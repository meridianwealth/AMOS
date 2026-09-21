"""Per-strategy budget range estimator (operator request 2026-09-03,
addendum 185).

Pins: the cost floor from flat fees (the §32 ISUS lesson generalised),
percentage-fee venues flooring at the venue minimum, NOT-VIABLE as a
real verdict when floor exceeds ceiling, unmeasured sizing reported as
pilot-only (never guessed), the ruled-machinery recommendation clipped
into [floor, ceiling], and capacity sharing P-R27's 1% convention.
"""

from __future__ import annotations

import pytest

from adaptive_apex.testing.budget_estimator import (
    BudgetMisuse,
    CAPACITY_PARTICIPATION,
    cost_floor_gbp,
    estimate_budget,
)


def test_the_flat_fee_floor_reproduces_the_isus_arithmetic():
    # 2026-09-21 (tiered plan): GBP1/side minimum at 5.51bps: floor =
    # 1 / 0.000551 ~ GBP1,815 — below it the flat minimum alone exceeds
    # the whole modelled cost. (Was GBP3 -> GBP5,445 on the fixed plan;
    # the pin follows the plan, by function identity.)
    assert cost_floor_gbp(venue="ibkr", declared_side_cost_bps=5.51) == \
        pytest.approx(1814.88, rel=1e-3)
    # Percentage-only venue: the floor is just the venue minimum.
    assert cost_floor_gbp(venue="kraken", declared_side_cost_bps=80.0) == 25.0
    with pytest.raises(BudgetMisuse, match="guessed"):
        cost_floor_gbp(venue="nyse", declared_side_cost_bps=5.0)


def _estimate(**over):
    kwargs = dict(strategy_id="S", venue="kraken",
                  declared_side_cost_bps=80.0,
                  median_dollar_volume=50_000_000.0, capital_gbp=1000.0,
                  forward_returns=[0.002] * 20 + [-0.001] * 20,
                  current_drawdown=0.0, ruled_dd_limit=0.30)
    kwargs.update(over)
    return estimate_budget(**kwargs)


def test_not_viable_is_a_real_verdict_not_a_clamp():
    r = _estimate(venue="ibkr", declared_side_cost_bps=5.51)
    assert not r.viable and r.recommended_gbp is None
    assert "NOT VIABLE" in r.basis and "1,815" in r.basis


def test_unmeasured_sizing_reports_pilot_only_never_a_guess():
    r = _estimate(forward_returns=[0.001] * 5)  # below the forward floor
    assert r.viable and r.recommended_gbp is None
    assert "UNMEASURED" in r.basis and "pilot only" in r.basis


def test_a_measured_recommendation_is_clipped_into_the_range():
    r = _estimate()
    assert r.viable and r.recommended_gbp is not None
    lo, hi = r.recommended_gbp
    assert r.floor_gbp <= lo <= hi <= r.ceiling_gbp
    assert r.sizing_fraction is not None and 0 < r.sizing_fraction <= 1
    assert "quarter-Kelly" in r.basis and "Grossman-Zhou" in r.basis


def test_capacity_shares_p_r27s_one_percent_convention():
    assert CAPACITY_PARTICIPATION == 0.01
    thin = _estimate(median_dollar_volume=40_000.0)  # 1% = GBP400 cap
    assert thin.ceiling_gbp == pytest.approx(400.0)
    nogap = _estimate(median_dollar_volume=None)
    assert "capacity unmeasured" in nogap.basis
    assert nogap.ceiling_gbp == 1000.0  # falls back to capital, declared


def test_drawdown_melts_the_recommendation():
    calm = _estimate()
    stressed = _estimate(current_drawdown=0.15)  # half the ruled limit
    assert stressed.sizing_fraction < calm.sizing_fraction
