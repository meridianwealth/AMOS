"""The bound that travels with a result, and the fixed cross-check that proves
the inversion.

**WHY A FIXED CROSS-CHECK AND NOT A SELF-CONSISTENT ONE.** An inverse checked
only against its own forward function passes for any pair of mutually
consistent errors. So the forward function is checked against M00's OWN
RECORDED TABLE — four figures written down before this module existed — and the
inverse is checked against the ruled two-sided values. Neither is a number this
file chose.
"""
from __future__ import annotations

import math

import pytest

from adaptive_apex.research.detectability import (
    EFFECTIVE_BREADTH_TODAY,
    T_CRIT_ONE_SIDED_95,
    T_CRIT_TWO_SIDED_95,
    TWO_SIDED_BONFERRONI,
    Detectability,
    detectability,
    minimum_detectable_sharpe,
    two_sided_bonferroni_t,
    years_to_evidence,
)

#: `05-build/milestone-notes/M00-notes.md:69-89`, verbatim: years for the lower
#: 95% bound on Sharpe to clear zero, at effective breadth 1.00.
M00_YEARS_TO_CLEAR_ZERO = {0.20: 67.7, 0.30: 30.1, 0.50: 10.8, 0.80: 4.2}


@pytest.mark.parametrize("sharpe,want", sorted(M00_YEARS_TO_CLEAR_ZERO.items()))
def test_the_forward_function_reproduces_m00s_recorded_table(sharpe, want):
    """**THE FIXED CROSS-CHECK.** Four independent figures recorded in M00
    before this module existed. If the port drifted from
    `meridian-reference/stage0/universe_measurement.py:73-79`, these move."""
    got = years_to_evidence(sharpe, EFFECTIVE_BREADTH_TODAY,
                            T_CRIT_ONE_SIDED_95)
    assert round(got, 1) == want, f"S={sharpe}: {got:.3f} vs M00's {want}"


def test_the_inverse_reproduces_the_ruled_two_sided_figures():
    """The convention ruled on 2026-08-19, checked against its own figures.

    0.661 on 8.79 years at k=1, and ~0.87 at k_eff=5. Both come from the
    ruling, not from this file.
    """
    assert round(minimum_detectable_sharpe(
        8.79, EFFECTIVE_BREADTH_TODAY, T_CRIT_TWO_SIDED_95), 3) == 0.661

    t_at_5 = two_sided_bonferroni_t(5)
    got = minimum_detectable_sharpe(8.79, EFFECTIVE_BREADTH_TODAY, t_at_5)
    assert round(got, 2) == 0.87, got


def test_the_inverse_actually_inverts():
    """Round trip, over a range rather than at one point — a single point can
    be satisfied by a constant."""
    for sharpe in (0.15, 0.25, 0.4, 0.7, 1.1):
        span = years_to_evidence(sharpe, EFFECTIVE_BREADTH_TODAY,
                                 T_CRIT_ONE_SIDED_95)
        back = minimum_detectable_sharpe(span, EFFECTIVE_BREADTH_TODAY,
                                         T_CRIT_ONE_SIDED_95)
        assert math.isclose(back, sharpe, rel_tol=1e-9), (sharpe, back)


def test_m00s_stated_breakeven_of_0_557_does_not_correspond_to_8_79_years():
    """**A PREMISE CORRECTION, PINNED SO IT IS NOT RE-MADE.**

    The act commissioning this module required the inversion to reproduce
    "M00's own breakeven of Sharpe 0.557 at t_crit=1.645 on 8.79 years", and
    said the act stops if it does not. **It does not, and the inversion is
    nonetheless correct** — every other figure reproduces exactly.

    M00's own words are *"Solving `8.8 = (1.645 / Sharpe)^2` gives the
    breakeven at Sharpe ≈ 0.557."* Solving that equation gives **0.5545**.
    0.557 corresponds to a span of **8.722** years, not 8.8 and not 8.79. The
    discrepancy is M00's rounding of its own arithmetic, not an error in the
    port, and this test records which figure is which so the next reader does
    not "fix" a correct inversion to match a rounded one.
    """
    assert round(minimum_detectable_sharpe(
        8.79, EFFECTIVE_BREADTH_TODAY, T_CRIT_ONE_SIDED_95), 4) == 0.5548
    assert round(minimum_detectable_sharpe(
        8.8, EFFECTIVE_BREADTH_TODAY, T_CRIT_ONE_SIDED_95), 4) == 0.5545
    # And the span 0.557 actually implies:
    assert round((T_CRIT_ONE_SIDED_95 / 0.557) ** 2, 3) == 8.722


