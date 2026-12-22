"""F03 / CL-1171: T2 condition (b) reads NOT CHECKED, never MET, and gates
nothing until a spec's own in-sample fill rate is stored (R-CL1171-1 option
O4r, RULED by Hussain, "ys for ruling 3", ledger addendum 1863). The family
plan's departure is carried as information. Research and gate:
research/R-CL1171-1-trade-range-four-steps.md, scripts/mc_cl1171_b_not_checked.py.

Plants are RED on the tree before the build; twins are GREEN on both.
"""
from __future__ import annotations

import pathlib

import pytest

from adaptive_apex.testing import promotion_judge as pj

REPO = pathlib.Path(__file__).resolve().parents[1]


def _gate(**over):
    kw = dict(parity_streak_unbroken=True, paper_trade_count=35,
              expected_trade_range=(1, 100), paper_shortfall_mean_bps=6.0,
              cost_dial_bps=40.0, pooled_shortfalls_bps=[5.0 + 0.1 * i for i in range(35)])
    kw.update(over)
    return pj.t2_promotion_gate(**kw)


# ───────────────────────────── plants

def test_plant_b_is_never_a_condition_and_never_reads_MET():
    r = _gate()
    assert not any(k.startswith("b_") for k in r.conditions), r.conditions
    assert r.b_trade_count["reading"] == "NOT CHECKED"
    assert r.b_trade_count["gates"] is False


def test_plant_a_count_far_outside_a_supplied_range_refuses_nothing():
    """O4r: (b) gates nothing, so a count outside any range does not refuse."""
    assert _gate(paper_trade_count=500).passed


def test_plant_the_reason_says_b_was_not_checked():
    assert "(b) NOT CHECKED" in _gate().reason


def test_plant_the_family_plan_departure_is_information_matching_the_census():
    """S-BG-0239 in the 2026-12-22 census: 9 fills, N = 4.0517, 0.263 years."""
    rd = pj.trade_count_reading(9, plan={"N_rt_per_yr": 4.0517, "years": 0.263, "source": "sesoi.N"})
    assert rd["plan"]["expected_fills"] == pytest.approx(2.131, abs=1e-3)
    assert rd["plan"]["ratio"] == pytest.approx(4.223, abs=1e-2)
    assert rd["plan"]["p_at_least"] == pytest.approx(0.00037, abs=5e-5)
    assert rd["unit"].startswith("fills")


def test_plant_no_plan_reads_not_checked_with_no_plan():
    rd = pj.trade_count_reading(3, plan=None)
    assert rd["reading"] == "NOT CHECKED" and rd["plan"] is None


def test_plant_the_T2_runner_passes_no_range():
    text = (REPO / "scripts" / "t2_live_run.py").read_text(encoding="utf-8")
    assert "expected_trade_range=(1, 10 ** 6)" not in text
    assert "trade_count_plan=_b_plan" in text


# ───────────────────────────── twins

def test_twin_zero_fills_with_no_shortfall_mean_never_promotes():
    assert not _gate(paper_trade_count=0, paper_shortfall_mean_bps=None).passed


def test_twin_each_other_condition_still_refuses_alone():
    assert not _gate(parity_streak_unbroken=False).passed
    assert not _gate(paper_shortfall_mean_bps=50.0).passed
    assert not _gate(pooled_shortfalls_bps=[6.0] * 10).passed


def test_twin_a_healthy_strategy_still_passes():
    r = _gate()
    assert r.passed and all(r.conditions.values())
