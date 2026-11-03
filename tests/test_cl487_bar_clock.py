"""CL-487: `series/bar_clock.py` reads which bar a daily OHLC row describes, per quarter, and
`execution/spread_estimate.py`'s CSV readers estimate on the bars it rebuilds.

Every world here is planted in a temporary folder; nothing reads the live cache (the live readings
are the gate's L2, `scripts/mc_cl487_bar_clock.py`)."""
from __future__ import annotations

import datetime as dt
import math
import os
import random
import time

import pytest

from adaptive_apex.execution import spread_estimate as SE
from adaptive_apex.series import bar_clock as B

START = dt.date(2021, 1, 1)


def _prints(seed: int, days: int = 400, *, session: bool = False, spread_bps: float = 4.0):
    """5-minute prints of a seeded efficient path; continuous FX hours (Sunday 22:00 to Friday
    22:00 UTC) or a 14:00-20:00 session."""
    rnd = random.Random(seed)
    t = dt.datetime.combine(START, dt.time(0))
    end = t + dt.timedelta(days=days)
    e, v, s = 0.0, 0.0, 0.006
    half = spread_bps / 2e4
    out = []
    while t < end:
        if t.hour == 0 and t.minute == 0:
            v = 0.7 * v + rnd.gauss(0.0, 0.2)
            s = 0.006 * math.exp(v)
        e += rnd.gauss(0.0, s / math.sqrt(288))
        wk = t.weekday()
        live = ((wk < 5 and 14 <= t.hour <= 20) if session else
                not (wk == 5 or (wk == 6 and t.hour < 22) or (wk == 4 and t.hour >= 22)))
        if live:
            out.append((t, math.exp(e + (half if rnd.random() < 0.5 else -half))))
        t += dt.timedelta(minutes=5)
    return out


def _bars(prints):
    by = {}
    for t, p in prints:
        by.setdefault(t.date(), []).append(p)
    return {d: (ps[0], max(ps), min(ps), ps[-1]) for d, ps in sorted(by.items())}


def _coherent_rows(bars):
    return [(d.isoformat(), *b) for d, b in bars.items() if d.weekday() < 5]


def _late_rows(bars):
    """The vendor's shape: the row's close is the last print BEFORE its own day, and the row's
    range contains it."""
    out, prev = [], None
    for d in sorted(bars):
        o, h, l, c = bars[d]
        if prev is not None and d.weekday() < 5:
            out.append((d.isoformat(), o, max(h, prev), min(l, prev), prev))
        prev = c
    return out


def _write(path, rows):
    path.write_text("date,open,high,low,close,adjusted_close,volume\n" + "".join(
        f"{d},{o:.8f},{h:.8f},{l:.8f},{c:.8f},{c:.8f},0\n" for d, o, h, l, c in rows), encoding="utf-8")


@pytest.fixture(scope="module")
def world():
    bars = _bars(_prints(13))
    return bars, _coherent_rows(bars), _late_rows(bars)


# ---------------------------------------------------------------- the reading

def test_a_coherent_continuous_file_reads_coherent_in_every_quarter(world):
    _, coherent, _ = world
    r = B.read_bars(coherent, venue_class=B.CONTINUOUS)
    measured = [p for p in r.periods.values() if p.verdict != B.UNMEASURED]
    assert measured and all(p.verdict == B.COHERENT for p in measured)


def test_a_file_whose_close_sits_a_day_late_reads_close_late_in_every_quarter(world):
    _, _, late = world
    r = B.read_bars(late, venue_class=B.CONTINUOUS)
    measured = [p for p in r.periods.values() if p.verdict != B.UNMEASURED]
    assert measured and all(p.verdict == B.CLOSE_LATE for p in measured)


def test_a_clock_that_changes_inside_a_quarter_is_mixed_never_a_lag(world):
    bars, coherent, late = world
    cut = "2021-08-15"
    rows = [r for r in coherent if r[0] < cut] + [r for r in late if r[0] >= cut]
    r = B.read_bars(rows, venue_class=B.CONTINUOUS)
    assert r.periods["2021Q3"].verdict == B.MIXED
    assert r.periods["2021Q2"].verdict == B.COHERENT and r.periods["2021Q4"].verdict == B.CLOSE_LATE


def test_a_session_venue_never_reads_the_open_leg_and_defaults_to_one_session():
    bars = _bars(_prints(17, session=True))
    rows = [(d.isoformat(), *b) for d, b in bars.items()]
    r = B.read_bars(rows, venue_class=B.SESSION)
    measured = [p for p in r.periods.values() if p.verdict != B.UNMEASURED]
    assert measured and all(p.verdict == B.COHERENT and p.open_leg is None for p in measured)


