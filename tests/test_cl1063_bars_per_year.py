"""F217 / CL-1063: the loop's annualisation counts a sub-day series' OWN bars per year, never 24/7 for a
session venue.

Plant (RED on HEAD): a US-equity-shaped 1h series, 7 bars a date on 252 dates a year, read 8,760 bars a year
from `BARS_PER_YEAR`; it must read its own 1,764. Twin (GREEN, same path): a 24/7 crypto 1h series reads
8,760 exactly, as before. 1d keeps the table's 252 convention.
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import inspect
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def _lb():
    if "loop_background_cl1063" in sys.modules:
        return sys.modules["loop_background_cl1063"]
    spec = importlib.util.spec_from_file_location("loop_background_cl1063", REPO / "scripts" / "loop_background.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["loop_background_cl1063"] = mod
    spec.loader.exec_module(mod)
    return mod


def _session_1h(years: int = 3):
    """7 bars a weekday (13:30 to 19:30), 252 weekdays a year from 2021-01-04."""
    out, d, per_year = [], dt.date(2021, 1, 4), {}
    while d.year < 2021 + years:
        if d.weekday() < 5 and per_year.get(d.year, 0) < 252:
            per_year[d.year] = per_year.get(d.year, 0) + 1
            for h in range(7):
                out.append((f"{d.isoformat()} {13 + h:02d}:30", 100.0 + h))
        d += dt.timedelta(days=1)
    return out


def _crypto_1h(years: int = 3):
    out, t = [], dt.datetime(2021, 1, 1)
    while t.year < 2021 + years:
        out.append((t.strftime("%Y-%m-%d %H:%M"), 100.0))
        t += dt.timedelta(hours=1)
    return out


def test_plant_a_session_hours_series_reads_its_own_bars_per_year_not_24_7():
    lb = _lb()
    assert lb.series_bars_per_year(_session_1h(), "1h") == 7 * 252


def test_twin_a_24_7_series_reads_the_table_value_exactly():
    lb = _lb()
    assert lb.series_bars_per_year(_crypto_1h(), "1h") == lb.BARS_PER_YEAR["1h"] == 8760


def test_daily_keeps_the_252_convention():
    lb = _lb()
    daily = [(f"2021-01-{d:02d}", 1.0) for d in range(1, 29)]
    assert lb.series_bars_per_year(daily, "1d") == 252


def test_a_series_with_no_full_calendar_year_reads_the_table_never_a_guess():
    lb = _lb()
    short = _session_1h(years=1)[:7 * 100]
    assert lb.series_bars_per_year(short, "1h") == lb.BARS_PER_YEAR["1h"]


def test_run_cell_pipeline_hands_the_measured_figure_not_the_table():
    lb = _lb()
    src = inspect.getsource(lb.run_cell_pipeline)
    assert "BARS_PER_YEAR[hunt_iv]" not in src
    assert "series_bars_per_year(" in src


@pytest.mark.parametrize("iv", ["15m", "4h", "8h"])
def test_never_above_the_24_7_count(iv):
    lb = _lb()
    assert lb.series_bars_per_year(_crypto_1h(), iv) <= lb.BARS_PER_YEAR[iv]
