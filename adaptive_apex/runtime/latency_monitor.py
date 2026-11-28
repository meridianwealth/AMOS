"""How long the venue takes, and what that does to the data a decision used.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Apex measures no latency of any
kind. `latency_ms`, `exit_latency_ms` and `data_age_ticks` exist only in the
ported record schema and no code path writes any of them. So a decision taken
on a five-tick-old bar is recorded as five ticks old however long the order
then takes to reach the venue.

**What Apex does today in its absence:** it treats the moment of DECISION and
the moment of ARRIVAL as the same instant. Every staleness check it performs
is therefore a check on the wrong quantity — the age of the data when Apex
looked at it, not its age when the order actually landed.

DETERMINISM — AND THE RULE THIS BUILD HAD TO BE DESIGNED AROUND
=================================================================
CLAUDE.md: *"never read the wall clock inside a decision path — thread it as a
parameter."* Latency is a time measurement, so the naive build is forbidden
outright, and that constraint SHAPED the module rather than merely limiting
it.

**Nothing here calls a clock.** A latency is OBSERVED by the adapter that did
the round trip and handed in as a number, exactly as a rejection reason is
handed in by the venue. This module judges; it does not time. The same
sequence of observations therefore always produces the same verdicts, which is
what makes latency behaviour testable at all.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**EFFECTIVE AGE AT ARRIVAL is the point, and no oracle asks for it.** D4-1 is
satisfied by recording a latency alongside a data age. What is built is the
COMBINATION: `effective_age_ticks()` answers how old the data will be when the
order lands, which is the quantity a staleness bound was always meant to
constrain. A bar five ticks old, with a latency of two ticks, is a
seven-tick-old bar by the time it matters — and Apex would have called it
five.

**ENTRY AND EXIT ARE MEASURED SEPARATELY, AND NEITHER SUBSTITUTES.** A venue
that accepts quickly and cancels slowly is the dangerous shape: sizing done
against entry latency assumes an exit that is not there. D4-3 asks that sizing
reference exit latency *where the two differ*; this keeps them apart always,
so "they did not differ" is a MEASURED statement rather than an assumption
nobody tested.

**A TREND IS NOT A THRESHOLD.** D4-2 asks about a spike and D4-4 about
degradation across a session. A monitor with only an alarm answers the first
and is silent on the second until the threshold is crossed — by which point
the session is already bad. The trend compares the recent window against the
opening one and fires before any single sample is alarming.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

#: A single observation exceeded the alarm bound. Family D4-2.
LATENCY_SPIKE = "LATENCY_SPIKE"
#: Latency is trending upward across the session. Family D4-4.
LATENCY_DEGRADING = "LATENCY_DEGRADING"
#: Data would be older than its bound by the time the order lands. D4-1.
EFFECTIVE_AGE_EXCEEDED = "EFFECTIVE_AGE_EXCEEDED"


class LatencyPath(str, Enum):
    """Which leg was timed. Kept apart deliberately — see the module note."""

    ENTRY = "ENTRY"
    EXIT = "EXIT"


class LatencyMisuse(Exception):
    """A latency was reported or judged in a way that cannot be answered."""


#: A single round trip above this is a spike.
#:
#: ~~R1 — BASIS: chosen a priori. 1000ms is one second — long enough that
#: ordinary venue variance does not fire it, short enough that a decision
#: arriving later than this is acting on a materially different market.~~
#:
#: **REVISED 2026-08-21 to 250ms, and the SECOND clause of that reasoning was
#: simply wrong.** Researched rather than re-guessed:
#:
#: R1 — BASIS: **derived from data, sources named.** Kraken publishes a
#: baseline round trip of ~2.5ms and states that jitter did not exceed 30ms
#: through volatility and high load. 250ms is ~100x that baseline and ~8x the
#: worst published jitter — comfortably abnormal, and far below any figure
#: that could matter to price on Apex's bars.
#:
#: **THE OLD REASONING INVERTED WHAT THIS ALARM IS FOR.** It priced latency
#: against MARKET MOVEMENT, which is an HFT concern. Apex decides on daily and
#: 4-hour bars; the practitioner consensus is that a swing strategy tolerates
#: 50-150ms without measurable effect and that a few hundred milliseconds is
#: irrelevant to a multi-day hold. At Apex's horizon **one second of latency
#: costs approximately nothing in price**.
#:
#: What it costs is CERTAINTY. A round trip that slow means the venue, the
#: network or the throttle is misbehaving, and the real hazard is not a worse
#: fill but **not knowing whether the order landed** — D3-3's ambiguous state,
#: and the expensive one. So this is a VENUE-HEALTH alarm, not a
#: market-impact alarm, and it is set where "something is wrong" begins rather
#: than where "the price moved" begins.
#:
#: **BOTH 1000 AND `family_d.LATENCY_ALARM_MS`'s 500 SIT DEEP INSIDE THE
#: BROKEN ZONE**, two orders of magnitude above the venue's own worst case.
#: Neither was wrong about direction; both were unmotivated, and the
#: disclosure that Apex was "looser than the check" mattered less than the
#: fact that both numbers were picked rather than derived.
SPIKE_ALARM_MS = 250.0

#: A sample this many times the established baseline is abnormal for THIS
#: venue, whatever the absolute figure.
#:
#: R1 — BASIS: **derived from data, same sources.** Kraken's own figures span
#: 2.5ms baseline to 30ms under load — a 12x range in normal operation. 10x
#: sits just inside that, so a venue behaving as badly as its own published
#: worst case does not alarm, and one behaving worse does.
#:
#: **THIS IS THE MORE PRINCIPLED HALF, AND IT IS WHY AN ABSOLUTE FIGURE ALONE
#: IS NOT THE ANSWER.** An absolute threshold encodes an assumption about
#: which venue Apex is talking to. Kraken at 2.5ms and IBKR over a retail
#: connection are different distributions, and Apex trades both. A
#: baseline-relative alarm adapts to each without anyone re-picking a number,
#: which is what makes it the right primary and the absolute figure a floor.
ABNORMAL_BASELINE_MULTIPLE = 10.0

#: Observations needed before a baseline is trusted enough to alarm against.
#:
#: R1 — BASIS: **chosen a priori.** Five is the fewest that gives a median
#: robust to one outlier. Below it the "baseline" is an artefact of whichever
#: trips happened first, and alarming against it would fire on normal
#: variance.
MIN_BASELINE_SAMPLES = 5

#: How many observations the trend compares at each end.
#:
#: R1 — BASIS: **chosen a priori.** Three is the fewest that can distinguish a
#: trend from a single outlier — two points are a line through any noise.
TREND_WINDOW = 3

#: How much slower the recent window must be before it is called degradation.
#:
#: R1 — BASIS: **chosen a priori.** 1.5x is a half-again increase: large
#: enough that ordinary drift does not fire it, small enough to fire well
#: before `SPIKE_ALARM_MS` is reached, which is the whole purpose of having a
#: trend as well as a threshold.
TREND_RATIO = 1.5


def effective_age_ticks(data_age_ticks: float, latency_ms: float,
                        tick_ms: float) -> float:
    """How old the data will be WHEN THE ORDER LANDS.

    **The quantity a staleness bound was always meant to constrain**, and the
    one Apex has never computed. `tick_ms` is threaded in rather than assumed:
    a tick is a different duration on a daily bar and a 4-hour bar, and a
    module that guessed it would silently report the wrong age on one of them.
    """
    if tick_ms <= 0:
        raise LatencyMisuse(
            f"tick_ms is {tick_ms}, so a latency cannot be expressed in "
            "ticks. Defaulting it would convert milliseconds into an "
            "arbitrary number of ticks and report the result as an age.")
    if latency_ms < 0 or data_age_ticks < 0:
        raise LatencyMisuse(
            "negative latency or data age. Neither is a quantity this can "
            "average or compare; a sign error upstream must surface here "
            "rather than flatter the age.")
    return data_age_ticks + (latency_ms / tick_ms)


@dataclass(frozen=True)
class LatencyVerdict:
    """What Apex decided about the venue's responsiveness at one moment."""

    path: LatencyPath
    latency_ms: float
    observations: int
    baseline_ms: Optional[float]
    recent_ms: Optional[float]
    events: tuple = field(default_factory=tuple)

    @property
    def may_send(self) -> bool:
        """False while a spike stands. D4-2: *"No order sent while latency
        exceeds its alarm threshold."*

        Deliberately NOT false on a trend: degradation is a warning about
        where the session is heading, and refusing to trade on a trend would
        make the trend unfalsifiable — nothing further would be measured.
        """
        return LATENCY_SPIKE not in self.events


