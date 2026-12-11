"""F20 / CL-1213: the authority ladder's mutation recall must be able to read below 1.0.

A drill that plants with no healthy twin scores a check that fires on EVERY input as
perfect, and a drill of a blind gate alone scores a mutation drill that catches nothing
as perfect. Each RED plant below swaps the shipped check for a degenerate one and
asserts the suite's recall falls below 1.0; each GREEN twin runs the shipped check and
asserts 1.0. Nothing reads the live tree.
"""
from __future__ import annotations

import pytest

from adaptive_apex.health import self_test as S
from adaptive_apex.health.ledger import CheckReceipt


def _receipt(outcome):
    return CheckReceipt(run_on="2026-12-10", checker="CORRECT", component_no=50,
                        component_label="t", question_id="q", outcome=outcome,
                        seed=None, inputs_note="planted degenerate check", detail="planted")


# ------------------------------------------------------------------ GREEN twins
def test_green_shipped_checks_score_full_recall(tmp_path):
    assert S.drill_grounded() == (4, 4)
    caught, planted = S.drill_alive(str(tmp_path))
    assert caught == planted and planted >= 1
    caught, planted = S.drill_productive()
    assert caught == planted and planted >= 1
    caught, planted = S.drill_correct(seed=20261210)
    assert caught == planted and planted >= 1


# ------------------------------------------------------------------ RED plants
def test_red_grounded_check_that_reds_everything_scores_below_one(monkeypatch):
    monkeypatch.setattr(S, "check_citations", lambda *a, **k: _receipt("RED"))
    caught, planted = S.drill_grounded()
    assert caught < planted


def test_red_alive_check_that_ambers_everything_scores_below_one(monkeypatch, tmp_path):
    monkeypatch.setattr(S, "check_alive", lambda obs, b, *a, **k: (_receipt("AMBER"), 1))
    caught, planted = S.drill_alive(str(tmp_path))
    assert caught < planted


def test_red_productive_chart_that_ambers_everything_scores_below_one(monkeypatch):
    class Loud:
        def __init__(self, *a, **k):
            pass

        def point(self, *a, **k):
            return _receipt("AMBER")
    monkeypatch.setattr(S, "ControlChart", Loud)
    caught, planted = S.drill_productive()
    assert caught < planted


@pytest.mark.parametrize("always", [True, False])
def test_red_mutation_drill_that_reports_one_answer_scores_below_one(monkeypatch, always):
    """A mutation drill that reports every defect caught (or none) is not measuring."""
    from adaptive_apex.health.checkers.correct import DrillResult, PLANTED_DEFECTS

    def fake(gate_fn, frame, defects=PLANTED_DEFECTS, *, seed):
        return [DrillResult(d, always, "x" if always else None) for d in defects]
    monkeypatch.setattr(S, "mutation_drill", fake)
    caught, planted = S.drill_correct(seed=20261210)
    assert caught < planted
