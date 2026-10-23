"""F66 / CL-205 (2026-10-12): a committed record under the artifacts folder
never loses a word unseen, and a gate's re-run never replaces it.

Three parts, each planted rather than read from the live estate:
  * `architecture.record_change` — the ledger monitor's rule applied to one
    change of one record;
  * `artifact_records` — the nightly question, run against REAL throwaway git
    repositories;
  * `gate_report.write_record` / `keep` and the in-place-writer backlog.
"""

import json
import pathlib
import subprocess

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import gate_report
from adaptive_apex.health import artifact_records as AR
from adaptive_apex.health.checkers.architecture import record_change

REPO = pathlib.Path(__file__).resolve().parents[1]


# --------------------------------------------------------------------------
# record_change
# --------------------------------------------------------------------------

def test_line_endings_alone_are_the_same_record():
    assert record_change(b'{"a": 1}\n', b'{"a": 1}\r\n', "x.json")[0] == "SAME"


def test_a_byte_append_is_kept():
    assert record_change(b"r1\n", b"r1\nr2\n", "s.jsonl")[0] == "APPEND"


def test_a_json_list_that_only_grows_is_an_append_and_one_that_changes_is_not():
    old = json.dumps([{"seed": 1}, {"seed": 2}], indent=1).encode()
    grew = json.dumps([{"seed": 1}, {"seed": 2}, {"seed": 3}], indent=1).encode()
    edited = json.dumps([{"seed": 1}, {"seed": 9}, {"seed": 3}], indent=1).encode()
    assert record_change(old, grew, "mc_x.json")[0] == "APPEND"
    assert record_change(old, edited, "mc_x.json")[0] == "REWRITE"


def test_a_dict_record_replaced_is_a_rewrite():
    v, d = record_change(b'{"verdict": "GREEN"}', b'{"verdict": "RED"}', "mc_x.json")
    assert v == "REWRITE" and "not a prefix" in d


def test_a_struck_correction_in_markdown_is_kept_and_a_lost_line_is_not():
    old = "# r\n\nthe figure is 12\n"
    struck = "# r\n\n~~the figure is 12~~ 13 (corrected 2026-10-12)\n"
    lost = "# r\n\nthe figure is 13\n"
    assert record_change(old.encode(), struck.encode(), "r.md")[0] == "CORRECTED"
    assert record_change(old.encode(), lost.encode(), "r.md")[0] == "REWRITE"


def test_a_deleted_record_is_deleted():
    assert record_change(b"x", None, "x.json")[0] == "DELETED"


# --------------------------------------------------------------------------
# the nightly question, on real git repositories
# --------------------------------------------------------------------------

def _git(repo, *a):
    subprocess.run(["git", *a], cwd=repo, check=True, capture_output=True, env=git_env.scrubbed())


@pytest.fixture()
def repo(tmp_path):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@t")
    _git(tmp_path, "config", "user.name", "t")
    _git(tmp_path, "config", "core.autocrlf", "false")
    (tmp_path / "artifacts").mkdir()
    return tmp_path


def _commit(repo, files, msg="c"):
    for rel, text in files.items():
        p = repo / rel
        if text is None:
            p.unlink()
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(text if isinstance(text, bytes) else text.encode())
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", msg)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True,
                          text=True, env=git_env.scrubbed()).stdout.strip()


def test_a_committed_rewrite_is_named_with_its_commit(repo):
    _commit(repo, {"artifacts/mc_a.json": '{"v": "GREEN"}'})
    sha = _commit(repo, {"artifacts/mc_a.json": '{"v": "RED"}'}, "rerun")
    ch = AR.committed_changes(str(repo), cut=None)
    lost = AR.losses(ch)
    assert [(c.where, c.path, c.verdict) for c in lost] == [(sha, "artifacts/mc_a.json", "REWRITE")]
    r = AR.receipt_from("2026-10-12", ch, [])
    assert r.outcome == "AMBER" and sha[:9] in r.detail


def test_appends_line_endings_and_list_growth_stay_quiet(repo):
    _commit(repo, {"artifacts/s.jsonl": "a\n", "artifacts/l.json": "[1]", "artifacts/c.json": '{"x":1}\n'})
    _commit(repo, {"artifacts/s.jsonl": "a\nb\n", "artifacts/l.json": "[1, 2]",
                   "artifacts/c.json": b'{"x":1}\r\n'})
    ch = AR.committed_changes(str(repo), cut=None)
    assert len(ch) == 3 and AR.losses(ch) == []
    assert AR.receipt_from("2026-10-12", ch, []).outcome == "GREEN"


