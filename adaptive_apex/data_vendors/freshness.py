r"""Is the newest bar the newest bar there SHOULD be?

`HC-DQ-3`. The pin: **"a 200 with a stale newest bar is a finding;
aggregate `n series stale` per vendor, not per series."**

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** the only detector that catches
success-with-stale-content. Every other check asks whether the request
failed; this asks whether it succeeded and returned something old.

**What the system does today in its absence**, measured 2026-09-26 over the
3,087 cache sidecars that carry a readable `fetched_on` and `last`:

      2,869   fresh within three calendar days
        189   **stale by ninety days or more**
         11   31-90 days
         10   8-30 days
          8   4-7 days

The worst are not near-misses. `CHF.US` has a newest bar **9,842 days**
before the day it was fetched — twenty-seven years. `MYR.US` 7,620,
`BRL.US` 6,486. These are dead tickers whose cache still answers, and every
answer is a well-formed 200. Addendum 404 measured the same shape at
Binance: *"a `BREAK` symbol returned HTTP 200, a well-formed non-empty
body, and a newest bar 147 days old."*

NO THRESHOLD IS INVENTED, BECAUSE NONE IS NEEDED
==================================================
The obvious design picks a number of days and calls anything older stale.
That number would be wrong for at least one interval and one venue: three
days is a long gap for 15-minute crypto and no gap at all for a daily
equity series over a bank-holiday weekend.

**So staleness is measured in MISSING BARS against the venue's own
calendar.** The calendar says when the venue was open; the interval says
how many bars that is; the sidecar says how many arrived. A series is
stale when bars that should exist do not, which is a fact rather than a
threshold.

**One bar of tolerance, and it is the estate's own posture rather than a
fudge.** R-TB-4 already excludes the final bar as possibly in-progress —
*"declining to consume a bar whose completeness cannot be established"* —
so a single missing newest bar is indistinguishable from one still open.
Two is not.

AGGREGATED PER VENDOR, NEVER PER SERIES
=========================================
The pin says so and `HC-DQ-4` gives the reason: 3,000 series each filing
their own finding is the low-traffic SLO pathology, and Google's SRE
Workbook prices the outcome — alerts arriving constantly while the SLO is
still met. **One line per vendor, naming the count and the worst case.**
"""

from __future__ import annotations

import datetime as _dt
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from adaptive_apex.runtime.session_calendar import (
    build_default_session_calendar, is_tradeable,
)

#: Bars that may be missing before a series is called stale. ONE, and the
#: reason is R-TB-4's in-progress posture rather than a tolerance chosen to
#: make a number look better.
IN_PROGRESS_BARS = 1

#: Seconds per bar, per declared interval. The sidecar carries the
#: interval; this turns it into a span.
INTERVAL_SECONDS: Dict[str, int] = {
    "15m": 900, "1h": 3600, "4h": 14400, "8h": 28800,
    "1d": 86400, "daily": 86400,
}


