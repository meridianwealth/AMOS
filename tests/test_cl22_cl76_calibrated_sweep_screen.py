"""F08 / CL-22, CL-76: the sweep's registered screen is the per-shape calibrated screen, not the coin.

PLANT (RED on HEAD 3ab3d853: no `fold_refit.calibrated_screen`, and the sweep called `fold_refit.screen`):
on NULL worlds, positions independent of returns, the sweep's screen must pass at about the ruled 5%
false-pass level; the coin `m_on > m_off` passes about half of them. GREEN TWIN: the same path on a
planted edge (returns drift up only while the position is on) still passes.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.research import fold_refit as fr  # noqa: E402

WARMUP, N = 5, 400


def _world(rng, edge_bps: float):
    on = (rng.random(N) < 0.5)
    runs = np.repeat(on[::10], 10)[:N]                      # positions held 10 bars at a time
    r = rng.normal(0.0, 0.01, N)
    r[1:] += np.where(runs[:-1], edge_bps * 1e-4, 0.0)      # earned going INTO the bar
    closes = 100.0 * np.exp(np.cumsum(r))
    dates = [f"2020-{1 + i // 28:03d}-{1 + i % 28:02d}" for i in range(N)]
    series = [(d, float(c)) for d, c in zip(dates, closes)]
    posmap = {i: (1 if runs[i] else 0) for i in range(N)}
    iidx = {d: i for i, d in enumerate(dates)}
    return series, posmap, iidx, dates


def _rate(fn, edge_bps, worlds=120, seed=2276):
    rng = np.random.default_rng(seed)
    hits = 0
    for w in range(worlds):
        series, posmap, iidx, dates = _world(rng, edge_bps)
        hits += bool(fn(series, posmap, iidx, dates, w))
    return hits / worlds


def _calibrated(series, posmap, iidx, dates, w):
    reading, line = fr.calibrated_screen(series, posmap, iidx, dates, warmup=WARMUP, shape="stretch",
                                         instrument="X", trial_id=f"SCREEN-X-STRETCH-{w}",
                                         total_bars=len(dates) + 100)
    assert line.startswith("p=") or line.startswith("screen refused"), line
    return reading.present


def _coin(series, posmap, iidx, dates, w):
    return fr.screen(series, posmap, iidx, dates, warmup=WARMUP).present


def test_plant_on_null_worlds_the_sweeps_screen_passes_at_the_ruled_level_not_the_coins():
    coin = _rate(_coin, 0.0)
    cal = _rate(_calibrated, 0.0)
    assert coin > 0.35, f"the plant does not discriminate: the coin passed {coin:.2f}"
    assert cal <= 0.10, f"calibrated screen false-pass {cal:.2f} on null worlds (ruled level 0.05)"


def test_twin_a_planted_edge_still_passes_the_calibrated_screen():
    assert _rate(_calibrated, 40.0, worlds=60) >= 0.8


def test_a_shape_with_no_statistic_is_refused_not_passed():
    rng = np.random.default_rng(1)
    series, posmap, iidx, dates = _world(rng, 40.0)
    reading, line = fr.calibrated_screen(series, posmap, iidx, dates, warmup=WARMUP, shape="threshold",
                                         instrument="X", trial_id="SCREEN-X-THRESHOLD-1",
                                         total_bars=len(dates))
    assert reading.present is False and "SpecSilent" in line


def test_the_oscillator_without_volume_is_refused_by_the_ruled_hard_fail():
    rng = np.random.default_rng(2)
    series, posmap, iidx, dates = _world(rng, 40.0)
    reading, line = fr.calibrated_screen(series, posmap, iidx, dates, warmup=WARMUP,
                                         shape="oscillator_extreme", instrument="X",
                                         trial_id="SCREEN-X-OSC-1", total_bars=len(dates),
                                         available_marks=("close",))
    assert reading.present is False and "DataRequirementUnmet" in line


def test_the_frame_reads_what_the_coin_reads():
    rng = np.random.default_rng(3)
    series, posmap, iidx, dates = _world(rng, 0.0)
    f = fr.screen_frame(series, posmap, iidx, dates, warmup=WARMUP, total_bars=len(dates) + 50)
    coin = fr.screen(series, posmap, iidx, dates, warmup=WARMUP)
    on = f.returns[f.positions > 0]
    off = f.returns[f.positions == 0]
    assert math.isclose(on.mean(), coin.m_on) and math.isclose(off.mean(), coin.m_off)
    assert f.holdout_bars == 50


def test_the_same_trial_draws_the_same_null():
    rng = np.random.default_rng(4)
    series, posmap, iidx, dates = _world(rng, 0.0)
    a = fr.calibrated_screen(series, posmap, iidx, dates, warmup=WARMUP, shape="ma_cross",
                             instrument="X", trial_id="T-same", total_bars=len(dates))[1]
    b = fr.calibrated_screen(series, posmap, iidx, dates, warmup=WARMUP, shape="ma_cross",
                             instrument="X", trial_id="T-same", total_bars=len(dates))[1]
    assert a == b


def test_the_sweep_calls_the_calibrated_screen_and_refuses_before_opening():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    j = src.index("def run_cell_pipeline(")
    pipe = src[j:src.index("\ndef ", j + 10)]
    live = "\n".join(ln for ln in pipe.splitlines() if not ln.strip().startswith("#"))
    # R-CL22-1: the sweep's look goes through the one copy with the calibration
    assert "warmup=rs.WARMUP, calibrate=_screen_cal)" in live
    assert "screen refused before the look" in src
    i_ref = src.index("screen refused before the look")
    i_open = src.index("trial = open_screen(POOL, srec")
    assert i_ref < i_open


# ---- R-CL22-1 (PROVISIONAL, O1; research/R-CL22-1-fold-refit-screen-four-steps.md) ----
# PLANT (RED on HEAD 5fb5e240: `fold_refit.screen` takes no `calibrate`, and the fold's refit re-asks the
# coin): a fold's refit re-asks the SAME calibrated screen as the sweep's registered look, through one
# copy. GREEN TWIN: without `calibrate`, `screen` is the coin, bit for bit.


def _cal(trial="SCREEN-X-STRETCH-F", look=""):
    return fr.Calibration(shape="stretch", instrument="X", trial_id=trial, total_bars=500, look=look)


def test_plant_the_fold_refit_reasks_the_calibrated_screen_through_one_copy():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    j = src.index("def run_cell_pipeline(")
    pipe = src[j:src.index("\ndef ", j + 10)]
    live = "\n".join(ln for ln in pipe.splitlines() if not ln.strip().startswith("#"))
    k = live.index("def _fold_select(")
    fold = live[k:live.index("return True, \"\"", k)]
    assert "_fcal = _dc.replace(_cal, look=" in fold and "calibrate=_fcal)" in fold
    assert "_fold_select, _cal=_screen_cal, _k=[0])" in live    # bound where the judge is handed it
    assert "_fr.calibrated_screen(" not in live          # one copy: both sites call `_fr.screen(`
    assert live.count("_fr.screen(") == 2


def test_plant_screen_with_calibrate_is_the_calibrated_reading_on_null_worlds():
    rng = np.random.default_rng(2276)
    hits = 0
    for w in range(120):
        series, posmap, iidx, dates = _world(rng, 0.0)
        rd = fr.screen(series, posmap, iidx, dates, warmup=WARMUP, calibrate=_cal(f"T-{w}", "#fold1"))
        assert rd.line.startswith("p=") or rd.line.startswith("screen refused"), rd.line
        hits += rd.present
    assert hits / 120 <= 0.10


def test_twin_screen_without_calibrate_is_the_coin_and_the_fold_seed_varies():
    rng = np.random.default_rng(5)
    series, posmap, iidx, dates = _world(rng, 0.0)
    bare = fr.screen(series, posmap, iidx, dates, warmup=WARMUP)
    assert bare.line == "" and bare.present == (bare.m_on > bare.m_off)
    a = fr.screen(series, posmap, iidx, dates, warmup=WARMUP, calibrate=_cal(look="#fold1")).line
    b = fr.screen(series, posmap, iidx, dates, warmup=WARMUP, calibrate=_cal(look="#fold2")).line
    c = fr.screen(series, posmap, iidx, dates, warmup=WARMUP, calibrate=_cal(look="#fold1")).line
    assert a == c and a != b                               # seeded per fold, deterministic (S8)
    sweep = fr.calibrated_screen(series, posmap, iidx, dates, warmup=WARMUP, shape="stretch",
                                 instrument="X", trial_id="SCREEN-X-STRETCH-F", total_bars=500)[1]
    assert fr.screen(series, posmap, iidx, dates, warmup=WARMUP, calibrate=_cal()).line == sweep
