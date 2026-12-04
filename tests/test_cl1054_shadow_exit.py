"""F246 / CL-920 R-CL920-1 E-B and E-C (RULED, ledger addendum 1591), CL-1054 and CL-1055 (session A15, 2026-12-04).

Plants written BEFORE the build (FIX_DRILL step 12), each RED on HEAD 1eb1feb7, with a GREEN twin on the same path:

  * the exit rule is the gate's rule (`scripts/mc_cl920_shadow_exit.py --module`), every plant and twin exact;
  * a proof alarm on a receipt after the lens's registration raises one line per (ruling, plant); STALE, a
    renewal stop, or an alarm before registration raise nothing (C1, T1-T3 on the live receipt shape);
  * CL-1054: every other hand-flagged shadow gets the same exit on its would-be-alarm EPISODES, a standing
    episode that began before its registration raising nothing;
  * the answer door refuses a line that is not raised, and a "caught" answer is what the gate's prospective
    check reads, so the question leaves shadow with no hand-typed flag;
  * the line repeats at each of the reader's session starts until it is answered, and only for the reader;
  * CL-1055: a shadow skip's work order names the exit as the open act, never "supply the input";
  * E-C is on the receipt: how many declared plants are killed only by a test born on or after them.
"""
from __future__ import annotations

import importlib
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

RB_Q = "HC.arch.ruled_behaviour"
SHADOW = "SHADOW — not adopted by the detector gate, so not raised; it would read AMBER: "
COV13 = ("[REGRESSED] R-COV-13: killed before and survives now: "
         "gut:adaptive_apex/scenarios/apex_harness_m11.py::_applicability_kind")
STALE = "[STALE] R-CL-05: the site or a failing test changed since the proof: gut:scripts/loop_background.py::run_cell_pipeline"


def _rb_row(run_on, body, outcome="SKIPPED", q=RB_Q):
    detail = (SHADOW + "1 ruling(s) whose recorded proof no longer stands: " + body + " || of 110 binding ruling(s)"
              if outcome == "SKIPPED" else "every recorded proof stands on the bytes it was run on || of 110")
    return {"run_on": run_on, "question_id": q, "outcome": outcome, "detail": detail, "checker": "ARCHITECTURE"}


def _row(run_on, q, alarm: bool):
    return {"run_on": run_on, "question_id": q, "outcome": "SKIPPED" if alarm else "GREEN",
            "detail": (SHADOW + "3 thing(s) wrong") if alarm else "nothing wrong", "checker": "ALIVE"}


def SE():
    return importlib.import_module("adaptive_apex.health.shadow_exit")


# ------------------------------------------------------------------ the rule is the gate's rule
def test_plant_the_built_rule_reads_the_gates_plants_and_twins_exactly():
    gate = importlib.import_module("scripts.mc_cl920_shadow_exit")
    rb = importlib.import_module("adaptive_apex.health.ruled_behaviour")
    rule = {"exit_lines": rb.shadow_exit_lines, "self_killed": rb.self_killed_count}
    got = gate.score(rule, 920)
    assert got["pass"], got["rate"]


def test_twin_the_gates_own_candidate_reads_its_worlds_exactly():
    gate = importlib.import_module("scripts.mc_cl920_shadow_exit")
    got = gate.score({"exit_lines": gate.exit_lines, "self_killed": gate.self_killed}, 920)
    assert got["pass"], got["rate"]


# ------------------------------------------------------------------ E-B on the live receipt shape
def test_plant_a_regressed_proof_after_registration_raises_one_line():
    rows = [_rb_row("2026-12-03", STALE), _rb_row("2026-12-04", COV13 + "; " + STALE)]
    st = SE().state(rows, [], "2026-12-04", registered={RB_Q: "2026-11-20"})
    assert [k for k, _ in st[RB_Q].open] == [
        "R-COV-13 gut:adaptive_apex/scenarios/apex_harness_m11.py::_applicability_kind"]
    assert st[RB_Q].open[0][1] == "2026-12-04"


def test_twin_stale_and_renewal_stopped_receipts_raise_nothing():
    rows = [_rb_row("2026-12-01", STALE),
            {"run_on": "2026-12-02", "question_id": RB_Q, "outcome": "SKIPPED",
             "detail": SHADOW + "renewal stopped: 4 plant(s) due and the nightly renewed nothing || of 110"},
            _rb_row("2026-12-03", "", outcome="GREEN")]
    st = SE().state(rows, [], "2026-12-04", registered={RB_Q: "2026-11-20"})
    assert st[RB_Q].open == [] and st[RB_Q].adopted is None