def test_an_uninformative_range_on_a_session_venue_reads_the_session_default():
    rnd = random.Random(5)
    rows, c = [], 100.0
    d = START
    while len(rows) < 80:
        if d.weekday() < 5:
            o = c * math.exp(rnd.gauss(0, 0.002))
            c2 = o * math.exp(rnd.gauss(0, 0.002))
            w = abs(rnd.gauss(0, 0.02))                       # a range unrelated to any return
            rows.append((d.isoformat(), o, max(o, c2) * math.exp(w), min(o, c2) * math.exp(-w), c2))
            c = c2
        d += dt.timedelta(days=1)
    r = B.read_bars(rows, venue_class=B.SESSION)
    reasons = {p.reason for p in r.periods.values() if p.verdict == B.COHERENT}
    assert B.SESSION_DEFAULT in reasons
    assert not any(p.verdict == B.CLOSE_LATE for p in r.periods.values())


def test_single_price_rows_are_not_bars_and_never_read_a_lag():
    rnd = random.Random(3)
    rows, c, d = [], 0.008, START
    while len(rows) < 120:
        c *= math.exp(rnd.gauss(0, 0.05))
        rows.append((d.isoformat(), c, c, c, c))              # LTC-USD.CC 2011-2013's shape
        d += dt.timedelta(days=1)
    r = B.read_bars(rows, venue_class=B.CONTINUOUS)
    assert all(p.verdict == B.UNMEASURED for p in r.periods.values())
    assert all("rows with a range" in p.reason for p in r.periods.values())


def test_the_open_leg_skips_a_row_that_follows_a_closure():
    # three rows: Thursday, Friday, Monday; Monday's previous row is three calendar days earlier
    items = B._triples([("2021-01-07", 1.0, 1.1, 0.9, 1.0), ("2021-01-08", 1.0, 1.1, 0.9, 1.05),
                        ("2021-01-11", 1.2, 1.3, 1.1, 1.2), ("2021-01-12", 1.2, 1.3, 1.1, 1.2)])
    assert [it[4] for it in items] == [1, 3]
    assert B.open_leg(items[:1]).n == 1                       # Friday follows Thursday: read
    assert B.open_leg(items[1:]).n == 0                       # Monday follows a weekend: skipped
    assert B.open_leg(items[1:]).detail["g_prev"] is None


def test_fewer_than_n_min_rows_is_unmeasured_and_its_rows_are_held(world):
    _, coherent, _ = world
    rows = coherent[:30]
    r = B.read_bars(rows, venue_class=B.CONTINUOUS)
    assert set(p.verdict for p in r.periods.values()) == {B.UNMEASURED}
    cb = B.coherent_bars(rows, r)
    assert not cb.bars and {why for _, why in cb.held} == {B.HELD_UNMEASURED}


def test_the_venue_class_is_the_fill_conventions_own():
    assert B.venue_class_for("CHFZAR.FOREX") == B.CONTINUOUS
    assert B.venue_class_for("BTC-USD.CC") == B.CONTINUOUS
    assert B.venue_class_for("AMD.US") == B.SESSION


def test_a_read_bars_call_names_a_bad_venue_class():
    with pytest.raises(ValueError):
        B.read_bars([], venue_class="weekly")


# ---------------------------------------------------------------- the rebuild

def test_a_close_late_row_takes_the_close_of_the_next_calendar_day_and_is_the_true_bar(world):
    bars, _, late = world
    r = B.read_bars(late, venue_class=B.CONTINUOUS)
    cb = B.coherent_bars(late, r)
    late_by = {x[0]: x for x in late}
    assert cb.bars
    for d, o, h, l, c in cb.bars:
        day = dt.date.fromisoformat(d)
        assert c == pytest.approx(bars[day][3], rel=1e-12)           # the day's own last print
        assert (o, h, l) == late_by[d][1:4]                           # the row's own open, high, low


def test_a_friday_with_no_saturday_row_is_held_never_given_mondays_close(world):
    _, _, late = world
    r = B.read_bars(late, venue_class=B.CONTINUOUS)
    cb = B.coherent_bars(late, r)
    fridays = {d for d, *_ in late if dt.date.fromisoformat(d).weekday() == 4}
    held = dict(cb.held)
    kept = {b[0] for b in cb.bars}
    assert fridays and not (fridays & kept)
    assert all(held[d] in (B.HELD_NO_CLOSE_ROW, B.HELD_UNMEASURED) for d in fridays)


