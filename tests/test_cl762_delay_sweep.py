"""CL-762 (F196): the delay sweep and the F28 delay dial.

PLANT (RED on bc8708cd): a judged row's F28 block carries a measured delay
dial, and the creation judge hands it one. TWIN (GREEN on both): a row with no
sweep keeps the dial None, with its reason, never a guessed number.
"""

from __future__ import annotations

import ast
import math
import pathlib
import random

import pytest

from adaptive_apex.research import creation_feedback as cf

REPO = pathlib.Path(__file__).resolve().parents[1]


def _world(phi=0.6, A=0.004, H=5, trips=60, sigma=0.0, seed=1):
    """A planted world: decaying drift after each decision, as the gate's."""
    rng = random.Random(seed)
    gap = 2 * H + 15
    n = 20 + trips * gap + 30
    drift, pos = [0.0] * n, [0] * n
    j = 20
    while j + H + 15 < n:
        for h in range(H):
            pos[j + h] = 1
        for t in range(j + 1, min(n, j + 60)):
            drift[t] += A * phi ** (t - j - 1)
        j += gap
    px, series = 100.0, []
    for i in range(n):
        px *= math.exp(drift[i] + (rng.gauss(0, sigma) if sigma else 0.0))
        series.append((f"d{i:06d}", px))
    posmap = {i: pos[i] for i in range(5, n)}
    flips = sum(1 for i in range(1, n) if pos[i] != pos[i - 1])
    return series, posmap, [d for d, _ in series[6:]], flips / len(posmap)


# ── PLANTS ────────────────────────────────────────────────────────────────

def test_plant_f28_block_records_the_measured_delay_curve():
    # Four-step redo (c827779e): curve only. The sweep is MEASURED and its curve
    # is on the record; the dial stays None with a TRUE basis, never "never
    # measured".
    from adaptive_apex.research import delay_sweep as ds
    s, pm, dates, tpb = _world()
    rec = ds.record(s, pm, dates, warmup=5, trips_per_bar=tpb, cost=0.004,
                    interval="1d")
    f28 = cf.f28_block(capture_per_trip_bps=None, g1_doors=(), delay=rec)
    assert f28["delay_sweep"]["state"] == "MEASURED"
    assert len(f28["delay_sweep"]["curve"]) == 11
    assert all(p["se"] is not None for p in f28["delay_sweep"]["curve"])
    assert f28["delay_dial_bars"] is None
    assert "never measured" not in f28["basis"]["delay"]
    assert "MEASURED" in f28["basis"]["delay"] and "no dial" in f28["basis"]["delay"]


def test_plant_the_creation_judge_hands_f28_a_delay_sweep():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.walk(ast.parse(src))
              if isinstance(n, ast.FunctionDef) and n.name == "judge_survivor")
    calls = [c for c in ast.walk(fn) if isinstance(c, ast.Call)
             and getattr(c.func, "attr", None) == "f28_block"]
    assert calls and all(any(k.arg == "delay" for k in c.keywords)
                         for c in calls)
    assert any(getattr(c.func, "attr", None) == "record"
               and getattr(c.func.value, "id", None) == "_dsw"
               for c in ast.walk(fn) if isinstance(c, ast.Call))


# ── TWIN ──────────────────────────────────────────────────────────────────

def test_twin_no_sweep_keeps_the_dial_none_with_its_reason():
    f28 = cf.f28_block(capture_per_trip_bps=None, g1_doors=())
    assert f28["delay_dial_bars"] is None
    assert "never measured" in f28["basis"]["delay"]


# ── the module ────────────────────────────────────────────────────────────

def test_an_unmeasured_sweep_leaves_the_dial_none_and_says_why():
    f28 = cf.f28_block(capture_per_trip_bps=None, g1_doors=(),
                       delay={"state": "UNMEASURED", "dial_bars": None,
                              "reason": "too short"})
    assert f28["delay_dial_bars"] is None
    assert "UNMEASURED" in f28["basis"]["delay"] and "too short" in f28["basis"]["delay"]


def test_k0_is_the_cost_dials_own_statistic_on_the_same_dates():
    from adaptive_apex.research import delay_sweep as ds
    from adaptive_apex.research import fold_refit as fr
    s, pm, dates, tpb = _world(sigma=0.01)
    pts = ds.curve(s, pm, dates, warmup=5, trips_per_bar=tpb, max_delay=10)
    iidx = {d: i for i, (d, _) in enumerate(s)}
    use = [d for d in dates if iidx[d] > 5 + 10]
    assert pts[0]["capture"] == fr.capture_per_trip(
        s, pm, iidx, use, warmup=5, trips_per_bar=tpb)
    assert [p["k"] for p in pts] == list(range(11))


