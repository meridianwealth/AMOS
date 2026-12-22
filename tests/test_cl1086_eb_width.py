"""F277 / CL-1086, R-CL1086-2 (K6, RULED addendum 1654; numbers PROVISIONAL on
research/R-CL1086-2-eb-width-build.md): condition (d) stops on the predictable plug-in
empirical-Bernstein width (Waudby-Smith & Ramdas 2024, Theorem 2, c = 1/2) over the venue's
declared range, and refuses a pool holding a value outside it.

Plants (RED before the build) and their healthy twins (same path, GREEN before and after)."""
from __future__ import annotations

import ast
import importlib.util
import math
from pathlib import Path

import numpy as np
import pytest

from adaptive_apex.testing.promotion_judge import shortfall_ci_gate, t2_promotion_gate

REPO = Path(__file__).resolve().parents[1]
LIVE_POOL = [136.161, 151.887, 31.405, 36.763, 50.075, 104.677, 35.747, 23.333, 92.367, 26.066,
             33.881, 22.08, 23.003, 30.361, 28.807, 36.865, 76.068, 26.036, 27.311, 29.301, 40.922,
             26.285, 46.743, 27.206, 24.242, 176.063, 20.171, 33.219, 39.797, 38.225, 25.333,
             30.345, 20.344]
RANGE_IBKR = 303.6789


def _gate_module():
    spec = importlib.util.spec_from_file_location(
        "_mc_r_cl1086_2", REPO / "scripts" / "mc_r_cl1086_2_eb_width.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- (d) on a range

def test_plant_zero_variance_sample_is_not_met_on_a_declared_range():
    """BTC's failure shape: 30 fills at one value report s = 0. The plug-in width is 0 and (d)
    is met at any limit; on the declared range the EB width is about 33 bps and (d) is not."""
    r = shortfall_ci_gate([80.0] * 30, cost_dial_bps=2.0, shortfall_range_bps=(0.0, 135.0))
    assert r.met is False
    assert "PrPl-EB" in r.reason and "R-CL1086-2" in r.reason


def test_twin_zero_variance_sample_without_a_range_is_unchanged():
    r = shortfall_ci_gate([80.0] * 30, cost_dial_bps=2.0)
    assert r.met is True and r.regime == "floor"


def test_plant_a_value_outside_the_declared_range_refuses_d_and_names_it():
    xs = [80.0] * 40 + [140.0]
    r = shortfall_ci_gate(xs, cost_dial_bps=1000.0, shortfall_range_bps=(0.0, 135.0))
    assert r.met is False
    assert "140" in r.reason and "outside the declared range" in r.reason


def test_plant_the_same_pool_inside_the_range_is_met_at_a_wide_limit():
    xs = [80.0] * 40 + [130.0]
    r = shortfall_ci_gate(xs, cost_dial_bps=1000.0, shortfall_range_bps=(0.0, 135.0))
    assert r.met is True


def test_plant_the_shipped_width_is_the_gate_reference_on_the_live_pool():
    from adaptive_apex.testing.eb_width import prpl_eb
    ref_c, ref_w = _gate_module().prpl_eb(np.asarray(LIVE_POOL)[None, :] / RANGE_IBKR)
    centre, width = prpl_eb(LIVE_POOL, 0.0, RANGE_IBKR)
    assert math.isclose(width, RANGE_IBKR * float(ref_w[0, -1]), rel_tol=1e-12)
    assert math.isclose(centre, RANGE_IBKR * float(ref_c[0, -1]), rel_tol=1e-12)
    assert round(width, 4) == 70.5546


def test_plant_regime_reads_the_eb_width_that_stops():
    # live pool's median (d) limit 17.881 = ~~0.25 x 71.524~~; max 101.226 = ~~0.25 x 404.904~~
    # (F68 / CL-1102, 2026-12-22: R-CL1102-1 RULED D1 (addendum 1845), (d)'s limit is 25% of the PER-FILL dial: limit = 0.125 x dial, so the same two limits are 0.125 x 143.048 and 0.125 x 809.808)
    w = shortfall_ci_gate(LIVE_POOL, cost_dial_bps=143.048, shortfall_range_bps=(0.0, RANGE_IBKR))
    f = shortfall_ci_gate(LIVE_POOL, cost_dial_bps=809.808, shortfall_range_bps=(0.0, RANGE_IBKR))
    assert (w.met, w.regime) == (False, "width")
    assert (f.met, f.regime) == (True, "floor")
    assert w.stop_basis.startswith("PrPl-EB") and f.stop_basis.startswith("PrPl-EB")


def test_twin_live_pool_without_a_range_keeps_the_plug_in_verdicts():
    w = shortfall_ci_gate(LIVE_POOL, cost_dial_bps=71.524)
    f = shortfall_ci_gate(LIVE_POOL, cost_dial_bps=404.904)
    assert (w.met, w.regime) == (False, "width")
    assert (f.met, f.regime) == (True, "floor")


def test_plant_the_t2_gate_passes_the_range_to_d():
    kw = dict(parity_streak_unbroken=True, paper_trade_count=30, expected_trade_range=(1, 10 ** 6),
              paper_shortfall_mean_bps=80.0, cost_dial_bps=2.0, pooled_shortfalls_bps=[80.0] * 30)
    assert t2_promotion_gate(**kw).conditions["d_ci_gate"] is True
    on = t2_promotion_gate(**kw, shortfall_range_bps=(0.0, 135.0))
    assert on.conditions["d_ci_gate"] is False


# ---------------------------------------------------------------- the declared range

def test_plant_the_venue_range_is_the_largest_contain_limit_on_the_venue():
    from adaptive_apex.testing.containment import COST_MARGIN
    from adaptive_apex.testing.eb_width import declared_ranges
    got = declared_ranges({"a": 100.0, "b": 404.905, "c": 180.0, "d": None},
                          {"a": "ibkr", "b": "ibkr", "c": "kraken", "d": "ibkr"})
    assert got == {"ibkr": (0.0, (1 + COST_MARGIN) * 404.905 / 2),
                   "kraken": (0.0, (1 + COST_MARGIN) * 180.0 / 2)}


def test_plant_the_t2_station_passes_the_venue_range_to_the_gate():
    tree = ast.parse((REPO / "scripts" / "t2_live_run.py").read_text(encoding="utf-8"))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "id", None) == "t2_promotion_gate"]
    assert calls, "t2_live_run no longer calls t2_promotion_gate"
    assert all(any(k.arg == "shortfall_range_bps" for k in c.keywords) for c in calls)


def test_plant_a_non_positive_range_is_misuse():
    from adaptive_apex.testing.promotion_judge import JudgeMisuse
    with pytest.raises(JudgeMisuse):
        shortfall_ci_gate([1.0] * 30, cost_dial_bps=10.0, shortfall_range_bps=(5.0, 5.0))