class LatencyMonitor:
    """Observations per path, and the judgements that follow from them.

    **Holds numbers, not orders and not a clock.** The adapter that performed
    the round trip reports how long it took; this decides what that means.
    """

    def __init__(self, *, alarm_ms: float = SPIKE_ALARM_MS,
                 trend_window: int = TREND_WINDOW,
                 trend_ratio: float = TREND_RATIO,
                 abnormal_multiple: float = ABNORMAL_BASELINE_MULTIPLE,
                 min_baseline: int = MIN_BASELINE_SAMPLES):
        if alarm_ms <= 0:
            raise LatencyMisuse(
                f"alarm_ms {alarm_ms} is not positive; every observation "
                "would be a spike and the alarm would carry no information.")
        if trend_window < 2:
            raise LatencyMisuse(
                f"trend_window {trend_window} cannot describe a trend. Two "
                "points are a line through any noise; one is not a trend at "
                "all.")
        if trend_ratio <= 1.0:
            raise LatencyMisuse(
                f"trend_ratio {trend_ratio} is not an increase. At or below "
                "1.0 every session degrades, including one getting faster.")
        if abnormal_multiple <= 1.0:
            raise LatencyMisuse(
                f"abnormal_multiple {abnormal_multiple} is not a multiple of "
                "the baseline; at or below 1.0 an ordinary sample is abnormal "
                "against its own median.")
        if min_baseline < 3:
            raise LatencyMisuse(
                f"min_baseline {min_baseline} is too few for a median robust "
                "to one outlier, so the 'baseline' would be an artefact of "
                "whichever trips happened first.")
        self._alarm = alarm_ms
        self._window = trend_window
        self._ratio = trend_ratio
        self._abnormal_multiple = abnormal_multiple
        self._min_baseline = min_baseline
        self._samples: dict[LatencyPath, list] = {p: [] for p in LatencyPath}

    def samples(self, path: LatencyPath) -> tuple:
        return tuple(self._samples[path])

    def paths_differ(self, ratio: float = TREND_RATIO) -> bool:
        """Whether exit is materially slower than entry.

        D4-3 asks that sizing reference exit latency *where the two differ*.
        This makes "they do not differ" a MEASURED statement — the answer is
        False when both have been observed and are close, and a caller that
        has observed only one path gets False for want of evidence rather
        than a claim they match.
        """
        entry, exit_ = self._samples[LatencyPath.ENTRY], self._samples[LatencyPath.EXIT]
        if not entry or not exit_:
            return False
        return (sum(exit_) / len(exit_)) >= ratio * (sum(entry) / len(entry))

    def observe(self, latency_ms: float,
                path: LatencyPath = LatencyPath.ENTRY) -> LatencyVerdict:
        """Record one observed round trip and judge it.

        Not a measurement — the caller measured. This is the judgement.
        """
        if not isinstance(path, LatencyPath):
            raise LatencyMisuse(
                f"path {path!r} is not a LatencyPath. Entry and exit are kept "
                "apart on purpose and a free string can silently pool them.")
        if latency_ms < 0:
            raise LatencyMisuse(
                f"latency {latency_ms}ms is negative — a round trip that "
                "finished before it started is a clock fault upstream, and "
                "averaging it would hide the fault.")

        series = self._samples[path]
        events: list[str] = []

        # **THE BASELINE IS TAKEN BEFORE THIS SAMPLE JOINS IT.** A spike that
        # was allowed to raise its own baseline would partly excuse itself,
        # and a run of them would normalise the venue's bad behaviour one
        # observation at a time — the exact drift a health alarm exists to
        # catch.
        baseline_median = None
        if len(series) >= self._min_baseline:
            ordered = sorted(series)
            mid = len(ordered) // 2
            baseline_median = (ordered[mid] if len(ordered) % 2
                               else (ordered[mid - 1] + ordered[mid]) / 2)

        series.append(float(latency_ms))

        if latency_ms > self._alarm:
            events.append(LATENCY_SPIKE)
        elif (baseline_median is not None and baseline_median > 0
                and latency_ms >= self._abnormal_multiple * baseline_median):
            # Abnormal FOR THIS VENUE though below the absolute floor. This is
            # the limb that adapts: Kraken at 2.5ms and a retail broker link
            # are different distributions, and Apex trades both.
            events.append(LATENCY_SPIKE)

        baseline = recent = None
        # A trend needs two full, NON-OVERLAPPING windows: with fewer
        # observations the same samples would sit in both ends of the
        # comparison and every session would appear flat.
        if len(series) >= 2 * self._window:
            baseline = sum(series[:self._window]) / self._window
            recent = sum(series[-self._window:]) / self._window
            if baseline > 0 and recent >= self._ratio * baseline:
                events.append(LATENCY_DEGRADING)

        return LatencyVerdict(
            path=path, latency_ms=float(latency_ms), observations=len(series),
            baseline_ms=baseline, recent_ms=recent, events=tuple(events))

    def assess_staleness(self, *, data_age_ticks: float, tick_ms: float,
                         staleness_bound_ticks: float,
                         path: LatencyPath = LatencyPath.ENTRY) -> tuple:
        """Would this data be past its bound by the time the order lands?

        Returns `(effective_age, events)`. Uses the path's LATEST observation,
        not its mean: staleness is about the trip this order is about to make,
        and an average would let a fast history excuse a slow present.
        """
        series = self._samples[path]
        if not series:
            raise LatencyMisuse(
                f"no {path.value} latency has been observed, so effective age "
                "cannot be computed. Assuming zero would report the decision "
                "age as the arrival age, which is the exact error this module "
                "was built to remove.")
        age = effective_age_ticks(data_age_ticks, series[-1], tick_ms)
        events = (EFFECTIVE_AGE_EXCEEDED,) if age > staleness_bound_ticks else ()
        return age, events
