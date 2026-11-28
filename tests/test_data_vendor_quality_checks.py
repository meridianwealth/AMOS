"""Bad-tick outlier flagging and reconciliation coverage checks — both
re-runnable, not one-time verifications limited to the three named
historical sample-pull cases.
"""

from __future__ import annotations

from datetime import date

from adaptive_apex.data_vendors.base import CanonicalBar
from adaptive_apex.data_vendors.quality_checks import (
    flag_return_outliers,
    reconcile_coverage,
)

VENDOR = "eodhd"


def _bar(symbol: str, d: date, close: float) -> CanonicalBar:
    return CanonicalBar(
        symbol=symbol, date=d, open=close, high=close, low=close, close=close,
        adjusted_close=close, volume=1000.0, source_vendor=VENDOR,
    )


# ---- bad-tick outlier flagging ----------------------------------------

def test_a_misplaced_decimal_is_flagged_as_an_outlier():
    bars = [
        _bar("AAPL", date(2020, 1, 1), 150.0),
        _bar("AAPL", date(2020, 1, 2), 15.0),   # decimal moved, 90% drop
    ]
    outliers = flag_return_outliers(bars)
    assert len(outliers) == 1
    assert outliers[0].date == date(2020, 1, 2)


def test_a_zero_price_tick_is_flagged():
    bars = [
        _bar("AAPL", date(2020, 1, 1), 150.0),
        _bar("AAPL", date(2020, 1, 2), 0.0),
    ]
    outliers = flag_return_outliers(bars)
    assert len(outliers) == 1


def test_normal_daily_moves_are_not_flagged():
    bars = [
        _bar("AAPL", date(2020, 1, 1), 150.0),
        _bar("AAPL", date(2020, 1, 2), 152.0),
        _bar("AAPL", date(2020, 1, 3), 148.5),
    ]
    assert flag_return_outliers(bars) == []


def test_a_genuine_split_sized_move_would_be_flagged_on_raw_close_alone():
    """Documents the intended scope boundary: this check runs against raw
    `close` values as stored, so a genuine split shows up as an "outlier"
    unless the caller runs it against reconstructed data instead. Flagging
    this explicitly rather than silently special-casing splits inside a
    check whose whole point is not knowing in advance what's legitimate."""
    bars = [
        _bar("AAPL", date(2020, 8, 28), 499.23),
        _bar("AAPL", date(2020, 8, 31), 127.58),   # the actual 2020 4-for-1 split
    ]
    outliers = flag_return_outliers(bars)
    assert len(outliers) == 1


def test_empty_bar_list_flags_nothing():
    assert flag_return_outliers([]) == []


# ---- reconciliation -----------------------------------------------------

def test_no_stored_data_is_flagged():
    findings = reconcile_coverage("AAPL", [], date(1990, 1, 1), date(2026, 1, 1))
    assert any(f.kind == "no_data" for f in findings)


def test_missing_historical_backfill_is_flagged():
    stored = [_bar("AAPL", date(2015, 1, 1), 100.0)]
    findings = reconcile_coverage("AAPL", stored, date(1990, 1, 1), date(2015, 1, 1))
    assert any(f.kind == "missing_historical_data" for f in findings)


def test_stale_refresh_is_flagged_as_missing_recent_data():
    stored = [_bar("AAPL", date(2026, 1, 1), 100.0)]
    findings = reconcile_coverage("AAPL", stored, date(1990, 1, 1), date(2026, 6, 1))
    assert any(f.kind == "missing_recent_data" for f in findings)


def test_fully_covered_range_produces_no_findings():
    stored = [_bar("AAPL", date(2026, 1, 1), 100.0), _bar("AAPL", date(2026, 1, 2), 101.0)]
    findings = reconcile_coverage("AAPL", stored, date(2026, 1, 1), date(2026, 1, 2))
    assert findings == []


def test_a_long_interior_gap_is_flagged():
    stored = [
        _bar("AAPL", date(2026, 1, 1), 100.0),
        _bar("AAPL", date(2026, 2, 1), 105.0),   # a month with no bars in between
    ]
    findings = reconcile_coverage("AAPL", stored, date(2026, 1, 1), date(2026, 2, 1))
    assert any(f.kind == "interior_gap" for f in findings)


def test_a_normal_weekend_gap_is_not_flagged_as_interior_gap():
    stored = [
        _bar("AAPL", date(2026, 1, 2), 100.0),   # Friday
        _bar("AAPL", date(2026, 1, 5), 101.0),   # Monday
    ]
    findings = reconcile_coverage("AAPL", stored, date(2026, 1, 2), date(2026, 1, 5))
    assert findings == []


def test_reconciliation_is_re_runnable_pure_function_over_the_same_input():
    stored = [_bar("AAPL", date(2026, 1, 1), 100.0)]
    first = reconcile_coverage("AAPL", stored, date(1990, 1, 1), date(2026, 6, 1))
    second = reconcile_coverage("AAPL", stored, date(1990, 1, 1), date(2026, 6, 1))
    assert first == second