@dataclass(frozen=True)
class Freshness:
    symbol: str
    vendor: str
    interval: str
    fetched_on: str
    last_bar: str
    missing_bars: Optional[int]
    reason: str

    @property
    def stale(self) -> bool:
        """Behind by more than the session in progress. The count includes
        the fetch day, and a sidecar carries the fetch DAY, not the time: a
        fetch made before that day's session returns the previous session's
        newest bar and is not stale. One bar of tolerance absorbed that for
        daily bars and not for intraday (2026-10-03, I22: 801 intraday series
        fetched the morning after their newest bar read stale), so the
        tolerance is one session's worth of bars at the series' interval."""
        if self.missing_bars is None:
            return False
        seconds = INTERVAL_SECONDS.get(self.interval)
        per_day = max(1, 86400 // seconds) if seconds else 1
        return self.missing_bars > max(IN_PROGRESS_BARS, per_day)


def _date(value: object) -> Optional[_dt.date]:
    try:
        return _dt.date.fromisoformat(str(value)[:10])
    except Exception:
        return None


def _trading_days(venue_open, start: _dt.date, end: _dt.date) -> int:
    """Days between, counting only those the venue's calendar calls open.

    A crypto venue is always open, so this is the calendar gap. An equity
    venue's weekend and holidays fall out for free, which is the whole
    reason the calendar is consulted rather than a weekday rule applied.
    """
    days = 0
    cursor = start + _dt.timedelta(days=1)
    while cursor <= end:
        if venue_open(cursor):
            days += 1
        cursor += _dt.timedelta(days=1)
    return days


def assess(sidecar: dict, calendar=None, *, as_of=None) -> Freshness:
    """One sidecar to a freshness reading.

    `missing_bars=None` means UNMEASURABLE — an unreadable date or an
    interval with no declared span. **Never zero**: a series whose
    freshness could not be computed has not been shown fresh.
    """
    symbol = str(sidecar.get("symbol", "?"))
    vendor = str(sidecar.get("vendor", "?"))
    interval = str(sidecar.get("interval") or "1d")
    fetched = _date(sidecar.get("fetched_on"))
    last = _date(sidecar.get("last"))

    if fetched is None or last is None:
        return Freshness(symbol, vendor, interval,
                         str(sidecar.get("fetched_on")),
                         str(sidecar.get("last")), None,
                         "UNMEASURABLE: fetched_on or last is unreadable")
    query_day = fetched if as_of is None else _date(as_of)
    if query_day is None:
        return Freshness(symbol, vendor, interval, str(fetched), str(last),
                         None, "UNMEASURABLE: explicit query day is unreadable")
    if query_day < fetched:
        return Freshness(
            symbol, vendor, interval, str(fetched), str(last), None,
            f"UNMEASURABLE: query day {query_day} precedes fetched_on {fetched}")
    seconds = INTERVAL_SECONDS.get(interval)
    if seconds is None:
        return Freshness(symbol, vendor, interval, str(fetched), str(last),
                         None, f"UNMEASURABLE: interval {interval!r} has no "
                               "declared span")

    cal = calendar or build_default_session_calendar()
    venue = str(sidecar.get("venue") or ("kraken" if symbol.upper()
                                         .endswith((".CC", "-USD.CC"))
                                         else "ibkr"))

    def venue_open(day: _dt.date) -> bool:
        # DEFECT FOUND BY WIRING THIS NIGHTLY (I22, 2026-10-03): the day was
        # probed at 12:00 UTC only, and the US session opens at 13:30 UTC,
        # so every equity day read CLOSED, every equity series had zero
        # missing bars, and no `.US` ticker could ever be stale - the 189
        # the first measurement counted were all crypto. A day is open when
        # ANY probe across it finds the venue tradeable.
        try:
            for hour in (2, 8, 12, 14, 16, 20):
                moment = _dt.datetime.combine(
                    day, _dt.time(hour, 0), tzinfo=_dt.timezone.utc)
                if is_tradeable(cal.state_for(venue, moment)):
                    return True
            return False
        except Exception:
            return day.weekday() < 5

    open_days = _trading_days(venue_open, last, query_day)
    bars_per_day = max(1, 86400 // seconds)
    missing = open_days * bars_per_day
    return Freshness(
        symbol, vendor, interval, str(fetched), str(last), missing,
        f"{open_days} trading day(s) between the newest bar and query day "
        f"{query_day} ({fetched_on_text(fetched)}), {bars_per_day} bar(s) "
        f"per day at {interval}")


def fetched_on_text(fetched: _dt.date) -> str:
    """The provenance clause kept beside a query-day freshness result."""
    return f"sidecar fetched_on {fetched}"


def not_a_series(sidecar: dict) -> Optional[str]:
    """Why this sidecar is no price series of its own, from its OWN record; None if it is one
    (F14 / CL-532). A folder name is not read: the record says what the file is."""
    if sidecar.get("endpoint"):
        return f"a {sidecar['endpoint']} record"
    if str(sidecar.get("role") or "").startswith("PRE-SAMPLE"):
        return "a pre-sample block"
    if sidecar.get("companion_of"):
        return "a companion of a series already counted"
    return None


def scan(cache_dir: str = "data/cache", calendar=None,
         not_series: Optional[dict] = None, *, as_of=None) -> List[Freshness]:
    """Every PRICE SERIES sidecar with a readable pair. Reads; decides nothing else.
    `not_series`, when given, is filled with how many sidecars were passed over, and why."""
    out: List[Freshness] = []
    root = Path(cache_dir)
    if not root.is_dir():
        return out
    for path in sorted(root.rglob("*.provenance.json")):
        try:
            from adaptive_apex.runtime.durable_replace import read_shared_text  # CL-351: shares delete
            sidecar = json.loads(read_shared_text(path, encoding="utf-8"))
        except Exception:
            continue
        why = not_a_series(sidecar)
        if why is not None:
            if not_series is not None:
                not_series[why] = not_series.get(why, 0) + 1
            continue
        if "fetched_on" in sidecar and "last" in sidecar:
            out.append(assess(sidecar, calendar, as_of=as_of))
    return out


def by_vendor(readings: Iterable[Freshness]) -> Dict[str, dict]:
    """`n series stale` per vendor — the aggregation the pin requires.

    Per series would be 3,000 findings for one condition, which is the
    low-traffic SLO pathology `HC-DQ-4` names.
    """
    out: Dict[str, dict] = {}
    for r in readings:
        row = out.setdefault(r.vendor, {"series": 0, "stale": 0,
                                        "unmeasurable": 0, "worst": None})
        row["series"] += 1
        if r.missing_bars is None:
            row["unmeasurable"] += 1
            continue
        if r.stale:
            row["stale"] += 1
            worst = row["worst"]
            if worst is None or r.missing_bars > worst.missing_bars:
                row["worst"] = r
    return out


def freshness_line(summary: Dict[str, dict]) -> str:
    """One line, per vendor, naming the worst case so it can be chased."""
    if not summary:
        return "FRESHNESS (HC-DQ-3): no sidecar carried a readable pair"
    bits = []
    for vendor in sorted(summary):
        row = summary[vendor]
        worst = row["worst"]
        tail = (f", worst {worst.symbol} missing {worst.missing_bars} bar(s)"
                if worst else "")
        bits.append(f"{vendor}: {row['stale']}/{row['series']} stale"
                    f"{tail}, {row['unmeasurable']} unmeasurable")
    return ("FRESHNESS (HC-DQ-3): " + "; ".join(bits)
            + ". Counted in MISSING BARS against each venue's own calendar, "
              "not in days — and aggregated per vendor, never per series.")
