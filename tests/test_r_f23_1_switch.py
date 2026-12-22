"""R-F23-1 RULED (Hussain, 2026-12-04, relayed by amos-assistant: "switch condition
accepted (d)"): `promotion_judge` condition (d), T-R3's CI gate, STOPS on the
anytime-valid half-width `containment.uniform_half_width` (Z3), the same interval
as condition (c), no longer on `STOP_Z` = 2.576 (Z2). The 95% interval is still
what is reported. Evidence: research/R-F268-live-order-path-four-steps.md §6.2
(Z2 covers the mean at only 0.78-0.94 on skewed shortfalls).

The plant is RED on HEAD c8717f35, which stops on STOP_Z; the twin is green on both.
"""
from __future__ import annotations

import math
import random

from adaptive_apex.testing.containment import uniform_half_width
from adaptive_apex.testing.promotion_judge import STOP_Z, shortfall_ci_gate

N, LIMIT = 100, 2.0
DIAL = 4 * LIMIT                                  # T-R3: limit is 25% of the dial


def _alternating(sd: float, n: int = N) -> list:
    return [sd if i % 2 else -sd for i in range(n)]


def _sample_sd(xs) -> float:
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def test_plant_the_gate_no_longer_stops_on_stop_z():
    """Between the two widths: Z2 would stop here, Z3 must not."""
    u = uniform_half_width(1.0, N) * math.sqrt(N)
    assert u > STOP_Z                             # the sequence width is wider at n=100
    sd = LIMIT * math.sqrt(N) / ((STOP_Z + u) / 2)
    xs = _alternating(sd)
    s = _sample_sd(xs)
    assert STOP_Z * s / math.sqrt(N) <= LIMIT < uniform_half_width(s * s, N)
    r = shortfall_ci_gate(xs, cost_dial_bps=DIAL)
    assert not r.met
    # ~~assert "anytime-valid" in r.reason~~ (F277 / CL-1086, R-CL1086-1, 2026-12-07: the reason
    # no longer calls the plug-in width "anytime-valid" (Howard et al. 2021 p. 18); what this
    # plant protects is that (d) stops on containment's width, which the reason names)
    assert "containment.uniform_half_width" in r.reason and r.regime == "width"


def test_the_stopping_half_width_is_containments_uniform_half_width():
    rng = random.Random(20261204)
    for n in (30, 47, 100, 333):
        xs = [rng.gauss(0.5, 3.0) for _ in range(n)]
        s2 = _sample_sd(xs) ** 2
        expect = uniform_half_width(s2, n)
        # ~~4 x~~ the bound (F68 / CL-1102, 2026-12-22: R-CL1102-1 RULED D1 (addendum 1845), (d)'s limit is 25% of the PER-FILL dial: limit = 0.125 x dial, so the dial is 8 x the bound)
        r = shortfall_ci_gate(xs, cost_dial_bps=8 * expect * 1.000001)
        assert r.met                              # exactly at the bound
        r2 = shortfall_ci_gate(xs, cost_dial_bps=8 * expect * 0.999999)
        assert not r2.met


def test_twin_a_tight_sample_still_meets_and_reports_at_95():
    xs = _alternating(0.5)
    r = shortfall_ci_gate(xs, cost_dial_bps=DIAL)
    assert r.met
    assert math.isclose(r.half_width, 1.96 * _sample_sd(xs) / math.sqrt(N))


def test_the_thirty_floor_is_unchanged():
    r = shortfall_ci_gate(_alternating(0.1, 29), cost_dial_bps=DIAL)
    assert not r.met and r.n == 29 and "30 floor" in r.reason
