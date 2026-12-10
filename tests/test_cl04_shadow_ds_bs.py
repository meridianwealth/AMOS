"""F11 / CL-04, R-CL04-1 re-ask RULED "yes" 2026-12-10: D-S and B-S go to the shadow record as
the forward test, computed by the regime predictor; sizing stays constant 1.0.

The PLANT: a live strategy whose own series sits in a stressed single-asset state has a D-S / B-S
shadow row whose B-S multiplier is the frozen world-S tier of that state and whose D-S multiplier
lies between that tier and 1. RED on HEAD 615f153e: no D-S / B-S record exists
(`measure_ds_bs` is absent). The TWIN: the same strategy in the calm state is recorded at 1.0 by
both schemes, equal to the paper."""
from __future__ import annotations

import json
import math
import os
import random
from datetime import date, timedelta

import pytest

from adaptive_apex.testing import regime_sizing_shadow as R


def _w(root, rel, rows):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _series(n=700, calm_tail=False, seed=3):
    """A random walk whose last 60 bars are violent and falling, or (calm_tail) near-flat."""
    rng = random.Random(seed)
    d0, px, out = date(2024, 1, 1), 100.0, []
    for i in range(n):
        tail = i >= n - 60
        sd = (0.002 if calm_tail else 0.06) if tail else 0.02
        mu = (0.0 if calm_tail else -0.01) if tail else 0.0
        px *= math.exp(rng.gauss(mu, sd))
        out.append(((d0 + timedelta(days=i)).isoformat(), px))
    return out


def _world(tmp_path, series):
    root = str(tmp_path)
    _w(root, R.REG_REL, [{"strategy_id": "S-1", "family": "breakout", "instrument": "AAA.US"}])
    eq = [(d, 1.0 + 0.01 * k) for k, (d, _) in enumerate(series[-5:])]
    _w(root, R.T1_REL, [{"strategy_id": "S-1", "held": True, "bar_equity": [list(e)]} for e in eq])
    _w(root, R.CALLS_REL, [])
    return root, eq[-1][0]


def _measure(root, on, series):
    return R.measure(root, on, series_for=lambda r, i: series, cost_for=lambda i: 0.001)


def _ds_rows(root):
    return R._rows(os.path.join(root, R.DS_BS_STORE_REL))


def test_plant_a_stressed_state_is_recorded_at_its_frozen_tier(tmp_path):
    series = _series()
    root, on = _world(tmp_path, series)
    s = _measure(root, on, series)
    rows = _ds_rows(root)
    assert s["ds_bs"]["written"] == len(rows) == 3   # 5 equity points, 4 returns, the first has no previous bar
    frozen = R.load_frozen()
    r = rows[-1]
    assert r["s_label"] in ("VOLATILE_DRAWDOWN", "VOLATILE_ADVANCE"), r
    t = frozen["tiers"][r["s_label"]]
    assert r["m_bs"] == t < 1.0
    assert t <= r["m_ds"] <= 1.0
    assert r["predictor"] == "PREDICTOR-1" and r["ruling"] == R.DS_BS_RULING
    assert abs(r["shadow_ret_bs"] - (r["m_bs"] * r["paper_ret"])) < 0.01


def test_twin_calm_state_is_recorded_at_one_by_both(tmp_path):
    series = _series(calm_tail=True)
    root, on = _world(tmp_path, series)
    _measure(root, on, series)
    rows = _ds_rows(root)
    assert rows and rows[-1]["s_label"] == "LOW_VOLATILITY_RANGE"
    assert rows[-1]["m_bs"] == rows[-1]["m_ds"] == 1.0
    assert rows[-1]["shadow_ret_ds"] == rows[-1]["paper_ret"]


def test_each_bar_is_written_once_and_nothing_else_is_written(tmp_path):
    series = _series()
    root, on = _world(tmp_path, series)
    _measure(root, on, series)
    assert _measure(root, on, series)["ds_bs"]["written"] == 0
    written = sorted(os.path.relpath(os.path.join(dp, f), root).replace("\\", "/")
                     for dp, _, fs in os.walk(root) for f in fs if not f.endswith((".rwlock", ".lock")))
    assert written == sorted([R.REG_REL, R.T1_REL, R.CALLS_REL, R.STORE_REL, R.DS_BS_STORE_REL])


FAKE = {"calm": "LOW_VOLATILITY_RANGE", "tiers": {"LOW_VOLATILITY_RANGE": 1.0, "VOLATILE_DRAWDOWN": 0.5},
        "cdf": {"VOLATILE_DRAWDOWN": [0.1, 0.2, 0.3, 0.4]}}


@pytest.mark.parametrize("state,p,basis,want", [
    ("LOW_VOLATILITY_RANGE", 0.9, "MODEL", 1.0),     # calm never cuts
    ("VOLATILE_DRAWDOWN", 0.25, "MODEL", 0.75),      # t + (1-t) F(p) = 0.5 + 0.5 * 2/4
    ("VOLATILE_DRAWDOWN", 0.25, "BASE_RATE", 0.5),   # a base rate never moves size
    ("VOLATILE_DRAWDOWN", None, "ABSENT", 0.5),
    (None, None, "ABSENT", 1.0),
])
def test_ds_release_rule(state, p, basis, want):
    assert R.ds_multiplier(state, p, basis, FAKE) == want


def test_frozen_tiers_are_the_run_records():
    rec = json.load(open(os.path.join(os.path.dirname(R.DS_BS_FROZEN), "..",
                                      "mc_cl1370_predictor_sizing", "run_20261210.json"),
                         encoding="utf-8"))["worlds"]["S"]["tiers"]
    assert {k: round(v, 3) for k, v in R.load_frozen()["tiers"].items()} == rec


def test_library_covariates_equal_the_gate_scripts():
    import scripts.mc_f11_regime_modules as F11
    from adaptive_apex.runtime import regime_exit as RX
    closes = {u: _series(n=200, seed=s) for u, s in (("a", 1), ("b", 2), ("c", 3))}
    assert RX.single_asset_covariates(closes) == F11._single_covariates(closes)


def test_signals_are_causal():
    series = _series()
    pred = R.frozen_predictor(R.load_frozen())
    day = series[-10][0]
    short = R.predictor_signals({"u": series[:-9]}, {"u": {day}}, pred)["u"][day]
    longer = R.predictor_signals({"u": series}, {"u": {day}}, pred)
    # covariates are per-unit here (one unit), so appending future bars moves nothing
    assert longer["u"][day] == short
