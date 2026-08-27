"""The plateau door and the F28 dial, and the collinearity trap they must not fall into.

The collinearity tests lead because that is the documented way this check
fails while appearing to work: flatness across two parameters that are really
one axis reads as robustness and proves nothing.
"""

from __future__ import annotations

import pytest

from adaptive_apex.research.parameter_plateau import (
    ParameterPlateauMisuse, discover_axes, evaluate)


def _rect(a_values, b_values):
    return [{"a": a, "b": b} for a in a_values for b in b_values]


# --------------------------------------------------------- the collinearity trap

def test_perfectly_collinear_parameters_collapse_into_one_axis():
    """**THE DOCUMENTED FAILURE MODE.** A band whose ends move together is one
    axis; counting it as two reports a plateau across a dimension the grid
    never explored."""
    grid = [{"n": n, "lower": lo, "upper": up}
            for n in (7, 14, 21)
            for lo, up in ((20, 80), (30, 70), (35, 65))]
    axes = discover_axes(grid)
    assert len(axes) == 2, f"expected n and the band, got {axes}"
    assert any(set(a) == {"lower", "upper"} for a in axes), (
        "lower and upper move together in every registered point and must be "
        "one axis; treating them as two is collinearity in a robustness "
        "costume")


def test_anti_collinear_parameters_are_also_one_axis():
    """`lower` RISES while `upper` FALLS — reflections, not copies — and the
    band is still one motion. A signature matching only identical patterns
    would have missed the estate's own real grid."""
    grid = [{"lo": lo, "hi": hi} for lo, hi in ((20, 80), (30, 70), (35, 65))]
    axes = discover_axes(grid)
    assert len(axes) == 1
    assert set(axes[0]) == {"lo", "hi"}


def test_the_estates_own_rsi_grid_has_fewer_axes_than_parameters():
    """Measured, not hypothetical: the real grid carries the trap."""
    import sys
    sys.path.insert(0, ".")
    import scripts.run_specifications as rs

    grid, candidate = rs.GRIDS["rsi_reversion"]
    verdict = evaluate(grid, candidate, [(p, 1.0) for p in grid])
    assert verdict.parameter_count == 3
    assert verdict.axis_count == 2, (
        "rsi_reversion registers three parameters over two axes; reporting "
        "three would overstate what the grid explores")
    assert verdict.collapsed_axes, "the collapsed axis must be reportable"


def test_a_constant_parameter_is_not_an_axis():
    """`ratio`'s legs never vary. Reporting it as an untestable axis would
    bury the two that are real."""
    grid = [{"look": L, "entry": e, "legs": ("GLD", "SLV")}
            for L in (126, 252, 504) for e in (1.5, 2.0, 2.5)]
    axes = discover_axes(grid)
    assert not any("legs" in a for a in axes)
    assert len(axes) == 2


# ------------------------------------------------------------------- the door

def test_the_door_fails_when_a_neighbour_turns_negative():
    grid = _rect((1, 2, 3), (10, 20))
    candidate = {"a": 2, "b": 10}
    scores = [(p, -0.5 if (p["a"], p["b"]) == (3, 10) else 1.0) for p in grid]

    verdict = evaluate(grid, candidate, scores)
    assert verdict.passed is False
    assert "a" in verdict.reason


def test_the_door_passes_on_a_genuine_plateau():
    grid = _rect((1, 2, 3), (10, 20))
    candidate = {"a": 2, "b": 10}
    verdict = evaluate(grid, candidate, [(p, 1.0) for p in grid])
    assert verdict.passed is True
    assert verdict.reason == ""


def test_a_negative_score_two_steps_away_does_not_fail_the_door():
    """R-CL-15's door is ONE step. Two steps is the dial's business, and
    conflating them would make the door stricter than the ruling."""
    grid = _rect((1, 2, 3, 4), (10,))
    candidate = {"a": 2, "b": 10}
    scores = [(p, -1.0 if p["a"] == 4 else 1.0) for p in grid]
    verdict = evaluate(grid, candidate, scores)
    assert verdict.passed is True
    (axis_a,) = [x for x in verdict.axes if x.parameters == ("a",)]
    # R-CL-12's wording is steps BEFORE sign flip: one safe step (a=3), then
    # a=4 flips. This test first asserted 2 — the index of the flipping step —
    # while its sibling below asserted the safe-step count, and the two
    # conventions cannot coexist. The ruling's wording decides it.
    assert axis_a.steps_up == 1, "steps BEFORE the flip: a=3 is safe, a=4 flips"


