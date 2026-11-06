r"""HC-DQ-3: the newest bar, against the venue's own calendar.

Register row D02. The pin: **"a 200 with a stale newest bar is a finding;
aggregate `n series stale` per vendor, not per series."**

THE ONLY DETECTOR THAT CATCHES SUCCESS-WITH-STALE-CONTENT
===========================================================
Every other check asks whether the request failed. This asks whether it
succeeded and returned something old. Measured 2026-09-26 over the 3,087
cache sidecars carrying a readable pair: **189 are stale by ninety days or
more**, the worst being `CHF.US` with a newest bar 9,842 days — twenty-seven
years — before the day it was fetched. Every one of those is a well-formed
200.

NO THRESHOLD IS INVENTED
==========================
A day count would be wrong for at least one interval and one venue. Three
days is a long gap for 15-minute crypto and no gap at all for a daily
equity series over a bank-holiday weekend, so staleness is counted in
MISSING BARS against the calendar — a fact rather than a threshold.
"""

from __future__ import annotations

import json

import pytest

from adaptive_apex.data_vendors.freshness import (
    IN_PROGRESS_BARS, INTERVAL_SECONDS, assess, by_vendor, freshness_line,
    scan,
)


def _side(**kw) -> dict:
    base = dict(symbol="BTC-USD.CC", vendor="binance-public-klines",
                interval="1d", fetched_on="2026-09-25", last="2026-09-25",
                venue="kraken")
    base.update(kw)
    return base


# --------------------------------------------------------------------------
# THE CALENDAR IS THE POINT
# --------------------------------------------------------------------------

def test_an_equity_gap_over_a_weekend_is_not_staleness():
    """**What a day-count threshold would get wrong.**

    Friday 2026-07-31 to Monday 2026-08-03 is three calendar days and ONE
    trading day — the Monday the fetch was made on, whose session may not
    have closed. A three-day rule would file a finding on a series that
    missed nothing.

    Corrected 2026-10-03 (I22): this test read ``missing_bars == 0`` and
    passed only because the venue-open probe looked at 12:00 UTC, before the
    US open, so Monday read CLOSED — the defect that made every equity
    series unmeasurable. The count includes the fetch day (the crypto twin
    below pins three bars for the same dates), so the Monday is the one bar,
    and it is the session in progress, not staleness.
    """
    r = assess(_side(symbol="AMD.US", vendor="EODHD", venue="ibkr",
                     interval="1d", last="2026-07-31",
                     fetched_on="2026-08-03"))
    assert r.missing_bars == 1
    assert r.stale is False


def test_the_same_gap_on_an_always_open_venue_is_staleness():
    """Crypto does not close, so three days is three days of bars."""
    r = assess(_side(interval="1d", last="2026-07-31",
                     fetched_on="2026-08-03"))
    assert r.missing_bars == 3
    assert r.stale is True


def test_the_interval_scales_the_count():
    """15-minute bars: three days is 288 of them, not 3."""
    r = assess(_side(interval="15m", last="2026-09-22",
                     fetched_on="2026-09-25"))
    assert r.missing_bars == 3 * 96
    assert r.stale is True


# --------------------------------------------------------------------------
# THE TOLERANCE, AND WHERE IT COMES FROM
# --------------------------------------------------------------------------

def test_one_missing_bar_is_tolerated_as_possibly_in_progress():
    """R-TB-4's posture, not a fudge: the estate already excludes the final
    bar, *"declining to consume a bar whose completeness cannot be
    established"*. One missing newest bar is indistinguishable from one
    still open. Two is not."""
    assert IN_PROGRESS_BARS == 1
    one = assess(_side(interval="1d", last="2026-09-24",
                       fetched_on="2026-09-25"))
    assert one.missing_bars == 1 and one.stale is False
    two = assess(_side(interval="1d", last="2026-09-23",
                       fetched_on="2026-09-25"))
    assert two.missing_bars == 2 and two.stale is True


