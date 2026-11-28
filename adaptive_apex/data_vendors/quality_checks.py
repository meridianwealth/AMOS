"""
Ongoing data-quality checks — re-runnable, not one-off verifications done
only at initial backfill. Two distinct concerns:

  * `flag_return_outliers` — bad-tick detection (a misplaced decimal, a
    zero where a price should be). Real risk on every incremental daily
    update, not just the three named historical sample-pull cases.
  * `reconcile_coverage` — catches silent drift between what's stored and
    what the vendor currently reports as available. Meant to be re-run on
    a schedule as the pipeline does ongoing refreshes, not just checked
    once at ingest.

Neither of these enforces anything by itself (unlike `storage.py`'s
overwrite-anomaly guard, which blocks a bad write outright) — they surface
findings for a human or a calling job to act on, same spirit as the cost
registry's `stated_gaps`: declared, not silently absorbed.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

from .base import CanonicalBar

DEFAULT_RETURN_OUTLIER_THRESHOLD = 0.5   # 50% day-over-day move
DEFAULT_GAP_TOLERANCE_DAYS = 5


@dataclass(frozen=True)
class ReturnOutlier:
    symbol: str
    date: date
    prior_close: float
    close: float
    pct_change: float


def flag_return_outliers(
    bars: list, threshold: float = DEFAULT_RETURN_OUTLIER_THRESHOLD
) -> list:
    """Day-over-day |return| > threshold, across the full stored series.
    Pure function over already-fetched bars — callable on every ingest,
    and just as validly re-run later against the whole stored history."""
    if not bars:
        return []
    ordered = sorted(bars, key=lambda b: b.date)
    flags = []
    for prev, cur in zip(ordered, ordered[1:]):
        if prev.close <= 0:
            continue
        pct = (cur.close - prev.close) / prev.close
        if abs(pct) > threshold:
            flags.append(
                ReturnOutlier(
                    symbol=cur.symbol, date=cur.date,
                    prior_close=prev.close, close=cur.close, pct_change=pct,
                )
            )
    return flags


@dataclass(frozen=True)
class ReconciliationFinding:
    kind: str      # "no_data" | "missing_historical_data" | "missing_recent_data" | "interior_gap" | "row_count_mismatch"
    detail: str


def _weekdays_between(start: date, end: date) -> int:
    days = (end - start).days
    return sum(1 for i in range(days + 1) if (start + timedelta(days=i)).weekday() < 5)


def _interior_gaps(dates: list, tolerance_days: int) -> list:
    gaps = []
    for prev, cur in zip(dates, dates[1:]):
        weekdays_missing = _weekdays_between(prev, cur) - 1  # exclude both endpoints
        if weekdays_missing > tolerance_days:
            gaps.append((prev, cur, weekdays_missing))
    return gaps


def reconcile_coverage(
    symbol: str,
    stored_bars: list,
    vendor_first_available: Optional[date],
    vendor_last_available: Optional[date],
    gap_tolerance_days: int = DEFAULT_GAP_TOLERANCE_DAYS,
) -> list:
    """Compare what's stored against what the vendor currently reports as
    available. Re-runnable on a schedule as ongoing refreshes happen — not
    a one-time initial-ingest check.

    `vendor_first_available`/`vendor_last_available` are supplied by the
    caller (typically the earliest/latest date the adapter's own fetch
    reports being able to return for this symbol right now) rather than
    fetched inside this function, so this stays a pure, fast, easily-tested
    comparison rather than a network call.
    """
    findings = []
    if not stored_bars:
        findings.append(ReconciliationFinding("no_data", f"{symbol}: nothing stored"))
        return findings

    stored_dates = sorted(b.date for b in stored_bars)

    if vendor_first_available is not None:
        gap = (stored_dates[0] - vendor_first_available).days
        if gap > gap_tolerance_days:
            findings.append(ReconciliationFinding(
                "missing_historical_data",
                f"{symbol}: vendor reports data back to {vendor_first_available}, "
                f"but stored history only starts {stored_dates[0]} "
                f"({gap} days of history not yet pulled)",
            ))

    if vendor_last_available is not None:
        gap = (vendor_last_available - stored_dates[-1]).days
        if gap > gap_tolerance_days:
            findings.append(ReconciliationFinding(
                "missing_recent_data",
                f"{symbol}: vendor reports data through {vendor_last_available}, "
                f"but stored history ends {stored_dates[-1]} "
                f"({gap} days behind — refresh is overdue)",
            ))

    for prev, cur, missing in _interior_gaps(stored_dates, gap_tolerance_days):
        findings.append(ReconciliationFinding(
            "interior_gap",
            f"{symbol}: {missing} weekday bars missing between {prev} and {cur}",
        ))

    return findings