def test_a_file_outside_the_folder_is_not_read(repo):
    _commit(repo, {"data/x.json": "1", "artifacts/k.json": "1"})
    _commit(repo, {"data/x.json": "2"})
    assert AR.committed_changes(str(repo), cut=None) == []


def test_the_census_is_counted_and_not_raised_and_a_later_loss_is(repo):
    _commit(repo, {"artifacts/a.json": '{"v": 1}'})
    cut = _commit(repo, {"artifacts/a.json": '{"v": 2}'}, "old loss")
    ch = AR.committed_changes(str(repo), cut=cut)
    assert [c.census for c in AR.losses(ch)] == [True]
    assert AR.receipt_from("2026-10-12", ch, []).outcome == "GREEN"
    _commit(repo, {"artifacts/a.json": '{"v": 3}'}, "new loss")
    ch = AR.committed_changes(str(repo), cut=cut)
    assert sorted(c.census for c in AR.losses(ch)) == [False, True]
    assert AR.receipt_from("2026-10-12", ch, []).outcome == "AMBER"


def test_an_uncommitted_rewrite_and_deletion_are_seen_and_a_line_ending_flip_is_not(repo):
    _commit(repo, {"artifacts/a.json": '{"v": 1}\n', "artifacts/b.json": "1",
                   "artifacts/c.json": '{"c": 1}\n'})
    (repo / "artifacts/a.json").write_text('{"v": 2}\n')
    (repo / "artifacts/b.json").unlink()
    (repo / "artifacts/c.json").write_bytes(b'{"c": 1}\r\n')
    (repo / "artifacts/new.json").write_text("untracked")
    w = AR.working_changes(str(repo))
    assert {(c.path, c.verdict) for c in AR.losses(w)} == {("artifacts/a.json", "REWRITE"),
                                                          ("artifacts/b.json", "DELETED")}
    r = AR.receipt_from("2026-10-12", [], w)
    assert r.outcome == "AMBER" and "still undoable from HEAD" in r.detail


def test_shadow_caps_amber_to_skipped_and_says_what_it_would_read(repo):
    _commit(repo, {"artifacts/a.json": "1"})
    _commit(repo, {"artifacts/a.json": "2"})
    r = AR.receipt_from("2026-10-12", AR.committed_changes(str(repo), cut=None), [], shadow=True)
    assert r.outcome == "SKIPPED" and "would read AMBER" in r.detail


def test_one_writer_losing_many_records_in_one_folder_is_one_line(repo):
    files = {f"artifacts/run/s_{i}.jsonl": "x\n" for i in range(5)}
    _commit(repo, files)
    _commit(repo, {k: None for k in files}, "cleanup")
    lines = AR.grouped(AR.losses(AR.committed_changes(str(repo), cut=None)))
    assert len(lines) == 1 and "5 records (5 DELETED)" in lines[0]


def test_a_repository_that_cannot_be_read_is_an_error_not_a_green(tmp_path):
    r, _ = AR.artifact_records_receipt("2026-10-12", str(tmp_path))
    assert r.outcome == "ERROR"


def test_the_census_cut_is_in_this_repository():
    assert AR.census_shas(str(REPO)), f"{AR.CENSUS_CUT} is not a commit here"


# --------------------------------------------------------------------------
# the writer half
# --------------------------------------------------------------------------

@pytest.fixture()
def estate(tmp_path, monkeypatch):
    monkeypatch.setattr(gate_report, "REPO", tmp_path)
    monkeypatch.setattr(gate_report, "ARTIFACTS", tmp_path / "artifacts")
    monkeypatch.setattr(gate_report.tempfile, "gettempdir", lambda: str(tmp_path / "tmp"))
    (tmp_path / "artifacts").mkdir()
    return tmp_path


def test_the_first_run_creates_the_record(estate):
    out = gate_report.write_record('{"v": 1}', "artifacts/mc_x.json")
    assert out == estate / "artifacts" / "mc_x.json"
    assert out.read_text(encoding="utf-8") == '{"v": 1}'


