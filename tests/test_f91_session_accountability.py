"""F91 / CL-305 (addendum 773): session accountability — the assignments
ledger, the hand-off verifier, the nightly question and their readers. Every
test PLANTS its own ledger under tmp_path; none reads the live estate."""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from adaptive_apex.governance import git_env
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
                     select_f=lambda f, extra=(): ["tests/test_x.py"], head="h",
                     exists_f=lambda t: True)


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
                  tests_f=lambda ts: (True, "x"), select_f=lambda f, extra=(): ["tests/t.py"],
                  exists_f=lambda t: True)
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
    # F191 / CL-730: F2-B is handed while F1-A is CLOSED (s1 free), then F1-A reopens - the same final
    # board as before; a hand to s1 while F1-A is reopened and unclosed is now refused (one hand per session)
    AS.hand("F1-A", "s1", by="a", on="2026-11-01", rows=[], root=tmp_path)
    AS.close("F1-A", by="s1", on="2026-11-02", verdict={"passed": True}, root=tmp_path)
    AS.hand("F2-B", "s1", by="a", on="2026-11-01", rows=[], root=tmp_path)
    AS.reopen("F1-A", by="nightly", on="2026-11-03", verdict={"passed": False}, root=tmp_path)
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


# ---- pre-registration addendum 1 (sha1 4a7a9e61): plants Q1-Q3c -----------

def _t_verify(root, **kw):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=root)
    base = dict(state=AS.load(root), clusters=_cluster(), open_rows=set(), ledger="",
                handoff_rows=[], known_cl=lambda i: True, is_commit_f=lambda t: False,
                is_ancestor_f=lambda t: True, at_head_f=lambda fs: (True, []),
                select_f=lambda f, extra=(): ["tests/test_x.py"], exists_f=lambda t: True,
                open_rows_f=lambda: {})
    base.update(kw)
    return HC.verify(KEY, **base)["checks"]["T"]


def test_q1_a_declared_test_that_does_not_exist_is_named(tmp_path):
    ok, why = _t_verify(tmp_path, exists_f=lambda t: False, tests_f=lambda ts: (True, "x"))
    assert not ok and "tests/test_x.py" in why and "no tests ran" not in why.split(" - ")[0]
    assert _t_verify(tmp_path / "twin", tests_f=lambda ts: (True, "x"))[0]


def test_q3_a_red_another_open_fault_owns_is_excluded_and_named(tmp_path):
    nid = "tests/test_x.py::test_red"
    red = lambda ts: (False, "1 failed", [nid])
    # R-F91-7 E2/E3 (ratified 2026-10-19): the excusing row's cluster has an
    # OPEN holder who is not the closer - the planted world carries one
    other = "F98-OTHER"
    clusters = dict(_cluster(), **{other: SimpleNamespace(key=other, rows=("239",), files=())})
    for root in (tmp_path, tmp_path / "t"):
        AS.hand(other, "s2", by="a", on="2026-10-30", rows=["CL-239"], root=root)
    ok, why = _t_verify(tmp_path, tests_f=red, clusters=clusters,
                        open_rows_f=lambda: {"CL-239": f"| **CL-239** | ... `{nid}` ... |"})
    assert ok and "CL-239" in why and nid in why
    # twin: the owning row is FOLDED (absent from the open rows) -> still red
    assert not _t_verify(tmp_path / "t", tests_f=red, clusters=clusters, open_rows_f=lambda: {})[0]


def test_q3b_this_clusters_own_row_never_excuses_its_red(tmp_path):
    nid = "tests/test_x.py::test_red"
    ok, _ = _t_verify(tmp_path, tests_f=lambda ts: (False, "1 failed", [nid]),
                      open_rows_f=lambda: {"CL-901": f"| **CL-901** | {nid} |"})
    assert not ok


def test_q3c_a_file_name_alone_owns_nothing(tmp_path):
    ok, _ = _t_verify(tmp_path, tests_f=lambda ts: (False, "1 failed", ["tests/test_x.py::test_red"]),
                      open_rows_f=lambda: {"CL-239": "| **CL-239** | tests/test_x.py is red |"})
    assert not ok


def test_q2_a_test_file_off_head_is_read_at_heads_version(tmp_path):
    """Real git, a real pytest run: the working copy of the selected test fails
    (another session's uncommitted line), HEAD's version passes -> T reads HEAD.
    Twin: a CLUSTER file off HEAD still fails T."""
    import subprocess as sp
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "pkg.py").write_text("X = 1\n", encoding="utf-8")
    (repo / "tests" / "test_q.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    for cmd in (["init", "-q"], ["add", "-A"],
                ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"]):
        sp.run(["git", *cmd], cwd=repo, check=True, env=git_env.scrubbed())
    (repo / "tests" / "test_q.py").write_text("def test_ok():\n    assert False\n", encoding="utf-8")
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path / "led")
    clusters = {KEY: SimpleNamespace(key=KEY, rows=("901",), files=("pkg.py",))}
    v = HC.verify(KEY, state=AS.load(tmp_path / "led"), clusters=clusters, open_rows=set(),
                  ledger="", handoff_rows=[], known_cl=lambda i: True,
                  is_commit_f=lambda t: False, is_ancestor_f=lambda t: True,
                  select_f=lambda f, extra=(): ["tests/test_q.py"], repo=repo,
                  open_rows_f=lambda: {})
    ok, why = v["checks"]["T"]
    assert ok and "read at HEAD's version" in why, why
    assert not list((repo / "tests").glob(HC.HEAD_COPY_PREFIX + "*"))      # cleaned up
    (repo / "pkg.py").write_text("X = 2\n", encoding="utf-8")                # twin
    v = HC.verify(KEY, state=AS.load(tmp_path / "led"), clusters=clusters, open_rows=set(),
                  ledger="", handoff_rows=[], known_cl=lambda i: True,
                  is_commit_f=lambda t: False, is_ancestor_f=lambda t: True,
                  select_f=lambda f, extra=(): ["tests/test_q.py"], repo=repo,
                  open_rows_f=lambda: {})
    assert not v["checks"]["T"][0] and "cluster file" in v["checks"]["T"][1]



# ---- pre-registration addendum 2 (sha1 5ee559d8): CL-314, plants U1-U7, L1 ---
def _ruled_assess(root, run_on, open_rows=("901",)):
    return [f["kind"] for f in AH.assess(
        run_on, state=AS.load(root), clusters=_cluster(), open_rows=set(open_rows),
        verify_f=lambda c: {"passed": True}, progress_f=lambda *a: ["2026-11-01"],
        claims=[], ruled=AS.load_ruled(root))["findings"]]


def test_u1_a_ruled_row_no_session_holds_after_a_run_day_is_named(tmp_path):
    AS.record_ruled(KEY, "CL-901", addendum=9001, by="assistant", on="2026-11-01", root=tmp_path)
    assert _ruled_assess(tmp_path, "2026-11-02") == ["RULED_UNHELD"]
    res = AH.assess("2026-11-02", state=AS.load(tmp_path), clusters=_cluster(), open_rows={"901"},
                    verify_f=lambda c: {"passed": True}, progress_f=lambda *a: [], claims=[],
                    ruled=AS.load_ruled(tmp_path))
    f = res["findings"][0]
    assert f["session"] == AH.UNASSIGNED and "addendum 9001" in f["detail"]


def test_u1_twin_a_ruled_row_handed_the_same_day_is_silent(tmp_path):
    AS.record_ruled(KEY, "CL-901", addendum=9001, by="assistant", on="2026-11-01", root=tmp_path)
    AS.hand(KEY, "s1", by="assistant", on="2026-11-01", rows=["CL-901"], root=tmp_path)
    assert _ruled_assess(tmp_path, "2026-11-02") == []


def test_u2_u3_the_ruling_day_itself_and_a_settled_row_are_silent(tmp_path):
    AS.record_ruled(KEY, "CL-901", addendum=9001, by="assistant", on="2026-11-01", root=tmp_path)
    assert _ruled_assess(tmp_path, "2026-11-01") == []
    assert _ruled_assess(tmp_path, "2026-11-02", open_rows=()) == []


def test_u4_a_row_held_by_another_clusters_open_assignment_is_silent(tmp_path):
    AS.hand("F98-OTHER", "s2", by="assistant", on="2026-11-01", rows=[], root=tmp_path)
    AS.add_row("F98-OTHER", "CL-901", by="the door", on="2026-11-01", root=tmp_path)
    AS.record_ruled(KEY, "CL-901", addendum=9001, by="assistant", on="2026-11-01", root=tmp_path)
    assert _ruled_assess(tmp_path, "2026-11-03") == []


def test_u5_closed_before_the_ruling_is_unheld_closed_after_is_not(tmp_path):
    for name, closed_on, expect in (("before", "2026-10-30", ["ORPHAN", "RULED_UNHELD"]),
                                    ("after", "2026-11-01", ["ORPHAN"])):
        r = tmp_path / name
        AS.hand(KEY, "s1", by="assistant", on="2026-10-29", rows=[], root=r)
        AS.close(KEY, by="s1", on=closed_on, verdict={"passed": True}, root=r)
        AS.record_ruled(KEY, "CL-901", addendum=9001, by="assistant", on="2026-11-01", root=r)
        assert _ruled_assess(r, "2026-11-02") == expect, name