def test_the_block_names_its_convention():
    """A number without its convention is the ambiguity the ruling closes."""
    block = detectability(200)
    assert block.convention == TWO_SIDED_BONFERRONI
    rendered = "\n".join(block.lines())
    assert "Bonferroni" in rendered and "FIX4" in rendered
    assert "nominal, not deflated" in rendered
    assert "not a verdict" in rendered


def test_too_few_events_report_a_bound_above_any_plausible_edge():
    """**A thin run says so, in the units a reader can act on.**

    At 4 closed trades the minimum detectable Sharpe is far above anything a
    real strategy claims, which is the honest statement that the run could not
    have found its own edge.
    """
    thin = detectability(4)
    assert thin.s_min_single > 0.9, thin.s_min_single


def test_the_block_would_change_if_the_trade_count_changed():
    """**THE CONTROL.** The two assertions above hold on one shape each, so
    either could pass against a block that ignored its input entirely — the
    failure this estate has now found four times, where a check is green
    because nothing varies.

    So the count is VARIED and the bound is required to move monotonically
    with it, which a constant cannot do.
    """
    bounds = [detectability(n).s_min_single for n in (4, 25, 100, 400, 1600)]
    assert all(a > b for a, b in zip(bounds, bounds[1:])), bounds

    # And the relationship is the ruled one: quadrupling the events halves the
    # detectable Sharpe. A block returning a constant, or scaling any other
    # way, fails here.
    assert math.isclose(bounds[0] / bounds[2], 5.0, rel_tol=1e-9)

    # k also moves it, and in the stricter direction.
    assert detectability(200, hypotheses=45).s_min_at_k > \
        detectability(200, hypotheses=1).s_min_at_k


def test_a_run_with_no_events_reports_an_infinite_bound_rather_than_raising():
    """A strategy that never traded is a real outcome. The honest bound on it
    is that no edge of any size could have been detected."""
    empty = detectability(0)
    assert empty.events == 0
    assert empty.s_min_single == float("inf")
    assert "inf" in "\n".join(empty.lines())


def test_the_hypothesis_count_is_nominal_and_refuses_a_count_below_one():
    """Ruled: hypotheses NOMINAL — S023's 45-point sweep counts 45, not 1."""
    assert detectability(200, hypotheses=45).hypotheses == 45
    with pytest.raises(ValueError, match="not a count"):
        two_sided_bonferroni_t(0)


def test_the_three_result_objects_carry_the_block():
    """Wired, not merely available. Each of the three names its own unit,
    because the observation count differs by result shape."""
    from adaptive_apex.strategy_testing.equity_curve_tester import (
        EquityCurveResult)
    from adaptive_apex.strategy_testing.kill_criteria import (
        detectability_block)
    from adaptive_apex.strategy_testing.t1_strategy_tester import (
        StrategyTesterReport)

    report = StrategyTesterReport(trades=[], open_position=None, mode="gated")
    block = report.summary()["detectability"]
    assert block["span_units"] == "closed trades"
    assert block["convention"] == TWO_SIDED_BONFERRONI

    assert hasattr(EquityCurveResult, "detectability")
    assert callable(detectability_block)


def test_effective_breadth_is_one_today_and_the_block_says_so():
    """Recorded, not fixed: breadth is forced to 1.00 by n=1, so `s_min` is
    computed against a breadth the estate cannot currently improve. The
    rendered block states that rather than leaving a reader to infer it."""
    assert EFFECTIVE_BREADTH_TODAY == 1.00
    rendered = "\n".join(detectability(200).lines())
    assert "forced by n=1" in rendered


def test_the_rendered_block_is_ascii():
    """`EquityCurveResult.format_report` is asserted ASCII-clean elsewhere and
    these lines render into it."""
    for n in (0, 4, 200):
        "\n".join(detectability(n).lines()).encode("ascii")


def test_the_block_is_frozen_so_a_reader_cannot_edit_a_bound():
    assert isinstance(detectability(10), Detectability)
    with pytest.raises(Exception):
        detectability(10).s_min_single = 0.0    # type: ignore[misc]