def test_twin_an_alarm_on_or_before_registration_raises_nothing():
    rows = [_rb_row("2026-11-20", COV13)]
    st = SE().state(rows, [], "2026-11-21", registered={RB_Q: "2026-11-20"})
    assert st[RB_Q].open == []


# ------------------------------------------------------------------ CL-1054: every hand-flagged shadow
def test_plant_a_new_episode_after_registration_raises_and_a_false_answer_counts_and_a_later_one_raises_again():
    q = "HC.x.planted"
    rows = [_row("2026-10-30", q, True), _row("2026-11-02", q, True), _row("2026-11-04", q, False),
            _row("2026-11-05", q, True), _row("2026-11-06", q, False), _row("2026-11-07", q, True)]
    ans = [{"question": q, "key": f"{q} since 2026-11-05", "answer": "false", "on": "2026-11-06", "by": "r"}]
    st = SE().state(rows, ans, "2026-11-08", registered={q: "2026-11-01"})
    assert [k for k, _ in st[q].open] == [f"{q} since 2026-11-07"]
    assert st[q].false == 1


def test_twin_a_standing_episode_begun_before_registration_raises_nothing():
    q = "HC.x.planted"
    rows = [_row(d, q, True) for d in ("2026-10-30", "2026-10-31", "2026-11-02", "2026-11-03")]
    st = SE().state(rows, [], "2026-11-04", registered={q: "2026-11-01"})
    assert st[q].open == []


def test_plant_every_hand_flagged_shadowed_question_has_a_registration_day():
    from adaptive_apex.health import detector_changes as D
    reg = SE().hand_shadowed()
    want = sorted(q for r in D.CHANGES if not r.classes and r.can_shadow and r.prospective_by_hand
                  and r.prospective_by_hand[0] is False for q in r.questions)
    assert sorted(reg) == want and RB_Q in reg and reg[RB_Q] == "2026-11-20"


# ------------------------------------------------------------------ the door and the gate
def test_plant_the_door_refuses_a_line_that_is_not_raised(tmp_path):
    rows = [_rb_row("2026-12-04", STALE)]
    with pytest.raises(ValueError):
        SE().answer(tmp_path, RB_Q, "R-COV-13 gut:x.py::f", "caught", by="amos-assistant", why="w",
                    today="2026-12-04", rows=rows, registered={RB_Q: "2026-11-20"})
    assert not (tmp_path / SE().ANSWERS).exists()


def test_plant_a_caught_answer_adopts_the_question_at_the_gate(tmp_path):
    from adaptive_apex.health import detector_changes as D
    assert RB_Q in D.refused_questions(str(tmp_path))
    rows = [_rb_row("2026-12-04", COV13)]
    key = "R-COV-13 gut:adaptive_apex/scenarios/apex_harness_m11.py::_applicability_kind"
    row = SE().answer(tmp_path, RB_Q, key, "caught", by="amos-assistant", why="a real loss of enforcement",
                      today="2026-12-04", rows=rows, registered={RB_Q: "2026-11-20"})
    assert row["raised_on"] == "2026-12-04" and row["answer"] == "caught"
    assert RB_Q not in D.refused_questions(str(tmp_path))
    v = dict((r.change.change_id, g) for r, g in D.gate_all(str(tmp_path)))["CL-920"]
    assert v.adopted


def test_twin_a_false_answer_keeps_the_question_in_shadow(tmp_path):
    from adaptive_apex.health import detector_changes as D
    rows = [_rb_row("2026-12-04", COV13)]
    key = "R-COV-13 gut:adaptive_apex/scenarios/apex_harness_m11.py::_applicability_kind"
    SE().answer(tmp_path, RB_Q, key, "false", by="amos-assistant", why="a ruled rewrite",
                today="2026-12-04", rows=rows, registered={RB_Q: "2026-11-20"})
    assert RB_Q in D.refused_questions(str(tmp_path))
    st = SE().state(rows, SE().read_answers(tmp_path), "2026-12-05", registered={RB_Q: "2026-11-20"})
    assert st[RB_Q].open == [] and st[RB_Q].false == 1


# ------------------------------------------------------------------ the reader's line
def test_plant_the_line_repeats_for_the_reader_until_answered():
    rows = [_rb_row("2026-12-04", COV13)]
    reg = {RB_Q: "2026-11-20"}
    for today in ("2026-12-04", "2026-12-05", "2026-12-09"):
        out = SE().lines(SE().state(rows, [], today, registered=reg))
        assert len(out) == 1 and "R-COV-13" in out[0] and "tools/shadow_exit.py answer" in out[0], out


