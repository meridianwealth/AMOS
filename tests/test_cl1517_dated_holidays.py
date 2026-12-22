"""F14 / CL-1517: the venue session calendar answers a past date with the rule
IN FORCE THAT YEAR, not today's rule. Juneteenth closes NYSE from 2022, MLK
Day from 1998; Ontario's Family Day closes the TSX from 2008; the UK's moved
and one-off bank holidays are the ones proclaimed; a UK Saturday New Year's
Day or Christmas moves FORWARD to the substitute Monday, never back to Friday.
And the creation loop, whose holiday leg waited on this (CL-1483 LIMIT), now
applies it. Research: research/R-CL1517-dated-holidays.md.

Plants are RED on the tree before the build (b4d35790);
twins are GREEN on both.
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import pathlib

import pytest

from adaptive_apex.runtime.session_calendar import (
    SessionState,
    build_default_session_calendar,
    tsx_holidays,
    uk_market_holidays,
    us_market_holidays,
)

REPO = pathlib.Path(__file__).resolve().parents[1]
LOOP = REPO / "scripts" / "loop_background.py"
UTC = dt.timezone.utc
D = dt.date


def _at(venue, day, hour, minute=0):
    zone = build_default_session_calendar().for_venue(venue).timezone
    from zoneinfo import ZoneInfo
    when = dt.datetime.combine(day, dt.time(hour, minute), tzinfo=ZoneInfo(zone))
    return build_default_session_calendar().state_for(venue, when.astimezone(UTC))


# ───────────────────────────── plants: a past year answered with its own rule

def test_plant_juneteenth_closes_nyse_only_from_2022():
    assert D(2020, 6, 19) not in us_market_holidays(2020)
    assert D(2021, 6, 18) not in us_market_holidays(2021)     # Sat 19th: Friday traded
    assert D(2022, 6, 20) in us_market_holidays(2022)         # Sun 19th: observed Monday
    assert _at("ibkr", D(2020, 6, 19), 11) is SessionState.OPEN


def test_plant_mlk_day_closes_nyse_only_from_1998():
    assert D(1997, 1, 20) not in us_market_holidays(1997)
    assert D(1998, 1, 19) in us_market_holidays(1998)


def test_plant_a_saturday_new_year_closes_no_friday_at_nyse():
    """NYSE Rule 7.2: a Saturday holiday closes the Friday before, EXCEPT where
    that Friday ends a monthly or yearly accounting period."""
    assert D(2021, 12, 31) not in us_market_holidays(2022)
    assert D(2021, 12, 31) not in us_market_holidays(2021)


def test_plant_uk_moved_early_may_and_spring_bank_holidays():
    assert D(2020, 5, 4) not in uk_market_holidays(2020)
    assert D(2020, 5, 8) in uk_market_holidays(2020)
    assert D(1995, 5, 1) not in uk_market_holidays(1995)
    assert D(1995, 5, 8) in uk_market_holidays(1995)
    for year, gone, moved in ((2002, D(2002, 5, 27), {D(2002, 6, 3), D(2002, 6, 4)}),
                              (2012, D(2012, 5, 28), {D(2012, 6, 4), D(2012, 6, 5)}),
                              (2022, D(2022, 5, 30), {D(2022, 6, 2), D(2022, 6, 3)})):
        h = uk_market_holidays(year)
        assert gone not in h, year
        assert moved <= h, year


def test_plant_uk_one_off_bank_holidays_close_the_lse():
    for day in (D(1999, 12, 31), D(2011, 4, 29), D(2022, 9, 19), D(2023, 5, 8)):
        assert day in uk_market_holidays(day.year), day


def test_plant_a_uk_weekend_christmas_or_new_year_moves_forward_never_back():
    h21 = uk_market_holidays(2021)                           # Christmas Sat, Boxing Sun
    assert D(2021, 12, 24) not in h21
    assert {D(2021, 12, 27), D(2021, 12, 28)} <= h21
    assert D(2022, 1, 3) in uk_market_holidays(2022)          # New Year Sat
    assert _at("lse", D(2021, 12, 24), 10) is SessionState.HALF_DAY
    assert D(2010, 12, 24) not in uk_market_holidays(2010)


def test_plant_family_day_closes_the_tsx_only_from_2008():
    assert D(2007, 2, 19) not in tsx_holidays(2007)
    assert D(2008, 2, 18) in tsx_holidays(2008)


def test_plant_option_expiry_is_not_moved_by_a_juneteenth_nyse_never_kept():
    from adaptive_apex.research.rule_library import expiry_of
    assert expiry_of(2020, 6) == D(2020, 6, 19)
    assert expiry_of(2015, 6) == D(2015, 6, 19)
    assert expiry_of(2021, 6) == D(2021, 6, 18)


def test_plant_each_dated_rule_names_its_first_year_and_source():
    from adaptive_apex.runtime import session_calendar as sc
    assert sc.HOLIDAY_RULE_YEARS, "no dated-rule table"
    for key, (first, last, source) in sc.HOLIDAY_RULE_YEARS.items():
        assert isinstance(first, int) and (last is None or last >= first), key
        assert source and "http" in source, key
    assert {"us.juneteenth", "us.mlk", "uk.early_may", "tsx.family_day"} <= set(sc.HOLIDAY_RULE_YEARS)
    for day, (why, source) in sc.UK_PROCLAIMED.items():
        assert why and "http" in source, day


# ───────────────────────────── creation: the holiday leg is applied (CL-1483 LIMIT)

_SANDBOX: dict = {}


@pytest.fixture
def _sandbox(tmp_path_factory):
    from adaptive_apex.research.loop_sandbox import station_one_stores
    _SANDBOX["data"] = tmp_path_factory.mktemp("stage") / "data"
    try:
        with station_one_stores(_SANDBOX["data"]):
            yield
    finally:
        _SANDBOX.clear()


def _prepared(sym, series):
    spec = importlib.util.spec_from_file_location("loop_background", LOOP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    from adaptive_apex.research.loop_sandbox import redirect_loop_paths
    redirect_loop_paths(mod, _SANDBOX["data"])
    mod.mark = lambda *a, **k: None
    mod.get_bars = lambda spec, interval="1d", fetched_on=None, refresh=False: list(series)
    mod.cost_blocks_for = lambda on: {}
    mod.cost_blocks_error = lambda on: None
    mod._reference_prices = lambda: {}

    class _Args:
        continuous = False

    cell = mod.prepare_instrument({"symbol": sym, "screening": "test"}, cls="equities_singles",
                                  args=_Args(), run_on="2026-09-30", hunt_ivs={})
    return mod, cell


def _us_weekdays(start, end):
    out, d, i = [], start, 0
    while d <= end:
        if d.weekday() < 5:
            out.append((d.isoformat(), 100.0 + i * 0.01 + (i % 3) * 0.003))
            i += 1
        d += dt.timedelta(days=1)
    return out


def test_plant_creation_drops_a_bar_dated_on_a_venue_holiday(_sandbox):
    series = _us_weekdays(D(2023, 9, 1), D(2026, 9, 30))
    mod, cell = _prepared("AAPL.US", series)
    assert cell is not None
    dates = {d for d, _ in cell.series}
    assert "2026-01-19" not in dates                       # MLK 2026
    assert "2025-07-04" not in dates                       # Independence Day 2025
    rd = mod._OFF_SESSION_READINGS[("AAPL.US", "1d")]
    assert rd["holidays"] is True


def test_twin_creation_keeps_a_pre_2022_juneteenth_session(_sandbox):
    series = _us_weekdays(D(2019, 9, 2), D(2026, 9, 30))
    _, cell = _prepared("AAPL.US", series)
    assert cell is not None
    dates = {d for d, _ in cell.series}
    assert "2021-06-18" in dates or "2021-06-18" < min(dates)
    assert "2020-06-19" in dates or "2020-06-19" < min(dates)


# ───────────────────────────── twins: today's calendar does not move

def test_twin_the_2026_us_calendar_is_unchanged():
    assert us_market_holidays(2026) == {
        D(2026, 1, 1), D(2026, 1, 19), D(2026, 2, 16), D(2026, 5, 25), D(2026, 6, 19),
        D(2026, 7, 3), D(2026, 9, 7), D(2026, 11, 26), D(2026, 12, 25)}


def test_twin_the_2026_uk_calendar_is_unchanged():
    assert uk_market_holidays(2026) == {
        D(2026, 1, 1), D(2026, 5, 4), D(2026, 5, 25), D(2026, 8, 31), D(2026, 12, 25),
        D(2026, 12, 28)}


def test_twin_a_saturday_juneteenth_after_2022_still_closes_friday():
    assert D(2027, 6, 18) in us_market_holidays(2027)
    assert D(2022, 6, 20) in us_market_holidays(2022)


def test_twin_a_saturday_christmas_still_closes_the_us_friday():
    assert D(2021, 12, 24) in us_market_holidays(2021)


def test_twin_june_expiry_in_a_juneteenth_friday_year_moves_to_thursday():
    from adaptive_apex.research.rule_library import expiry_of
    assert expiry_of(2026, 6) == D(2026, 6, 18)