def test_a_rerun_that_differs_leaves_the_record_and_goes_to_scratch(estate, capsys):
    rec = gate_report.write_record('{"v": "GREEN"}', "artifacts/mc_x.json")
    out = gate_report.write_record('{"v": "RED"}', "artifacts/mc_x.json")
    assert rec.read_text(encoding="utf-8") == '{"v": "GREEN"}'
    assert out == estate / "tmp" / "amos_gate_runs" / "mc_x.json"
    assert out.read_text(encoding="utf-8") == '{"v": "RED"}'
    assert "keep mc_x.json" in capsys.readouterr().err


def test_a_rerun_with_the_same_text_writes_nothing(estate):
    rec = gate_report.write_record('{"v": 1}\n', "artifacts/mc_x.json")
    rec.write_bytes(b'{"v": 1}\r\n')                       # a checkout's line endings
    assert gate_report.write_record('{"v": 1}\n', "artifacts/mc_x.json") == rec
    assert rec.read_bytes() == b'{"v": 1}\r\n'
    assert not (estate / "tmp").exists()


def test_a_path_outside_the_folder_is_written_as_before(estate):
    p = estate / "elsewhere" / "out.json"
    gate_report.write_record("1", p)
    assert gate_report.write_record("2", p) == p and p.read_text(encoding="utf-8") == "2"


def test_keep_makes_a_new_record_and_never_lands_on_one(estate):
    gate_report.write_record("A", "artifacts/mc_x.json")
    gate_report.write_record("B", "artifacts/mc_x.json")
    new = gate_report.keep("mc_x.json", "artifacts/mc_x_2026-10-12.json")
    assert new.read_text(encoding="utf-8") == "B"
    with pytest.raises(gate_report.RecordExists):
        gate_report.keep("mc_x.json", "artifacts/mc_x.json")
    with pytest.raises(ValueError):
        gate_report.keep("mc_x.json", estate / "data" / "x.json")


def test_the_in_place_backlog_only_shrinks_and_names_no_migrated_gate():
    """A new gate that writes its record in place fails here: use
    `gate_report.write_record` (or `write_report`). A migrated gate must
    leave the backlog the same act."""
    now = set(gate_report.in_place_writers(REPO))
    grown = sorted(now - gate_report.LEGACY_IN_PLACE)
    stale = sorted(gate_report.LEGACY_IN_PLACE - now)
    assert not grown, f"new in-place writers (use gate_report.write_record): {grown}"
    assert not stale, f"no longer in-place writers, remove from LEGACY_IN_PLACE: {stale}"


def test_every_gate_the_history_caught_rewriting_its_record_is_migrated():
    for name in gate_report.MIGRATED_F66:
        s = (REPO / "scripts" / name).read_text(encoding="utf-8")
        assert "gate_report.write_record(" in s, name
        assert name not in gate_report.LEGACY_IN_PLACE, name


def test_an_r24_rebaseline_is_a_new_dated_record_and_the_newest_governs(tmp_path, monkeypatch):
    import sys as _sys
    _sys.path.insert(0, str(REPO / "tools"))
    import r24_conformance as r24
    (tmp_path / "artifacts").mkdir()
    (tmp_path / "artifacts" / "r24_ratchet.json").write_text('{"gates": {}, "frozen": 1}')
    monkeypatch.setattr(r24, "REPO", str(tmp_path))
    monkeypatch.setattr(gate_report, "REPO", tmp_path)
    monkeypatch.setattr(gate_report, "ARTIFACTS", tmp_path / "artifacts")
    assert r24.load_ratchet(str(tmp_path)) == {"gates": {}, "frozen": 1}
    for _ in range(2):
        monkeypatch.setattr(_sys, "argv", ["r24", "--write", "--on", "2026-10-12"])
        r24.main()
    dated = sorted(p.name for p in (tmp_path / "artifacts" / "r24_ratchet").iterdir())
    assert dated == ["2026-10-12-01.json", "2026-10-12-02.json"]
    assert r24.ratchet_path(str(tmp_path)).endswith("2026-10-12-02.json")
    assert "frozen" not in r24.load_ratchet(str(tmp_path))
    assert (tmp_path / "artifacts" / "r24_ratchet.json").read_text() == '{"gates": {}, "frozen": 1}'