def test_a_delay_shifts_the_holding_by_k_bars():
    from adaptive_apex.research import delay_sweep as ds
    assert ds.shifted({5: 1, 6: 0}, 2) == {7: 1, 8: 0}
    assert ds.shifted({5: 1}, 0) == {5: 1}


def test_noise_free_decay_crosses_where_the_truth_does():
    from adaptive_apex.research import delay_sweep as ds
    s, pm, dates, tpb = _world(phi=0.5, A=0.005)
    pts = ds.curve(s, pm, dates, warmup=5, trips_per_bar=tpb, max_delay=10)
    caps = [p["capture"] for p in pts]
    assert all(a >= b for a, b in zip(caps, caps[1:]))
    k = ds.dial(pts, 0.004, rule=ds.POINT)
    assert not k["censored"] and 0.0 < k["bars"] < 3.0
    lo, hi = int(k["bars"]), int(k["bars"]) + 1
    assert caps[lo] > 0.004 >= caps[hi]


def test_an_edge_that_outlasts_the_sweep_is_a_censored_lower_bound():
    from adaptive_apex.research import delay_sweep as ds
    pts = [{"k": k, "capture": 0.05, "se": 0.001} for k in range(11)]
    d = ds.dial(pts, 0.004, rule=ds.POINT)
    assert d == {"bars": 10.0, "censored": True, "rule": ds.POINT}


def test_a_curve_already_at_cost_reads_zero():
    from adaptive_apex.research import delay_sweep as ds
    pts = [{"k": k, "capture": 0.003, "se": 0.0} for k in range(4)]
    assert ds.dial(pts, 0.004, rule=ds.POINT)["bars"] == 0.0


def test_isotonic_fit_is_non_increasing_and_pools_violators():
    from adaptive_apex.research import delay_sweep as ds
    fit = ds._isotonic_down([5.0, 3.0, 4.0, 1.0], [1, 1, 1, 1])
    assert fit == [5.0, 3.5, 3.5, 1.0]


def test_the_rule_in_force_is_curve_only_and_a_named_reading_still_computes():
    from adaptive_apex.research import delay_sweep as ds
    assert ds.DIAL_RULE == ds.CURVE_ONLY
    pts = [{"k": 0, "capture": 0.010, "se": 0.002},
           {"k": 1, "capture": 0.006, "se": 0.002},
           {"k": 2, "capture": 0.003, "se": 0.002}]
    with pytest.raises(ds.DelaySweepUnmeasurable):
        ds.dial(pts, 0.004)
    lb = ds.dial(pts, 0.004, rule=ds.LOWER_BAND)["bars"]
    assert lb <= ds.dial(pts, 0.004, rule=ds.POINT)["bars"]


def test_record_never_raises_and_gates_nothing():
    from adaptive_apex.research import delay_sweep as ds
    rec = ds.record([("a", 1.0)], {}, ["a"], warmup=0, trips_per_bar=0.1,
                    cost=0.004, interval="1d")
    assert rec["state"] == "UNMEASURED" and rec["dial_bars"] is None
    assert rec["gates"] is False


@pytest.mark.parametrize("iv,k", [("1d", 10), ("1h", 24), ("4h", 10), ("x", 10)])
def test_the_sweep_length_by_interval(iv, k):
    from adaptive_apex.research import delay_sweep as ds
    assert ds.max_delay_for(iv) == k


def test_the_decay_monitor_profile_reads_no_delay_dial_under_curve_only():
    # T1 telemetry reads observed_delay_bars 1.0 by construction: a dial at or
    # under it would read "delay crossed" every day (redo step 1, F1).
    from adaptive_apex.research import delay_sweep as ds
    from adaptive_apex.research.forward_feedback import Telemetry, attribute
    from adaptive_apex.testing.forward_intake import profiles_from_passes
    s, pm, dates, tpb = _world()
    rec = ds.record(s, pm, dates, warmup=5, trips_per_bar=tpb, cost=0.004,
                    interval="1d")
    f28 = cf.f28_block(capture_per_trip_bps=None, g1_doors=(), delay=rec)
    profiles, _ = profiles_from_passes([{"strategy_id": "S-X", "f28": f28}])
    prof = profiles["S-X"]
    assert prof.delay_dial_bars is None
    a = attribute(Telemetry("S-X", observed_delay_bars=1.0, observed_drawdown=0.01),
                  prof.__class__(bad_luck_dial_drawdown=0.2))
    assert a.cause != "delay crossed"
