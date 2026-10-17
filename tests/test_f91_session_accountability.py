"""F91 / CL-305 (addendum 773): session accountability — the assignments
ledger, the hand-off verifier, the nightly question and their readers. Every
test PLANTS its own ledger under tmp_path; none reads the live estate."""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.health import assignment_health as AH

KEY = "F99-PLANTED"


def _cluster(rows=("901",)):
    return {KEY: SimpleNamespace(key=KEY, rows=tuple(rows), files=("adaptive_apex/x.py",))}


def _verify(root, *, live=(), report=True, tests_ok=True, leftovers="- CL-901: FAULT"):
    if report:
        AS.record_handoff(KEY, "s1", on="2026-11-02", by="a",
                          sections={s: "none" for s in AS.SECTIONS}, root=root)
    led = (f"## Addendum 9001 — {KEY} (2026-11-02)\n\nin a1b2c3d.\n\n**LEFTOVERS:**\n"
           f"{leftovers}\n\nRULINGS: none.\nFILES: none.\n")
    return HC.verify(KEY, state=AS.load(root), clusters=_cluster(), open_rows=set(live),
                     ledger=led, handoff_rows=AS.handoffs(root), known_cl=lambda i: i == "CL-901",
                     is_commit_f=lambda t: t == "a1b2c3d", is_ancestor_f=lambda t: True,
                     at_head_f=lambda fs: (True, []), tests_f=lambda ts: (tests_ok, "x"),
                     select_f=lambda f, extra=(): ["tests/test_x.py"], head="h")


def test_a_cluster_is_owned_by_one_session_at_a_time(tmp_path):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path)
    with pytest.raises(AS.AssignmentRefused):
        AS.hand(KEY, "s2", by="a", on="2026-11-02", rows=[], root=tmp_path)
    assert AS.open_owner(KEY, tmp_path) == "s1"


def test_a_row_added_inherits_the_open_session_and_is_refused_with_none(tmp_path):
    with pytest.raises(AS.AssignmentRefused):
        AS.add_row(KEY, "CL-902", by="door", on="2026-11-01", root=tmp_path)
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=[], root=tmp_path)
    assert AS.add_row(KEY, "CL-902", by="door", on="2026-11-02", root=tmp_path)["session"] == "s1"
    assert AS.current(KEY, tmp_path).all_rows == ["CL-902"]


def test_close_needs_a_passing_verdict_or_a_stated_reason(tmp_path):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=[], root=tmp_path)
    with pytest.raises(AS.AssignmentRefused):
        AS.close(KEY, by="s1", on="2026-11-02", verdict={"passed": False, "missing": ["R"]},
                 root=tmp_path)
    AS.close(KEY, by="a", on="2026-11-02", verdict={"passed": False}, why="re-handed",
             root=tmp_path)
    assert AS.current(KEY, tmp_path).state == "CLOSED"


def test_the_report_needs_all_five_sections(tmp_path):
    with pytest.raises(AS.AssignmentRefused):
        AS.record_handoff(KEY, "s1", on="2026-11-02", by="a",
                          sections={"landed": "x"}, root=tmp_path)


def test_the_verifier_passes_a_finished_cluster_and_names_each_missing_check(tmp_path):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path)
    assert _verify(tmp_path)["passed"]
    bad = _verify(tmp_path, live=("901",), tests_ok=False, leftovers="- an untagged item")
    assert {m.split(":")[0] for m in bad["missing"]} == {"R", "B", "T", "L"}


def test_a_cluster_file_off_head_fails_the_tests_check(tmp_path):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path)
    AS.record_handoff(KEY, "s1", on="2026-11-02", by="a",
                      sections={s: "none" for s in AS.SECTIONS}, root=tmp_path)
    v = HC.verify(KEY, state=AS.load(tmp_path), clusters=_cluster(), open_rows=set(), ledger="",
                  handoff_rows=AS.handoffs(tmp_path), known_cl=lambda i: True,
                  is_commit_f=lambda t: False, is_ancestor_f=lambda t: True,
                  at_head_f=lambda fs: (False, ["adaptive_apex/x.py"]),
                  tests_f=lambda ts: (True, "x"), select_f=lambda f, extra=(): ["tests/t.py"])
    assert "not a reading at HEAD" in v["checks"]["T"][1]