def test_u6_a_ruled_event_is_not_the_sessions_progress(tmp_path):
    AS.hand(KEY, "s1", by="assistant", on="2026-11-01", rows=["CL-901"], root=tmp_path)
    AS.record_ruled(KEY, "CL-902", addendum=9001, by="assistant", on="2026-11-08", root=tmp_path)
    res = AH.assess("2026-11-09", state=AS.load(tmp_path), clusters=_cluster(), open_rows={"901"},
                    verify_f=lambda c: {"passed": True}, progress_f=lambda *a: [], claims=[],
                    ruled=AS.load_ruled(tmp_path))
    assert [f["kind"] for f in res["findings"]] == ["STALL"]
    assert AS.current(KEY, tmp_path).events[-1]["event"] == "handed"


def test_u7_the_writer_refuses_a_partial_or_repeated_ruling(tmp_path):
    with pytest.raises(AS.AssignmentRefused):
        AS.record_ruled(KEY, "CL-901", addendum="", by="assistant", on="2026-11-01", root=tmp_path)
    with pytest.raises(AS.AssignmentRefused):
        AS.record_ruled(KEY, "", addendum=9001, by="assistant", on="2026-11-01", root=tmp_path)
    AS.record_ruled(KEY, "CL-901", addendum=9001, by="assistant", on="2026-11-01", root=tmp_path)
    with pytest.raises(AS.AssignmentRefused):
        AS.record_ruled(KEY, "901", addendum="9001", by="assistant", on="2026-11-02", root=tmp_path)
    assert AS.load_ruled(tmp_path)["901"]["addendum"] == "9001"


def test_l1_an_estate_copy_neither_reopens_nor_writes_the_record(tmp_path, monkeypatch):
    """The `live` parameter was rebound to the open-row set: an estate copy with
    any open row reopened assignments and wrote the record (fixed with CL-314)."""
    root = tmp_path / "led"
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=[], root=root)
    AS.close(KEY, by="s1", on="2026-11-02", verdict={"passed": True}, root=root)
    monkeypatch.setattr(AS, "REPO", tmp_path)
    monkeypatch.setattr(AS, "STORE_REL", "led")
    monkeypatch.setattr(HC, "cluster_table", lambda *a, **k: _cluster())
    monkeypatch.setattr(HC, "live_open_rows", lambda *a, **k: {"777"})
    monkeypatch.setattr(HC, "verify", lambda c, **k: {"passed": False, "missing": ["T: planted"]})
    monkeypatch.setattr(AH, "claims_rows", lambda *a, **k: [])
    monkeypatch.setattr(AH, "git_progress_days", lambda *a, **k: [])
    AH.assignments_receipts("2026-11-03", str(tmp_path), live=False, run_tests=False)
    assert AS.current(KEY, root).state == "CLOSED"
    assert not (tmp_path / AH.RECORD).exists()
    AH.assignments_receipts("2026-11-03", str(tmp_path), live=True, run_tests=False)
    assert AS.current(KEY, root).state == "OPEN" and (tmp_path / AH.RECORD).exists()



def test_the_verifier_reads_the_doors_log_path_without_importing_the_door():
    """HC-39d: nothing under adaptive_apex/ imports the door, so the verifier
    spells the path itself; this pins it to the door's own (b282d31 imported
    the door and turned test_nothing_unattended_can_call_the_door red)."""
    from adaptive_apex.governance import fault_intake as FI
    assert HC.FAULT_LOG_REL == FI.VAULT_LOG_REL



# ---- pre-registration addendum 4 (sha1 5cb1864e): CL-325, plants Q4, Q4b ----
def _q4_repo(tmp_path, *, red_at_head: bool):
    import subprocess as sp
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "pkg.py").write_text("X = 1\n", encoding="utf-8")
    (repo / "peer.py").write_text(f"Y = {2 if red_at_head else 1}\n", encoding="utf-8")
    (repo / "tests" / "test_q.py").write_text(
        "import peer\n\ndef test_ok():\n    assert peer.Y == 1\n", encoding="utf-8")
    for cmd in (["init", "-q"], ["add", "-A"],
                ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"]):
        sp.run(["git", *cmd], cwd=repo, check=True, env=git_env.scrubbed())
    (repo / "peer.py").write_text("Y = 3\n", encoding="utf-8")   # a peer's uncommitted line
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path / "led")
    v = HC.verify(KEY, state=AS.load(tmp_path / "led"),
                  clusters={KEY: SimpleNamespace(key=KEY, rows=("901",), files=("pkg.py",))},
                  open_rows=set(), ledger="", handoff_rows=[], known_cl=lambda i: True,
                  is_commit_f=lambda t: False, is_ancestor_f=lambda t: True,
                  select_f=lambda f, extra=(): ["tests/test_q.py"], repo=repo,
                  open_rows_f=lambda: {})
    return repo, v["checks"]["T"]


def test_q4_a_red_only_a_peers_uncommitted_module_causes_is_not_this_clusters(tmp_path):
    import subprocess as sp
    repo, (ok, why) = _q4_repo(tmp_path, red_at_head=False)
    assert ok and "red only in the live tree" in why and "tests/test_q.py::test_ok" in why, why
    wts = sp.run(["git", "worktree", "list"], cwd=repo, capture_output=True, text=True, env=git_env.scrubbed()).stdout
    assert len(wts.strip().splitlines()) == 1, wts                      # Q4b: removed


def test_q4_twin_a_red_at_head_stays_red(tmp_path):
    _repo, (ok, why) = _q4_repo(tmp_path, red_at_head=True)
    assert not ok and "tests/test_q.py::test_ok" in why, why



# ---- pre-registration addendum 5 (sha1 d7adf13f): plants Q5-Q5d ------------
def _q5_claims(*, holder="s2", closer_holds=False, closer_waits=False, unit="module::X"):
    from adaptive_apex.governance import fold_claims as FC
    rows = []
    if holder:
        rows.append({"verb": "claim", "session": holder, "cluster": "F98", "units": [f"pkg.py::{unit}"]})
    if closer_holds:
        rows.append({"verb": "claim", "session": "s1", "cluster": KEY, "units": [f"pkg.py::{unit}"]})
    if closer_waits:
        rows.append({"verb": "wait", "session": "s1", "cluster": KEY, "units": [f"pkg.py::{unit}"],
                     "holders": [[holder, "F98"]]})
    return FC.fold(rows)


def _q5(tmp_path, claims, *, head_ok=True, head_red=()):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path / "led")
    runs = []
    v = HC.verify(KEY, state=AS.load(tmp_path / "led"),
                  clusters={KEY: SimpleNamespace(key=KEY, rows=("901",), files=("pkg.py",))},
                  open_rows=set(), ledger="", handoff_rows=[], known_cl=lambda i: True,
                  is_commit_f=lambda t: False, is_ancestor_f=lambda t: True,
                  at_head_f=lambda fs: (False, ["pkg.py"]) if "pkg.py" in fs else (True, []),
                  select_f=lambda f, extra=(): ["tests/test_q.py"], exists_f=lambda t: True,
                  open_rows_f=lambda: {}, claims_f=lambda: claims,
                  head_text_f=lambda f: "X = 1\n\ndef f():\n    return 1\n",
                  work_text_f=lambda f: "X = 2\n\ndef f():\n    return 1\n",
                  tests_f=lambda ts: (True, "live green", []),
                  head_run_f=lambda ts: runs.append(ts) or (head_ok, "head", list(head_red)))
    return v["checks"]["T"], runs


def test_q5_a_cluster_file_only_a_peer_holds_lines_in_is_read_at_head_and_named(tmp_path):
    (ok, why), runs = _q5(tmp_path, _q5_claims())
    assert ok and "s2/F98" in why and "worktree of HEAD" in why and runs, why


def test_q5_twin_the_closers_own_claimed_unit_fails(tmp_path):
    (ok, why), runs = _q5(tmp_path, _q5_claims(closer_holds=True))
    assert not ok and "OWN" in why and not runs, why


def test_q5b_a_unit_nobody_holds_is_unattributed(tmp_path):
    (ok, why), _ = _q5(tmp_path, _q5_claims(holder=None))
    assert not ok and "UNATTRIBUTED" in why, why


def test_q5c_the_closer_waiting_on_a_peer_held_unit_is_its_own(tmp_path):
    (ok, why), _ = _q5(tmp_path, _q5_claims(closer_waits=True))
    assert not ok and "OWN" in why, why


def test_q5d_a_red_a_peers_line_hides_in_the_live_tree_is_read_at_head(tmp_path):
    (ok, why), runs = _q5(tmp_path, _q5_claims(), head_ok=False,
                          head_red=["tests/test_q.py::test_ok"])
    assert not ok and "tests/test_q.py::test_ok" in why and runs, why