def test_twin_the_session_start_shows_no_exit_line_to_any_other_session(tmp_path):
    sys.path.insert(0, str(ROOT / "tools" / "hooks"))
    hook = importlib.import_module("session_start")
    assert hook.shadow_exit_lines("A15", str(tmp_path), "2026-12-04") == []


# ------------------------------------------------------------------ CL-1055: the work order's cause
def _receipt(day, detail):
    from adaptive_apex.health.ledger import CheckReceipt
    return CheckReceipt(run_on=day, checker="ARCHITECTURE", component_no=48, component_label="Shared truth layer",
                        question_id=RB_Q, outcome="SKIPPED", seed=None, inputs_note="n", detail=detail)


def test_plant_a_shadow_skip_order_names_the_exit_not_a_missing_input():
    from adaptive_apex.health.receipt_findings import mechanical_findings
    hist = [_receipt(d, SHADOW + "x") for d in ("2026-12-01", "2026-12-02")]
    out, _ = mechanical_findings([_receipt("2026-12-03", SHADOW + "x")], hist)
    assert len(out) == 1
    cause = out[0].likely_cause
    assert "shadow" in cause.lower() and "tools/shadow_exit.py" in cause and "supply it" not in cause


def test_twin_a_plain_skip_still_names_the_missing_input():
    from adaptive_apex.health.receipt_findings import mechanical_findings
    hist = [_receipt(d, "UNMEASURED: no input") for d in ("2026-12-01", "2026-12-02")]
    out, _ = mechanical_findings([_receipt("2026-12-03", "UNMEASURED: no input")], hist)
    assert len(out) == 1 and "supply it" in out[0].likely_cause


# ------------------------------------------------------------------ E-C on the receipt
def test_plant_the_receipt_reports_self_killed_plants():
    from adaptive_apex.health import ruled_behaviour as RB
    r = RB.receipt_from("2026-12-04", [], self_killed=(2, 25, ["R-A-1 gut:a.py::f", "R-B-2 gut:b.py::g"]))
    assert "E-C: 2 of 25 declared plant(s)" in r.detail and "R-A-1 gut:a.py::f" in r.detail


def test_twin_self_killed_count_ignores_a_killing_file_older_than_its_plant():
    from adaptive_apex.health import ruled_behaviour as RB
    assert RB.self_killed_count([("2026-11-20", "2026-10-01"), ("2026-11-20", "2026-11-20"),
                                 ("2026-11-20", "2026-11-25")]) == 2


# ------------------------------------------------------------------ refinements measured on the live store (2026-12-04)
def test_twin_an_episode_on_the_lenses_first_nights_raises_nothing():
    q = "HC.x.planted"
    rows = [_row("2026-11-02", q, True), _row("2026-11-03", q, True)]
    st = SE().state(rows, [], "2026-11-04", registered={q: "2026-11-01"})
    assert st[q].open == []


def test_plant_a_sub_question_absent_on_a_run_day_ends_its_episode_and_its_return_raises():
    q = "HC.x.planted"
    sub = q + ".STALL.F1"
    rows = [_row("2026-11-02", q, False), _row("2026-11-03", q, False), _row("2026-11-03", sub, True),
            _row("2026-11-04", q, False), _row("2026-11-05", q, False), _row("2026-11-05", sub, True)]
    ans = [{"question": q, "key": f"{sub} since 2026-11-03", "answer": "false", "on": "2026-11-04", "by": "r"}]
    st = SE().state(rows, ans, "2026-11-06", registered={q: "2026-11-01"})
    assert [k for k, _ in st[q].open] == [f"{sub} since 2026-11-05"] and st[q].false == 1


def test_plant_one_line_per_question_names_the_oldest_key_and_the_count():
    q = "HC.x.planted"
    rows = [_row("2026-11-02", q, False)]
    for i, d in enumerate(("2026-11-03", "2026-11-04", "2026-11-05")):
        rows += [_row(d, q, False), _row(d, f"{q}.STALL.F{i}", True)]
    out = SE().lines(SE().state(rows, [], "2026-11-06", registered={q: "2026-11-01"}))
    assert len(out) == 1 and f"{q}.STALL.F0 since 2026-11-03" in out[0] and "2 more raised" in out[0], out
