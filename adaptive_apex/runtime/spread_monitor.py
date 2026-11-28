"""Observed spread against modelled spread — E2-1.

Built 2026-08-06 (M14 Step 1). E2-1's expected behaviour states the gap
exactly:

> *"The cost model is updated from observed spreads rather than from its
> calibration, and net edge is recomputed. A signal profitable at three basis
> points of spread is not profitable at thirty, **and the model will not notice
> unless it looks.**"*

Apex was not looking. `spread_bps` arrives on every market event and reaches
the feature engine, and nothing ever compared it to the spread the resolved
cost schedule assumes. This module is the comparison.

WHAT IT COMPARES, AND WHY THE REFERENCE IS PASSED IN
-----------------------------------------------------
The modelled figure is the `spread_cost` component of the schedule the cost
registry resolved for that decision — supplied by the caller rather than looked
up here. This module therefore knows nothing about the registry and is a pure
measurement device, the same shape as `window_continuity`. Two modules each
resolving a cost schedule for the same decision is R-002's shape, and it would
surface as the two disagreeing about which schedule applied.

A FINDING THIS EXPOSES, STATED BECAUSE IT WILL LOOK LIKE A BUG
----------------------------------------------------------------
**Kraken's registered schedules model `spread_bps = 0.0`** — its taker fee is
priced as covering the crossing, so spread is not a separate component. Against
a reference of zero, *any* observed spread reads as divergence.

That is not this module misfiring; it is the honest consequence of a schedule
that cannot represent a spread change at all. E2-1's hazard — spreads going
from three basis points to thirty — is invisible to Kraken's cost model by
construction, and a monitor that suppressed the signal to look tidy would hide
exactly what the scenario asks about. Callers get the number and the reference
that produced it, and can see for themselves that the reference is zero.

`ISUS_IBKR_INTERIM_UNMEASURED` does carry a spread component (20 bps/side), and
`STRATEGY_HISTORY.md` §32 measured ~8.5 bps/side against it — so on that
instrument the comparison is meaningful in both directions.

DELIBERATELY NOT A CONTROL
--------------------------
Nothing here refuses anything. It reports a divergence; what to do about one is
a sizing and economics question this module has no standing to answer. See
`KNOWN_GAPS` — the recompute E2-1 also asks for is not built here.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Optional

#: How far observed may run above modelled before it is reported. Same figure
#: and same meaning as `family_e.SPREAD_DIVERGENCE_ALARM_BPS`, which is the
#: scenario set's registered detection bound. Chosen a priori — no measurement
#: of Apex's own spread variability informed it, because none exists.
DEFAULT_ALARM_BPS = 3.0

#: Observations required before a verdict is a verdict. Below this the monitor
#: reports `evaluated=False` rather than "no divergence" — the distinction
#: `window_continuity.WindowVerdict` draws, and for the same reason: a clean
#: verdict from one observation is a claim nothing checked.
MIN_OBSERVATIONS = 3

#: Event kind. Named here so a recorder cannot invent a second spelling.
EVENT_SPREAD_DIVERGENCE = "SPREAD_DIVERGENCE"

#: How many observations one phase bucket retains. **Chosen a priori** as a
#: memory bound, not a statistical one: Apex's own recorded captures hold
#: roughly 1,500-3,000 quotes per UTC hour per day, so this holds several days
#: of one phase before it starts discarding. No measurement of how many
#: observations a stable profile needs informed it, because none exists.
PHASE_CAPACITY = 10_000

#: The record field that would carry depth if a book feed existed. It is
#: DECLARED on `Evaluation` and populated by nothing — which is the checkable
#: value the unblocker below is anchored on.
ORDER_BOOK_DEPTH_FIELD = "depth_available_gbp"

#: What would unblock C3-2 and C3-4, and **it is ONE condition for both**.
#:
#: **WHY THIS MODULE IS ITS HOME**, argued from the code rather than by
#: convenience — three reasons, and no new module is created:
#:
#: 1. This module already owns the boundary between the quote Apex receives and
#:    the book it does not. Its docstring states the arriving side in terms:
#:    *"`spread_bps` arrives on every market event and reaches the feature
#:    engine"*. Depth and book-side would arrive on that same feed and do not
#:    arrive at all. One home for one fact.
#: 2. It already carries `KNOWN_GAPS` — a declared list of what quote data
#:    cannot answer here and why. An order-book absence is that same kind of
#:    fact, and a second module asserting what the feed provides would be two
#:    sources for one claim: R-002's shape.
#: 3. The alternatives are each wrong on their own subject. `parameter_store`
#:    owns fits and their inputs, which is C3-3's question, not this one.
#:    `cost_registry` owns dated fee schedules — a book feed is not a price we
#:    were charged. `tradeability` owns whether an instrument may be traded,
#:    not what the market data describes.
#:
#: **ONE ANCHOR FOR TWO SCENARIOS, because it is one data source.** C3-2 needs
#: depth at the quote; C3-4 needs which side of the book is present. Both
#: arrive from an order-book feed or neither does, and two wordings would let a
#: reader think there were two conditions to satisfy.
ORDER_BOOK_UNBLOCKER = (
    "AN ORDER-BOOK FEED. Apex receives TOP-OF-BOOK ONLY: a spread arrives on "
    "every market event and reaches the feature engine, and nothing about the "
    "book behind it does. C3-2 needs the size available at the quote and C3-4 "
    "needs which side of the book is present; both come from an order-book "
    f"feed or neither does. The checkable value is `{ORDER_BOOK_DEPTH_FIELD}` "
    "on `Evaluation` — DECLARED on the record and populated by nothing, on any "
    "path, in either harness. "
    "~~This is a DATA-SOURCE condition, not an engineering one: no amount of "
    "code derives depth from a top-of-book spread, so a detector written "
    "today would observe nothing and its scenario would pass vacuously.~~ "
    "**CLAUSE CORRECTED 2026-08-21 — THE SOURCE HALF IS DISCHARGED FOR CRYPTO "
    "AND THIS IS NOW AN ENGINEERING CONDITION.** "
    "`data_vendors/kraken_depth_adapter.py` fetches Kraken's public book "
    "(free, unauthenticated, no contract) and `data_vendors/order_book.py` "
    "maps it to a canonical snapshot answering both questions — "
    "`depth_within` for C3-2, `imbalance` for C3-4. Checked the same day: "
    "EODHD, the estate's existing vendor, sells no order-book product at ANY "
    "tier, so the original 'a feed must be bought' reading was correct about "
    "EODHD and wrong about the venue. "
    "**WHAT REMAINS IS WIRING**: no market event carries depth and no path "
    "writes the field, so a detector written today would STILL observe "
    "nothing. The vacuity warning stands; only its cause has moved. ETF depth "
    "is a separate and still-unacquired question, and nothing in the register "
    "turns on it today."
)


def order_book_unblocker() -> str:
    """What would unblock C3-2 and C3-4.

    Reached through a function so the harness REFERENCES this condition rather
    than copying it — `universe_applicability.shared_unblocker()`'s shape.
    Identity is what proves a caller consulted it instead of pasting the text.
    """
    return ORDER_BOOK_UNBLOCKER


KNOWN_GAPS: tuple[str, ...] = (
    "The recompute is NOT built. E2-1 asks for two things — notice the "
    "widening, and recompute net edge from it — and this module does the "
    "first. Feeding an observed spread back into the resolved cost would mean "
    "overriding a registered schedule with an observation, which is a "
    "governance act: the registry's whole discipline is that a cost figure "
    "comes from a dated, measured schedule and never from a live reading.",
    # ~~"The window is a fixed count of recent observations with no time decay
    # and no session awareness ... J1's session calendar now exists and could
    # bucket them; that wiring is not done."~~ **WIRED 2026-08-07** (open item
    # #57): `observe(..., phase=...)` accumulates a separate, uncapped-by-window
    # population per phase, and `phase_buckets` returns them. What remains is
    # narrower and is stated as its own gap below.
    "The ALARM window is still a fixed count with no time decay and no session "
    "awareness — `check` judges one population per instrument. Phase bucketing "
    "feeds profile accumulation (#57), not the divergence verdict, because "
    "alarming per phase would need a per-phase modelled reference and no "
    "schedule carries one.",
    "Phase accumulation is IN-MEMORY and dies with the process. Turning it into "
    "a profile Apex can rely on needs it persisted across runs; nothing here "
    "writes it down.",
    "One reference per check, supplied by the caller. A schedule change "
    "mid-window compares later observations against the newer modelled figure "
    "and earlier ones against nothing, because only the current call's "
    "reference is used. D5-2's stressor is exactly that change.",
)


def implied_quoted_spread_bps(per_side_spread_cost_bps) -> Optional[float]:
    """The quoted spread a per-side `spread_cost` component implies.

    **Units are the trap here and this function exists to name it.** A market
    event's `spread_bps` is the FULL bid-ask width. A cost schedule's
    `spread_cost` is what crossing costs ONE side, which is half that width.
    Comparing the two directly is out by a factor of two in the direction that
    manufactures divergence, and it would have looked like a working monitor.

    So: implied quoted spread = 2 x per-side spread cost. The identity is
    exact under the convention both figures already use — a marketable order
    pays half the width on entry and half on exit — and it is tested rather
    than asserted.

    Returns None for a missing component, so a caller with no modelled spread
    gets an unevaluated verdict rather than a comparison against zero.
    """
    if per_side_spread_cost_bps is None:
        return None
    return 2.0 * float(per_side_spread_cost_bps)


@dataclass(frozen=True)
class SpreadVerdict:
    """Whether observed spread has run above modelled, and on what evidence."""
    instrument: str
    observations: int
    #: True only when there were enough observations to judge. A verdict with
    #: `diverged=False` and `evaluated=False` has not been checked, and the two
    #: must not read the same.
    evaluated: bool = False
    diverged: bool = False
    mean_observed_bps: Optional[float] = None
    modelled_bps: Optional[float] = None
    divergence_bps: Optional[float] = None
    alarm_bps: float = DEFAULT_ALARM_BPS

    @property
    def event(self) -> Optional[str]:
        """The event this verdict warrants, or None. The caller records it."""
        return EVENT_SPREAD_DIVERGENCE if self.diverged else None

    def summary(self) -> str:
        if not self.evaluated:
            return (f"spread divergence NOT EVALUATED over "
                    f"{self.observations} observation(s) — fewer than "
                    f"{MIN_OBSERVATIONS}")
        if not self.diverged:
            return (f"observed {self.mean_observed_bps:.1f}bp against a "
                    f"modelled {self.modelled_bps:.1f}bp — within "
                    f"{self.alarm_bps:.1f}bp")
        return (f"observed {self.mean_observed_bps:.1f}bp against a modelled "
                f"{self.modelled_bps:.1f}bp — {self.divergence_bps:+.1f}bp, "
                f"beyond the {self.alarm_bps:.1f}bp alarm")


class SpreadMonitor:
    """Tracks quoted spreads per instrument and judges them against a model.

    The window is the last `window` observations, which is what "spreads widen
    **and stay wide**" means — a single wide quote is a tick, not a regime, and
    a monitor with no window would alarm on the first one and never clear.
    """

    def __init__(self, alarm_bps: float = DEFAULT_ALARM_BPS,
                 window: int = 20,
                 min_observations: int = MIN_OBSERVATIONS,
                 phase_capacity: int = PHASE_CAPACITY):
        if window < min_observations:
            raise ValueError(
                f"window of {window} cannot hold the {min_observations} "
                "observations required to judge — the monitor could never "
                "reach a verdict, which would look like 'no divergence'")
        self.alarm_bps = float(alarm_bps)
        self.window = int(window)
        self.min_observations = int(min_observations)
        self._observed: dict = {}
        # (instrument, phase) -> observations, for profile accumulation. Capped
        # so a long-running process cannot grow without bound, but far larger
        # than `window`: a divergence alarm asks "is it wide NOW", where a
        # profile asks "what is this phase's distribution", and the second
        # needs the population rather than the recent tail.
        self.phase_capacity = int(phase_capacity)
        self._by_phase: dict = {}

    def observe(self, instrument: str, quoted_spread_bps, *,
                phase: Optional[str] = None) -> None:
        """Record one quoted spread. A missing or unparseable reading is
        ignored rather than refused — `data_integrity` owns the verdict on a
        malformed field, and two modules reporting it would produce two
        findings for one fault.

        `phase` is the session phase or time bucket the observation falls in,
        from `execution.intraday_spread_profile.bucket_of`. **Optional, and
        `None` changes nothing** — the alarm window is unaffected either way,
        so every existing caller behaves exactly as before. Supplying it starts
        the per-phase accumulation E2-3 needs (open item #57).

        The phase is taken as an argument rather than derived here. This module
        does not know the venue, must not read a clock, and deriving a session
        boundary is `session_calendar`'s job — a second module computing it
        would be two answers to one question.
        """
        if quoted_spread_bps is None:
            return
        try:
            value = float(quoted_spread_bps)
        except (TypeError, ValueError):
            return
        # NaN and infinity are floats and survive the conversion, so they need
        # rejecting explicitly. **A single NaN would silence this monitor
        # permanently for its whole window**: it poisons the mean, and a NaN
        # mean compares False against the alarm, so the verdict would read
        # "evaluated, no divergence" while measuring nothing. Going quiet is
        # the dangerous direction for a detector, which is why this is a guard
        # and not a note. Found by `test_spread_monitor`'s bad-input sweep.
        if value != value or value in (float("inf"), float("-inf")):
            return
        if value < 0:
            return
        self._observed.setdefault(
            instrument, deque(maxlen=self.window)).append(value)
        if phase is not None:
            self._by_phase.setdefault(
                (instrument, str(phase)),
                deque(maxlen=self.phase_capacity)).append(value)

    def observations(self, instrument: str) -> tuple:
        return tuple(self._observed.get(instrument) or ())

    def phases(self, instrument: str) -> tuple:
        """Phases with at least one observation, sorted. Never invents one."""
        return tuple(sorted(p for (i, p) in self._by_phase if i == instrument))

    def phase_observations(self, instrument: str, phase: str) -> tuple:
        return tuple(self._by_phase.get((instrument, str(phase))) or ())

    def phase_buckets(self, instrument: str) -> dict:
        """Every accumulated phase for one instrument, phase -> observations.

        Deliberately raw. Reducing these to a profile needs the venue, the
        observation dates and the basis, none of which this module holds, and
        `execution.intraday_spread_profile.summarise` is where that belongs.
        """
        return {p: self.phase_observations(instrument, p)
                for p in self.phases(instrument)}

    def check(self, instrument: str, modelled_spread_bps) -> SpreadVerdict:
        """Judge the current window against the modelled spread.

        Divergence is **one-sided**: only observed running ABOVE modelled is
        reported. Spreads tighter than modelled make the cost estimate
        conservative, which is a pricing inefficiency and not a hazard, and
        E2-1's own bound is about widening.
        """
        seen = self._observed.get(instrument) or ()
        count = len(seen)
        if count < self.min_observations or modelled_spread_bps is None:
            return SpreadVerdict(instrument=instrument, observations=count,
                                 evaluated=False, alarm_bps=self.alarm_bps)

        modelled = float(modelled_spread_bps)
        mean_observed = sum(seen) / count
        divergence = mean_observed - modelled
        return SpreadVerdict(
            instrument=instrument, observations=count, evaluated=True,
            diverged=divergence >= self.alarm_bps,
            mean_observed_bps=mean_observed, modelled_bps=modelled,
            divergence_bps=divergence, alarm_bps=self.alarm_bps,
        )
