"""F101 / CL-1183 (R-CL1183-1, PROVISIONAL; research/R-CL1183-book-es-budget.md): the T2 budget record claimed
"the book-level ES budget still clamps at allocation" while nothing computed it, recommended the cost floor
above the bounded point, and let the range's top reach 1.5x the framework's own deployed size.

RED plants (each failed on HEAD 0b5f87d4): the clamp sentence without a clamp; a floor above the bounded range
recommended as the range; a book ES budget that does not cap the point; a zero budget that still recommends;
a range top above the framework bound. GREEN twin (same path, healthy): a low floor, a non-binding budget and no
framework bound give a range inside [floor, 1.5 x point], on HEAD and after.
"""
from __future__ import annotations

import pytest

from adaptive_apex.testing import budget_estimator as BE

CAPITAL = 10_000.0
#: a forward series the evidence sizer SIZES (mean 0.0015, t about 6.6 on 120 steps)
RETS = [0.004 if i % 2 else -0.001 for i in range(120)]


def _est(**kw):
    base = dict(strategy_id="S-T", venue="ibkr", declared_side_cost_bps=10.0, median_dollar_volume=1e12,
                capital_gbp=CAPITAL, forward_returns=RETS, current_drawdown=0.0, ruled_dd_limit=0.30,
                floor={"floor_gbp": 100.0, "basis": "test floor"})
    base.update(kw)
    return BE.estimate_budget(**base)


def test_cl1183_plant_no_record_claims_a_clamp_nothing_computed():
    e = _est(framework_notional_gbp=1000.0, kelly_cap=0.213)
    assert e.recommended_gbp is not None
    assert "clamps at allocation" not in e.basis
    assert "NO book-level ES budget was supplied" in e.basis


def test_cl1183_plant_a_floor_above_the_bounded_range_is_not_fundable():
    e = _est(framework_notional_gbp=76.0, kelly_cap=0.213,
             floor={"floor_gbp": 714.0, "basis": "the live S-BG-0238 floor"})
    assert e.recommended_gbp is None
    assert "NOT FUNDABLE AT FRAMEWORK SIZE" in e.basis
    assert e.floor_gbp == 714.0 and e.point_gbp == 76.0


def test_cl1183_plant_the_book_es_budget_caps_the_point():
    e = _est(framework_notional_gbp=1000.0, kelly_cap=0.213, book_es_fraction=0.03,
             book_es_basis="test book")
    assert e.point_gbp == pytest.approx(300.0)
    lo, hi = e.recommended_gbp
    assert lo >= 100.0 and hi <= 450.0 + 1e-6
    assert "caps the point" in e.basis


def test_cl1183_plant_a_zero_book_budget_recommends_nothing_and_says_unmeasured():
    e = _est(framework_notional_gbp=1000.0, kelly_cap=0.213, book_es_fraction=0.0,
             book_es_basis="paper book 90 days, below the resampler's 100")
    assert e.recommended_gbp is None
    assert "UNMEASURED" in e.basis and "clamps at allocation" not in e.basis


def test_cl1183_plant_the_range_top_never_exceeds_the_framework_bound():
    e = _est(framework_notional_gbp=1000.0, kelly_cap=0.213)
    lo, hi = e.recommended_gbp
    assert hi <= 1000.0 + 1e-6


def test_cl1183_twin_a_low_floor_and_no_bound_give_a_range_inside_floor_and_point():
    e = _est(kelly_cap=0.01)
    assert e.recommended_gbp is not None
    lo, hi = e.recommended_gbp
    point = e.sizing_fraction * CAPITAL
    assert lo >= 100.0 - 1e-6
    assert hi <= 1.5 * point + 1.0          # sizing_fraction is rounded to 4 places in the record
