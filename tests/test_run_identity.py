"""F107 CODE-IDENTITY (CL-372, CL-376, CL-377): the run-identity record and
the tolerant ledger reader. The planted-world gate is
scripts/mc_f107_code_identity.py; these pin the units it rests on."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from dataclasses import asdict

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import locked_append
from adaptive_apex.governance import run_identity as RI
from adaptive_apex.health import ledger as LG
from adaptive_apex.health import receipt_identity as RX


def _r(i=0, **kw):
    base = dict(run_on="2026-10-23", checker="ALIVE", component_no=1, component_label="g",
                question_id=f"Q{i}", outcome="GREEN", seed=None, inputs_note="x", detail=f"d{i}")
    base.update(kw)
    return LG.CheckReceipt(**base)


# ------------------------------------------------------------ CL-372, the reader
def test_a_row_with_an_unknown_key_is_read_and_the_key_counted(tmp_path):
    p = tmp_path / LG.LEDGER_BASENAME
    row = asdict(_r())
    p.write_text(json.dumps(row) + "\n" + json.dumps(dict(row, code_identity={"commit": "x"})) + "\n")
    led = LG.HarnessLedger(str(tmp_path))
    got = led.receipts()
    assert len(got) == 2 and got[0] == got[1]
    assert led.unknown_keys == {"code_identity": 1}


def test_a_row_missing_a_required_field_is_refused_by_name():
    row = asdict(_r())
    del row["outcome"]
    with pytest.raises(LG.RowMalformed, match="outcome"):
        LG.receipt_from_row(row)
    # still a TypeError, which is what CheckReceipt(**row) raised before F107
    assert issubclass(LG.RowMalformed, TypeError)


def test_the_optional_field_may_be_absent():
    row = asdict(_r())
    del row["finding_id"]
    rec, extras = LG.receipt_from_row(row)
    assert rec.finding_id is None and extras == {}


def test_the_crew_page_reads_a_row_with_an_unknown_key_instead_of_dropping_it():
    from adaptive_apex.reporting.crew_projection import _receipts
    row = asdict(_r())
    out = _receipts([row, dict(row, release="r1"), {"run_on": "x"}])
    assert len(out) == 2          # the malformed third row is skipped, never invented


# ------------------------------------------------------------ the offset
def test_append_line_returns_the_offset_the_row_starts_at(tmp_path):
    p = tmp_path / "s.jsonl"
    assert locked_append.append_line(str(p), "abc") == 0
    assert locked_append.append_line(str(p), "de") == 4
    assert p.read_bytes()[4:7] == b"de\n"


# ------------------------------------------------------------ CL-377, attribution
def test_every_append_is_claimed_and_attributed_to_this_process(tmp_path):
    led = LG.HarnessLedger(str(tmp_path))
    for i in range(3):
        led.append(_r(i))
    att = RI.attribute(led.path, led.runs_path)
    assert [s for _, s, _ in att["rows"]] == [RI.ATTRIBUTED] * 3
    rid = att["rows"][0][2]
    assert att["idents"][rid]["pid"] == os.getpid()
    assert att["orphans"] == []


def test_a_row_written_without_a_claim_reads_unattributed_never_guessed(tmp_path):
    LG.HarnessLedger(str(tmp_path)).append(_r(0))
    LG.HarnessLedger(str(tmp_path), record_identity=False).append(_r(1))
    att = RI.attribute(str(tmp_path / LG.LEDGER_BASENAME), str(tmp_path / LG.RUNS_BASENAME))
    assert [s for _, s, _ in att["rows"]] == [RI.ATTRIBUTED, RI.UNATTRIBUTED]


def test_a_rewritten_row_reads_mismatch_and_a_truncated_one_leaves_an_orphan(tmp_path):
    led = LG.HarnessLedger(str(tmp_path))
    for i in range(3):
        led.append(_r(i))
    p = tmp_path / LG.LEDGER_BASENAME
    lines = p.read_bytes().splitlines(keepends=True)
    p.write_bytes(lines[0] + lines[1].replace(b'"d1"', b'"dX"') + lines[2])
    assert [s for _, s, _ in RI.attribute(str(p), led.runs_path)["rows"]][1] == RI.MISMATCH
    p.write_bytes(lines[0] + lines[1])
    assert len(RI.attribute(str(p), led.runs_path)["orphans"]) == 1


def test_one_identity_row_per_process_per_runs_file(tmp_path):
    led = LG.HarnessLedger(str(tmp_path))
    for i in range(4):
        led.append(_r(i))
    kinds = [json.loads(l)["kind_row"] for l in open(led.runs_path, encoding="utf-8")]
    assert kinds.count("identity") == 1 and kinds.count("claim") == 4


def test_a_module_loaded_after_the_identity_is_recorded_as_a_delta(tmp_path, monkeypatch):
    led = LG.HarnessLedger(str(tmp_path))
    led.append(_r(0))
    real = RI.loaded_sources
    monkeypatch.setattr(RI, "loaded_sources", lambda root: real(root) + ["zz_loaded_later.py"])
    led.append(_r(1))
    rows = [json.loads(l) for l in open(led.runs_path, encoding="utf-8")]
    # order-safe: the identity is computed once per PROCESS, so in a long run
    # the modules earlier tests loaded are rightly in a delta too, and sort
    # before the planted one. Assert the planted file is recorded exactly once.
    named = [f["path"] for r in rows if r["kind_row"] == "identity_delta" for f in r["files"]]
    assert named.count("zz_loaded_later.py") == 1
    idents, _ = RI.read_runs(led.runs_path)
    assert any(f["path"] == "zz_loaded_later.py"
               for i in idents.values() for f in i.get("loaded_later", []))


def test_a_failed_claim_never_loses_the_receipt(tmp_path, monkeypatch, capsys):
    def boom(self, *a):
        raise OSError("disk says no")
    monkeypatch.setattr(RI.RunRecorder, "claim", boom)
    LG.HarnessLedger(str(tmp_path)).append(_r(0))
    assert len(LG.HarnessLedger(str(tmp_path)).receipts()) == 1
    assert "UNATTRIBUTED" in capsys.readouterr().err


# ------------------------------------------------------------ CL-376, identity
def _git(cwd, *a):
    subprocess.run(["git", *a], cwd=str(cwd), check=True, capture_output=True,
                   env=git_env.scratch_env(cwd))


@pytest.fixture
def tree(tmp_path, monkeypatch):
    for k, v in git_env.scrubbed().items():
        monkeypatch.setenv(k, v)
    d = tmp_path / "tree"
    d.mkdir()
    _git(d, "init", "-q")
    _git(d, "config", "user.email", "t@example.invalid")
    _git(d, "config", "user.name", "t")
    _git(d, "config", "core.autocrlf", "false")
    (d / "a.py").write_bytes(b"X = 1\n")
    _git(d, "add", "a.py")
    _git(d, "commit", "-q", "-m", "base")
    past = time.time() - 3600
    os.utime(d / "a.py", (past - 10, past - 10))
    return d, past


def test_a_clean_tree_names_its_commit_and_no_file(tree):
    d, past = tree
    i = RI.identity(str(d), rels=["a.py"], started=past)
    assert i["kind"] == "tree" and len(i["commit"]) == 40
    assert i["not_named"] == [] and i["faithful"] and i["uncommitted_digest"] is None


def test_two_different_uncommitted_edits_give_two_identities(tree):
    d, past = tree
    (d / "a.py").write_bytes(b"X = 2\n")
    os.utime(d / "a.py", (past - 5, past - 5))
    i1 = RI.identity(str(d), rels=["a.py"], started=past)
    (d / "a.py").write_bytes(b"X = 3\n")
    os.utime(d / "a.py", (past - 5, past - 5))
    i2 = RI.identity(str(d), rels=["a.py"], started=past)
    assert [(f["path"], f["state"]) for f in i1["not_named"]] == [("a.py", RI.UNCOMMITTED)]
    assert i1["commit"] == i2["commit"]
    assert i1["uncommitted_digest"] != i2["uncommitted_digest"]


def test_a_file_changed_after_the_process_started_makes_the_identity_not_faithful(tree):
    d, past = tree
    os.utime(d / "a.py", (past + 5, past + 5))
    i = RI.identity(str(d), rels=["a.py"], started=past)
    assert [(f["path"], f["state"]) for f in i["not_named"]] == [("a.py", RI.CHANGED_SINCE_START)]
    assert not i["faithful"]


def test_a_release_is_checked_against_its_own_manifest_without_git(tmp_path):
    rel = tmp_path / "rel"
    rel.mkdir()
    (rel / "a.py").write_bytes(b"X = 1\n")
    (rel / "RELEASE.json").write_text(json.dumps({"release_id": "rT", "commit": "c", "live_root": str(tmp_path)}))
    (rel / "RELEASE.manifest.json").write_text(json.dumps({"a.py": RI.blob_id(b"X = 1\n")}))
    past = time.time() - 3600
    os.utime(rel / "a.py", (past - 10, past - 10))
    assert RI.identity(str(rel), rels=["a.py"], started=past)["not_named"] == []
    (rel / "a.py").write_bytes(b"X = 9\n")
    os.utime(rel / "a.py", (past - 10, past - 10))
    i = RI.identity(str(rel), rels=["a.py"], started=past)
    assert i["release_id"] == "rT"
    assert [(f["path"], f["state"]) for f in i["not_named"]] == [("a.py", RI.EDITED_AFTER_EXPORT)]


def test_an_unreadable_check_is_never_read_as_clean(tmp_path):
    d = tmp_path / "rel"
    d.mkdir()
    (d / "RELEASE.json").write_text(json.dumps({"release_id": "r", "commit": "c", "live_root": str(tmp_path)}))
    i = RI.identity(str(d), rels=[], started=time.time())
    assert i["not_named_checked"] is False and i["faithful"] is False


def test_identity_names_the_loaded_sources_of_this_process():
    # the list is taken BEFORE identity(): identity itself imports deploy_gate
    # lazily, and a module loaded after the snapshot belongs to the delta row
    root = RI.code_root()
    rels = RI.loaded_sources(root)
    i = RI.identity(root)
    assert "adaptive_apex/governance/run_identity.py" in rels
    assert i["files"] == len(rels) and i["python"] == sys.version.split()[0]


# ------------------------------------------------------------ the day reader
def test_the_day_report_counts_attributed_and_unattributed_rows(tmp_path):
    LG.HarnessLedger(str(tmp_path)).append(_r(0))
    LG.HarnessLedger(str(tmp_path)).append(_r(1, run_on="2026-10-22"))
    LG.HarnessLedger(str(tmp_path), record_identity=False).append(_r(2))
    rep = RX.day_report("2026-10-23", root=str(tmp_path))
    assert rep["rows"] == 2
    assert rep["states"] == {RI.ATTRIBUTED: 1, RI.UNATTRIBUTED: 1}
    assert rep["runs"][0]["rows"] == 1
    assert "1 of 2 rows UNATTRIBUTED" in RX.code_line(rep)


def test_uncommitted_bytes_are_kept_once_per_blob_and_reproduce_the_blob(tree, tmp_path):
    d, past = tree
    runs = str(tmp_path / "runs" / "harness_runs.jsonl")
    rec = RI.RunRecorder(runs, root=str(d))
    clean = RI.identity(str(d), rels=["a.py"], started=past)
    rec._keep_sources(clean)
    assert not os.path.exists(RI.sources_path_for(runs))     # a clean tree keeps nothing
    (d / "a.py").write_bytes(b"X = 2\n")
    os.utime(d / "a.py", (past - 5, past - 5))
    i1 = RI.identity(str(d), rels=["a.py"], started=past)
    rec._keep_sources(i1)
    rec._keep_sources(i1)                                     # once per blob
    blob = i1["not_named"][0]["blob"]
    assert RI.kept_blobs(RI.sources_path_for(runs)) == {blob}
    assert RI.source_bytes(RI.sources_path_for(runs), blob) == b"X = 2\n"
    (d / "a.py").write_bytes(b"X = 3\n")                      # the working copy moves on
    assert RI.source_bytes(RI.sources_path_for(runs), blob) == b"X = 2\n"


def test_the_local_blob_id_is_the_release_manifests_blob_id():
    from adaptive_apex.governance.release import blob_id as release_blob_id
    for data in (b"", b"X = 1\n", bytes(range(256)) * 3):
        assert RI.blob_id(data) == release_blob_id(data)


def test_a_plain_export_with_no_git_and_no_stamp_reads_not_checked_never_clean(tmp_path, monkeypatch):
    for k, v in git_env.scrubbed().items():
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    d = tmp_path / "export"
    d.mkdir()
    (d / "a.py").write_bytes(b"X = 1\n")
    i = RI.identity(str(d), rels=["a.py"], started=time.time() + 60)
    assert i["kind"] == "tree" and i["commit"] is None
    assert i["not_named_checked"] is False and i["faithful"] is False