def test_leftovers_tags_follow_addendum_700():
    known = lambda i: i in ("CL-1", "CL-2")
    ok, _ = HC.check_leftovers("**LEFTOVERS:**\n- CL-1: x\n- FIXED CL-2\n- LIMIT — by design\n"
                               "- ROW I60\n\nRULINGS: none", known)
    assert ok
    assert not HC.check_leftovers("**LEFTOVERS:**\n- CL-3: x\n", known)[0]      # dead id
    assert not HC.check_leftovers("no block here", known)[0]
    assert HC.check_leftovers("**LEFTOVERS:** none\n", known)[0]


def test_a_row_waiting_on_a_ruling_is_not_a_stall(tmp_path):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path)
    kw = dict(state=AS.load(tmp_path), clusters=_cluster(), open_rows={"901"},
              verify_f=lambda c: {"passed": True}, progress_f=lambda *a: [], claims=[])
    assert [f["kind"] for f in AH.assess("2026-11-09", **kw)["findings"]] == ["STALL"]
    res = AH.assess("2026-11-09", ruling_rows={"901"}, **kw)
    assert res["findings"] == [] and res["waiting_on_ruling"] == [KEY]


def test_a_commit_naming_the_cluster_is_progress(tmp_path):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path)
    res = AH.assess("2026-11-09", state=AS.load(tmp_path), clusters=_cluster(), open_rows={"901"},
                    verify_f=lambda c: {"passed": True}, progress_f=lambda *a: ["2026-11-08"],
                    claims=[])
    assert res["findings"] == []


def test_in_shadow_every_condition_reads_skipped_and_names_its_session():
    res = {"findings": [{"kind": "STALL", "cluster": KEY, "session": "s1", "detail": "d"}],
           "checked": [KEY], "waiting_on_ruling": [], "half_finished": [KEY]}
    rs = AH.receipts_from("2026-11-09", res, shadow=True)
    assert {r.outcome for r in rs} == {"SKIPPED"} and "[s1]" in rs[0].detail
    assert all(r.checker == "ARCHITECTURE" for r in rs)           # the inlet keeps them
    assert {r.outcome for r in AH.receipts_from("2026-11-09", res, shadow=False)} == {"AMBER"}


def test_the_alert_rule_is_silent_in_shadow_and_pages_p1_when_adopted(tmp_path):
    from adaptive_apex.alerts import rules
    p = tmp_path / "data" / "health" / "assignments_health.json"
    p.parent.mkdir(parents=True)
    rec = {"run_on": "2026-11-09", "shadow": True, "checked": [KEY],
           "findings": [{"kind": "STALL", "cluster": KEY, "session": "s1", "detail": "d"}]}
    p.write_text(json.dumps(rec), encoding="utf-8")
    assert rules.assignment_conditions(str(tmp_path)) == ([], [])
    p.write_text(json.dumps(dict(rec, shadow=False)), encoding="utf-8")
    cands, _ = rules.assignment_conditions(str(tmp_path))
    assert [c.tier for c in cands] == [rules.P1] and "s1" in cands[0].lines[0]


def test_the_scoreboard_counts_per_session(tmp_path):
    AS.hand("F1-A", "s1", by="a", on="2026-11-01", rows=[], root=tmp_path)
    AS.close("F1-A", by="s1", on="2026-11-02", verdict={"passed": True}, root=tmp_path)
    AS.reopen("F1-A", by="nightly", on="2026-11-03", verdict={"passed": False}, root=tmp_path)
    AS.hand("F2-B", "s1", by="a", on="2026-11-01", rows=[], root=tmp_path)
    b = AS.scoreboard(AS.load(tmp_path), half_finished=["F2-B"])
    assert b["s1"] == {"handed": 2, "finished": 0, "in_progress": 1, "half_finished": 1,
                       "reopened": 1}


def test_the_question_is_claimed_and_born_in_shadow():
    from adaptive_apex.health import detector_changes as dc
    reg = [r for r in dc.CHANGES if "HC.governance.assignments" in r.questions]
    assert len(reg) == 1 and reg[0].can_shadow


