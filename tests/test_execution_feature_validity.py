"""Regression tests for the execution-input data-validity guard
(vault open item #39, closed 2026-08-05).

The defect these lock against: `spread_bps=-5.0` produced eqs=111, clipped
to a perfect 100.0 — malformed input scored BETTER than good input. NaN
passed through silently. Both are now refused rather than clamped, matching
CostRegistry's "no default, no nearest match, no silent zero" convention."""

import math

import pytest

from adaptive_apex.features.execution import (
    ExecutionFeatureBuilder,
    ExecutionFeatureInvalid,
)


def _event(**overrides) -> dict:
    event = {"spread_bps": 5.0}
    event.update(overrides)
    return event


def test_valid_spread_still_builds_normally():
    features = ExecutionFeatureBuilder().build(_event(spread_bps=5.0))
    assert features.spread_bps == 5.0
    assert features.eqs == pytest.approx(89.0)


def test_zero_spread_is_allowed_not_treated_as_missing():
    """Zero is a legitimate (if idealised) spread — e.g. fixtures and the
    equity-curve tester's stub. It must not be conflated with malformed."""
    features = ExecutionFeatureBuilder().build(_event(spread_bps=0.0))
    assert features.spread_bps == 0.0
    assert features.eqs == 100.0


def test_negative_spread_is_refused_not_scored_as_perfect():
    """The exact defect open item #39 recorded: -5.0 -> eqs 111 -> clipped
    to 100.0 -> passed cleanly."""
    with pytest.raises(ExecutionFeatureInvalid, match="negative"):
        ExecutionFeatureBuilder().build(_event(spread_bps=-5.0))


def test_nan_spread_is_refused():
    with pytest.raises(ExecutionFeatureInvalid, match="finite"):
        ExecutionFeatureBuilder().build(_event(spread_bps=float("nan")))


def test_infinite_spread_is_refused():
    with pytest.raises(ExecutionFeatureInvalid, match="finite"):
        ExecutionFeatureBuilder().build(_event(spread_bps=float("inf")))


def test_missing_spread_is_refused_with_a_clear_message():
    with pytest.raises(ExecutionFeatureInvalid, match="no 'spread_bps'"):
        ExecutionFeatureBuilder().build({})


def test_none_spread_is_refused():
    with pytest.raises(ExecutionFeatureInvalid, match="None"):
        ExecutionFeatureBuilder().build(_event(spread_bps=None))


def test_non_numeric_spread_is_refused():
    with pytest.raises(ExecutionFeatureInvalid, match="not numeric"):
        ExecutionFeatureBuilder().build(_event(spread_bps="wide"))


def test_negative_slippage_and_fees_are_also_refused():
    """The same reasoning applies to every cost-like input, not just spread."""
    with pytest.raises(ExecutionFeatureInvalid, match="slippage_bps"):
        ExecutionFeatureBuilder().build(_event(slippage_bps=-1.0))
    with pytest.raises(ExecutionFeatureInvalid, match="fees_bps"):
        ExecutionFeatureBuilder().build(_event(fees_bps=-1.0))


def test_guard_refuses_rather_than_clamping_across_the_bad_range():
    """No negative value anywhere should survive as a clamped 'good' score."""
    for bad in (-0.01, -1.0, -100.0, -1e9):
        with pytest.raises(ExecutionFeatureInvalid):
            ExecutionFeatureBuilder().build(_event(spread_bps=bad))