# ---- pre-registration addendum 6 (sha1 7e332144): plant Q6 and its safety leg --
def test_q6_the_head_worktree_reaches_the_live_store_and_leaves_it_intact(tmp_path):
    import subprocess as sp
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "data").mkdir()
    (repo / ".gitignore").write_text("data/store.txt\n", encoding="utf-8")
    (repo / "data" / "fixture.txt").write_text("tracked\n", encoding="utf-8")
    (repo / "tests" / "test_s.py").write_text(
        "from pathlib import Path\n\ndef test_store():\n"
        "    assert (Path(__file__).parents[1] / 'data' / 'store.txt').read_text() == 'live'\n",
        encoding="utf-8")
    for cmd in (["init", "-q"], ["add", "-A"],
                ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"]):
        sp.run(["git", *cmd], cwd=repo, check=True, env=git_env.scrubbed())
    (repo / "data" / "store.txt").write_text("live", encoding="utf-8")   # ignored, live only
    ok, _tail, failed = HC.run_at_head(["tests/test_s.py"], repo)
    assert ok and not failed
    assert (repo / "data" / "store.txt").read_text(encoding="utf-8") == "live"        # intact
    assert (repo / "data" / "fixture.txt").read_text(encoding="utf-8") == "tracked\n"
    wts = sp.run(["git", "worktree", "list"], cwd=repo, capture_output=True, text=True, env=git_env.scrubbed()).stdout
    assert len(wts.strip().splitlines()) == 1, wts



# ---- pre-registration addendum 7 (sha1 3262e1d4): plants Q7-Q7f -------------
def _q7_ledger(*, extra=""):
    return (f"## Addendum 899 — something else\n\nmentions {KEY} in passing, 0a1b2c3.\n\n"
            f"## Addendum 901 — {KEY}, the build (2026-11-01)\n\nin a1b2c3d.\n\n"
            f"**LEFTOVERS:**\n- CL-901: FAULT\n\n"
            f"## Addendum 902 — F98 another cluster (2026-11-03)\n\nmentions {KEY}, b2c3d4e.\n\n"
            f"## Addendum 903 — F97 a cluster whose record s1 also names (2026-11-01)\n\nc3d4e5f.\n\n"
            + extra)


def _q7_report(led, session="s1", on="2026-11-01", names="addendum 901"):
    AS.record_handoff(KEY, session, on=on, by="a", root=led,
                      sections={s: (names if s == "landed" else "none") for s in AS.SECTIONS})


def _q7(tmp_path, *, close_only=True, names="addendum 901", extra="", plain_rehand=False):
    led = tmp_path / "led"
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=led)
    _q7_report(led, names=names)
    AS.close(KEY, by="a", on="2026-11-03", verdict={"passed": False}, root=led, why="re-hand")
    if plain_rehand:                      # Q7g: an ordinary hand, released unreported
        AS.hand(KEY, "s2", by="a", on="2026-11-03", rows=[], root=led)
        AS.close(KEY, by="a", on="2026-11-03", verdict={"passed": False}, root=led, why="mark")
    AS.hand(KEY, "s2", by="a", on="2026-11-03", rows=[], root=led, close_only=close_only)
    recs = AS.handoffs(led)
    v = HC.verify(KEY, state=AS.load(led), open_rows=set(),
                  clusters={KEY: SimpleNamespace(key=KEY, rows=("901",), files=("pkg.py",))},
                  ledger=_q7_ledger(extra=extra), handoff_rows=recs, known_cl=lambda i: True,
                  is_commit_f=lambda t: t in ("a1b2c3d", "e5f6a7b"), is_ancestor_f=lambda t: True,
                  select_f=lambda f, extra=(): ["tests/test_q.py"], exists_f=lambda t: True,
                  at_head_f=lambda fs: (True, []), tests_f=lambda ts: (True, "ok", []),
                  open_rows_f=lambda: {})
    return v


def test_q7_a_close_only_hand_reads_the_builders_report_and_addendum(tmp_path):
    v = _q7(tmp_path)
    c = v["checks"]
    assert c["A"][0] and "addendum 901" in c["A"][1], c["A"]
    assert c["L"][0], c["L"]
    assert c["H"][0] and "builder" in c["H"][1], c["H"]
    assert v["passed"], v["missing"]


def test_q7_twin_a_normal_re_hand_keeps_the_strict_rule(tmp_path):
    v = _q7(tmp_path, close_only=False)
    assert not v["checks"]["H"][0] and "from s2" in v["checks"]["H"][1], v["checks"]["H"]


def test_q7b_close_only_without_the_builders_report_is_refused(tmp_path):
    led = tmp_path / "led"
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=[], root=led)
    AS.close(KEY, by="a", on="2026-11-03", verdict={"passed": False}, root=led, why="x")
    with pytest.raises(AS.AssignmentRefused, match="no earlier holder reported"):
        AS.hand(KEY, "s2", by="a", on="2026-11-03", rows=[], root=led, close_only=True)


def test_q7g_the_builder_is_the_holder_who_reported_not_the_previous_hand(tmp_path):
    v = _q7(tmp_path, plain_rehand=True)
    assert v["close_only"].startswith("built by s1"), v["close_only"]
    assert v["passed"], v["missing"]


def test_q7c_a_report_naming_no_addendum_headed_by_the_cluster_fails_a(tmp_path):
    v = _q7(tmp_path, names="addendum 903 and addendum 902")
    assert not v["checks"]["A"][0] and "names no addendum" in v["checks"]["A"][1], v["checks"]["A"]


def test_q7d_a_later_build_addendum_restores_the_strict_rule(tmp_path):
    v = _q7(tmp_path, extra=f"## Addendum 905 — {KEY}, built again (2026-11-04)\n\ne5f6a7b.\n\n"
                            f"LEFTOVERS: none\n")
    assert not v["checks"]["H"][0] and "from s2" in v["checks"]["H"][1], v["checks"]["H"]
    assert v["checks"]["A"][0] and "addendum 905" in v["checks"]["A"][1], v["checks"]["A"]
    assert "NOT applied" in v["close_only"]


def test_q7e_a_close_only_hand_with_no_build_before_it_is_refused(tmp_path):
    with pytest.raises(AS.AssignmentRefused):
        AS.hand(KEY, "s2", by="a", on="2026-11-03", rows=[], root=tmp_path / "led", close_only=True)


def test_q7f_the_builder_carries_through_a_second_close_only_hand(tmp_path):
    led = tmp_path / "led"
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=[], root=led)
    _q7_report(led)
    AS.close(KEY, by="a", on="2026-11-02", verdict={"passed": False}, root=led, why="x")
    AS.hand(KEY, "s2", by="a", on="2026-11-02", rows=[], root=led, close_only=True)
    AS.close(KEY, by="a", on="2026-11-03", verdict={"passed": False}, root=led, why="x")
    AS.hand(KEY, "s3", by="a", on="2026-11-03", rows=[], root=led, close_only=True)
    a = AS.current(KEY, root=led)
    assert (a.close_only, a.built_by, a.built_on) == (True, "s1", "2026-11-01")



# ---- pre-registration addendum 9 (sha1 cda5aec3): CL-337, plants Q8-Q8c ------
def _q8(tmp_path, live_red, head_red, *, peer=False):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path / "led")
    kw = dict(at_head_f=lambda fs: (True, []), tests_f=lambda ts: (not live_red, "live", list(live_red)),
              head_rerun_f=lambda ns: [n for n in ns if n in head_red])
    if peer:
        kw = dict(at_head_f=lambda fs: (False, ["pkg.py"]) if "pkg.py" in fs else (True, []),
                  claims_f=_q5_claims, head_text_f=lambda f: "X = 1\n\ndef f():\n    return 1\n",
                  work_text_f=lambda f: "X = 2\n\ndef f():\n    return 1\n",
                  tests_f=lambda ts: (True, "live green", []),
                  head_run_f=lambda ts: (not head_red, "head", list(head_red)))
    return HC.verify(KEY, state=AS.load(tmp_path / "led"),
                     clusters={KEY: SimpleNamespace(key=KEY, rows=("901",), files=("pkg.py",))},
                     open_rows=set(), ledger="", handoff_rows=[], known_cl=lambda i: True,
                     is_commit_f=lambda t: False, is_ancestor_f=lambda t: True,
                     select_f=lambda f, extra=(): ["tests/test_q.py"], exists_f=lambda t: True,
                     open_rows_f=lambda: {}, **kw)


def test_q8_every_red_is_named_with_its_reading_and_none_is_cut(tmp_path):
    reds = [f"tests/test_q.py::test_{i}" for i in range(5)]
    v = _q8(tmp_path, reds, set(reds))
    ok, why = v["checks"]["T"]
    assert not ok and v["reds"] == {n: "HEAD_AND_LIVE" for n in reds}, v["reds"]
    for n in reds:
        assert f"{n} [red at HEAD and in the live tree]" in why, why


def test_q8b_a_mixed_reading_names_each_red_by_where_it_was_red(tmp_path):
    reds = [f"tests/test_q.py::test_{i}" for i in range(3)]
    v = _q8(tmp_path, reds, {reds[2]})
    ok, why = v["checks"]["T"]
    assert not ok and v["reds"] == {reds[0]: "LIVE_ONLY", reds[1]: "LIVE_ONLY",
                                     reds[2]: "HEAD_AND_LIVE"}, v["reds"]
    assert f"{reds[2]} [red at HEAD and in the live tree]" in why
    assert reds[0] in why and reds[1] in why and "red only in the live tree" in why, why


def test_q8c_a_red_read_in_the_head_worktree_says_so(tmp_path):
    v = _q8(tmp_path, [], {"tests/test_q.py::test_ok"}, peer=True)
    ok, why = v["checks"]["T"]
    assert not ok and v["reds"] == {"tests/test_q.py::test_ok": "HEAD_WORKTREE"}, v["reds"]
    assert "tests/test_q.py::test_ok [read only in a worktree of HEAD]" in why, why


def test_q8_twin_no_red_records_no_reading(tmp_path):
    v = _q8(tmp_path, [], set())
    ok, why = v["checks"]["T"]
    assert ok and v["reds"] == {} and "[" not in why, why


def test_q8d_the_recorded_verdict_carries_each_reds_reading():
    b = AS._brief({"passed": False, "missing": ["T: x"], "head": "h",
                   "reds": {"tests/test_q.py::test_0": "HEAD_AND_LIVE"}})
    assert b["reds"] == {"tests/test_q.py::test_0": "HEAD_AND_LIVE"}
    assert "reds" not in AS._brief({"passed": True, "missing": [], "head": "h", "reds": {}})



