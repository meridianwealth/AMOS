"""F14 / CL-327: the drift alert (`adaptive_apex/series/fx_drift.py`) — a
moved feed reads DRIFT, a moved clock CLOCK_MOVED, an unmeasured pair is
never a quiet one."""

from __future__ import annotations

import datetime as dt
import math
import random

from adaptive_apex.series import fx_candle as FC
from adaptive_apex.series import fx_day as FD
from adaptive_apex.series import fx_drift as DR


def _world(seed=3, n=270):
    rng = random.Random(seed)
    days = [d.isoformat() for d in FD.trading_days(dt.date(2025, 6, 2), dt.date(2026, 12, 31))][:n]
    store, at16, at17 = {}, {}, {}
    p = 1.0
    for d in days:
        p16 = p * math.exp(rng.gauss(0, 30e-4))
        p17 = p16 * math.exp(rng.gauss(0, 4e-4))
        p00 = p17 * math.exp(rng.gauss(0, 8e-4))
        store[d] = {"NY1600": p16, FD.CONVENTION: p17, "UTC0000": p00}
        at16[d] = p16 * math.exp(rng.gauss(0, 0.1e-4))
        at17[d] = p17 * math.exp(rng.gauss(0, 0.1e-4))
        p = p00
    return days, store, at16, at17


def test_a_steady_vendor_is_quiet():
    days, store, at16, _ = _world()
    r = DR.read("P", "NY1600", store, at16)
    assert r.state == DR.QUIET and r.recent_days == DR.RECENT and r.baseline_days == 250


def test_a_shifted_feed_reads_drift_not_a_clock_move():
    days, store, at16, _ = _world()
    recent = set(days[-DR.RECENT:])
    shifted = {d: v * (math.exp(4e-4) if d in recent else 1) for d, v in at16.items()}
    r = DR.read("P", "NY1600", store, shifted)
    assert r.state == DR.DRIFT and r.recent_median_bp > DR.TOL_BP


def test_a_vendor_that_moved_its_clock_reads_clock_moved_naming_the_new_one():
    days, store, at16, at17 = _world()
    recent = set(days[-DR.RECENT:])
    moved = {d: (at17[d] if d in recent else at16[d]) for d in days}
    r = DR.read("P", "NY1600", store, moved)
    assert r.state == DR.CLOCK_MOVED and FD.CONVENTION in r.reason


def test_unmeasured_is_stated_with_its_reason():
    days, store, at16, _ = _world(n=50)
    assert DR.read("P", None, store, at16).state == DR.UNMEASURED
    r = DR.read("P", "NY1600", store, at16)
    assert r.state == DR.UNMEASURED and "baseline" in r.reason
    few = {d: store[d] for d in days[:5]}
    assert DR.read("P", "NY1600", few, at16).state == DR.UNMEASURED


def test_the_diluted_window_plant_misses_the_shift(monkeypatch):
    days, store, at16, _ = _world()
    recent = set(days[-DR.RECENT:])
    shifted = {d: v * (math.exp(4e-4) if d in recent else 1) for d, v in at16.items()}
    monkeypatch.setattr(DR, "RECENT", DR.BASELINE + 400)
    assert DR.read("P", "NY1600", store, shifted).state != DR.DRIFT        # RED


def test_store_closes_take_complete_candles_with_their_clocks():
    c = FC.Candle("2026-07-01", 1, 1, 1, 1.5, 1440, 1440, 1.0, 0, None, None,
                  FC.COMPLETE, (), {"NY1600": 1.4})
    h = FC.Candle("2026-07-02", 1, 1, 1, 9.0, 100, 1440, 0.07, 0, None, None,
                  FC.HOLE, (FC.R_COVERAGE,))
    assert DR.store_closes([c, h]) == {"2026-07-01": {"NY1600": 1.4, FD.CONVENTION: 1.5}}
