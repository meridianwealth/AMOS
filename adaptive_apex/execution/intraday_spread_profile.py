"""Observed spread conditioned on the time of day — E2-3, open item #57.

Built 2026-08-07. E2-3's hazard, in the scenario's own words:

> *"A constant figure makes mid-session trades look expensive and open and
> close trades look cheap — biasing execution toward exactly the worst
> moments."*

Apex's cost registry has no intraday dimension: a schedule resolves per
(instrument, venue, account_class, date), so every moment in a session returns
the identical figure. This module is the missing dimension, built as a
**measurement record** and deliberately **not** as a pricing input. Why it stops
short of pricing is the whole of `WHY THIS DOES NOT SET A COST` below.

WHAT #57 GOT WRONG, CORRECTED HERE
-----------------------------------
Open item #57 states that *"Apex has measured no intraday spreads"*. **That is
false and was written without reading the data.** `data/market_events_*.jsonl`
holds **51,044 timestamped quotes with a real `spread_bps` on every one**, from
three capture runs spanning six UTC dates in April 2026 and covering all 24
hours. The measurement exists.

What is true is narrower and is the actual blocker: **the observations are from
`coinbase`, a venue Apex de-registered on 2026-07-29** because it "was never
costed under M4" (`execution/fees.py`). Apex executes BTC-USD on `kraken`. A
spread observed at one venue is not evidence about cost at another, so these
observations cannot price anything Apex does — which is a different and much
more fixable problem than having no data.

*(This is the second finding raised on an unread primary source, after #55.
The rule from that one — read the clause that sets the criterion before
raising a finding about it — applies to data files too.)*

WHY A 24-HOUR VENUE HAS NO OPEN, MID OR CLOSE
----------------------------------------------
E2-3's stressor is defined against a **session**: open, mid-session, close. A
continuous venue has none of the three, so this module refuses to label crypto
observations with session phases and records them on a `UTC_HOUR` basis
instead. The two bases are kept distinct and a profile states which it carries.

**This refusal is deliberate and it is what keeps the module honest.** The
measured data does show structure — pooled hourly p99 runs from 0.069 bps at
10:00 UTC to 0.622 bps at 22:00 UTC, **9.0x**, clustering around the US equity
session. It would have been easy to draw three "phase" bands around
those peaks and report that Apex now conditions cost on time of day. That is
**fitting the buckets to the answer**, and ARCH-06 §46.11 names it exactly:
*"restatement after results are observed is rationalisation irrespective of its
statistical merit, and the argument for it will sound reasonable, which is what
makes it dangerous."* Session phases come from the venue's calendar or they do
not exist.

WHY THIS DOES NOT SET A COST
-----------------------------
`runtime/spread_monitor.py`'s own `KNOWN_GAPS` already ruled on this before the
question was asked here:

> *"Feeding an observed spread back into the resolved cost would mean
> overriding a registered schedule with an observation, **which is a governance
> act**: the registry's whole discipline is that a cost figure comes from a
> dated, measured schedule and never from a live reading."*

So this module produces a profile and **nothing consumes it for pricing**.
`CostRegistry.resolve` is untouched and every existing caller resolves exactly
what it resolved yesterday. Wiring an observed spread into `cost_resolved_bps`
is the ruling #57 actually needs, and taking it here — by writing the wiring and
letting a passing scenario argue for it afterwards — is the shape of governance
decision the standing rules reserve.

WHAT WOULD MAKE E2-3 PASSABLE
------------------------------
Two things, in this order, and only the first is Engineering's:

  1. **Matched-venue observations.** `SpreadMonitor` now buckets by phase (the
     wiring its own KNOWN_GAPS named as not done), so from the next paper or
     live run Apex accumulates exactly this data on a venue it actually trades.
     Nothing further is needed to start; it needs elapsed time, not a build.
  2. **A ruling that an observed spread may condition a resolved cost**, with
     the guards it must carry. Until then a matched-venue profile is still only
     a record.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from enum import Enum
from typing import Mapping, Optional


class IntradayProfileMisuse(Exception):
    """Caller broke the contract — wrong venue, wrong basis, or no data."""


class SessionPhase(str, Enum):
    """Where in a trading session an observation falls.

    `CONTINUOUS` is not a fourth phase of a session; it is the statement that
    the venue has no session, and it exists so that a 24-hour venue cannot be
    silently labelled `MID` and read later as a mid-session measurement.
    """
    OPEN = "OPEN"
    MID = "MID"
    CLOSE = "CLOSE"
    CONTINUOUS = "CONTINUOUS"


class PhaseBasis(str, Enum):
    """How an observation was assigned to a bucket.

    Kept on the profile because the two bases answer different questions and a
    profile that did not say which it carried could be read as either.
    """
    #: Buckets are session phases from the venue's calendar. What E2-3 asks for.
    SESSION = "SESSION"
    #: Buckets are UTC hours, 0..23. Mechanical, no session assumed, no bands
    #: chosen. The only basis available for a continuous venue.
    UTC_HOUR = "UTC_HOUR"


#: How long after the open, and before the close, counts as the auction effect.
#: **Chosen a priori** — 30 minutes is the conventional window for open and
#: close auction effects in equity microstructure, and **no measurement of
#: Apex's own instruments informed it**, because none exists. It is a bucket
#: boundary and not a threshold anything trips on, so a wrong value mislabels
#: observations rather than changing a decision. Stated here rather than left
#: implicit because R1 requires the basis in the same breath as the figure.
AUCTION_WINDOW_MINUTES = 30

#: Venues with no session, for the case where no calendar is registered. A
#: profile for one of these can only be `UTC_HOUR`. Sourced from the venues'
#: own market structure: spot crypto books quote continuously. `ibkr` is absent
#: deliberately — it has a session, and `runtime/session_calendar.py` owns it.
#:
#: **Only venues Apex actually trades appear here.** A de-registered venue must
#: not be named in executable code anywhere in this package; that is the
#: single-venue discipline of open item #31, pinned by
#: `tests/test_single_venue_discipline.py::test_no_module_hardcodes_coinbase`.
CONTINUOUS_VENUES = frozenset({"kraken", "binance"})


@dataclass(frozen=True)
class PhaseSpread:
    """Observed quoted spread within one bucket.

    Carries four statistics rather than one because they disagree, and the
    disagreement is the finding. On Apex's real data the hourly median spans
    0.00134..0.00141 bps — a 5% range — while the p99 over the same hours spans
    0.069..0.622 bps, **9.0x**. The reason is that **92.4% of quotes sit at the
    venue's $0.01 minimum tick**, so a profile built on the median would report,
    precisely and wrongly, that almost nothing varies.
    """
    bucket: str
    n: int
    median_bps: float
    mean_bps: float
    p99_bps: float
    max_bps: float

    def __post_init__(self):
        if self.n < 1:
            raise IntradayProfileMisuse(
                f"bucket {self.bucket!r} has no observations. An empty bucket "
                "is absent, not zero.")

    def summary(self) -> str:
        return (f"{self.bucket:>10}  n={self.n:<7} median={self.median_bps:.5f} "
                f"mean={self.mean_bps:.5f} p99={self.p99_bps:.5f} "
                f"max={self.max_bps:.5f} bps")


@dataclass(frozen=True)
class IntradaySpreadProfile:
    """Measured quoted spread by time of day, for one instrument at one venue.

    **This is a measurement, not a fee schedule.** It carries no commission, no
    slippage and no impact, it is never registered with `CostRegistry`, and
    `pricing_eligible` is the flag that says whether it could even be a
    candidate for one.
    """
    instrument_id: str
    #: The venue the observations were TAKEN AT. Not where Apex executes.
    source_venue: str
    basis: PhaseBasis
    observed_from: date
    observed_to: date
    buckets: Mapping[str, PhaseSpread]
    #: Why this profile may not price a decision, empty if it may.
    non_pricing_reasons: tuple = ()
    stated_gaps: tuple = ()

    def __post_init__(self):
        """F114 / CL-688: both declarations are tuples of sentences; a reason
        written as one string would print one line per character in
        `summary()` — `adaptive_apex/contracts/declared_gaps.py`."""
        from adaptive_apex.contracts.declared_gaps import shape_refusal
        fields = ("non_pricing_reasons", "stated_gaps")
        why = shape_refusal(self, fields, fields)
        if why:
            raise IntradayProfileMisuse(f"{self.instrument_id}: {why}")

    @property
    def pricing_eligible(self) -> bool:
        return not self.non_pricing_reasons

    @property
    def observation_count(self) -> int:
        return sum(b.n for b in self.buckets.values())

    def spread_for(self, bucket: str, *, execution_venue: str) -> PhaseSpread:
        """The observation for one bucket, if it may speak for this venue.

        **The venue guard is the point of this method.** Apex's only intraday
        data is `coinbase` and Apex executes on `kraken`; returning it for a
        kraken lookup would substitute one venue's microstructure for another's
        silently, which is R-002's shape — one figure, two unreconciled
        sources — relocated into the time dimension.
        """
        if execution_venue != self.source_venue:
            raise IntradayProfileMisuse(
                f"profile was observed at {self.source_venue!r} and was asked "
                f"to speak for {execution_venue!r}. A spread observed at one "
                "venue is not evidence about cost at another, and no nearest "
                "match is substituted.")
        if not self.pricing_eligible:
            raise IntradayProfileMisuse(
                f"profile for {self.instrument_id}/{self.source_venue} is not "
                "eligible to price: " + "; ".join(self.non_pricing_reasons))
        if bucket not in self.buckets:
            raise IntradayProfileMisuse(
                f"no observations in bucket {bucket!r} for "
                f"{self.instrument_id}/{self.source_venue}. Absent, not zero.")
        return self.buckets[bucket]

    def varies(self, *, statistic: str = "p99_bps",
               tolerance_bps: float = 0.0) -> bool:
        """Whether the chosen statistic actually differs across buckets.

        E2-3 turns on this and nothing else: two buckets resolving the same
        figure is the failure the scenario describes.
        """
        values = [getattr(b, statistic) for b in self.buckets.values()]
        if len(values) < 2:
            return False
        return (max(values) - min(values)) > tolerance_bps

    def summary(self) -> str:
        head = (f"{self.instrument_id}/{self.source_venue} — "
                f"{self.observation_count} observations "
                f"{self.observed_from}..{self.observed_to}, "
                f"basis {self.basis.value}, "
                f"{len(self.buckets)} bucket(s)")
        lines = [head]
        if not self.pricing_eligible:
            lines.append("  NOT ELIGIBLE TO PRICE:")
            lines += [f"    - {r}" for r in self.non_pricing_reasons]
        for k in sorted(self.buckets):
            lines.append("  " + self.buckets[k].summary())
        for g in self.stated_gaps:
            lines.append(f"  GAP: {g}")
        return "\n".join(lines)


def phase_of(venue: str, ts: datetime, *, session_calendar=None) -> SessionPhase:
    """Which session phase a timestamp falls in at a venue.

    Returns `CONTINUOUS` for a venue with no session, rather than guessing.
    `ts` is supplied, never read from the clock — the determinism rule applies
    to a bucketing function as much as to a decision path.
    """
    # The calendar is asked first where one exists, so continuity is read off
    # the venue's own registered rules rather than from the list below. The
    # list is only for venues with no calendar — coinbase has none, having been
    # de-registered before `session_calendar.py` was written.
    calendar = None
    if session_calendar is not None:
        try:
            calendar = session_calendar.for_venue(venue)
        except Exception:
            calendar = None
    if calendar is not None and calendar.always_open:
        return SessionPhase.CONTINUOUS
    if calendar is None:
        if venue in CONTINUOUS_VENUES:
            return SessionPhase.CONTINUOUS
        raise IntradayProfileMisuse(
            f"{venue!r} has a session, so a session calendar is required to "
            "place a timestamp in it. Defaulting to MID would label the open "
            "and the close as mid-session, which is E2-3's own hazard.")

    state = calendar.state_at(ts)
    if state.value not in ("OPEN", "HALF_DAY"):
        raise IntradayProfileMisuse(
            f"{venue!r} is {state.value} at {ts.isoformat()} — an observation "
            "outside the session has no phase within it")

    here = calendar.local(ts)
    # A half day closes early, so the CLOSE bucket has to move with it.
    # Measuring the last 30 minutes against the regular close would put the
    # half-day auction in MID and leave CLOSE empty.
    closes = (calendar.half_day_close if state.value == "HALF_DAY"
              else calendar.close_time)
    open_minutes = calendar.open_time.hour * 60 + calendar.open_time.minute
    close_minutes = closes.hour * 60 + closes.minute
    now_minutes = here.hour * 60 + here.minute + here.second / 60.0

    if now_minutes - open_minutes < AUCTION_WINDOW_MINUTES:
        return SessionPhase.OPEN
    if close_minutes - now_minutes <= AUCTION_WINDOW_MINUTES:
        return SessionPhase.CLOSE
    return SessionPhase.MID


def bucket_of(venue: str, ts: datetime, *, basis: PhaseBasis,
              session_calendar=None) -> str:
    """The bucket label for a timestamp under a given basis."""
    if basis is PhaseBasis.UTC_HOUR:
        return f"{ts.astimezone(timezone.utc).hour:02d}"
    return phase_of(venue, ts, session_calendar=session_calendar).value


def summarise(bucket: str, values) -> PhaseSpread:
    """Reduce raw observations for one bucket to its statistics."""
    v = sorted(float(x) for x in values)
    if not v:
        raise IntradayProfileMisuse(f"bucket {bucket!r} has no observations")
    return PhaseSpread(
        bucket=bucket, n=len(v),
        median_bps=statistics.median(v),
        mean_bps=statistics.fmean(v),
        # Nearest-rank p99 on the sorted sample. No interpolation and no
        # distributional assumption — with 92% of mass on a single tick value,
        # a fitted quantile would be reporting the fit and not the book.
        p99_bps=v[min(int(0.99 * (len(v) - 1)), len(v) - 1)],
        max_bps=v[-1])


# --------------------------------------------------------------------- registry

class IntradaySpreadProfileRegistry:
    """Profiles by (instrument, source venue). Deliberately small.

    Mirrors `CostRegistry`'s three rules where they apply: no default, no
    nearest match, no silent zero. An absent profile raises.
    """

    def __init__(self):
        self._profiles: dict = {}

    def register(self, profile: IntradaySpreadProfile) -> None:
        key = (profile.instrument_id, profile.source_venue)
        if key in self._profiles:
            raise IntradayProfileMisuse(
                f"a profile for {key} is already registered. Overlapping "
                "profiles are a registry defect, not a tie to break.")
        self._profiles[key] = profile

    @property
    def profiles(self) -> tuple:
        return tuple(self._profiles.values())

    def get(self, instrument_id: str, venue: str) -> IntradaySpreadProfile:
        try:
            return self._profiles[(instrument_id, venue)]
        except KeyError:
            raise IntradayProfileMisuse(
                f"no intraday spread profile for {instrument_id}/{venue}. "
                "No default is applied and no nearest match is substituted.")

    def pricing_eligible_for(self, instrument_id: str, venue: str) -> bool:
        """Whether a profile exists that may price this pair. Never raises."""
        p = self._profiles.get((instrument_id, venue))
        return p is not None and p.pricing_eligible


def build_default_profile_registry() -> IntradaySpreadProfileRegistry:
    """The profiles Apex ships. **EMPTY, and deliberately so.**

    Same discipline as `corporate_actions.build_default_registry()`: a registry
    populated with figures nobody measured is worse than an empty one, because
    an empty one cannot be mistaken for evidence.

    **Apex has exactly one body of intraday spread observations and it cannot
    be registered here.** 51,044 quotes sit in `data/market_events_*.jsonl`,
    but they were observed at a venue Apex DE-REGISTERED on 2026-07-29 for
    never having been costed (open item #31, `execution/fees.py`). Naming that
    venue in executable code anywhere in this package is forbidden by
    `tests/test_single_venue_discipline.py::test_no_module_hardcodes_coinbase`,
    and the guard is correct: it exists because pricing a decision against an
    unregistered venue is R-002 itself.

    So the measurement is kept as **evidence rather than as code** — derive it
    with `scripts/derive_intraday_spread_profile.py`, which writes to
    `artifacts/`. The figures and what they show are recorded in
    `MILESTONE_LEDGER.md`.

    This registry becomes non-empty when Apex has observations from a venue it
    actually trades. `runtime/spread_monitor.py` now buckets by phase, so that
    accumulation starts on the next paper or live run without further work.
    """
    return IntradaySpreadProfileRegistry()