def test_a_mixed_quarters_rows_are_held_with_the_reason(world):
    _, coherent, late = world
    cut = "2021-08-15"
    rows = [r for r in coherent if r[0] < cut] + [r for r in late if r[0] >= cut]
    cb = B.coherent_bars(rows, B.read_bars(rows, venue_class=B.CONTINUOUS))
    q3 = {d for d, *_ in rows if "2021-07-01" <= d <= "2021-09-30"}
    assert q3 <= {d for d, why in cb.held if why == B.HELD_MIXED}


def test_a_coherent_quarters_rows_stand_as_written(world):
    _, coherent, _ = world
    cb = B.coherent_bars(coherent, B.read_bars(coherent, venue_class=B.CONTINUOUS))
    by = {r[0]: r for r in coherent}
    assert cb.bars and all(b == by[b[0]] for b in cb.bars)
    assert cb.summary()["close_outside_range"] == 0


# ---------------------------------------------------------------- the cache

def test_the_symbol_is_the_caches_own_spelling_reversed():
    assert B.symbol_for_path("x/CHFZAR_FOREX_ohlcv.csv") == "CHFZAR.FOREX"
    assert B.symbol_for_path("BTC-USD_CC_ohlcv.csv") == "BTC-USD.CC"
    assert B.symbol_for_path("ABBN_SW_ohlcv.csv") == "ABBN.SW"


def test_a_reading_is_recomputed_when_the_file_moves(tmp_path, world):
    _, coherent, late = world
    p = tmp_path / "SIM_FOREX_ohlcv.csv"
    _write(p, coherent)
    _, r1 = B.reading_for_path(p)
    _write(p, late)
    st = os.stat(p)
    os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000))
    _, r2 = B.reading_for_path(p)
    assert r1.counts()[B.CLOSE_LATE] == 0 and r2.counts()[B.CLOSE_LATE] > 0


# ---------------------------------------------------------------- the estimators

def test_one_run_is_exactly_the_plain_estimator(world):
    _, coherent, _ = world
    run = [r[1:] for r in coherent[:200]]
    o, h, l, c = ([x[i] for x in run] for i in range(4))
    assert SE.ar_spread_bps_runs([run]) == SE.ar_spread_bps(h, l, c)
    assert SE.edge_spread_bps_runs([run]) == SE.edge_spread_bps(o, h, l, c)


def test_no_pair_is_formed_across_a_hold():
    a = [(1.0, 1.01, 0.99, 1.0)] * 3
    b = [(2.0, 2.02, 1.98, 2.0)] * 3
    _, n_runs = SE.ar_spread_bps_runs([a, b])
    _, n_joined = SE.ar_spread_bps_runs([a + b])
    assert (n_runs, n_joined) == (4, 5)
    _, e_runs = SE.edge_spread_bps_runs([a, b])
    assert e_runs == 4


def test_the_csv_readers_estimate_on_coherent_bars_and_name_it(tmp_path, world):
    bars, _, late = world
    p = tmp_path / "SIM_FOREX_ohlcv.csv"
    _write(p, late)
    span = dict(start="2021-01-01", end="2022-12-31")
    for fn in (SE.ar_spread_from_ohlcv_csv, SE.edge_spread_from_ohlcv_csv):
        coh = fn(str(p), **span)
        raw = fn(str(p), bars="raw", **span)
        assert coh["bars"] == "coherent" and raw["bars"] == "raw"
        assert coh["bar_clock"]["periods"].get(B.CLOSE_LATE, 0) > 0
        assert coh["bar_clock"]["held_in_window"] > 0
        assert raw["spread_bps"] > 3 * max(coh["spread_bps"], 1.0)   # the raw rows' error, measured


def test_the_raw_reading_is_the_reading_before_cl487(tmp_path, world):
    _, coherent, _ = world
    p = tmp_path / "SIM_FOREX_ohlcv.csv"
    _write(p, coherent)
    rows = B.read_ohlcv_rows(p)
    o, h, l, c = ([r[i] for r in rows] for i in range(1, 5))
    raw = SE.edge_spread_from_ohlcv_csv(str(p), start="2021-01-01", end="2022-12-31", bars="raw")
    assert raw["spread_bps"] == round(SE.edge_spread_bps(o, h, l, c)[0], 2)


def test_an_unknown_bars_word_is_refused(tmp_path, world):
    p = tmp_path / "SIM_FOREX_ohlcv.csv"
    _write(p, world[1])
    with pytest.raises(SE.SpreadEstimateMisuse):
        SE.ar_spread_from_ohlcv_csv(str(p), start="2021-01-01", end="2022-12-31", bars="adjusted")
