"""F277 / CL-1086 (R-CL1086-1, K7): condition (d) records WHICH regime decided it, and its record
no longer calls the plug-in width a coverage guarantee.

research/R-CL1086-d-gate-calibration.md: on every measured instrument (d) stops at the 30 floor,
where the stopping width is idle (step 1, M5; gate 8ab4ff01, C1 at the measured ratios), and
the shipped width is Howard et al.'s "Naive SN", which "does not guarantee coverage" on
asymmetric, heavy-tailed data (step 2, S3 p. 18; C3: 0.559-0.562 at the floor on BTC's shape).
The stop is unchanged (Z3, addendum 1629).
"""
import math

import pytest

from adaptive_apex.testing import promotion_judge as pj
from adaptive_apex.testing.containment import FLOOR_N, uniform_half_width


def _sample(n, sd):
    # deterministic, mean 10, sample sd exactly `sd` (alternating +/- a)
    a = sd * math.sqrt((n - 1) / n)
    return [10.0 + (a if i % 2 else -a) for i in range(n)]


def test_plant_a_dispersion_the_floor_cannot_absorb_reads_width():
    """RED plant: a sample whose width at the floor is outside the limit, but inside it at
    its own n, is decided by the WIDTH; the record must say so."""
    # ~~dial 8.0~~ (F68 / CL-1102, 2026-12-22: R-CL1102-1 RULED D1 (addendum 1845), (d)'s limit is 25% of the PER-FILL dial, 0.125 x the dial): 16.0 keeps the limit at 2.0.
    dial, n = 16.0, 400                      # limit 2.0
    sd = 2.0 / uniform_half_width(1.0, 200)  # inside at 200 and 400, outside at 30
    r = pj.shortfall_ci_gate(_sample(n, sd), cost_dial_bps=dial)
    assert r.met
    assert r.regime == "width"
    assert "regime width" in r.reason


def test_twin_a_sample_the_floor_decides_reads_floor():
    """GREEN twin, same path: a dispersion whose width is inside the limit already at the
    floor is decided by the floor, and the record says so."""
    r = pj.shortfall_ci_gate(_sample(60, 0.1), cost_dial_bps=8.0)
    assert r.met and r.regime == "floor" and "regime floor" in r.reason


def test_zero_dispersion_reads_floor_and_says_so():
    r = pj.shortfall_ci_gate([5.51] * FLOOR_N, cost_dial_bps=8.0)
    assert r.met and r.regime == "floor"


def test_below_the_floor_has_no_regime():
    r = pj.shortfall_ci_gate([1.0] * 12, cost_dial_bps=8.0)
    assert not r.met and r.regime is None


def test_the_verdict_is_unchanged_by_the_reading():
    """K7 decides nothing: met is exactly the Z3 stop of 103a0de8."""
    for n, sd in ((30, 0.1), (30, 5.0), (90, 1.2), (400, 3.0)):
        xs = _sample(n, sd)
        m = sum(xs) / n
        var = sum((x - m) ** 2 for x in xs) / (n - 1)
        r = pj.shortfall_ci_gate(xs, cost_dial_bps=8.0)
        assert r.met == (uniform_half_width(var, n) <= 2.0)


def test_the_record_no_longer_calls_the_width_a_coverage_guarantee():
    r = pj.shortfall_ci_gate(_sample(60, 0.1), cost_dial_bps=8.0)
    assert "stopping half-width" in r.reason
    assert "sample variance plugged in" in r.reason
    assert "not a coverage guarantee on skewed fills" in r.reason
    assert "anytime-valid (containment" not in r.reason


def test_positional_constructors_still_work():
    """forward_judge, the health check and tests build PrecisionResult positionally."""
    p = pj.PrecisionResult(True, 30, 1.0, 2.0, "met")
    assert p.regime is None
