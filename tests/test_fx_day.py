"""F14 / CL-327: the FX trading day — the ONE ruled cutoff (17:00 New York,
addendum 768), built in its zone (`adaptive_apex/series/fx_day.py`)."""

from __future__ import annotations

import ast
import datetime as dt
import pathlib

import pytest

from adaptive_apex.series import fx_day as FD

UTC = dt.timezone.utc


def _u(*a):
    return dt.datetime(*a, tzinfo=UTC)


def test_the_boundary_follows_new_york_across_the_dst_change():
    # 2026-03-08 (a Sunday) New York moves to daylight time
    assert FD.bounds_utc(dt.date(2026, 3, 6)) == (_u(2026, 3, 5, 22), _u(2026, 3, 6, 22))
    assert FD.bounds_utc(dt.date(2026, 3, 9)) == (_u(2026, 3, 8, 21), _u(2026, 3, 9, 21))
    # 2026-11-01 back to standard time
    assert FD.day_end_utc(dt.date(2026, 10, 30)) == _u(2026, 10, 30, 21)
    assert FD.day_end_utc(dt.date(2026, 11, 2)) == _u(2026, 11, 2, 22)


def test_every_canonical_day_is_1440_minutes_because_dst_falls_in_the_weekend():
    # the handover expected 1,380 / 1,500-minute days; computing the bounds refuted it
    lengths = {FD.expected_minutes(d)
               for d in FD.trading_days(dt.date(2010, 1, 4), dt.date(2030, 12, 31))}
    assert lengths == {1440}


def test_a_minute_belongs_to_the_day_its_start_falls_in():
    assert FD.trading_day_of(_u(2026, 3, 9, 20, 59)) == dt.date(2026, 3, 9)
    assert FD.trading_day_of(_u(2026, 3, 9, 21, 0)) == dt.date(2026, 3, 10)   # the close opens the next
    assert FD.trading_day_of(_u(2026, 3, 9, 21, 0).timestamp()) == dt.date(2026, 3, 10)
    assert FD.trading_day_of("2026-03-09T12:00:00+00:00") == dt.date(2026, 3, 9)


def test_the_weekend_gap_belongs_to_no_day_and_sunday_1700_opens_monday():
    assert FD.trading_day_of(_u(2026, 3, 6, 22, 0)) is None     # Friday 17:00 NY
    assert FD.trading_day_of(_u(2026, 3, 7, 12, 0)) is None     # Saturday
    assert FD.trading_day_of(_u(2026, 3, 8, 20, 59)) is None    # Sunday 16:59 NY
    assert FD.trading_day_of(_u(2026, 3, 8, 21, 0)) == dt.date(2026, 3, 9)


def test_completeness_is_against_the_close():
    d = dt.date(2026, 7, 1)
    assert not FD.is_complete(d, _u(2026, 7, 1, 20, 59))
    assert FD.is_complete(d, _u(2026, 7, 1, 21, 0))
    assert FD.last_closed_day("2026-10-19T12:00:00+00:00") == dt.date(2026, 10, 16)
    assert FD.last_closed_day("2026-10-19T21:00:00+00:00") == dt.date(2026, 10, 19)


def test_the_comparison_clocks_are_values_and_never_the_convention():
    assert FD.UTC0000.end_utc(dt.date(2026, 3, 9)) == _u(2026, 3, 10, 0)
    assert FD.NY1600.end_utc(dt.date(2026, 7, 1)) == _u(2026, 7, 1, 20)
    assert FD.CANONICAL.label == FD.CONVENTION == "FX-NY1700"
    assert [c.label for c in FD.CANDIDATES] == ["NY1600", "FX-NY1700", "UTC0000"]
    assert FD.trading_day_of(_u(2026, 3, 9, 23, 59), FD.UTC0000) == dt.date(2026, 3, 9)


def test_the_dst_plant_moves_summer_and_its_twin_does_not(monkeypatch):
    summer = dt.date(2026, 7, 1)
    healthy = FD.day_end_utc(summer)
    monkeypatch.setattr(FD, "FIXED_OFFSET_PLANT", -5.0)
    assert FD.day_end_utc(summer) == healthy + dt.timedelta(hours=1)        # RED
    assert FD.day_end_utc(dt.date(2026, 1, 15)) == _u(2026, 1, 15, 22)      # winter agrees


def test_no_wall_clock_is_read():
    src = pathlib.Path(FD.__file__).read_text(encoding="utf-8")
    calls = {n.func.attr for n in ast.walk(ast.parse(src))
             if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
    assert not {"now", "utcnow", "today"} & calls
