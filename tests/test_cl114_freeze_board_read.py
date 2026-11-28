"""F201 / CL-114 — the freeze board is READ: asked on the ledger (HC.freeze),
carried on the full-assurance page and JSON, and paged; with I59 P2 (the two
RED-capable sections report under CORRECT instead of raising) and P3 (a
zero-tolerance raw RED is named on the report and paged at P0).

Every state is PLANTED in a temp health root; nothing is read from the live
estate. research/R-CL114-freeze-board-unread.md carries the route and gap.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptive_apex.health import freeze_board as fb
from adaptive_apex.health import full_assurance as fa

RUN_ON = "2026-11-19"


def _eff(red_qids=(), component_no=23):
    return {q: {"effective": "RED", "raw": "RED", "component_no": component_no,
                "reason": "planted", "escalated": False, "checker": "CORRECT"}
            for q in red_qids}


def _health(tmp_path) -> Path:
    h = tmp_path / "health"
    h.mkdir(exist_ok=True)
    return h


def _rows(h: Path):
    p = h / "harness_ledger.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


# ---------------------------------------------------------------- HC.freeze

def test_plant_a_frozen_loop_reads_amber_and_is_named(tmp_path):
    h = _health(tmp_path)
    eff = _eff(["Q17.C1"])                       # component 23: CREATION LOOP
    fb.write_board(fb.build_board(RUN_ON, eff), str(h))
    r = fb.freeze_receipt(RUN_ON, eff, str(h))
    assert r.question_id == "HC.freeze" and r.outcome == "AMBER"
    assert "FROZEN: CREATION LOOP spawn_and_judge by Q17.C1" in r.detail


def test_twin_an_empty_board_written_tonight_reads_green(tmp_path):
    h = _health(tmp_path)
    fb.write_board(fb.build_board(RUN_ON, {}), str(h))
    r = fb.freeze_receipt(RUN_ON, {}, str(h))
    assert r.outcome == "GREEN", r.detail
    assert "nothing frozen" in r.detail


def test_a_board_not_written_tonight_or_absent_is_amber(tmp_path):
    h = _health(tmp_path)
    assert fb.freeze_receipt(RUN_ON, {}, str(h)).outcome == "AMBER"
    fb.write_board(fb.build_board("2026-11-17", {}), str(h))
    r = fb.freeze_receipt(RUN_ON, {}, str(h))
    assert r.outcome == "AMBER" and "not tonight's" in r.detail


def test_a_board_that_disagrees_with_tonights_pass_is_amber(tmp_path):
    h = _health(tmp_path)
    fb.write_board(fb.build_board(RUN_ON, {}), str(h))       # empty on disk
    r = fb.freeze_receipt(RUN_ON, _eff(["Q17.C1"]), str(h))   # pass says freeze
    assert r.outcome == "AMBER" and "disagrees" in r.detail


def test_a_refusal_with_no_freeze_behind_it_is_amber(tmp_path):
    h = _health(tmp_path)
    fb.write_board(fb.build_board("2026-11-18", {}), str(h))  # previous: empty
    fb.record_refusal("promotions", "TESTING LOOP", "planted", "2026-11-18T10:00",
                      health_root=str(h))
    fb.write_board(fb.build_board(RUN_ON, {}), str(h))
    r = fb.freeze_receipt(RUN_ON, {}, str(h))
    assert r.outcome == "AMBER" and "no freeze ordering them" in r.detail


def test_twin_a_refusal_the_previous_board_ordered_is_not_flagged(tmp_path):
    h = _health(tmp_path)
    eff = _eff(["Q34.C1"], component_no=34)
    from adaptive_apex.health.freeze_board import loop_of
    if loop_of(34) != "TESTING LOOP":
        pytest.skip("component 34 is not a testing-loop component in this bank")
    fb.write_board(fb.build_board("2026-11-18", eff), str(h))
    fb.record_refusal("promotions", "TESTING LOOP", "FROZEN", "2026-11-18T10:00",
                      health_root=str(h))
    fb.write_board(fb.build_board(RUN_ON, {}), str(h))
    r = fb.freeze_receipt(RUN_ON, {}, str(h))
    assert r.outcome == "GREEN", r.detail
    assert fb.report_block(fb.read_board(str(h)), RUN_ON, str(h))[
        "refusals_since_previous_board"] == 1


# ------------------------------------------------------- the report carries it

def _report(tmp_path, h, board=None):
    return fa.run_full_assurance(RUN_ON, root=str(tmp_path), health_root=str(h),
                                 night_receipts=[], effective={}, freeze_board=board)


def test_plant_a_freeze_is_on_the_report_page_and_json(tmp_path):
    h = _health(tmp_path)
    board = fb.build_board(RUN_ON, _eff(["Q17.C1"]))
    fb.write_board(board, str(h))
    report = _report(tmp_path, h, board)
    page = (h / fa.REPORT_PAGE_BASENAME).read_text(encoding="utf-8")
    assert "FREEZE BOARD (2026-11-19): 1 freeze(s)" in page
    assert "FROZEN: CREATION LOOP spawn_and_judge" in page
    on_disk = json.loads((h / fa.REPORT_BASENAME).read_text(encoding="utf-8"))
    assert on_disk["freeze"]["frozen"][0]["act"] == "spawn_and_judge"
    assert report["freeze"]["frozen"][0]["question_id"] == "Q17.C1"


def test_twin_an_empty_board_is_still_stated_on_the_page(tmp_path):
    h = _health(tmp_path)
    fb.write_board(fb.build_board(RUN_ON, {}), str(h))
    _report(tmp_path, h)                         # standalone: reads the disk
    page = (h / fa.REPORT_PAGE_BASENAME).read_text(encoding="utf-8")
    assert "FREEZE BOARD (2026-11-19): empty" in page
    assert "FROZEN:" not in page


# ------------------------------------------- I59 P2 and P3 on the same report

def test_p2_a_bound_broken_is_red_under_correct_not_a_crash(tmp_path):
    h = _health(tmp_path)
    st = tmp_path / "data" / "tester"
    st.mkdir(parents=True)
    (st / "t2_status.json").write_text(json.dumps({"as_of": RUN_ON, "status": {
        "S1": {"budget": {"bound": "planted", "evidence": {
            "status": "SIZED", "sized_fraction": 0.5, "full_kelly": 0.1,
            "shrink": 0.5, "t_squared": 4.0, "kelly_multiple": 5.0}}}}}),
        encoding="utf-8")
    report = _report(tmp_path, h)
    rows = [r for r in _rows(h) if r["question_id"] == "item11.size_by_evidence"]
    assert len(rows) == 1 and rows[0]["outcome"] == "RED" and rows[0]["checker"] == "CORRECT"
    assert not any("size by evidence" in l and "could not run" in l
                   for l in report["assurance_limitations"])
    assert report["zero_tolerance_red"] == ["item11.size_by_evidence"]
    page = (h / fa.REPORT_PAGE_BASENAME).read_text(encoding="utf-8")
    assert "ZERO-TOLERANCE BREACH" in page


def test_p2_a_class1_apply_is_red_under_correct_not_a_crash(tmp_path, monkeypatch):
    import adaptive_apex.research.shadow_proposals as sp
    h = _health(tmp_path)
    ls = tmp_path / "data" / "loop_state"
    ls.mkdir(parents=True)
    (ls / "bg_proposals.jsonl").write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(sp, "record_report", lambda rec: {
        "totals": {"raised": 1, "open": 0, "resolved": 1, "refused_by_gate": 0,
                   "applied_by_gate": 1, "decided_by_hand": 0, "considered": 1},
        "skill": {"no_change": None, "n_scored": 0}, "classes": {},
        "last_run_on": RUN_ON, "last_considered": {}})
    monkeypatch.setattr(sp, "past_horizon_unresolved", lambda rep, on: [])
    report = _report(tmp_path, h)
    rows = [r for r in _rows(h) if r["question_id"] == "item3.shadow_proposals"]
    assert len(rows) == 1 and rows[0]["outcome"] == "RED" and rows[0]["checker"] == "CORRECT"
    assert "item3.shadow_proposals" in report["zero_tolerance_red"]


def test_twin_no_zero_tolerance_breach_names_none(tmp_path):
    h = _health(tmp_path)
    report = _report(tmp_path, h)
    assert report["zero_tolerance_red"] == []
    assert "ZERO-TOLERANCE" not in (h / fa.REPORT_PAGE_BASENAME).read_text(encoding="utf-8")


def test_zero_tolerance_set_is_the_four_named_invariants_only():
    assert fa.is_zero_tolerance("ARCH.append_only.MILESTONE_LEDGER.md")
    assert fa.is_zero_tolerance("item10.cost_sensitivity")
    assert not fa.is_zero_tolerance("ARCH.orphans")
    assert not fa.is_zero_tolerance("Q17.C1")


# ------------------------------------------------------------------- the pages

def _alert_root(tmp_path):
    h = tmp_path / "data" / "health"
    h.mkdir(parents=True, exist_ok=True)
    return h


def test_plant_a_freeze_on_a_fresh_board_pages_p1(tmp_path):
    from adaptive_apex.alerts import rules
    h = _alert_root(tmp_path)
    fb.write_board(fb.build_board(RUN_ON, _eff(["Q17.C1"])), str(h))
    c, d = rules.frozen_loops(str(tmp_path), day=RUN_ON)
    assert [x.tier for x in c] == ["P1"] and c[0].title == "LOOP FROZEN"
    assert c[0].key == "freeze:spawn_and_judge:Q17.C1"


def test_twin_an_empty_or_stale_board_pages_nothing(tmp_path):
    from adaptive_apex.alerts import rules
    h = _alert_root(tmp_path)
    fb.write_board(fb.build_board(RUN_ON, {}), str(h))
    assert rules.frozen_loops(str(tmp_path), day=RUN_ON) == ([], [])
    fb.write_board(fb.build_board("2026-11-01", _eff(["Q17.C1"])), str(h))
    assert rules.frozen_loops(str(tmp_path), day=RUN_ON)[0] == []   # fail-open: freezes nothing


def test_plant_a_zero_tolerance_red_pages_p0_once_per_question(tmp_path):
    from adaptive_apex.alerts import rules
    h = _alert_root(tmp_path)
    (h / "full_assurance_report.json").write_text(json.dumps(
        {"run_on": RUN_ON, "zero_tolerance_red": ["ARCH.append_only.MILESTONE_LEDGER.md"]}),
        encoding="utf-8")
    c, _ = rules.zero_tolerance(str(tmp_path), day=RUN_ON)
    assert [(x.tier, x.key) for x in c] == [("P0", "zero_tolerance:ARCH.append_only.MILESTONE_LEDGER.md")]


def test_twin_no_breach_or_an_old_report_pages_nothing(tmp_path):
    from adaptive_apex.alerts import rules
    h = _alert_root(tmp_path)
    (h / "full_assurance_report.json").write_text(json.dumps(
        {"run_on": RUN_ON, "zero_tolerance_red": []}), encoding="utf-8")
    assert rules.zero_tolerance(str(tmp_path), day=RUN_ON)[0] == []
    (h / "full_assurance_report.json").write_text(json.dumps(
        {"run_on": "2026-11-01", "zero_tolerance_red": ["item3.shadow_proposals"]}), encoding="utf-8")
    c, d = rules.zero_tolerance(str(tmp_path), day=RUN_ON)
    assert c == [] and "days old" in d[0]


# ------------------------------------------- I59 P1, built SWITCHED OFF (R-CL114-1)

def test_p1_drills_catch_their_plants_on_the_shipped_checks(tmp_path):
    from adaptive_apex.health import self_test
    assert self_test.drill_architecture() == (3, 3)
    assert self_test.drill_double_loop(str(tmp_path)) == (1, 1)


def test_p1_a_check_that_reds_its_twin_scores_zero(tmp_path, monkeypatch):
    from adaptive_apex.health import self_test
    from adaptive_apex.health.checkers import architecture
    monkeypatch.setattr(architecture, "classify_text_change", lambda o, n: ("RED", [], 0))
    assert self_test.drill_architecture() == (0, 3)


# ~~def test_p1_is_switched_off_until_r_cl114_1_is_ruled(tmp_path):~~
#     ~~assert "ARCHITECTURE" not in false_alarms.SUITE_OF_CHECKER~~
#     ~~assert "DOUBLE_LOOP" not in false_alarms.SUITE_OF_CHECKER~~
#     ~~run_self_test(...) runs neither drill~~
# *(RETIRED deliberately, 2026-11-20, session A14: R-CL114-1 was RULED (E) by
# Hussain, "the ones which are ready are ratified", ledger 6d451fde. The test
# pinned "switched off UNTIL ruled"; the ruling is given, and both drills now
# run and both checkers are mapped. What it guarded, that no DOUBLE_LOOP RED
# can freeze the creation loop, is now pinned in tests/test_cl114_1_enrolment.py
# by the RED bar, test_red_plant_a_double_loop_red_never_acts_even_at_a_hand_set_rung
# and test_the_bar_names_cl_914_and_emptying_it_needs_that_ruling.)*


def test_p1_both_suites_stay_named_for_the_pinned_gate():
    """The gate scripts/mc_cl114_1_enrolment.py (blob 570c8acd) imports this
    map by name; it now names suites that are enrolled, not pending."""
    from adaptive_apex.health import false_alarms
    assert false_alarms.SUITES_PENDING_RULING == {
        c: false_alarms.SUITE_OF_CHECKER[c] for c in ("ARCHITECTURE", "DOUBLE_LOOP")}
