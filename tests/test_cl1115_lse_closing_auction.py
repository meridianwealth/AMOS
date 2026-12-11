"""F43 / CL-1115: the LSE daily bar is complete only once its closing auction can have uncrossed.

The LSE `VenueCalendar` declared the bar closed at 16:30 London, the END OF CONTINUOUS TRADING,
with no `closing_print_end`; the official close is the closing-auction uncross after it. The
plant: an `.LSE` daily bar fetched at 16:31 London, inside the auction, is WITHHELD. The twin,
same path: a fetch after the auction's bound (16:50, which covers every published
extension: LSEG Business Parameters, Trading Cycles legend) trusts it. The state machine keeps reading
`close_time` (no continuous-trading order can be entered after 16:30).
"""
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

from adaptive_apex.data_vendors import bar_completeness as bc
from adaptive_apex.runtime.session_calendar import (
    SessionState, build_default_session_calendar)

DAY = dt.date(2026, 12, 9)  # a Wednesday, GMT (UTC+0)
SUMMER = dt.date(2026, 7, 8)  # a Wednesday, BST (UTC+1)
SERIES = [("2026-12-07", 100.0), ("2026-12-08", 101.0), (DAY.isoformat(), 102.0)]


def _at_london(day, h, m, s=0) -> str:
    return dt.datetime.combine(day, dt.time(h, m, s), ZoneInfo("Europe/London")).astimezone(
        dt.timezone.utc).isoformat()


def _read(symbol, observed_at):
    return bc.completeness(SERIES, observed_at=observed_at, symbol=symbol, interval="1d",
                           timestamp_convention="open")


def _lse():
    return build_default_session_calendar().for_venue("lse")


def test_cl1115_plant_a_bar_fetched_inside_the_closing_auction_is_withheld():
    r = _read("ISUS.LSE", _at_london(DAY, 16, 31))
    assert r.basis == "SESSION_CALENDAR"
    assert r.trusted_bars == len(SERIES) - 1


def test_cl1115_plant_a_fetch_at_the_uncross_before_its_random_end_bound_is_withheld():
    r = _read("ISUS.LSE", _at_london(DAY, 16, 35, 10))
    assert r.trusted_bars == len(SERIES) - 1


def test_cl1115_plant_a_fetch_inside_the_longest_published_extension_is_withheld():
    # two 5-minute price monitoring extensions after a 2-minute market order extension,
    # each preceded by a random period of up to 30 s: the uncross can come at 16:49:00
    r = _read("ISUS.LSE", _at_london(DAY, 16, 48, 59))
    assert r.trusted_bars == len(SERIES) - 1


def test_cl1115_twin_a_fetch_after_the_auction_bound_trusts_the_bar():
    r = _read("ISUS.LSE", _at_london(DAY, 16, 50, 1))
    assert r.basis == "SESSION_CALENDAR"
    assert r.trusted_bars == len(SERIES)


def test_cl1115_the_lse_bar_closes_at_the_auction_bound_in_both_zones():
    lse = _lse()
    assert lse.closing_print_end == dt.time(16, 50)
    assert lse.bar_close_utc(DAY) == dt.datetime(2026, 12, 9, 16, 50, tzinfo=dt.timezone.utc)
    assert lse.bar_close_utc(SUMMER) == dt.datetime(2026, 7, 8, 15, 50,
                                                    tzinfo=dt.timezone.utc)


def test_cl1115_the_session_state_still_reads_continuous_trading_close():
    lse = _lse()
    assert lse.close_time == dt.time(16, 30)
    at = dt.datetime.combine(DAY, dt.time(16, 32), ZoneInfo("Europe/London"))
    assert lse.state_at(at) is not SessionState.OPEN


def test_cl1115_the_source_names_the_auction():
    assert "auction" in _lse().source.lower()
