"""F14 / CL-72 (estate-wide origin time; the session calendars ruled by
Hussain 2026-10-16, ledger addendum 768) and CL-16 (the hunt floor)."""

import ast
import datetime as dt
import pathlib

import pytest

from adaptive_apex.contracts import origin_time as ot
from adaptive_apex.data_vendors import bar_completeness as bc
from adaptive_apex.runtime import session_calendar as sc
from adaptive_apex.runtime.data_integrity import (
    ORIGIN_STALE_FLOOR_S, ORIGIN_STALE_POLLS, DataIntegrityGate)

REPO = pathlib.Path(__file__).resolve().parents[1]
UTC = dt.timezone.utc


# -- the convention --------------------------------------------------------------
def test_unchanged_content_keeps_its_first_seen_time_and_a_change_resets_it():
    t = ot.UnchangedSince()
    assert t.first_seen("BTC", {"c": ["1"]}, 100.0) == 100.0
    assert t.first_seen("BTC", {"c": ["1"]}, 105.0) == 100.0
    assert t.first_seen("BTC", {"c": ["2"]}, 110.0) == 110.0
    assert t.first_seen("ETH", {"c": ["1"]}, 111.0) == 111.0


def test_a_venue_time_wins_and_the_basis_says_which():
    e = ot.stamp({"symbol": "X"}, observed_at=50.0, venue_time=40.0)
    assert (e["ts"], e["observed_at"], e["ts_basis"]) == (40.0, 50.0, ot.VENUE_TIME)
    e = ot.stamp({"symbol": "X"}, observed_at=50.0, content={"a": 1},
                 tracker=ot.UnchangedSince())
    assert e["ts_basis"] == ot.UNCHANGED_SINCE and ot.origin_age(e) == 0.0


def test_an_event_cannot_leave_an_adapter_undated():
    with pytest.raises(ValueError):
        ot.stamp({"symbol": "X"}, observed_at=50.0)


def test_venue_milliseconds_are_read_as_seconds():
    assert ot.venue_time_ms(1_760_000_000_123) == pytest.approx(1_760_000_000.123)
    assert ot.venue_time_ms("bad") is None


def test_no_adapter_stamps_the_poll_clock_as_the_data_time_any_more():
    """The four sites CL-72 and station 1 found. A `"ts": time.time()` line
    is the defect's exact spelling; it may not come back in any of them."""
    for rel in ("adaptive_apex/execution/live_kraken_adapter.py",
                "adaptive_apex/connectors/kraken_adapter.py",
                "adaptive_apex/connectors/binance_adapter.py",
                "adaptive_apex/connectors/ibkr_adapter.py"):
        src = (REPO / rel).read_text(encoding="utf-8")
        assert '"ts": time.time()' not in src, rel
        assert "_origin.stamp(" in src, rel


# -- the polled staleness rule ---------------------------------------------------
def _poll(gate, origin, observed, sym="BTC"):
    return gate.evaluate({"symbol": sym, "ts": origin, "observed_at": observed,
                          "price": 100.0})


def test_a_live_feed_repeating_for_a_poll_or_two_is_not_refused():
    """Measured on Kraken 2026-10-19: identical Ticker content on consecutive
    polls 20 times in 330, never more than 2 in a row. The old advance rule
    would have refused each of those."""
    g = DataIntegrityGate()
    obs = 1000.0
    origin = obs
    for i in range(40):
        obs += 5.0
        if i % 7 not in (3, 4):          # two repeats in a row, now and then
            origin = obs
        v = _poll(g, origin, obs)
        assert v.ok or v.event_kind != "STALENESS_DETECTED", v.reason


def test_a_frozen_polled_feed_is_refused_once_its_data_is_older_than_the_ladder():
    """THE DEFECT: on our clock a frozen feed read fresh forever."""
    g = DataIntegrityGate()
    obs = 1000.0
    for _ in range(10):
        obs += 5.0
        assert _poll(g, obs, obs).ok
    frozen_at = obs
    limit = max(ORIGIN_STALE_FLOOR_S, ORIGIN_STALE_POLLS * 5.0)
    verdicts = []
    for _ in range(12):
        obs += 5.0
        verdicts.append((obs - frozen_at, _poll(g, frozen_at, obs)))
    assert all(v.ok or v.event_kind != "STALENESS_DETECTED"
               for age, v in verdicts if age <= limit)
    stale = [v for age, v in verdicts if age > limit]
    assert stale and all(v.event_kind == "STALENESS_DETECTED"
                         and v.detail["shape"] == "ORIGIN_STALE" for v in stale)


def test_a_replayed_bar_stream_keeps_the_advance_rule():
    """No `observed_at`: a bar's `ts` is its own and must advance."""
    g = DataIntegrityGate()
    assert g.evaluate({"symbol": "S", "ts": 100.0, "price": 1.0}).ok
    v = g.evaluate({"symbol": "S", "ts": 100.0, "price": 1.0})
    assert v.event_kind == "STALENESS_DETECTED" and v.detail["shape"] == "FROZEN"


# -- the ruled calendars -----------------------------------------------------------
CAL = sc.build_default_session_calendar()


def test_the_four_ruled_venues_are_registered_with_their_sources():
    for venue in ("hkex", "asx", "tsx", "fx"):
        vc = CAL.for_venue(venue)
        assert vc.source and len(vc.source) > 60, venue


