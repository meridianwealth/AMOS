"""I26 HC-AUTHORITY — authority is consulted before a RED acts; three
consecutive ambers escalate. Planted both ways on temporary roots.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

from adaptive_apex.health.authority import (MIN_RUNS_FOR_RED, RED_TRIGGER,
                                            STORM_BUDGET_PER_WEEK, AuthorityLadder)
from adaptive_apex.health.authority_gate import (QUESTION_ID, STATE_BASENAME,
                                                 authority_receipt, effective_outcomes,
                                                 write_state)
from adaptive_apex.health.ledger import CheckReceipt
from adaptive_apex.health.receipt_findings import mechanical_findings

REPO = Path(__file__).resolve().parents[1]


def _r(run_on, qid, outcome, checker="ALIVE", comp=16):
    return CheckReceipt(run_on=run_on, checker=checker, component_no=comp,
                        component_label="x", question_id=qid, outcome=outcome,
                        seed=None, inputs_note="planted", detail="planted")


def _earned(ladder: AuthorityLadder, suite: str) -> None:
    rec = ladder.suite(suite)
    rec.mutation_recall = 1.0
    for i in range(MIN_RUNS_FOR_RED):
        rec.record_run(False, f"2026-01-{i % 28 + 1:02d}")
    assert rec.step_at_boundary() == RED_TRIGGER


def test_a_red_on_an_unearned_suite_acts_as_amber_and_files_on_persistence(tmp_path):
    ladder = AuthorityLadder(root=str(tmp_path))
    tonight = [_r("2026-10-03", "Q16.A1", "RED")]
    eff = effective_outcomes(tonight, [], ladder, "2026-10-03")
    assert eff["Q16.A1"]["effective"] == "AMBER" and "AMBER_ONLY" in eff["Q16.A1"]["reason"]
    found, tally = mechanical_findings(tonight, [], effective=eff)
    assert found == [] and tally["red_downgraded"] == 1 and tally["amber_withheld"] == 1
    # without the gate (callers that predate it) the raw word still acts
    found, tally = mechanical_findings(tonight, [])
    assert len(found) == 1 and tally["red_filed"] == 1


def test_a_red_on_a_red_trigger_suite_stands_and_storm_needs_corroboration(tmp_path):
    ladder = AuthorityLadder(root=str(tmp_path))
    _earned(ladder, "alive.deadlines")
    tonight = [_r("2026-10-03", "Q16.A1", "RED")]
    eff = effective_outcomes(tonight, [], ladder, "2026-10-03")
    assert eff["Q16.A1"]["effective"] == "RED"
    found, tally = mechanical_findings(tonight, [], effective=eff)
    assert len(found) == 1 and tally["red_filed"] == 1
    ladder.week_false_alarms = STORM_BUDGET_PER_WEEK + 1
    eff = effective_outcomes(tonight, [], ladder, "2026-10-03")
    assert eff["Q16.A1"]["effective"] == "AMBER" and "storm" in eff["Q16.A1"]["reason"]
    # corroborated by a second checker RED on the same component tonight
    both = tonight + [_r("2026-10-03", "Q16.C1", "RED", checker="CORRECT")]
    eff = effective_outcomes(both, [], ladder, "2026-10-03")
    assert eff["Q16.A1"]["effective"] == "RED" and "corroborated" in eff["Q16.A1"]["reason"]


def test_three_consecutive_run_days_amber_escalate_and_two_do_not(tmp_path):
    ladder = AuthorityLadder(root=str(tmp_path))
    hist = [_r("2026-10-01", "Q16.A1", "AMBER"), _r("2026-10-02", "Q16.A1", "AMBER"),
            _r("2026-10-01", "Q16.A2", "GREEN"), _r("2026-10-02", "Q16.A2", "AMBER")]
    tonight = [_r("2026-10-03", "Q16.A1", "AMBER"), _r("2026-10-03", "Q16.A2", "AMBER")]
    eff = effective_outcomes(tonight, hist, ladder, "2026-10-03")
    assert eff["Q16.A1"]["escalated"] is True and "three consecutive" in eff["Q16.A1"]["reason"]
    assert "Q16.A2" not in eff                      # two days: nothing to escalate
    # escalated, but the suite is AMBER_ONLY: it acts as AMBER (persistence files it anyway)
    assert eff["Q16.A1"]["effective"] == "AMBER"
    _earned(ladder, "alive.deadlines")
    eff = effective_outcomes(tonight, hist, ladder, "2026-10-03")
    assert eff["Q16.A1"]["effective"] == "RED"
    r = authority_receipt("2026-10-03", eff, ladder)
    assert r.outcome == "AMBER" and r.question_id == QUESTION_ID and "Q16.A1" in r.detail


def test_a_checker_with_no_suite_never_raises_red_and_a_quiet_night_is_green(tmp_path):
    ladder = AuthorityLadder(root=str(tmp_path))
    tonight = [_r("2026-10-03", "Q7.CAP", "RED", checker="HARMONY", comp=7)]
    eff = effective_outcomes(tonight, [], ladder, "2026-10-03")
    assert eff["Q7.CAP"]["effective"] == "AMBER" and "no drill suite" in eff["Q7.CAP"]["reason"]
    eff = effective_outcomes([_r("2026-10-03", "Q16.A1", "GREEN")], [], ladder, "2026-10-03")
    assert eff == {}
    assert authority_receipt("2026-10-03", eff, ladder).outcome == "GREEN"
    path = write_state("2026-10-03", eff, health_root=str(tmp_path))
    assert Path(path).name == STATE_BASENAME and json.loads(Path(path).read_text())["run_on"] == "2026-10-03"


def test_the_nightly_gates_before_the_assurance_and_hands_the_pass_in():
    src = (REPO / "scripts" / "run_health_checker.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    calls = {getattr(n.func, "id", ""): n for n in ast.walk(tree) if isinstance(n, ast.Call)}
    assert "effective_outcomes" in calls and "authority_receipt" in calls
    rfa = calls["run_full_assurance"]
    assert any(k.arg == "effective" for k in rfa.keywords)
    assert src.index("effective_outcomes(") < src.index("run_full_assurance(")