# ---- pre-registration addendum 10 (sha1 92e067d7): CL-338, plant Q9 ----------
def test_q9_another_closes_head_copy_is_never_overwritten_or_removed(tmp_path):
    import os
    import subprocess as sp
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "pkg.py").write_text("X = 1\n", encoding="utf-8")
    (repo / "tests" / "test_q.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    for cmd in (["init", "-q"], ["add", "-A"],
                ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"]):
        sp.run(["git", *cmd], cwd=repo, check=True, env=git_env.scrubbed())
    (repo / "tests" / "test_q.py").write_text("def test_ok():\n    assert False\n", encoding="utf-8")
    others = [repo / "tests" / (HC.HEAD_COPY_PREFIX + "test_q.py"),                 # the old fixed name
              repo / "tests" / f"{HC.HEAD_COPY_PREFIX}{os.getpid()}_0__test_q.py"]  # this pid's first
    for o in others:
        o.write_text("# another close's copy\n", encoding="utf-8")
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path / "led")
    v = HC.verify(KEY, state=AS.load(tmp_path / "led"),
                  clusters={KEY: SimpleNamespace(key=KEY, rows=("901",), files=("pkg.py",))},
                  open_rows=set(), ledger="", handoff_rows=[], known_cl=lambda i: True,
                  is_commit_f=lambda t: False, is_ancestor_f=lambda t: True,
                  select_f=lambda f, extra=(): ["tests/test_q.py"], repo=repo,
                  open_rows_f=lambda: {})
    ok, why = v["checks"]["T"]
    assert ok and "read at HEAD's version" in why, why
    for o in others:
        assert o.read_text(encoding="utf-8") == "# another close's copy\n", o
    left = sorted(p.name for p in (repo / "tests").glob(HC.HEAD_COPY_PREFIX + "*"))
    assert left == sorted(o.name for o in others), left



# ---- pre-registration addendum 11 (sha1 b5b6abef): CL-339, plants Q10-Q10c ---
_Q10_OWN = "## Addendum 785 — F99 `PLANTED` built (2026-11-01)\n\nin a1b2c3d.\n\n"
_Q10_MENTION = ("## Addendum 805 — F74 `STANDING-REDS` (CL-239): each row names its node id "
                "so the F99 verifier can read it (2026-11-02)\n\nb2c3d4e.\n\n")


def test_q10_a_later_heading_that_mentions_the_cluster_second_is_not_its_own():
    got = HC.closing_addendum(_Q10_OWN + _Q10_MENTION, KEY, "2026-11-01")
    assert got is not None and got[0] == 785, got


def test_q10_twin_a_later_heading_whose_subject_is_the_cluster_is_its_own():
    later = "## Addendum 806 — F99's follow-up: one more fix (2026-11-02)\n\nc3d4e5f.\n\n"
    got = HC.closing_addendum(_Q10_OWN + _Q10_MENTION + later, KEY, "2026-11-01")
    assert got is not None and got[0] == 806, got


def test_q10b_an_f_number_inside_a_ruling_id_is_not_a_subject():
    head = ("## Addendum 797 — R-F67-1 RULED by Hussain: parked; the brief is APPROVED "
            "for F14 (2026-10-19)\n")
    assert HC._heads_cluster(head, "F14-VENDOR-FETCH-AND-TIME")
    assert not HC._heads_cluster(head, "F67-LIBRARY-RULE-FIDELITY")


def test_q10c_the_close_only_builder_addendum_skips_a_mention():
    rec = {"sections": {"landed": "addendum 785 and addendum 805"}}
    got = HC.builder_addendum(_Q10_OWN + _Q10_MENTION, KEY, rec)
    assert got is not None and got[0] == 785, got



# ---- pre-registration addendum 12 (sha1 380ab619): CL-340, plant Q11 --------
def _q11(tmp_path, body_b):
    import subprocess as sp
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "pkg.py").write_text("X = 1\n", encoding="utf-8")
    (repo / "tests" / "test_q.py").write_text(
        "def test_a():\n    assert True\n\n\ndef test_b():\n" + body_b
        + "\n\ndef test_c():\n    assert True\n", encoding="utf-8")
    for cmd in (["init", "-q"], ["add", "-A"],
                ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"]):
        sp.run(["git", *cmd], cwd=repo, check=True, env=git_env.scrubbed())
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path / "led")
    v = HC.verify(KEY, state=AS.load(tmp_path / "led"),
                  clusters={KEY: SimpleNamespace(key=KEY, rows=("901",), files=("pkg.py",))},
                  open_rows=set(), ledger="", handoff_rows=[], known_cl=lambda i: True,
                  is_commit_f=lambda t: False, is_ancestor_f=lambda t: True,
                  select_f=lambda f, extra=(): ["tests/test_q.py"], repo=repo,
                  open_rows_f=lambda: {})
    return v["checks"]["T"]


def test_q11_a_run_that_dies_mid_test_says_so_and_names_the_test(tmp_path):
    ok, why = _q11(tmp_path, "    import os\n    os._exit(3)\n")
    assert not ok and "RUN DIED" in why and "exited 3" in why, why
    assert "tests/test_q.py::test_b" in why, why


def test_q11_twin_an_ordinary_failure_is_named_and_is_not_a_death(tmp_path):
    ok, why = _q11(tmp_path, "    assert False\n")
    assert not ok and "tests/test_q.py::test_b" in why and "RUN DIED" not in why, why


# ---------------------------------------------------- Q12: the ratchet pin (CL-335)
# R-CL335-1, RULED by Hussain 2026-10-20 (addendum 819, "adopt e."). Every
# plant builds its OWN git vault under tmp_path holding only the fault-log
# table - none reads the live estate. Each pairs the status quo's reading (the
# vault WORKING COPY, `build_index`) with the pinned one (`build_index_at`).

def _q12_site():
    from adaptive_apex.governance.id_registry import ISSUANCE_SITES
    return [s for s in ISSUANCE_SITES if s.header and s.header[0] == "ID"
            and "Needs a ruling" in s.header]


def _q12_row(n):
    return (f"| **CL-{n}** | planted fault {n} | x.py | it happens | measured | it matters "
            f"| s1 | no | — | OPEN |")


def _q12_text(ids):
    from adaptive_apex.governance.id_registry import ISSUANCE_SITES  # noqa: F401
    head = "| " + " | ".join(_q12_site()[0].header) + " |"
    rule = "|" + "---|" * len(_q12_site()[0].header)
    return "# open items\n\n" + "\n".join([head, rule] + [_q12_row(n) for n in ids]) + "\n"


def _q12_git(v, *a):
    import subprocess as sp
    r = sp.run(["git", "-C", str(v), "-c", "user.name=t", "-c", "user.email=t@t",
                "-c", "core.autocrlf=false", *a], capture_output=True, text=True, env=git_env.scrubbed())
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def _q12_vault(tmp_path, ids=(901, 902, 903, 904)):
    v = tmp_path / "vault"
    (v / "05-build").mkdir(parents=True)
    (v / "05-build" / "open-items.md").write_text(_q12_text(ids), encoding="utf-8")
    _q12_git(v, "init", "-q")
    _q12_git(v, "add", "-A")
    _q12_git(v, "commit", "-q", "-m", "pin")
    return v, _q12_git(v, "rev-parse", "HEAD")


def _q12_counts(v, pin, disposition):
    from adaptive_apex.governance.id_registry import (build_index, build_index_at,
                                                      unfolded_cl_ids)
    live = len(unfolded_cl_ids(build_index(v, _q12_site()), disposition))
    pinned = len(unfolded_cl_ids(build_index_at(v, pin, _q12_site()), disposition))
    return live, pinned


DISP12 = {"901": "CR-X", "902": "CR-X"}     # two folded, two open: the literal is 2


def test_q12_a_peers_uncommitted_door_row_moves_the_working_copy_only(tmp_path):
    """PLANT (CL-335's defect): a peer's door row on the vault working copy,
    uncommitted. The status quo's reading moves to 3 against a literal of 2
    (both ratchet tests RED for every session); the pinned reading stays 2."""
    v, pin = _q12_vault(tmp_path)
    p = v / "05-build" / "open-items.md"
    p.write_text(_q12_text((901, 902, 903, 904, 990)), encoding="utf-8")
    live, pinned = _q12_counts(v, pin, DISP12)
    assert (live, pinned) == (3, 2)


def test_q12_twin_with_no_peer_row_both_readings_agree(tmp_path):
    v, pin = _q12_vault(tmp_path)
    assert _q12_counts(v, pin, DISP12) == (2, 2)


def test_q12b_a_fold_undone_is_still_caught_at_the_pin(tmp_path):
    v, pin = _q12_vault(tmp_path)
    undone = {"901": "CR-X"}                         # 902's disposition removed
    assert _q12_counts(v, pin, undone)[1] == 3       # > literal 2: RED


def test_q12c_a_literal_left_high_after_a_fold_fails_the_equality(tmp_path):
    """The planted test's equality, at the pin: a fold that adds a disposition
    and leaves the literal at 2 reads 1 + 1 != 2 + 1."""
    from adaptive_apex.governance.id_registry import build_index_at, unfolded_cl_ids
    v, pin = _q12_vault(tmp_path)
    folded = dict(DISP12, **{"903": "CR-X"})
    planted = dict(folded); planted.pop("901")
    n = len(unfolded_cl_ids(build_index_at(v, pin, _q12_site()), planted))
    assert n != 2 + 1 and n == 1 + 1