# -------------------------------------------------------------- the F28 dial

def test_the_dial_reports_steps_in_both_directions():
    grid = _rect((1, 2, 3, 4, 5), (10,))
    candidate = {"a": 3, "b": 10}
    scores = [(p, -1.0 if p["a"] in (1, 5) else 1.0) for p in grid]
    verdict = evaluate(grid, candidate, scores)
    (axis_a,) = [x for x in verdict.axes if x.parameters == ("a",)]
    assert axis_a.steps_down == 1
    assert axis_a.steps_up == 1
    assert verdict.dial[("a",)] == (1, 1)


def test_no_neighbour_is_reported_as_none_not_as_robust():
    """**A candidate at the edge is UNTESTED in that direction, not proven.**
    Reporting the two the same way would let an unexplored axis read as a
    passed one."""
    grid = _rect((1, 2, 3), (10,))
    candidate = {"a": 1, "b": 10}          # low end of `a`
    verdict = evaluate(grid, candidate, [(p, 1.0) for p in grid])
    (axis_a,) = [x for x in verdict.axes if x.parameters == ("a",)]
    assert axis_a.steps_down is None, "no point to step onto is None, not 0"
    assert axis_a.steps_up == 2
    assert verdict.passed is True


def test_an_irregular_grid_does_not_invent_the_missing_point():
    """breakout omits (N=20, M=40) under M<=N. The plateau test must not
    evaluate it: that would be a trial nobody registered."""
    grid = [{"N": n, "M": m} for n in (20, 40, 55) for m in (10, 20, 40)
            if m <= n]
    candidate = {"N": 20, "M": 10}
    verdict = evaluate(grid, candidate, [(p, 1.0) for p in grid])
    (axis_m,) = [x for x in verdict.axes if x.parameters == ("M",)]
    # From N=20 only M=10 and M=20 exist, so one step up and then the line ends.
    assert axis_m.steps_up == 1
    assert verdict.passed is True


def test_an_unscored_grid_point_is_reported_not_assumed():
    grid = _rect((1, 2, 3), (10,))
    candidate = {"a": 2, "b": 10}
    scores = [(p, 1.0) for p in grid if p["a"] != 3]
    verdict = evaluate(grid, candidate, scores)
    (axis_a,) = [x for x in verdict.axes if x.parameters == ("a",)]
    assert axis_a.unscored, "a point the caller never scored must be visible"
    assert axis_a.steps_up is None, (
        "an unscored neighbour is not a passed one; with nothing to step onto "
        "the direction is untested")


# ------------------------------------------------------------------ refusals

def test_a_candidate_outside_the_grid_is_refused():
    grid = _rect((1, 2), (10,))
    with pytest.raises(ParameterPlateauMisuse, match="not a point in the registered"):
        evaluate(grid, {"a": 99, "b": 10}, [(p, 1.0) for p in grid])


def test_a_candidate_without_a_score_is_refused():
    grid = _rect((1, 2), (10,))
    with pytest.raises(ParameterPlateauMisuse, match="no score"):
        evaluate(grid, {"a": 1, "b": 10},
                 [(p, 1.0) for p in grid if p["a"] != 1])


def test_an_empty_grid_is_refused():
    with pytest.raises(ParameterPlateauMisuse, match="no plateau"):
        evaluate([], {"a": 1}, {})
    with pytest.raises(ParameterPlateauMisuse, match="no axes"):
        discover_axes([])


def test_it_is_deterministic():
    grid = _rect((1, 2, 3), (10, 20))
    candidate = {"a": 2, "b": 10}
    scores = [(p, 1.0) for p in grid]
    assert evaluate(grid, candidate, scores) == evaluate(grid, candidate, scores)
