"""F43 / CL-62, RULED (a) 2026-11-19 (ledger note fe8a297e): KRX at 15:30:30 Asia/Seoul.

The plant: a `.KO` daily bar fetched after the published closing-auction end plus its 30 s bound is
TRUSTED on the session calendar (on HEAD before the ruling it read UNDETERMINED and was withheld).
The twin, same path: a fetch inside the 30 s random-end window withholds it. The five unregistered
suffixes keep addendum 768's withhold.
"""
from __future__ import annotations

import datetime as dt

import pytest

from adaptive_apex.data_vendors import bar_completeness as bc
from adaptive_apex.runtime.session_calendar import build_default_session_calendar

DAY = dt.date(2026, 11, 18)
SERIES = [("2026-11-16", 100.0), ("2026-11-17", 101.0), (DAY.isoformat(), 102.0)]


def _at_kst(h, m, s=0) -> str:
    from zoneinfo import ZoneInfo
    return dt.datetime.combine(DAY, dt.time(h, m, s), ZoneInfo("Asia/Seoul")).astimezone(
        dt.timezone.utc).isoformat()


def _read(symbol, observed_at):
    return bc.completeness(SERIES, observed_at=observed_at, symbol=symbol, interval="1d",
                           timestamp_convention="open")


def test_cl62_plant_a_ko_bar_fetched_after_1530_30_is_trusted_on_the_calendar():
    r = _read("000270.KO", _at_kst(17, 34))
    assert r.basis == "SESSION_CALENDAR"
    assert r.trusted_bars == len(SERIES)


def test_cl62_twin_a_fetch_inside_the_random_end_window_withholds_the_bar():
    r = _read("000270.KO", _at_kst(15, 30, 10))
    assert r.basis == "SESSION_CALENDAR"
    assert r.trusted_bars == len(SERIES) - 1


def test_cl62_the_krx_close_is_its_published_bound():
    cal = build_default_session_calendar()
    assert bc.venue_for("005930.KO") == "krx"
    assert bc.session_close_utc("krx", DAY, cal) == dt.datetime(2026, 11, 18, 6, 30, 30,
                                                                 tzinfo=dt.timezone.utc)


@pytest.mark.parametrize("symbol", ["NESN.SW", "ASML.AS", "MC.PA", "NOVO-B.CO", "SAP.XETRA"])
def test_cl62_the_five_unbounded_venues_keep_the_withhold(symbol):
    r = _read(symbol, _at_kst(23, 59))
    assert r.basis == "UNDETERMINED"
    assert r.trusted_bars == len(SERIES) - 1