def test_q12d_a_pin_the_vault_does_not_hold_is_refused_by_name(tmp_path):
    from adaptive_apex.governance.id_registry import RegisterShapeChanged, build_index_at
    v, _ = _q12_vault(tmp_path)
    with pytest.raises(RegisterShapeChanged, match="0" * 40):
        build_index_at(v, "0" * 40, _q12_site())


def test_q12e_the_rows_logged_since_the_pin_are_named(tmp_path):
    from adaptive_apex.governance.id_registry import (build_index, build_index_at,
                                                      cl_ids_since_pin)
    v, pin = _q12_vault(tmp_path)
    (v / "05-build" / "open-items.md").write_text(
        _q12_text((901, 902, 903, 904, 990, 991)), encoding="utf-8")
    assert cl_ids_since_pin(build_index_at(v, pin, _q12_site()),
                            build_index(v, _q12_site())) == ["990", "991"]


def test_q12e_twin_nothing_logged_since_the_pin_names_nothing(tmp_path):
    from adaptive_apex.governance.id_registry import (build_index, build_index_at,
                                                      cl_ids_since_pin)
    v, pin = _q12_vault(tmp_path)
    assert cl_ids_since_pin(build_index_at(v, pin, _q12_site()),
                            build_index(v, _q12_site())) == []


def test_q12f_a_pin_moved_backwards_is_refused(tmp_path):
    """The stale-fold attack (research/cl335_ratchet_pin/mc_concurrency.py):
    a fold re-measuring on the vault it saw when it started would pin an
    OLDER commit and hide the rows between. measure_pin refuses it."""
    from adaptive_apex.governance.id_registry import PinRefused, measure_pin
    v, old = _q12_vault(tmp_path)
    (v / "05-build" / "open-items.md").write_text(
        _q12_text((901, 902, 903, 904, 990)), encoding="utf-8")
    _q12_git(v, "commit", "-qam", "row")
    new = _q12_git(v, "rev-parse", "HEAD")
    with pytest.raises(PinRefused, match="does not descend"):
        measure_pin(v, old, new, DISP12, _q12_site())


def test_q12f_twin_a_pin_moved_forward_names_what_arrived_and_left(tmp_path):
    from adaptive_apex.governance.id_registry import measure_pin
    v, old = _q12_vault(tmp_path)
    (v / "05-build" / "open-items.md").write_text(
        _q12_text((901, 902, 903, 904, 990)), encoding="utf-8")
    _q12_git(v, "commit", "-qam", "row")
    m = measure_pin(v, "HEAD", old, dict(DISP12, **{"903": "CR-X"}), _q12_site(),
                    old_disposition=DISP12)
    assert m["count"] == 2 and m["arrived"] == ["990"] and m["left"] == ["903"]
    assert len(m["pin"]) == 40


def test_q12g_the_pinned_reader_reads_what_the_working_reader_reads_at_rest(tmp_path):
    """Reader equivalence: on a clean vault the two readers return the same
    issuances, so the pin changes WHERE the bytes come from, never the parse."""
    from adaptive_apex.governance.id_registry import build_index, build_index_at
    v, pin = _q12_vault(tmp_path)
    a = [(i.qualified, i.state, i.cells) for i in build_index(v, _q12_site()).issuances]
    b = [(i.qualified, i.state, i.cells) for i in build_index_at(v, pin, _q12_site()).issuances]
    assert a == b and len(a) == 4


# ---------------------------------------------------- Q13: a withdrawn key (CL-343)
# The ledger could not retire a cluster KEY: `closed` was the only way out of
# OPEN, and the nightly re-verified that close every run, reopened it, and
# named its rows orphans. `withdrawn` moves an assignment to a SUCCESSOR key,
# and accountability does not leave with it: the successor must hold every
# open row, a withdrawn key is never handed again, and nothing is withdrawn
# without a reason and a successor (R-F91-8, provisional).

OLD13, NEW13 = "F98-OLD-KEY", "F97-NEW-KEY"


def _q13_world(tmp_path, successor_rows=("CL-901",)):
    AS.hand(OLD13, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path)
    AS.withdraw(OLD13, moved_to=NEW13, by="s1", on="2026-11-02",
                why="key mis-issued", root=tmp_path)
    if successor_rows is not None:
        AS.hand(NEW13, "s1", by="a", on="2026-11-02", rows=list(successor_rows), root=tmp_path)
    return AS.load(tmp_path)


def _q13_assess(state, clusters=None):
    clusters = clusters if clusters is not None else {
        NEW13: SimpleNamespace(key=NEW13, rows=("901",), files=("adaptive_apex/x.py",))}
    return AH.assess("2026-11-03", state=state, clusters=clusters, open_rows={"901"},
                     verify_f=lambda c: {"passed": False, "missing": ["no such cluster"]},
                     progress_f=lambda *a: ["2026-11-03"], claims=[])


def test_q13_a_withdrawn_key_whose_successor_holds_its_rows_reads_nothing(tmp_path):
    """PLANT (CL-343): before `withdrawn` existed the only correction was a
    close, which the nightly re-verified against a cluster that no longer
    exists and REOPENED every night."""
    state = _q13_world(tmp_path)
    assert AS.current(OLD13, state=state).state == "WITHDRAWN"
    kinds = [(f["kind"], f["cluster"]) for f in _q13_assess(state)["findings"]]
    assert kinds == [], kinds


def test_q13_twin_a_withdrawn_key_whose_rows_nobody_holds_is_named(tmp_path):
    """Accountability does not leave with the key: no successor assignment
    holding the open row reads WITHDRAWN_UNHELD, naming the row."""
    state = _q13_world(tmp_path, successor_rows=None)
    f = _q13_assess(state, clusters={})["findings"]
    assert [x["kind"] for x in f] == ["WITHDRAWN_UNHELD"] and "CL-901" in f[0]["detail"], f


def test_q13b_a_withdrawn_key_is_never_handed_again(tmp_path):
    _q13_world(tmp_path)
    with pytest.raises(AS.AssignmentRefused, match="withdrawn"):
        AS.hand(OLD13, "s2", by="a", on="2026-11-04", rows=[], root=tmp_path)


def test_q13c_withdrawing_needs_a_reason_a_successor_and_an_open_assignment(tmp_path):
    with pytest.raises(AS.AssignmentRefused):
        AS.withdraw(OLD13, moved_to=NEW13, by="s1", on="2026-11-02", why="x",
                    root=tmp_path)                                   # nothing OPEN
    AS.hand(OLD13, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path)
    for kw in (dict(moved_to=NEW13, why=""), dict(moved_to="", why="x"),
               dict(moved_to=OLD13, why="x")):
        with pytest.raises(AS.AssignmentRefused):
            AS.withdraw(OLD13, by="s1", on="2026-11-02", root=tmp_path, **kw)
    assert AS.current(OLD13, root=tmp_path).state == "OPEN"


def test_q13d_a_withdrawn_key_is_not_scored_twice(tmp_path):
    """The successor's hand counts the work; the withdrawn key is not a second
    hand-out, not finished and not in progress."""
    b = AS.scoreboard(_q13_world(tmp_path))
    assert b["s1"] == {"handed": 1, "finished": 0, "in_progress": 1, "half_finished": 0,
                       "reopened": 0}


def test_q13_twin_an_ordinary_close_is_still_re_verified(tmp_path):
    """Unchanged: a CLOSED assignment that no longer verifies is REOPENED."""
    AS.hand(NEW13, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path)
    AS.close(NEW13, by="s1", on="2026-11-02", verdict={"passed": True}, root=tmp_path)
    kinds = [f["kind"] for f in _q13_assess(AS.load(tmp_path))["findings"]]
    assert "REOPENED" in kinds


# ---------------------------------------------------- Q14: the ledger's loss (R-F91-5)
# R-F91-5 said the assignments ledger is git-ignored with "no snapshot branch
# yet". Read on 2026-10-20, that gap is closed by F58 (CL-167): the ledger is
# an E-class store, so the evidence branch snapshots it (nine captures from
# 2026-10-17) and the nightly's append-only monitor watches it from a baseline
# outside the tree. These pin the two properties the closure rests on, so a
# reclassification cannot reopen the gap silently.

def test_q14_the_accountability_ledgers_are_snapshot_class():
    from adaptive_apex.governance import live_stores as LS
    for rel in ("data/governance/assignments/assignments.jsonl",
                "data/governance/assignments/handoffs.jsonl",
                "data/governance/fold_claims/claims.jsonl"):
        assert LS.classify(rel) in LS.SNAPSHOT and rel.endswith(".jsonl"), rel


def _q14_monitor(tmp_path):
    from adaptive_apex.health.checkers.architecture import AppendOnlyMonitor
    root = tmp_path / "led"
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=root)
    AS.add_row(KEY, "CL-902", by="door", on="2026-11-02", root=root)
    p = str(AS.ledger_path(root))
    mon = AppendOnlyMonitor(root=str(tmp_path / "h"), baseline_root=str(tmp_path / "h"))
    assert mon.check_and_update(p) == "SKIPPED"          # first sight: baseline taken
    return mon, p, root


def test_q14b_a_truncated_ledger_is_red(tmp_path):
    """PLANT: the ledger loses its last row - the loss R-F91-5 named."""
    mon, p, _ = _q14_monitor(tmp_path)
    lines = open(p, encoding="utf-8").read().splitlines(keepends=True)
    open(p, "w", encoding="utf-8").write("".join(lines[:-1]))
    assert mon.check_and_update(p) == "RED"