def test_the_real_cluster_table_and_register_load_unplanted():
    """The plants inject the cluster table; this reads the REAL one. The
    first live backfill crashed here: tools/fold_clusters.py was executed
    without being registered in sys.modules, and its dataclass failed."""
    table = HC.cluster_table()
    assert "F91-SESSION-ACCOUNTABILITY" in table
    assert all(hasattr(c, "rows") and hasattr(c, "files") for c in table.values())
    assert isinstance(HC.live_open_rows(), set)


def test_verify_runs_end_to_end_on_real_inputs(tmp_path):
    """Every input read for real except the test run: the verifier must
    reach a verdict, never raise."""
    AS.hand("F91-SESSION-ACCOUNTABILITY", "s1", by="a", on="2026-10-17", rows=[], root=tmp_path)
    v = HC.verify("F91-SESSION-ACCOUNTABILITY", root=tmp_path, run_tests=False)
    assert set(v["checks"]) == set(HC.CHECKS) and v["passed"] is False
    assert v["checks"]["T"][0] is False                    # not run: never a pass


def test_the_cluster_is_read_from_its_own_addendum_not_one_that_mentions_it():
    """Live finding, 2026-10-17: F21 was judged on F35's addendum 782, which
    only mentioned it. The heading decides first; a body mention is a fallback."""
    led = ("## Addendum 776 — F21 `GOVERNANCE-TOOLING`, second fold (2026-10-17)\n\nown.\n"
           "## Addendum 782 — F35 `SITTING` (2026-10-17)\n\nsee F21-GOVERNANCE-TOOLING.\n")
    assert HC.closing_addendum(led, "F21-GOVERNANCE-TOOLING", "2026-10-17")[0] == 776
    led2 = "## Addendum 782 — F35 (2026-10-17)\n\nsee F21-GOVERNANCE-TOOLING.\n"
    assert HC.closing_addendum(led2, "F21-GOVERNANCE-TOOLING", "2026-10-17")[0] == 782
    assert HC.closing_addendum(led, "F21-GOVERNANCE-TOOLING", "2026-10-18") is None
    led3 = "## Addendum 9 — F210 other (2026-10-17)\n\nx.\n"            # F210 is not F21
    assert HC.closing_addendum(led3, "F21-GOVERNANCE-TOOLING", "2026-10-17") is None


def test_leftovers_read_qualified_markers_trailing_tags_and_every_block():
    """Live shapes from addendum 776: a qualified marker, a tag written last in
    backticks, and a second LEFTOVERS block in a dated note."""
    known = lambda i: True
    ok, why = HC.check_leftovers(
        "LEFTOVERS (additional):\n- a refused blob - `FIXED CL-309`\n"
        "- the S2 trip - `LIMIT — a generation's own`\n\nRULINGS: none\n", known)
    assert ok, why
    assert not HC.check_leftovers("LEFTOVERS:\n- mentions CL-309 in passing\n", known)[0]
    two = ("LEFTOVERS:\n- CL-1: x\n\nRULINGS: none\n*Dated note*\n"
           "LEFTOVERS:\n- an untagged second-block line\n")
    assert not HC.check_leftovers(two, known)[0]


def test_an_evidence_token_is_not_a_cited_code_commit():
    """CL-167 requires `evidence@<commit>` (the evidence branch, never an
    ancestor of HEAD). Found by prod-e0 on addendum 777: A refused every
    addendum that obeyed CL-167. Its twin: a plain off-HEAD commit still fails."""
    block = (777, "", "## Addendum 777 — F47 (2026-10-17)\nin 6fd7154; evidence@7f6b45f3984b.\n")
    anc = lambda t: t == "6fd7154"
    ok, why = HC.check_addendum(block, is_commit_f=lambda t: True, is_ancestor_f=anc)
    assert ok, why
    twin = (777, "", "## Addendum 777 — F47 (2026-10-17)\nin 6fd7154 and 7f6b45f3984b.\n")
    assert not HC.check_addendum(twin, is_commit_f=lambda t: True, is_ancestor_f=anc)[0]
