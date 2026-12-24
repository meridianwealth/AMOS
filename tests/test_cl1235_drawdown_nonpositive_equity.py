"""F290 / CL-1235: `forward_intake.max_drawdown` must read a path that reaches
zero or below as the loss it is, never drop those points as missing.

Plants (RED on the shipped reader, which kept only `e > 0`): a path to zero,
a total loss, a path through negative equity, and the consumer it feeds — the
forward-feedback envelope test — on a wiped-out path. Twins (GREEN before and
after): a positive path reads unchanged, non-numeric points are still dropped
as missing, and too few numeric points still read None.

Research note: research/R-CL1235-drawdown-nonpositive-equity.md.
"""
from __future__ import annotations

import math

import pytest

from adaptive_apex.research.forward_feedback import (
    F28Profile, ROUTE_DECAY, Telemetry, attribute)
from adaptive_apex.testing.forward_intake import max_drawdown


# ---- plants: RED on the shipped reader ----------------------------------

def test_plant_a_path_to_zero_reads_a_full_drawdown():
    # shipped: 0.0 (the zero dropped, [100, 100] read)
    assert max_drawdown([100.0, 0.0, 100.0]) == pytest.approx(1.0)


def test_plant_a_total_loss_reads_a_full_drawdown():
    # shipped: 0.5 (the two zeros dropped, [100, 50] read)
    assert max_drawdown([100.0, 50.0, 0.0, 0.0]) == pytest.approx(1.0)


def test_plant_negative_equity_reads_beyond_a_total_loss():
    # shipped: 0.0. A loss beyond the capital is read as what it is (1.05),
    # never capped, so it cannot be mistaken for a smaller loss.
    assert max_drawdown([100.0, -5.0, 100.0]) == pytest.approx(1.05)


def test_plant_a_wiped_out_path_breaches_the_envelope():
    """The consumer the row names: `forward_feedback.attribute` reads the
    observed drawdown against the p95 envelope. A wiped-out path must breach
    any envelope below a total loss. Shipped: 0.1, inside a 0.30 envelope."""
    dd = max_drawdown([100.0, 90.0, 0.0])
    tel = Telemetry(strategy_id="plant", observed_drawdown=dd)
    out = attribute(tel, F28Profile(bad_luck_dial_drawdown=0.30))
    assert out.route == ROUTE_DECAY


# ---- twins: GREEN before and after ---------------------------------------

def test_twin_a_positive_path_reads_unchanged():
    assert max_drawdown([100.0, 80.0, 120.0, 60.0]) == pytest.approx(0.5)
    assert max_drawdown([100.0, 110.0, 120.0]) == 0.0


def test_twin_non_numeric_points_are_still_missing_not_zero():
    # None, a bool and NaN are missing values, not a loss: dropped as before.
    assert max_drawdown([100.0, None, True, float("nan"), 80.0]) == \
        pytest.approx(0.2)


def test_twin_too_few_numeric_points_reads_none():
    assert max_drawdown([100.0]) is None
    assert max_drawdown([None, 100.0]) is None
    assert max_drawdown([]) is None


def test_twin_a_healthy_path_does_not_breach():
    dd = max_drawdown([100.0, 95.0, 105.0])
    tel = Telemetry(strategy_id="twin", observed_drawdown=dd)
    out = attribute(tel, F28Profile(bad_luck_dial_drawdown=0.30))
    assert out.route != ROUTE_DECAY


# ---- the edges the fix had to decide (GREEN after; stated, not planted) ---

def test_points_before_the_first_positive_peak_have_no_base():
    """A drawdown is a fraction of a positive peak. Points before the first
    positive equity have no base to be a fraction of, so the reading starts
    at the first positive point; every point after it is read, whatever its
    sign."""
    assert max_drawdown([0.0, 100.0, 50.0]) == pytest.approx(0.5)


def test_a_path_with_no_positive_equity_reads_none():
    """No positive peak, no fraction: None (unmeasured), never 0.0, which
    would read a path that never had capital as one at its peak."""
    assert max_drawdown([0.0, 0.0]) is None
    assert max_drawdown([-5.0, -10.0]) is None


def test_infinite_points_are_missing():
    assert max_drawdown([100.0, math.inf, 50.0]) == pytest.approx(0.5)