def test_q14b_twin_an_appended_ledger_is_green(tmp_path):
    mon, p, root = _q14_monitor(tmp_path)
    AS.close(KEY, by="s1", on="2026-11-03", verdict={"passed": True}, root=root)
    assert mon.check_and_update(p) == "GREEN"


def test_q14c_a_deleted_ledger_is_red_not_skipped(tmp_path):
    import os
    mon, p, _ = _q14_monitor(tmp_path)
    os.remove(p)
    assert mon.check_and_update(p) == "RED"


# ---------------------------------------------------- Q15: test selection (CL-344)
# The T check selected a cluster's tests by path or full dotted module only,
# and missed `from <package> import <module>` - the estate's usual spelling -
# so F91's own test file was outside F91's selection. Each plant writes its own
# tests folder under tmp_path.

def _q15_select(tmp_path, body, files=("adaptive_apex/governance/assignments.py",)):
    d = tmp_path / "tests"
    d.mkdir()
    (d / "test_planted.py").write_text(body, encoding="utf-8")
    return HC.select_tests(files, tests_dir=d)


def test_q15_a_from_package_import_module_test_is_selected(tmp_path):
    """PLANT (CL-344)."""
    assert _q15_select(tmp_path, "from adaptive_apex.governance import assignments as AS\n"
                       ) == ["tests/test_planted.py"]


def test_q15_also_inside_a_parenthesised_list(tmp_path):
    assert _q15_select(tmp_path, "from adaptive_apex.governance import (\n"
                       "    fold_claims,\n    assignments,\n)\n") == ["tests/test_planted.py"]


def test_q15_twin_a_sibling_module_of_the_same_package_is_not_selected(tmp_path):
    """The package alone is not the module: `assignments_extra` and
    `fold_claims` share the package and are not the cluster's file."""
    assert _q15_select(tmp_path, "from adaptive_apex.governance import fold_claims, "
                       "assignments_extra\n") == []


def test_q15b_f91s_own_imports_select_it_from_its_cluster_files_alone(tmp_path):
    """F91's own test file's import block, planted alone - its path strings
    left out, so the file cannot select itself by naming a path."""
    import pathlib
    src = pathlib.Path(__file__).read_text(encoding="utf-8")
    block = "".join(l for l in src.splitlines(keepends=True)[:15]
                    if l.startswith(("from adaptive_apex", "import adaptive_apex")))
    assert "from adaptive_apex.governance import assignments" in block
    files = HC.cluster_table()["F91-SESSION-ACCOUNTABILITY"].files
    assert _q15_select(tmp_path, block, files) == ["tests/test_planted.py"]


# ---------------------------------------------------- Q16: an undated heading (CL-347)
# The verifier read an addendum heading it could not date as IN RANGE, and
# read a date only as a bare trailing "(YYYY-MM-DD)". `landed_f` is the git
# reader (`git_landed`: the date of the commit that first added the heading);
# each plant passes its own, so nothing here reads the live ledger.

_Q16_OLD = "## Addendum 610 — F99 `PLANTED`, first fold\n\nin a1b2c3d.\n\n"


def test_q16_an_old_undated_heading_is_not_a_closing_addendum():
    """PLANT (CL-347): committed 2026-10-06, handed 2026-11-01."""
    got = HC.closing_addendum(_Q16_OLD, KEY, "2026-11-01",
                              landed_f=lambda n: "2026-10-06" if n == 610 else "")
    assert got is None, got


def test_q16_twin_an_uncommitted_undated_heading_stays_in_range():
    """prod-18's objection, answered: a heading no commit has added yet is new."""
    got = HC.closing_addendum(_Q16_OLD, KEY, "2026-11-01", landed_f=lambda n: "")
    assert got is not None and got[0] == 610, got


def test_q16b_a_date_inside_the_headings_parenthesis_is_read():
    """The estate's own form, '(session ...; 2026-10-20)', which 819-822 use."""
    head = "## Addendum 820 — F99 `PLANTED` built (session s1, on his hand; 2026-10-30)\n\nx.\n\n"
    assert HC.closing_addendum(head, KEY, "2026-11-01", landed_f=lambda n: "") is None
    got = HC.closing_addendum(head, KEY, "2026-10-30", landed_f=lambda n: "")
    assert got is not None and got[0] == 820, got


def test_q16c_the_git_reader_dates_a_real_heading_and_not_a_missing_one():
    assert HC.git_landed(610) == "2026-10-06" and HC.git_landed(10 ** 7) == ""


# ---------------------------------------------------- Q17: whose commit (CL-350, R5)
# R-F91-2 as REDESIGNED (R5), RATIFIED by Hussain (ledger addendum 829): the
# nightly asks WHOSE commit it is before counting it. The owner's commit that
# names the cluster by full key, own CL id, or a subject that LEADS with its
# F-number is PROGRESS; the owner's passing mention, or a legacy commit's
# short-form mention, is WEAK; another session's commit never counts; a stall
# with a WEAK commit in its window reads SECOND_LOOK. The plants are
# research/f91_progress_rule/r5_proto.py's, run through the shipped code.

_Q17_HANDED, _Q17_RUN = "2026-11-01", "2026-11-05"


def _q17_commit(sha, subject, body="", session=None, day="2026-11-03"):
    return {"sha": sha, "day": day, "subject": subject, "body": subject + "\n" + body,
            "session": session}


def _q17(commits, owner="prod-aa"):
    prog, weak = AH.progress_signals(KEY, ["901"], owner, commits)
    state = {KEY: [AS.Assignment(cluster=KEY, session=owner, handed_on=_Q17_HANDED,
                                 handed_by="a", rows=["CL-901"], number=1,
                                 events=[{"event": "handed", "on": _Q17_HANDED}])]}
    res = AH.assess(_Q17_RUN, state=state, clusters=_cluster(), open_rows={"901"},
                    verify_f=lambda c: {"passed": True},
                    progress_f=lambda c, rows, s, u: sorted(d for d in prog if s <= d <= u),
                    weak_f=lambda c, rows, s, u: {d: v for d, v in weak.items() if s <= d <= u},
                    claims=[])
    kinds = [f["kind"] for f in res["findings"]]
    return kinds, res


def test_q17_p1_another_sessions_full_key_commit_hides_no_stall():
    """PLANT: the shipped rule read this as progress (a hidden stall)."""
    kinds, _ = _q17([_q17_commit("p1", "F91 fix", "touches F99-PLANTED's verifier", "prod-bb")])
    assert kinds == ["STALL"], kinds


def test_q17_p2_the_owners_short_form_commit_is_progress():
    """PLANT: the shipped rule missed this (a real progress day)."""
    kinds, _ = _q17([_q17_commit("p2", "F99 fold: the bookkeeping", "", "prod-aa")])
    assert kinds == [], kinds


def test_q17_p3_a_legacy_body_mention_reads_second_look_with_its_commit():
    kinds, res = _q17([_q17_commit("p3", "F74 notes", "see F99 for the verifier", None)])
    assert kinds == ["SECOND_LOOK"] and "p3" in res["findings"][0]["detail"], res


def test_q17_p4_the_owners_passing_mention_is_a_second_look_not_progress():
    kinds, _ = _q17([_q17_commit("p4", "F12 build", "as F99 also does", "prod-aa")])
    assert kinds == ["SECOND_LOOK"], kinds


def test_q17_p5_gaming_the_owners_empty_commit_naming_the_key_counts():
    """STATED: the stall rule asks whether the owner is alive, not whether the
    work is good; the DONE verifier judges the work."""
    kinds, _ = _q17([_q17_commit("p5", "F99-PLANTED keepalive", "", "prod-aa")])
    assert kinds == [], kinds


def test_q17_twin_the_same_empty_commit_by_another_session_is_a_stall():
    kinds, _ = _q17([_q17_commit("p5b", "F99-PLANTED keepalive", "", "prod-bb")])
    assert kinds == ["STALL"], kinds


def test_q17_twin_no_commits_is_a_stall():
    assert _q17([])[0] == ["STALL"]


def test_q17_twin_the_owners_own_cl_id_and_a_legacy_full_key_are_progress():
    assert _q17([_q17_commit("t3", "fix CL-901", "", "prod-aa")])[0] == []
    assert _q17([_q17_commit("t4", "F99-PLANTED fold", "", None)])[0] == []


def test_q17_second_look_is_not_half_finished_and_never_adds_a_condition():
    """A SECOND_LOOK only REPLACES a stall that would be raised: never more
    conditions than the stall rule, and not counted half-finished."""
    _, res = _q17([_q17_commit("p3", "F74 notes", "see F99 here", None)])
    assert res["half_finished"] == [] and len(res["findings"]) == 1


def test_q17b_the_route_stamps_the_session_beside_the_route_label():
    from adaptive_apex.governance import safe_commit as SC
    out = SC.with_route_trailer(SC.with_session_trailer("subject\n\nbody", "prod-aa"))
    assert out.endswith(f"\n\n{SC.ROUTE_TRAILER}\nCommit-Session: prod-aa\n"), out
    assert SC.with_session_trailer(out, "prod-aa") == out                 # idempotent
    assert SC.with_session_trailer("subject", None) == "subject"          # nothing to stamp


