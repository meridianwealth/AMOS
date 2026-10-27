"""F109 / CL-367 — who may adopt the live code, on what authority (option A as
RULED by Hussain, ledger addendum 874).

Each test builds a tiny live tree with git: commit one is exported as a real
release; commit two adds ledger addenda that name it, so the resolver reads
HEAD exactly as it does live. Every PLANT has a TWIN that must pass:

* compensation 1 — `--by` resolves on the COMMITTED ledger to a ruling by
  Hussain whose addendum names the release; free text, an unrelated ruling,
  a provisional, a struck or negated ruling, an uncommitted one, and a
  reversed or deferred ticket are each refused; `--interim` bypasses none;
* compensation 2 — an edited stamp, and a release with no build record, are
  refused; the restored stamp adopts;
* compensation 3 — the nightly reads GREEN on a clean history and AMBER on a
  hand-set current, a re-pointed junction, a stamp edited after adoption, a
  history row the chain never saw, a chain act the history lost, a chain
  rewritten since the last anchor, an edited legacy act, and a rollback with
  no ruling;
* break-glass — a rollback without authority, or on a broken chain, still
  rolls back and says so.

Windows-only where a junction is made (`mklink /J`), like test_release_model.
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.governance import adopt_authority as AA     # noqa: E402
from adaptive_apex.governance import git_env                   # noqa: E402
from adaptive_apex.governance import live_root as LR           # noqa: E402
from adaptive_apex.governance import release as R              # noqa: E402
from adaptive_apex.health import release_authority as RA       # noqa: E402
from adaptive_apex.reporting import receipts as RC             # noqa: E402

ON = dt.date(2026, 10, 26)
NL = chr(10)


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                          text=True, check=True, env=git_env.scrubbed()).stdout


def _ledger(rid: str, other: str) -> str:
    return NL.join([
        "# ledger", "",
        f"## Addendum 900 — R-T-1 RULED by Hussain: adopt {rid}", "",
        "**His words, verbatim:** *\"go\"*", "",
        f"RULINGS: R-T-1 RULED by Hussain, *\"go\"* (adopt {rid})", "",
        "## Addendum 901 — an unrelated ruling", "",
        "RULINGS: R-U-1 RULED by Hussain, *\"yes\"*", "",
        "## Addendum 902 — a provisional", "",
        f"RULINGS: none asked; R-P-1 self-resolved, PROVISIONAL, in force (adopt {rid})", "",
        "## Addendum 903 — a struck ruling", "",
        f"RULINGS: ~~R-S-1 RULED by Hussain, *\"yes\"* (adopt {rid})~~ withdrawn", "",
        "## Addendum 904 — a negated verb", "",
        f"RULINGS: R-N-1 is the reading kept for {rid}. None ruled by Hussain", "",
        "## Addendum 905 — a range", "",
        f"RULINGS: R-G-1..3 RATIFIED by Hussain, *\"all three\"* ({rid})", "",
        "## Addendum 906 — a ruling about another release", "",
        f"RULINGS: R-O-1 RULED by Hussain, *\"yes\"* (adopt {other})", ""])


@pytest.fixture
def estate(tmp_path):
    """(live, release folder, release id, commit) with the ledger committed at HEAD."""
    live = tmp_path / "Live_Tree"
    live.mkdir()
    _git(live, "init", "-q")
    _git(live, "config", "user.email", "t@t")
    _git(live, "config", "user.name", "t")
    _git(live, "config", "core.autocrlf", "true")
    (live / "scripts").mkdir()
    (live / "scripts" / "loop_x.py").write_bytes(b"x = 1\n")
    (live / "data").mkdir()
    (live / "data" / "fixture.csv").write_bytes(b"a\n")
    (live / "artifacts").mkdir()
    (live / "artifacts" / "r.json").write_bytes(b"{}\n")
    _git(live, "add", "-A")
    _git(live, "commit", "-q", "-m", "code")
    sha = _git(live, "rev-parse", "HEAD").strip()
    rid = R.release_id_for(sha, ON)
    dest = live.parent / "releases" / rid
    R.export(live, sha, dest, on=ON)
    (live / "MILESTONE_LEDGER.md").write_text(_ledger(rid, "r20261001-0000000"), encoding="utf-8")
    _git(live, "add", "MILESTONE_LEDGER.md")
    _git(live, "commit", "-q", "-m", "ledger")
    return live, dest, rid, sha


def _second_release(live: Path, on=dt.date(2026, 10, 27)):
    (live / "scripts" / "loop_x.py").write_bytes(b"x = 2\n")
    _git(live, "commit", "-q", "-am", "code two")
    sha2 = _git(live, "rev-parse", "HEAD").strip()
    rid2 = R.release_id_for(sha2, on)
    dest2 = live.parent / "releases" / rid2
    R.export(live, sha2, dest2, on=on)
    led = (live / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    led += NL.join(["", "## Addendum 907 — adopt two", "",
                    f"RULINGS: R-T-2 RULED by Hussain, *\"go two\"* (adopt {rid2})", ""])
    (live / "MILESTONE_LEDGER.md").write_text(led, encoding="utf-8")
    _git(live, "commit", "-q", "-am", "ledger two")
    return dest2, rid2, sha2


def _tool(monkeypatch, live: Path):
    spec = importlib.util.spec_from_file_location("release_tool_f109", HERE / "tools" / "release.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "_live", lambda: live)
    return mod


def _resolve(estate, tok, tickets=()):
    live, _dest, rid, sha = estate
    return AA.resolve(tok, ledger_text=AA.committed_ledger(live), release_id=rid, commit=sha,
                      tickets=tickets)


# ──────────────────────────────────────────────────── compensation 1: authority

@pytest.mark.parametrize("tok,status", [
    ("R-T-1", AA.AUTHORISED), ("ADD-900", AA.AUTHORISED), ("R-G-2", AA.AUTHORISED),
    ("R-U-1", AA.UNBOUND), ("ADD-901", AA.UNBOUND), ("R-O-1", AA.UNBOUND),
    ("R-P-1", AA.UNRESOLVED), ("R-S-1", AA.UNRESOLVED), ("R-N-1", AA.UNRESOLVED),
    ("ADD-902", AA.UNRESOLVED), ("ADD-999", AA.UNRESOLVED), ("R-G-4", AA.UNRESOLVED),
    ("Hussain", AA.FREE_TEXT), ("adaptive-apex-oneclick-prod-c5", AA.FREE_TEXT), ("", AA.ABSENT),
])
def test_an_authority_resolves_only_to_a_committed_ruling_that_names_the_release(estate, tok, status):
    a = _resolve(estate, tok)
    assert a.status == status, (tok, a.reason)
    if status == AA.AUTHORISED:
        assert a.quote and a.bound_by.startswith("release id")


def test_plant_a_ruling_in_the_working_copy_only_does_not_resolve_and_the_twin_committed_does(estate):
    live, _dest, rid, sha = estate
    led = live / "MILESTONE_LEDGER.md"
    led.write_text(led.read_text(encoding="utf-8") + NL.join(
        ["", "## Addendum 908 — written, not committed", "",
         f"RULINGS: R-W-1 RULED by Hussain, *\"go\"* (adopt {rid})", ""]), encoding="utf-8")
    assert _resolve(estate, "R-W-1").status == AA.UNRESOLVED          # the plant: the working copy
    _git(live, "commit", "-q", "-am", "commit it")
    assert _resolve(estate, "R-W-1").status == AA.AUTHORISED          # the twin: on the record


def test_a_commit_prefix_binds_as_well_as_the_release_id(estate):
    live, _dest, rid, sha = estate
    text = "## Addendum 1 — x\n\nRULINGS: R-C-1 RULED by Hussain, *\"go\"* (commit " + sha[:9] + ")\n"
    a = AA.resolve("R-C-1", ledger_text=text, release_id=rid, commit=sha)
    assert a.ok and a.bound_by == f"commit {sha[:9]}"
    # CL-407: the near-miss differs from the commit in its FIRST digit whatever that digit is; the
    # fixture's hash changes with the time it is made, and an "f" prefixed onto sha[1:9] equalled
    # sha[:9] whenever the hash already began with f (about one run in sixteen)
    near = AA.resolve("R-C-1", ledger_text=text.replace(sha[:9], _near_miss(sha[:9])), release_id=rid, commit=sha)
    assert near.status == AA.UNBOUND


def _near_miss(prefix: str) -> str:
    """`prefix` with its first hex digit replaced by a DIFFERENT one, so it can never be a prefix
    of the commit it was cut from (CL-407)."""
    return ("e" if prefix[0] == "f" else "f") + prefix[1:]


@pytest.mark.parametrize("first", list("0123456789abcdef"))
def test_the_near_miss_is_never_a_prefix_of_its_commit_whatever_its_first_digit(first):
    """CL-407's plant and twin, with no git: every first digit, including the f the old construction
    collided on. The old construction is the RED plant; the helper is the GREEN twin."""
    sha = first + "1234567" + "0" * 32
    rid = "r20261027-" + sha[:7]
    text = "## Addendum 1 — x\n\nRULINGS: R-C-1 RULED by Hussain, *\"go\"* (commit " + sha[:9] + ")\n"
    old = AA.resolve("R-C-1", ledger_text=text.replace(sha[:9], "f" + sha[1:9]), release_id=rid, commit=sha)
    assert (old.status == AA.AUTHORISED) == (first == "f")          # the plant: collides on f only
    near = AA.resolve("R-C-1", ledger_text=text.replace(sha[:9], _near_miss(sha[:9])), release_id=rid, commit=sha)
    assert _near_miss(sha[:9])[0] != first and near.status == AA.UNBOUND


def test_tickets_authorise_only_an_approving_unreversed_ticket_that_names_the_release(estate):
    _live, _dest, rid, _sha = estate
    t = {"kind": "ticket", "ticket": "RT-1", "disposition": "ACCEPT_DEFAULT",
         "formulation": f"adopt {rid}", "his_words": "yes"}
    assert _resolve(estate, "RT-1", [t]).status == AA.AUTHORISED
    assert _resolve(estate, "RT-1", [dict(t, disposition="DEFER")]).status == AA.UNRESOLVED
    assert _resolve(estate, "RT-1", [t, {"kind": "reversed", "ticket": "RT-1"}]).status == AA.UNRESOLVED
    assert _resolve(estate, "RT-1", [t, dict(t, ticket="RT-2", supersedes="RT-1")]).status == AA.UNRESOLVED
    assert _resolve(estate, "RT-1", [dict(t, formulation="adopt something")]).status == AA.UNBOUND
    assert _resolve(estate, "RT-9", [t]).status == AA.UNRESOLVED


# ──────────────────────────────────────────────────── the tool: compensations 1 and 2

def _adopt_argv(rid, by, *extra):
    return ["adopt", rid, "--by", by, "--session", "test-session", "--on", "2026-10-26", *extra]


def test_plant_free_text_or_an_unbound_ruling_is_refused_even_with_interim_and_the_twin_adopts(estate, monkeypatch):
    live, dest, rid, _sha = estate
    tool = _tool(monkeypatch, live)
    AA.record_build(live, dest, on="2026-10-26")
    for by in ("Hussain", "R-U-1", "R-P-1"):
        with pytest.raises(SystemExit) as e:
            tool.main(_adopt_argv(rid, by, "--interim"))
        assert "not adopted" in str(e.value)
    assert LR.release_state(live).get("current") is None
    assert tool.main(_adopt_argv(rid, "R-T-1", "--interim")) == 0          # the twin
    st = LR.release_state(live)
    assert st["current"] == rid
    act = st["history"][-1]
    assert act["authority"]["status"] == AA.AUTHORISED and act["session"] == "test-session"
    rows, post = AA.read_acts(live)
    assert post["posture"] == RC.VALID
    assert [r["kind"] for r in rows] == [AA.GENESIS, AA.BUILD, AA.ADOPT]
    assert act["act_receipt"] == rows[-1]["hash"]


def test_plant_a_stamp_edited_to_pass_after_its_build_is_refused_and_the_restored_twin_adopts(estate, monkeypatch):
    live, dest, rid, _sha = estate
    tool = _tool(monkeypatch, live)
    AA.record_build(live, dest, on="2026-10-26")
    stamp = dest / LR.STAMP
    good = stamp.read_bytes()
    R.update_stamp(dest, gate={"status": "PASS"})                         # the plant
    with pytest.raises(SystemExit) as e:
        tool.main(_adopt_argv(rid, "R-T-1"))
    assert "edited after its gate ran" in str(e.value)
    stamp.write_bytes(good)                                               # the twin
    assert tool.main(_adopt_argv(rid, "R-T-1", "--interim")) == 0


def test_a_release_with_no_build_record_is_refused_even_with_interim(estate, monkeypatch):
    live, _dest, rid, _sha = estate
    tool = _tool(monkeypatch, live)
    with pytest.raises(SystemExit) as e:
        tool.main(_adopt_argv(rid, "R-T-1", "--interim"))
    assert "no build record" in str(e.value)


def test_a_broken_chain_refuses_an_adopt_in_the_library_itself(estate):
    live, dest, rid, _sha = estate
    AA.record_build(live, dest, on="2026-10-26")
    p = AA.acts_path(live)
    lines = p.read_text(encoding="utf-8").splitlines()
    row = json.loads(lines[1]); row["event"]["gate_status"] = "PASS"
    p.write_text(NL.join([lines[0], json.dumps(row, sort_keys=True)]) + NL, encoding="utf-8")
    with pytest.raises(R.ReleaseRefused):
        R.adopt(live, dest, on=ON, by="R-T-1")
    assert LR.release_state(live).get("current") is None


def test_the_stamp_digest_is_canonical_and_moves_with_any_field():
    a = {"gate": {"status": "FAIL", "new_failures": ["t"]}, "release_id": "r"}
    b = {"release_id": "r", "gate": {"new_failures": ["t"], "status": "FAIL"}}
    assert AA.stamp_digest(a) == AA.stamp_digest(b)
    assert AA.stamp_digest(a) != AA.stamp_digest({**a, "gate": {"status": "PASS", "new_failures": ["t"]}})


# ──────────────────────────────────────────────────── break-glass rollback

def _two_adopted(estate, monkeypatch):
    live, dest, rid, sha = estate
    tool = _tool(monkeypatch, live)
    AA.record_build(live, dest, on="2026-10-26")
    assert tool.main(_adopt_argv(rid, "R-T-1", "--interim")) == 0
    dest2, rid2, _ = _second_release(live)
    AA.record_build(live, dest2, on="2026-10-27")
    assert tool.main(["adopt", rid2, "--by", "R-T-2", "--session", "s", "--on", "2026-10-27", "--interim"]) == 0
    return tool, live, rid, rid2


def test_a_rollback_without_authority_still_rolls_back_and_the_nightly_names_it(estate, monkeypatch):
    tool, live, rid, rid2 = _two_adopted(estate, monkeypatch)
    out, _n, d = RA.reading_for(str(live), ledger_text=AA.committed_ledger(live), tickets=[])
    assert out == "GREEN", d                                              # the twin: two authorised adopts
    assert tool.main(["rollback", "--by", "the new release is hurting fills", "--why", "break-glass",
                      "--on", "2026-10-27"]) == 0
    st = LR.release_state(live)
    assert st["current"] == rid and st["history"][-1]["authority"]["status"] == AA.FREE_TEXT
    out, _n, d = RA.reading_for(str(live), ledger_text=AA.committed_ledger(live), tickets=[])
    assert out == "AMBER" and "rollback" in d and "no matching ruling" in d
    rows, _ = AA.read_acts(live)
    assert rows[-1]["kind"] == AA.ROLLBACK


def test_a_rollback_on_a_broken_chain_rolls_back_and_records_the_chain_error(estate, monkeypatch):
    tool, live, rid, rid2 = _two_adopted(estate, monkeypatch)
    p = AA.acts_path(live)
    p.write_text(p.read_text(encoding="utf-8").replace('"go two"', '"go 2"'), encoding="utf-8")
    assert tool.main(["rollback", "--by", "R-T-1", "--why", "x", "--on", "2026-10-27"]) == 0
    act = LR.release_state(live)["history"][-1]
    assert LR.release_state(live)["current"] == rid
    assert act["act_receipt"] is None
    assert "TAMPERED" in act["chain_error"]


# ──────────────────────────────────────────────────── compensation 3: the nightly

def _clean(estate, monkeypatch):
    live, dest, rid, sha = estate
    tool = _tool(monkeypatch, live)
    AA.record_build(live, dest, on="2026-10-26")
    assert tool.main(_adopt_argv(rid, "R-T-1", "--interim")) == 0
    return live, dest, rid


def _read(live, **kw):
    return RA.reading_for(str(live), ledger_text=AA.committed_ledger(live), tickets=[], **kw)


def test_twin_a_clean_authorised_adopt_reads_green_and_anchors_the_chain_head(estate, monkeypatch):
    live, _dest, rid = _clean(estate, monkeypatch)
    out, _n, d = _read(live)
    assert out == "GREEN", d
    assert "AUTHORISED" in d and "ANCHOR seq=2 head=" in d and "its build record" in d


def _write_state(live, st):
    LR.write_release_state(live, st)


@pytest.mark.parametrize("plant,needle", [
    ("current", "current was set by hand"),
    ("history_row", "not on the release-acts chain"),
    ("history_lost", "does not carry"),
    ("stamp", "digest its build recorded"),
])
def test_plant_each_contradiction_reads_amber(estate, monkeypatch, plant, needle):
    live, dest, rid = _clean(estate, monkeypatch)
    st = LR.release_state(live)
    if plant == "current":
        st["current"] = "r20261001-0000000"; _write_state(live, st)
    elif plant == "history_row":
        st["history"].append({"on": "2026-10-26", "act": "adopt", "release_id": rid, "commit": "",
                              "by": "R-T-1", "why": ""}); _write_state(live, st)
    elif plant == "history_lost":
        st["history"] = []; _write_state(live, st)
    elif plant == "stamp":
        R.update_stamp(dest, gate={"status": "PASS"})
    out, _n, d = _read(live)
    assert out == "AMBER" and needle in d, d


def test_plant_a_junction_re_pointed_by_hand_reads_amber(estate, monkeypatch):
    live, dest, rid = _clean(estate, monkeypatch)
    dest2, rid2, _ = _second_release(live)
    link = LR.releases_dir(live) / LR.CURRENT_LINK
    R.remove_junction(link)
    R.make_junction(link, dest2)
    out, _n, d = _read(live)
    assert out == "AMBER" and "re-pointed by hand" in d, d


def test_plant_a_chain_rewritten_consistently_is_caught_by_the_last_nights_anchor(estate, monkeypatch):
    live, dest, rid = _clean(estate, monkeypatch)
    out, _n, d = _read(live)
    import re as _re
    m = _re.search(r"ANCHOR seq=(\d+) head=([0-9a-f]{64})", d)
    anchor = (int(m.group(1)), m.group(2))
    assert _read(live, anchor=anchor)[0] == "GREEN"                       # the twin: unchanged
    # the plant: rebuild the whole chain consistently with one field changed
    rows, _ = AA.read_acts(live)
    p = AA.acts_path(live)
    p.unlink()
    for r in rows:
        ev = dict(r["event"])
        if r["kind"] == AA.ADOPT:
            ev["why"] = "rewritten"
        RC.append(str(p), t=r["t"], kind=r["kind"], event=ev)
    assert AA.read_acts(live)[1]["posture"] == RC.VALID                   # it verifies on its own
    out, _n, d = _read(live, anchor=anchor)
    assert out == "AMBER" and "rewritten" in d, d


def test_plant_an_edited_legacy_act_breaks_the_genesis_digest(estate, monkeypatch):
    live, dest, rid, sha = estate
    _write_state(live, {"current": None, "previous": None, "history": [
        {"on": "2026-10-19", "act": "adopt", "release_id": rid, "commit": sha, "by": "Hussain",
         "why": "R-T-1 go now"}]})
    AA.record_genesis(live, on="2026-10-26")
    st = LR.release_state(live); st["current"] = rid; _write_state(live, st)
    R._point_current(LR.releases_dir(live), dest)
    out, _n, d = _read(live)
    assert out == "GREEN", d                                              # the twin: the legacy act resolves
    assert "(legacy)" in d and "genesis attestation only" in d
    st["history"][0]["why"] = "R-T-1 go now, edited"; _write_state(live, st)
    out, _n, d = _read(live)
    assert out == "AMBER" and "no longer hash to its digest" in d, d


def test_plant_a_legacy_act_citing_no_ruling_reads_amber(estate):
    live, dest, rid, sha = estate
    _write_state(live, {"current": rid, "previous": None, "history": [
        {"on": "2026-10-19", "act": "adopt", "release_id": rid, "commit": sha, "by": "Hussain",
         "why": "go now"}]})
    AA.record_genesis(live, on="2026-10-26")
    R._point_current(LR.releases_dir(live), dest)
    out, _n, d = _read(live)
    assert out == "AMBER" and "no matching ruling" in d and "FREE_TEXT" in d, d


def test_no_release_ever_adopted_reads_skipped(tmp_path):
    out, _n, d = RA.reading_for(str(tmp_path), ledger_text="", tickets=[])
    assert out == "SKIPPED"


def test_the_receipt_is_born_in_shadow_and_never_takes_the_nightly_down(estate, monkeypatch):
    live, dest, rid = _clean(estate, monkeypatch)
    st = LR.release_state(live); st["current"] = "r20261001-0000000"; _write_state(live, st)
    rc = RA.authority_receipt("2026-10-26", str(live), shadow=True, ledger_text=AA.committed_ledger(live),
                              tickets=[])
    assert rc.outcome == "SKIPPED" and rc.detail.startswith("SHADOW") and rc.question_id == "HC.release.authority"
    (live / LR.STATE_REL).write_text("{not json", encoding="utf-8")     # an unreadable record
    bad = RA.authority_receipt("2026-10-26", str(live), ledger_text="", tickets=[])
    assert bad.outcome == "ERROR" and "JSONDecodeError" in bad.detail


def test_the_genesis_is_written_once(estate):
    live, *_ = estate
    AA.record_genesis(live, on="2026-10-26")
    with pytest.raises(ValueError):
        AA.record_genesis(live, on="2026-10-26")


def test_the_chain_file_is_an_evidence_store_by_class():
    from adaptive_apex.governance import live_stores as LS
    assert LS.classify("data/governance/release_acts.jsonl") == LS.E
