"""`research/strategy_risk_fit.py` — the per-strategy throttle measurement (shadow).

Pins the ruled ladder's behaviour on a path, the measurement's determinism, and
that it gates nothing (research/R-RISKFIT-per-strategy-throttles.md).
"""
from __future__ import annotations

import math
import random

import pytest

from adaptive_apex.research import strategy_risk_fit as srf


def test_the_ladder_halves_quarters_and_stops_on_the_ruled_fractions():
    # one bar of -11% (log) puts the drawdown just over half a 0.20 limit
    out, stopped, halved = srf.manage([-0.11, 0.0, -0.06, 0.0, -0.20, 0.05],
                                      limit=0.20)
    assert halved
    assert out[0] == -0.11                    # full exposure on the first bar
    assert out[1] == 0.0 * 0.5                # decided from the PREVIOUS close
    assert stopped and out[-1] == 0.0         # zero AT the limit is final


def test_it_never_acts_on_the_bar_it_measures():
    out, _, _ = srf.manage([-0.5], limit=0.10)
    assert out == [-0.5]                      # the switch learns after the bar


def test_the_measurement_is_deterministic_and_gates_nothing():
    rng = random.Random(3)
    dev = [rng.gauss(0.0004, 0.01) for _ in range(600)]
    a = srf.measure(dev, limit=0.3, horizon=120, periods_per_year=252, seed=9, paths=40)
    b = srf.measure(dev, limit=0.3, horizon=120, periods_per_year=252, seed=9, paths=40)
    assert a == b
    assert a.gates is False and srf.GATES is False
    assert a.verdict in ("ADDS", "COSTS", "NEUTRAL")
    assert a.premium_lo <= a.stopping_premium <= a.premium_hi


def test_a_strategy_with_no_stop_out_reads_unmeasured_never_a_pass():
    rec = srf.shadow_record([0.001] * 200, limit=None, horizon=50,
                            periods_per_year=252, seed=1,
                            why_no_limit="R-CL-16 refused")
    assert rec["verdict"] == "UNMEASURED" and rec["gates"] is False
    assert "refused" in rec["reason"]


@pytest.mark.parametrize("limit", [0.0, -0.1, math.inf])
def test_it_refuses_a_limit_the_ladder_cannot_step_against(limit):
    with pytest.raises(srf.RiskFitMisuse):
        srf.measure([0.001] * 200, limit=limit, horizon=50,
                    periods_per_year=252, seed=1)