def test_q17b_the_session_is_read_back_from_the_trailer_only():
    """A session NAMED in prose is not a session: only the trailer counts."""
    assert AH.commit_session("subject (session prod-zz)\n\nCommit-Route: safe_commit\n"
                             "Commit-Session: prod-aa\n") == "prod-aa"
    assert AH.commit_session("F91 fold (session prod-zz)\n\nCommit-Route: safe_commit\n") is None


def test_q17c_a_legacy_vault_commit_naming_only_a_row_id_is_not_progress():
    """PLANT, found by running R5 on the live estate: vault 93c1d0c ('Register:
    CL-48 recorded as RULED ... by prod-07') has no session trailer and names
    F07's row, and read as progress it hid F07's real stall. A legacy VAULT
    commit counts only when its subject LEADS with the cluster; one naming a
    row id is a second look. Legacy REPO commits read as before (ruled)."""
    v = _q17_commit("v1", "Register: CL-901 recorded as RULED from ledger addendum 9", "", None)
    v["vault"] = True
    assert _q17([v])[0] == ["SECOND_LOOK"]


def test_q17c_twin_a_legacy_vault_fold_that_leads_with_the_cluster_is_progress():
    v = _q17_commit("v2", "Register: F99 fold (session prod-aa) - CL-901 FIXED", "", None)
    v["vault"] = True
    assert _q17([v])[0] == []


def _q18(tmp_path, ruling_rows):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path)
    claims = [{"cluster": KEY, "session": "s1", "verb": "release", "on": "2026-11-02"}]
    return AH.assess("2026-11-03", state=AS.load(tmp_path), clusters=_cluster(), open_rows={"901"},
                     verify_f=lambda c: {"passed": True}, progress_f=lambda *a: ["2026-11-02"],
                     claims=claims, ruling_rows=ruling_rows)


def test_q18_a_claim_released_while_every_row_waits_on_a_ruling_is_not_half_finished(tmp_path):
    """PLANT (found building R5, logged FIXED through the door): R-F91-4,
    RATIFIED in addendum 826 - a cluster whose every open row waits on a ruling
    is WAITING_ON_RULING - and RELEASED_OPEN still read it half-finished."""
    res = _q18(tmp_path, {"901"})
    assert res["findings"] == [] and res["waiting_on_ruling"] == [KEY], res
    assert res["half_finished"] == []


def test_q18_twin_a_claim_released_with_a_startable_row_is_released_open(tmp_path):
    res = _q18(tmp_path, set())
    assert [f["kind"] for f in res["findings"]] == ["RELEASED_OPEN"], res


def _q19(tmp_path, monkeypatch, capsys, passed=True):
    import importlib.util
    root = tmp_path / "led"
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=[], root=root)
    AS.close(KEY, by="s1", on="2026-11-02", verdict={"passed": True}, root=root)
    monkeypatch.setattr(AS, "REPO", tmp_path)
    monkeypatch.setattr(AS, "STORE_REL", "led")
    monkeypatch.setattr(HC, "verify", lambda c, **k: {"passed": passed, "missing": [] if passed else ["T"],
                                                         "checks": {}, "cluster": c})
    monkeypatch.setattr(HC, "render", lambda v: ["(verdict)"])
    spec = importlib.util.spec_from_file_location("hc_tool", HC.REPO / "tools" / "handoff_check.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    rc = tool.main([KEY, "--close", "--session", "s1"])
    return rc, capsys.readouterr().out, root


def test_q19_close_on_an_already_closed_assignment_reports_and_writes_nothing(tmp_path, monkeypatch, capsys):
    """PLANT (CL-355, logged by prod-e0): the refusal was an uncaught traceback."""
    rc, out, root = _q19(tmp_path, monkeypatch, capsys)
    assert rc == 0 and "ALREADY CLOSED" in out, out
    assert [e["event"] for e in AS.current(KEY, root).events].count("closed") == 1


def test_q19_twin_a_failing_re_verify_of_a_closed_assignment_says_so(tmp_path, monkeypatch, capsys):
    rc, out, _ = _q19(tmp_path, monkeypatch, capsys, passed=False)
    assert rc == 1 and "ALREADY CLOSED" in out and "no longer verifies" in out, out


# ---------------------------------------------------------------- CL-388
# F91 / CL-388 (pre-registration addenda 13 and 14): ONE row's accountability
# moved to another cluster by `row_moved`. The pre-registration called these
# Q15-Q20; those Q numbers were already taken in this file, so they are named
# for the row instead.
SUCC = "F98-SUCCESSOR"


def _two(rows_a=("901",), rows_b=("902",)):
    return {KEY: SimpleNamespace(key=KEY, rows=tuple(rows_a), files=()),
            SUCC: SimpleNamespace(key=SUCC, rows=tuple(rows_b), files=())}


def test_cl388_a_recorded_move_releases_the_source_and_credits_the_open_successor(tmp_path):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path)
    AS.add_row(KEY, "CL-902", by="door", on="2026-11-02", root=tmp_path)
    AS.hand(SUCC, "s2", by="a", on="2026-11-02", rows=[], root=tmp_path)
    ev = AS.move_row(KEY, "CL-902", moved_to=SUCC, by="a", on="2026-11-03",
                     why="addendum 873", root=tmp_path, board_rows=["CL-902"])
    assert ev["session"] == "s1" and ev["event"] == "row_moved"
    st = AS.load(tmp_path)
    assert st[KEY][-1].all_rows == ["CL-901"]
    assert "CL-902" in st[SUCC][-1].all_rows
    ok, why = HC.check_rows(_two()[KEY], st[KEY][-1], {"902"}, _two(), st)
    assert ok, why


def test_cl388_twin_unrecorded_the_source_reads_open_and_names_the_move(tmp_path):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path)
    AS.add_row(KEY, "CL-902", by="door", on="2026-11-02", root=tmp_path)
    st = AS.load(tmp_path)
    ok, why = HC.check_rows(_two()[KEY], st[KEY][-1], {"902"}, _two(), st)
    assert not ok
    assert f"on the board under {SUCC}" in why and "tools/assignments.py move" in why


def test_cl388_the_move_is_refused_where_it_would_misrecord(tmp_path):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=tmp_path)
    kw = dict(by="a", on="2026-11-03", root=tmp_path)
    for bad in (dict(row="CL-777", moved_to=SUCC, why="r"),        # not held
                dict(row="CL-901", moved_to=KEY, why="r"),         # onto itself
                dict(row="CL-901", moved_to=SUCC, why="  "),       # no reason
                dict(row="CL-901", moved_to=SUCC, why="r", board_rows=["CL-5"])):  # board disagrees
        with pytest.raises(AS.AssignmentRefused):
            AS.move_row(KEY, bad.pop("row"), **bad, **kw)
    AS.withdraw(KEY, moved_to="F97-NEW", by="a", on="2026-11-02", why="mis-issued", root=tmp_path)
    with pytest.raises(AS.AssignmentRefused):
        AS.move_row(KEY, "CL-901", moved_to=SUCC, why="r", **kw)
    assert not [e for e in AS._rows(AS.ledger_path(tmp_path)) if e["event"] == "row_moved"]


def test_cl388_a_move_the_board_contradicts_is_named_as_two_owners_disagreeing(tmp_path):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901", "CL-902"], root=tmp_path)
    AS.move_row(KEY, "CL-902", moved_to=SUCC, by="a", on="2026-11-03", why="r", root=tmp_path)
    st = AS.load(tmp_path)
    board = _two(rows_a=("901", "902"), rows_b=())
    ok, why = HC.check_rows(board[KEY], st[KEY][-1], {"902"}, board, st)
    assert not ok and "the board still places it here" in why and "R4(a)" in why


def test_cl388_the_receiving_end_of_a_mistaken_board_edit_is_named(tmp_path):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901", "CL-902"], root=tmp_path)
    AS.hand(SUCC, "s2", by="a", on="2026-11-01", rows=["CL-903"], root=tmp_path)
    st = AS.load(tmp_path)
    board = _two(rows_a=("901",), rows_b=("903", "902"))           # 902 edited across, unruled
    ok, why = HC.check_rows(board[SUCC], st[SUCC][-1], {"902"}, board, st)
    assert not ok and f"{KEY}'s assignment holds it" in why


def test_cl388_twin_with_no_other_holder_the_receiver_reads_plain_open(tmp_path):
    AS.hand(SUCC, "s2", by="a", on="2026-11-01", rows=["CL-903"], root=tmp_path)
    st = AS.load(tmp_path)
    board = _two(rows_a=(), rows_b=("903", "902"))
    ok, why = HC.check_rows(board[SUCC], st[SUCC][-1], {"902"}, board, st)
    assert not ok and why == "open row(s) ['CL-902']"


def test_cl388_moved_unheld_fires_while_no_successor_holds_the_row(tmp_path):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901", "CL-902"], root=tmp_path)
    AS.move_row(KEY, "CL-902", moved_to=SUCC, by="a", on="2026-11-03", why="r", root=tmp_path)
    st = AS.load(tmp_path)
    f = AH.moved_unheld(KEY, st[KEY][-1], state=st, clusters=_two(rows_b=()), open_rows={"902"})
    assert [x["kind"] for x in f] == ["MOVED_UNHELD"] and "has no assignment" in f[0]["detail"]
    assert "MOVED_UNHELD" in AH.KINDS