def test_a_current_series_is_not_stale():
    """The positive control. A detector that flags everything is not one."""
    r = assess(_side(last="2026-09-25", fetched_on="2026-09-25"))
    assert r.missing_bars == 0 and r.stale is False


def test_an_abandoned_sidecar_ages_to_the_explicit_query_day():
    """CL-531: `fetched_on` is provenance, not an immortal check day.

    The same successful crypto fetch is current on its own day and stale when
    queried three open days later.  The clock is threaded; this test never
    reads today from the environment.
    """
    side = _side(last="2026-09-25", fetched_on="2026-09-25")
    then = assess(side, as_of="2026-09-25")
    later = assess(side, as_of="2026-09-28")
    assert then.missing_bars == 0 and then.stale is False
    assert later.missing_bars == 3 and later.stale is True
    assert "query day 2026-09-28" in later.reason


# --------------------------------------------------------------------------
# UNMEASURABLE IS NEVER FRESH
# --------------------------------------------------------------------------

def test_an_unreadable_date_is_unmeasurable_not_zero():
    """A series whose freshness could not be computed has not been shown
    fresh, and reporting 0 would say exactly that."""
    r = assess(_side(last="not a date"))
    assert r.missing_bars is None and r.stale is False
    assert "UNMEASURABLE" in r.reason


def test_an_undeclared_interval_is_unmeasurable():
    r = assess(_side(interval="3w"))
    assert r.missing_bars is None
    assert "no declared span" in r.reason
    assert "3w" not in INTERVAL_SECONDS


# --------------------------------------------------------------------------
# AGGREGATED PER VENDOR, NEVER PER SERIES
# --------------------------------------------------------------------------

def test_the_summary_is_per_vendor_not_per_series():
    """3,000 series each filing their own finding is the low-traffic SLO
    pathology HC-DQ-4 names."""
    readings = [
        assess(_side(symbol="A", last="2026-01-01")),
        assess(_side(symbol="B", last="2026-09-25")),
        assess(_side(symbol="C", vendor="EODHD", venue="ibkr",
                     last="2026-01-01")),
        assess(_side(symbol="D", last="bad")),
    ]
    summary = by_vendor(readings)
    assert set(summary) == {"binance-public-klines", "EODHD"}
    assert summary["binance-public-klines"]["series"] == 3
    assert summary["binance-public-klines"]["stale"] == 1
    assert summary["binance-public-klines"]["unmeasurable"] == 1


def test_the_summary_names_the_worst_case_so_it_can_be_chased():
    """A count with no example is a number nobody can act on."""
    readings = [assess(_side(symbol="MILD", last="2026-09-20")),
                assess(_side(symbol="DEAD", last="1999-01-01"))]
    worst = by_vendor(readings)["binance-public-klines"]["worst"]
    assert worst.symbol == "DEAD"


def test_the_report_line_states_how_staleness_was_counted():
    line = freshness_line(by_vendor(
        [assess(_side(symbol="DEAD", last="1999-01-01"))]))
    assert "1/1 stale" in line and "DEAD" in line
    assert "MISSING BARS" in line
    assert "per vendor, never per series" in line


def test_an_empty_summary_says_so_rather_than_reading_clean():
    assert "no sidecar" in freshness_line({})


# --------------------------------------------------------------------------
# THE REAL CACHE — the probe must fire on data that exists
# --------------------------------------------------------------------------

def test_the_scan_finds_the_estates_own_stale_series():
    """**The zero is worth nothing unless the scan reaches real data.**

    Measured: 189 series stale by ninety days or more, including a
    twenty-seven-year-old one. If this ever reads clean, check the scan
    before believing the estate.
    """
    readings = scan()
    if not readings:
        pytest.skip("no cache sidecars present in this environment")
    assert len(readings) > 1000
    summary = by_vendor(readings)
    assert sum(v["stale"] for v in summary.values()) > 0, (
        "the scan reached the cache and found nothing stale, which "
        "contradicts the 2026-09-26 measurement — check the scan")


def test_the_scan_tolerates_a_missing_directory():
    assert scan(cache_dir="does/not/exist") == []
