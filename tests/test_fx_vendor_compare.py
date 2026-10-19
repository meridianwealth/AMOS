"""F14 / CL-327: which clock the vendor's FX daily candle is on
(`adaptive_apex/series/fx_vendor_compare.py`) — the pre-registered statistic
on planted worlds, and the diagnostic sweep."""

from __future__ import annotations

import datetime as dt
import math
import random

import pytest

from adaptive_apex.series import fx_candle as FC
from adaptive_apex.series import fx_day as FD
from adaptive_apex.series import fx_vendor_compare as VC

FIRST, LAST = dt.date(2026, 1, 20), dt.date(2026, 5, 15)     # W1, across DST


@pytest.fixture(scope="module")
def world():
    rng = random.Random(20261019)
    t0 = int(FD.day_start_utc(FIRST).timestamp())
    t1 = int(FD.day_end_utc(LAST).timestamp()) + 6 * 3600
    rows, p = [], 1.0
    for ts in range(t0, t1, 60):
        if FD.trading_day_of(ts) is None:
            continue
        p *= math.exp(rng.gauss(0, 1.3e-4))
        rows.append({"timestamp": ts, "close": p})
    days = list(FD.trading_days(FIRST, LAST))
    return rows, days, FC.closes_by_clock(rows, days)


def _vendor(world, clock, noise_bp=0.0, seed=1):
    rows, days, _ = world
    rng = random.Random(seed)
    truth = FC.closes_by_clock(rows, days, (clock,))[clock.label]
    return {d: v * math.exp(rng.gauss(0, noise_bp * 1e-4)) for d, v in truth.items()}


@pytest.mark.parametrize("clock", FD.CANDIDATES, ids=lambda c: c.label)
def test_a_vendor_on_a_candidate_clock_reads_match_at_that_clock(world, clock):
    r = VC.read_pair("P", world[2], _vendor(world, clock, 0.3))
    assert (r.verdict, r.clock) == (VC.MATCH, clock.label)
    assert r.median_bp[clock.label] <= VC.TOL_BP and r.win_share[clock.label] >= VC.MIN_WIN


def test_a_vendor_on_another_clock_reads_none_never_the_nearest(world):
    other = FD.Cutoff("NY1300", FD.NY, dt.time(13, 0), 0)
    r = VC.read_pair("P", world[2], _vendor(world, other))
    assert r.verdict == VC.NONE and r.clock is None
    assert min(r.median_bp.values()) > VC.TOL_BP


def test_a_fixed_utc_clock_across_dst_is_never_a_match(world):
    fixed21 = FD.Cutoff("UTC2100", FD.UTC, dt.time(21, 0), 0)
    r = VC.read_pair("P", world[2], _vendor(world, fixed21))
    assert r.verdict == VC.AMBIGUOUS and r.clock is None


def test_too_few_shared_days_is_insufficient_not_a_verdict(world):
    v = _vendor(world, FD.NY1600)
    few = dict(sorted(v.items())[:VC.MIN_DAYS - 1])
    assert VC.read_pair("P", world[2], few).verdict == VC.INSUFFICIENT


def test_only_weekdays_shared_by_every_clock_are_judged(world):
    v = _vendor(world, FD.NY1600)
    v["2026-03-07"] = 99.0          # a vendor Saturday row
    r = VC.read_pair("P", world[2], v)
    assert "2026-03-07" not in r.per_day and r.verdict == VC.MATCH


def test_the_diagnostic_finds_the_vendors_time_through_feed_noise(world):
    rows, days, _ = world
    fixed20 = FD.Cutoff("UTC2000", FD.UTC, dt.time(20, 0), 0)
    v = _vendor(world, fixed20, noise_bp=3.0)      # another feed: no level match
    assert VC.read_pair("P", world[2], v).verdict == VC.NONE
    d = VC.diagnose(rows, v, days)
    assert d["label"].startswith("DIAGNOSTIC")
    assert VC.latest_close_offset_h(d) == 20.0
    # a close dated by the day it ENDS on (00:00 UTC on D) is found at 0 h
    on_d = {dd: FC.closes_by_clock(rows, [dt.date.fromisoformat(dd) - dt.timedelta(days=1)],
                                   (FD.UTC0000,))["UTC0000"].get(
                                       (dt.date.fromisoformat(dd) - dt.timedelta(days=1)).isoformat())
            for dd in v}
    on_d = {k: x for k, x in on_d.items() if x}
    assert VC.latest_close_offset_h(VC.diagnose(rows, on_d, days)) == 0.0


def test_divergence_and_weekend_counts():
    assert VC.divergence({}, {}) == {"days": 0}
    dv = VC.divergence({"2026-03-09": 1.0001}, {"2026-03-09": 1.0, "2026-03-07": 1.0})
    assert dv["days"] == 1 and dv["median_bp"] == pytest.approx(1.0, abs=1e-3)
    assert VC.vendor_weekend_rows([("2026-03-06", 1), ("2026-03-07", 1), ("2026-03-08", 1)]) == {
        "saturday": 1, "sunday": 1, "rows": 3}