def test_cl388_twin_moved_unheld_is_silent_once_the_successor_is_handed(tmp_path):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901", "CL-902"], root=tmp_path)
    AS.move_row(KEY, "CL-902", moved_to=SUCC, by="a", on="2026-11-03", why="r", root=tmp_path)
    AS.hand(SUCC, "s2", by="a", on="2026-11-03", rows=["CL-902"], root=tmp_path)
    st = AS.load(tmp_path)
    assert AH.moved_unheld(KEY, st[KEY][-1], state=st, clusters=_two(), open_rows={"902"}) == []
    assert AH.moved_unheld(KEY, st[KEY][-1], state=st, clusters=_two(), open_rows=set()) == []


def test_cl388_a_move_reversed_or_a_row_logged_back_is_held_again(tmp_path):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901", "CL-902"], root=tmp_path)
    AS.hand(SUCC, "s2", by="a", on="2026-11-01", rows=[], root=tmp_path)
    AS.move_row(KEY, "CL-902", moved_to=SUCC, by="a", on="2026-11-03", why="r", root=tmp_path)
    AS.move_row(SUCC, "CL-902", moved_to=KEY, by="a", on="2026-11-04", why="reversed", root=tmp_path)
    st = AS.load(tmp_path)
    assert "CL-902" in st[KEY][-1].all_rows and "CL-902" not in st[SUCC][-1].all_rows
    AS.hand("F96-THIRD", "s3", by="a", on="2026-11-01", rows=["CL-905"], root=tmp_path)
    AS.move_row("F96-THIRD", "CL-905", moved_to=KEY, by="a", on="2026-11-03", why="r", root=tmp_path)
    AS.add_row("F96-THIRD", "CL-905", by="door", on="2026-11-05", root=tmp_path)
    assert "CL-905" in AS.current("F96-THIRD", tmp_path).all_rows


def test_cl388_the_move_names_the_rows_home_and_keeps_the_door_event(tmp_path):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=[], root=tmp_path)
    AS.add_row(KEY, "CL-902", by="door", on="2026-11-02", root=tmp_path, logged_by="s9")
    AS.hand(SUCC, "s2", by="a", on="2026-11-02", rows=[], root=tmp_path)
    AS.move_row(KEY, "CL-902", moved_to=SUCC, by="a", on="2026-11-03", why="r", root=tmp_path)
    home, ev = HC._row_home("CL-902", AS.load(tmp_path), _two())
    assert home == SUCC and ev["logged_by"] == "s9" and ev["event"] == "row_added"
    assert sum(e["event"] == "row_added" for e in AS._rows(AS.ledger_path(tmp_path))) == 1


def test_cl388_ruled_unheld_no_longer_credits_the_cluster_a_row_left(tmp_path):
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901", "CL-902"], root=tmp_path)
    AS.move_row(KEY, "CL-902", moved_to=SUCC, by="a", on="2026-11-03", why="r", root=tmp_path)
    AS.record_ruled(KEY, "CL-902", addendum=9001, by="a", on="2026-11-03", root=tmp_path)
    out = AH.ruled_unheld("2026-11-10", state=AS.load(tmp_path), ruled=AS.load_ruled(tmp_path),
                          open_rows={"902"})
    assert [x["kind"] for x in out] == ["RULED_UNHELD"]


def test_cl388_kinds_names_every_condition_assess_can_raise():
    import inspect
    import re
    src = inspect.getsource(AH)
    raised = set(re.findall(r'"kind": "([A-Z_]+)"', src))
    assert raised and raised <= set(AH.KINDS), sorted(raised - set(AH.KINDS))


def test_cl388_the_live_f35_shape_on_a_copy_of_the_ledger(tmp_path):
    """The live break test on a COPY: the ledger is read, never written. Skips
    where the live ledger does not carry the CL-384 shape (another tree)."""
    live = AS.ledger_path()
    if not live.exists():
        pytest.skip("no live assignments ledger in this tree")
    text = live.read_text(encoding="utf-8")
    rows = AS._rows(live)
    if not any(e.get("event") == "row_added" and e.get("row") == "CL-384"
               and e.get("cluster") == "F35-SITTING-RULING-ROUTE" for e in rows):
        pytest.skip("the live ledger does not carry the CL-384 shape")
    (tmp_path / AS.LEDGER_NAME).write_text(text, encoding="utf-8")
    F35, F111 = "F35-SITTING-RULING-ROUTE", "F111-RULING-QUOTE-FALLBACK"
    board = {F35: SimpleNamespace(key=F35, rows=("307", "313"), files=()),
             F111: SimpleNamespace(key=F111, rows=("384",), files=())}
    before = AS.load(tmp_path)
    if any(e.get("event") == "row_moved" and e.get("row") == "CL-384" for e in rows):
        assert HC.check_rows(board[F35], before[F35][-1], {"384"}, board, before)[0]
        return
    ok, why = HC.check_rows(board[F35], before[F35][-1], {"384"}, board, before)
    assert not ok and F111 in why
    AS.move_row(F35, "CL-384", moved_to=F111, by="test", on="2026-10-26",
                why="addendum 873", root=tmp_path, board_rows=["CL-384"])
    after = AS.load(tmp_path)
    assert HC.check_rows(board[F35], after[F35][-1], {"384"}, board, after)[0]
    assert AS.ledger_path().read_text(encoding="utf-8") == text


# ---------------------------------------------------------------- CL-400
# F91 / CL-400 (pre-registration addendum 15): a live store the CL-167 ruling
# took out of git is left out of the verifier's HEAD reading and NAMED; every
# other untracked or ignored path still differs. Each test plants a real git
# repository of its own (never the live one).
_STORE = "data/loop_state/bg_data_gate.json"
_FIXTURE = "data/plants/series/ZZZZ.csv"
_CODE = "adaptive_apex/planted_code.py"


def _repo(tmp_path, *, ignore=(), track=(), modify=(), present=()):
    import subprocess
    repo = tmp_path / "r"
    repo.mkdir()

    def g(*a):
        subprocess.run(["git", *a], cwd=str(repo), check=True, capture_output=True,
                       env=git_env.scratch_env(repo))
    g("init", "-q")
    g("config", "user.email", "plant@example.invalid")
    g("config", "user.name", "plant")
    (repo / ".gitignore").write_text("".join(f"/{p}\n" for p in ignore), encoding="utf-8")
    for p in set(track) | set(present):
        (repo / p).parent.mkdir(parents=True, exist_ok=True)
        (repo / p).write_text("v1\n", encoding="utf-8")
    g("add", ".gitignore", *track)
    g("commit", "-q", "-m", "plant")
    for p in modify:
        (repo / p).write_text("v2\n", encoding="utf-8")
    return repo


def _read(repo, path):
    out = []
    _same, differ = HC.files_at_head([path], repo, out_of_git=out)
    return path in differ, path in out


def test_cl400_a_ruled_live_store_out_of_git_is_left_out_and_named(tmp_path):
    repo = _repo(tmp_path, ignore=[_STORE], present=[_STORE])
    assert _read(repo, _STORE) == (False, True)


def test_cl400_twin_a_ruled_store_git_does_not_ignore_still_differs(tmp_path):
    repo = _repo(tmp_path, present=[_STORE])
    assert _read(repo, _STORE) == (True, False)


def test_cl400_twin_a_tracked_store_is_compared_as_before(tmp_path):
    repo = _repo(tmp_path, track=[_STORE], modify=[_STORE])
    assert _read(repo, _STORE) == (True, False)


def test_cl400_twin_an_ignored_file_that_is_not_a_ruled_store_still_differs(tmp_path):
    repo = _repo(tmp_path, ignore=[_CODE, _FIXTURE], present=[_CODE, _FIXTURE])
    assert _read(repo, _CODE) == (True, False)
    assert _read(repo, _FIXTURE) == (True, False)


def test_cl400_a_failing_ignore_check_can_only_make_a_file_differ(tmp_path, monkeypatch):
    import subprocess
    repo = _repo(tmp_path, ignore=[_STORE], present=[_STORE])
    real = HC.git
    monkeypatch.setattr(HC, "git", lambda *a, **k: (
        subprocess.CompletedProcess(a, 128, "", "fatal") if a[0] == "check-ignore" else real(*a, **k)))
    assert _read(repo, _STORE) == (True, False)


def test_cl400_verify_reads_at_head_and_names_the_store(tmp_path):
    repo = _repo(tmp_path, ignore=[_STORE], present=[_STORE], track=[_CODE])
    asg = tmp_path / "asg"
    AS.hand(KEY, "s1", by="a", on="2026-11-01", rows=["CL-901"], root=asg)
    AS.record_handoff(KEY, "s1", on="2026-11-02", by="a",
                      sections={s: "none" for s in AS.SECTIONS}, root=asg)
    c = SimpleNamespace(key=KEY, rows=("901",), files=(_STORE, _CODE))
    led = (f"## Addendum 9001 — {KEY} (2026-11-02)\n\nin a1b2c3d.\n\n**LEFTOVERS:**\n"
           f"- x — `LIMIT — planted`\n\nRULINGS: none.\nFILES: none.\n")
    v = HC.verify(KEY, root=asg, repo=repo, state=AS.load(asg), clusters={KEY: c},
                  open_rows=set(), ledger=led, handoff_rows=AS.handoffs(asg),
                  known_cl=lambda i: True, is_commit_f=lambda t: True,
                  is_ancestor_f=lambda t: True, tests_f=lambda ts: (True, "1 passed"),
                  select_f=lambda f, extra=(): ["tests/test_x.py"], head="h",
                  exists_f=lambda t: True, claims_f=lambda: [], open_rows_f=lambda: {})
    ok, why = v["checks"]["T"]
    assert ok and "not a reading at HEAD" not in why and _STORE in why, why
    assert v["live_stores"] == [_STORE]