@pytest.mark.parametrize("venue,listed", [
    # the exchanges' own published 2026 closures, Easter dates excluded and
    # declared in their KNOWN_GAPS
    ("tsx", ["2026-01-01", "2026-02-16", "2026-05-18", "2026-07-01",
             "2026-08-03", "2026-09-07", "2026-10-12", "2026-12-25",
             "2026-12-28"]),
    ("asx", ["2026-01-01", "2026-01-26", "2026-06-08", "2026-12-25",
             "2026-12-28"]),
])
def test_holiday_rules_reproduce_the_exchanges_2026_lists(venue, listed):
    got = sorted(d.isoformat() for d in CAL.for_venue(venue).holidays(2026))
    assert got == listed


def test_hkex_lunch_break_and_closing_auction():
    hk = CAL.for_venue("hkex")
    at = lambda h, m: dt.datetime(2026, 10, 15, h, m, tzinfo=UTC)
    assert hk.state_at(at(3, 0)) == sc.SessionState.OPEN       # 11:00 HKT
    assert hk.state_at(at(4, 30)) == sc.SessionState.CLOSED    # 12:30 lunch
    assert hk.state_at(at(5, 30)) == sc.SessionState.OPEN      # 13:30
    # the daily bar closes when the closing auction ends, not at 16:00
    assert hk.bar_close_utc(dt.date(2026, 10, 15)) == at(8, 10)


def test_fx_session_runs_from_the_new_york_roll_and_shuts_at_the_weekend():
    fx = CAL.for_venue("fx")
    at = lambda d, h, m: dt.datetime(2026, 10, d, h, m, tzinfo=UTC)
    assert fx.state_at(at(16, 20, 59)) == sc.SessionState.OPEN    # Fri 16:59 NY
    assert fx.state_at(at(16, 21, 1)) == sc.SessionState.CLOSED   # Fri 17:01 NY
    assert fx.state_at(at(18, 20, 59)) == sc.SessionState.CLOSED  # Sun 16:59 NY
    assert fx.state_at(at(18, 21, 1)) == sc.SessionState.OPEN     # Sun 17:01 NY


def test_the_fx_daily_bar_closes_at_the_latest_measured_candidate():
    """Provisional R-F14-1: 00:00 UTC next day is later than 17:00 New York
    in both seasons and than every other candidate the estate measured."""
    fx = CAL.for_venue("fx")
    for day in (dt.date(2026, 7, 15), dt.date(2026, 1, 15)):
        close = fx.bar_close_utc(day)
        ny17 = dt.datetime.combine(day, dt.time(17), tzinfo=sc.ZoneInfo(
            "America/New_York")).astimezone(UTC)
        assert close == dt.datetime.combine(day + dt.timedelta(days=1),
                                            dt.time(0), tzinfo=UTC)
        assert close > ny17


def test_completeness_now_trusts_a_closed_bar_on_the_ruled_venues():
    bars = [(f"2026-10-{d:02d}", 1.0) for d in (12, 13, 14, 15, 16)]
    for sym in ("0700.HK", "BHP.AU", "AEM.TO", "EURUSD.FOREX"):
        r = bc.completeness(bars, observed_at="2026-10-18T12:00:00+00:00",
                            symbol=sym, interval="1d")
        assert (r.basis, r.trusted_bars) == ("SESSION_CALENDAR", 5), sym
        open_now = bc.completeness(bars, observed_at="2026-10-16T01:00:00+00:00",
                                   symbol=sym, interval="1d")
        assert open_now.trusted_bars == 4, sym


# -- CL-16: the floor counts the series' own trading days ------------------------------
def _loop():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "loop_background", REPO / "scripts" / "loop_background.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _series(days, per_day, start=dt.date(2020, 1, 6)):
    out, d = [], start
    while len({x[:10] for x, _ in out}) < days:
        if d.weekday() < 5:
            for k in range(per_day):
                out.append((f"{d.isoformat()} {9 + k // 4:02d}:{(k % 4) * 15:02d}", 1.0))
        d += dt.timedelta(days=1)
    return out


def test_a_session_venue_series_of_504_trading_days_meets_the_floor():
    m = _loop()
    s = _series(504, 26)                    # a US equity's regular session
    assert len(s) < m.hunt_floor_bars("15m")            # failed before
    assert len(s) >= m.session_floor_bars(s, "15m")     # meets it now
    short = _series(400, 26)
    assert len(short) < m.session_floor_bars(short, "15m")


def test_a_continuous_series_reads_exactly_the_old_floor():
    m = _loop()
    s = [(f"2024-01-01 00:00", 1.0)] * 0
    d = dt.date(2023, 1, 1)
    for _ in range(30):
        for k in range(96):
            s.append((f"{d.isoformat()} {k // 4:02d}:{(k % 4) * 15:02d}", 1.0))
        d += dt.timedelta(days=1)
    assert m.session_floor_bars(s, "15m") == m.hunt_floor_bars("15m")


def test_the_floor_is_never_raised_above_the_24_hour_figure():
    m = _loop()
    dense = [(f"2024-01-01 00:{k:02d}", 1.0) for k in range(60)] * 5
    assert m.session_floor_bars(dense, "15m") == m.hunt_floor_bars("15m")
