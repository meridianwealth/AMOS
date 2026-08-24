"""FRED macro series — free, public, and refused when short.

**THE GAP, NAMED BEFORE THE BUILD (R3).** No macro series reaches Apex at all.
Eight library strategies condition on one — VIX level, VIX term structure,
credit spreads, breakevens, policy-rate differentials — and S054's own
feasibility cell names two by id: *"REQUIRES TWO FRED SERIES (VIXCLS,
BAMLH0A0HYM2)"*. Nothing fetches either.

**What Apex does in its absence:** a strategy whose entry is "VIX > 30" or
"risk-off trigger" has no input, so it cannot be tested at all. Not scored
badly — not runnable.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT REFUSES A WINDOW SHORTER THAN THE ONE ASKED FOR.** This is the whole
reason the module is shaped as it is. Fetching the seven series we need on
2026-08-22 returned deep history for six — VIXCLS from 1990, DFF from 1954 —
and **785 observations starting 2023-08-25 for BAMLH0A0HYM2**, a series whose
real history begins in 1996. The default CSV window truncated it silently. Had
that reached a backtest, S054 would have been "tested" over three years of
credit-spread history without anyone noticing: arithmetically fine, and a
different question from the one asked.

So `observation_start` is REQUIRED, and the returned window is checked against
it. A short answer raises rather than returning.

**MISSING VALUES ARE `None`, NEVER ZERO.** FRED encodes a missing observation
as `"."`. A credit spread of 0.0 is a market with no risk premium; a missing
one is a day nobody measured. Coercing the first into the second would be
invisible and would flatter every risk-off signal in the library.

**FREQUENCY IS DECLARED, NOT INFERRED.** CPIAUCSL is monthly and VIXCLS is
daily. Joining them to daily bars means forward-filling the monthly one, which
is a modelling decision — so the frequency travels with the series and the
caller has to decide, rather than a join deciding for them.

**NO API KEY, AND THAT IS RECORDED RATHER THAN ASSUMED.** The `fredgraph.csv`
endpoint is public. A reader looking for where the credential is handled
should find, here, that there is not one.

DETERMINISM
===========
No clock. `observation_start` and `observation_end` are threaded by the
caller; nothing is read off the wall clock. No randomness.

SOURCE
======
Federal Reserve Bank of St. Louis, FRED. Series ids are the publisher's own.
"""

from __future__ import annotations

import csv
import io
import urllib.request
from dataclasses import dataclass
from typing import Optional, Sequence

#: The public CSV endpoint. No key, no account, no contract.
FREDGRAPH_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv"


class FredError(Exception):
    """A FRED fetch could not be answered as asked."""


class FredSeriesTruncated(FredError):
    """The returned window is shorter than the one requested.

    Its own exception type because it is the failure this module exists to
    catch, and a caller may reasonably want to distinguish "the publisher has
    less history than you thought" from "the request was malformed".
    """


class FredSeriesAbsent(FredError):
    """No such series, or it returned nothing."""


#: The series the library's macro strategies name, with what each is for.
#: **Declared rather than free-form**: a typo'd series id returns a valid CSV
#: for a different quantity, which is a silent substitution no test catches.
#:
#: R1 — BASIS: primary source cited. Ids are FRED's own; the strategy
#: attributions are from the scorecard's `Feasibility 3` column and this
#: session's classification of the 244.
KNOWN_SERIES = {
    "VIXCLS": ("daily", "CBOE Volatility Index — S248, S249, S054"),
    "VXVCLS": ("daily", "CBOE 3-Month VIX — term structure, S249"),
    "BAMLH0A0HYM2": ("daily", "ICE BofA US High Yield OAS — S052, S054"),
    "T10YIE": ("daily", "10-Year Breakeven Inflation — S201, S103, S133, S134"),
    "T10Y2Y": ("daily", "10Y minus 2Y Treasury — yield curve"),
    "DFF": ("daily", "Effective Federal Funds Rate — S037"),
    "CPIAUCSL": ("monthly", "CPI, All Urban Consumers — inflation strategies"),
}


@dataclass(frozen=True)
class MacroSeries:
    """One FRED series over one requested window."""

    series_id: str
    frequency: str
    #: date -> value. Missing observations are ABSENT from this mapping
    #: rather than present as None, so `len()` is the count of real
    #: measurements and a caller cannot iterate past a hole by accident.
    observations: dict
    #: Dates FRED returned with no value. Kept, because "the publisher
    #: reported a gap" is evidence and losing it makes the gap look like
    #: something nobody asked about.
    missing: tuple
    requested_start: str
    requested_end: Optional[str]

    @property
    def first(self) -> Optional[str]:
        return min(self.observations) if self.observations else None

    @property
    def last(self) -> Optional[str]:
        return max(self.observations) if self.observations else None

    def values_between(self, start: str, end: str) -> list:
        return [self.observations[d] for d in sorted(self.observations)
                if start <= d <= end]

    def summary(self) -> str:
        return (f"{self.series_id} [{self.frequency}] "
                f"{len(self.observations)} obs {self.first} -> {self.last}"
                + (f", {len(self.missing)} reported gaps" if self.missing else ""))


def _days_between(earlier: str, later: str) -> int:
    """Calendar days between two ISO dates. Zero when `later` is not after."""
    from datetime import date

    def _d(v):
        y, m, d = (int(x) for x in v.split("-"))
        return date(y, m, d)

    delta = (_d(later) - _d(earlier)).days
    return max(0, delta)


def _fetch_csv(url: str, timeout: float) -> list:
    with urllib.request.urlopen(url, timeout=timeout) as response:
        text = response.read().decode()
    return list(csv.reader(io.StringIO(text)))


def fetch_series(series_id: str, *, observation_start: str,
                 observation_end: Optional[str] = None,
                 timeout: float = 30.0,
                 opener=None) -> MacroSeries:
    """Fetch one series over an EXPLICIT window.

    `observation_start` is required and is checked against what came back —
    see the module note on BAMLH0A0HYM2. `opener` is injected for tests so the
    parsing and truncation logic can be exercised without a network.
    """
    if not observation_start:
        raise FredError(
            f"{series_id}: observation_start is required. The endpoint's "
            "default window silently truncates some series, and a caller who "
            "did not name a start cannot be told their history is short.")

    freq = KNOWN_SERIES.get(series_id, (None, None))[0]
    if freq is None:
        raise FredError(
            f"{series_id} is not in KNOWN_SERIES. A mistyped id returns a "
            "valid CSV for a different quantity, which is a silent "
            "substitution — add it deliberately, with what it is for.")

    params = [f"id={series_id}", f"cosd={observation_start}"]
    if observation_end:
        params.append(f"coed={observation_end}")
    url = f"{FREDGRAPH_CSV}?{'&'.join(params)}"

    rows = (opener or _fetch_csv)(url, timeout)
    if len(rows) < 2:
        raise FredSeriesAbsent(f"{series_id}: FRED returned no observations")

    observations, missing = {}, []
    for row in rows[1:]:
        if len(row) < 2 or not row[0]:
            continue
        date, raw = row[0].strip(), row[1].strip()
        # **`.` IS FRED'S MISSING MARKER.** Never 0.0 — see the module note.
        if raw in ("", "."):
            missing.append(date)
            continue
        try:
            observations[date] = float(raw)
        except ValueError:
            missing.append(date)

    if not observations:
        raise FredSeriesAbsent(
            f"{series_id}: every returned row was a gap over "
            f"{observation_start}..{observation_end or 'today'}")

    # **THE TOLERANCE, AND WHY IT IS NOT ZERO.** The first draft refused
    # whenever the earliest observation post-dated the requested start, and
    # against live FRED it fired on VIXCLS asked from 2006-01-01: the first
    # TRADING day was 2006-01-03, because 1 Jan was a Sunday and 2 Jan the
    # observed holiday. That is a market closure, not a truncation, and a
    # guard that cannot tell them apart fires on every request that names a
    # calendar date rather than a session.
    #
    # Frequency-aware because the closure a series can legitimately skip
    # depends on it: a daily series can miss a long weekend, a monthly one
    # cannot report before its next period.
    #
    # R1 — BASIS: chosen a priori. 10 days covers any exchange holiday run;
    # 40 covers a monthly series requested mid-period. Neither is measured,
    # and neither needs to be: they separate "a few sessions" from "years",
    # which is the only distinction being drawn.
    tolerance_days = 40 if freq == "monthly" else 10
    first = min(observations)
    if _days_between(observation_start, first) > tolerance_days:
        raise FredSeriesTruncated(
            f"{series_id}: asked from {observation_start}, earliest returned "
            f"is {first} — a gap of "
            f"{_days_between(observation_start, first)} days against a "
            f"{tolerance_days}-day tolerance, {len(observations)} "
            f"observations. Either the "
            "publisher's history genuinely starts later, or the window was "
            "truncated. **Do not proceed on the short window**: a backtest "
            "over it answers a different question from the one asked. Confirm "
            "the series' real start, then request from there deliberately.")

    return MacroSeries(series_id=series_id, frequency=freq,
                       observations=observations, missing=tuple(missing),
                       requested_start=observation_start,
                       requested_end=observation_end)


def fetch_many(series_ids: Sequence[str], *, observation_start: str,
               observation_end: Optional[str] = None,
               timeout: float = 30.0, opener=None) -> dict:
    """Fetch several series over one window.

    **Failures are raised, not collected.** A partial macro panel is the
    shape that produces a strategy conditioned on a signal that was absent
    for half the window, which reads as the signal never firing.
    """
    return {sid: fetch_series(sid, observation_start=observation_start,
                              observation_end=observation_end,
                              timeout=timeout, opener=opener)
            for sid in series_ids}
