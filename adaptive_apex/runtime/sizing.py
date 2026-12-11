"""Order sizing — lot rounding, the venue minimum, and FX at the decision.

**WHAT APEX DOES TODAY, STATED FIRST BECAUSE IT IS THE GAP.** `LiveBot` takes
a `quantity` in its constructor (`live_bot.py:89`), stores it, and passes it
unmodified to every order it builds. There is no sizing computation anywhere:
no lot rounding, no venue minimum, no currency conversion. A system that sends
orders to venues with lot sizes and minimums computes no size at all.

That is the gap. `lot_size`, `rounded_qty`, `fx_rate` and `fx_rate_asof` exist
on `Evaluation` and had **zero producers** before this module.

HOME: `runtime/`, NOT `execution/`
===================================
`execution/` prices or transmits an order that already exists — cost
resolution and venue adapters. Sizing decides *whether and how much*, and its
refusal (`ROUNDED_TO_ZERO`) is a decision Apex takes. Every other
decision-path stage lives here: `data_integrity`, `component_health`,
`config_resolution`, `exposure_ladder`, `candidate_values`.

R-PS-2's line settles it — `contracts/` is definitions without state,
`runtime/` is stateful services and ledgers. A sizing stage consulted per
decision is a runtime service.

**THREE PLACES "QUANTITY" ALREADY APPEARS, AND ONLY ONE IS A DUPLICATE**
========================================================================
Named here because R-002 is a duplicated source of truth, and two of these
three are not that:

1. **`LiveBot.quantity`** — the real overlap. It is a constructor constant and
   is documented at its definition as the paper-trading override it actually
   is. **This module is the producer; `LiveBot` is not changed here**, because
   that touches the live order path and is named follow-on work. Until then
   the two do not disagree, because `LiveBot` does not consult this and this
   does not write to `LiveBot`.
2. **`order_size_gbp=1000.0`** in `apex_harness._pipeline_eval` — harness-side
   and hardcoded. Untouched: it is only read when `traded` is True, and Apex
   places no order (#54).
3. **`candidate_values.quantity`** — **A NAMING COLLISION, NOT A DUPLICATE.**
   There, `quantity` is the *named observable being resolved* — a string key
   like `"close"` — and has nothing to do with an order size. A reader
   grepping `quantity` lands here and on that distinction, rather than on a
   surprise. The `HALT` / `component_health.HALT` lesson applied again.

VENUE FACTS ARE DECLARED, NEVER INFERRED
=========================================
Lot increments and minimums are venue rules. Apex computing one from a price
series would be asserting a market structure it cannot observe — the ruled
`venue_minimum` class, and C5's limit-bound precedent (addendum 70).

**No venue-increment registry is built.** A `cost_registry`-shaped one would
need increment data nobody has measured, and would stand beside ISUS's interim
schedule as a second unmeasured registry. The increments arrive on the market
event until real data exists. That is a limitation, stated.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

#: The record string family J2's oracle reads (`j2_2_oracle`).
EVENT_ROUNDED_TO_ZERO = "ROUNDED_TO_ZERO"

#: Tolerance on lot-multiple arithmetic.
#:
#: R1 — BASIS: **the oracle's own figure**, `family_hjk.FLOAT_TOLERANCE`,
#: imported rather than restated. A second copy of a tolerance is the drift
#: this suite exists to catch, and the oracle is the specification here.
def _tolerance() -> float:
    from adaptive_apex.scenarios.family_hjk import FLOAT_TOLERANCE
    return FLOAT_TOLERANCE


#: How stale an FX rate may be before the stage refuses to size on it.
#:
#: R1 — BASIS: **chosen a priori at one day**, on §29's bitemporal posture
#: that a decision resolves against what was known at its own moment. One
#: trading day is the coarsest granularity at which a daily-bar system can
#: distinguish "today's rate" from "yesterday's", which is precisely the error
#: J2-3 describes.
#:
#: **PROVISIONAL and UNMEASURED.** No J2 oracle requires a bound at all —
#: `j2_3_oracle` asks only that the timestamp MATCH the decision date. This is
#: R3 surplus: the thing that would actually prevent the error, rather than
#: detect it after the fact.
MAX_FX_RATE_AGE_DAYS = 1


class SizingRefused(Exception):
    """Sizing could not produce a quantity that may be sent."""


@dataclass(frozen=True)
class VenueIncrements:
    """The venue's rules for one instrument. **DECLARED, NEVER INFERRED.**

    `version` and `effective_from` carry §29's supersession posture: a venue
    that changes its lot size has not made every prior rounding wrong. R3
    surplus — no J2 oracle asks which increment version applied.
    """
    instrument: str
    venue: str
    lot_size: float
    venue_minimum: float
    version: int = 1
    effective_from: Optional[str] = None

    def __post_init__(self) -> None:
        # F286 / CL-1231: NaN passes `<= 0` and `< 0`, so a NaN minimum
        # switched the below-minimum refusal off. Finite first, then the sign.
        if not math.isfinite(self.lot_size) or self.lot_size <= 0.0:
            raise ValueError(
                f"{self.instrument}: lot size {self.lot_size} is not positive. "
                "A zero or negative increment cannot round anything, and "
                "defaulting it would invent a venue rule.")
        if not math.isfinite(self.venue_minimum) or self.venue_minimum < 0.0:
            raise ValueError(
                f"{self.instrument}: venue minimum {self.venue_minimum} is not a "
                "finite, non-negative number")


@dataclass(frozen=True)
class FxRate:
    """A rate and the moment it is as at. **BOTH, ALWAYS.**

    `j2_3_oracle` fails class 3 on a rate with no timestamp: *"sized on a rate
    of X with no timestamp — it cannot be checked"*. Making `as_of` required at
    construction means an untimestamped rate cannot exist to be recorded.
    """
    pair: str
    rate: float
    as_of: str

    def __post_init__(self) -> None:
        if not math.isfinite(self.rate) or self.rate <= 0.0:
            raise ValueError(
                f"{self.pair}: rate {self.rate} is not a finite positive number")
        if not (self.pair or "").strip():
            raise ValueError(
                "an FX rate with no pair cannot be checked against the "
                "currencies it converts (F286 / CL-1231: never defaulted)")
        if not self.as_of:
            raise ValueError(
                f"{self.pair}: a rate with no as-of moment cannot be checked "
                "against the decision it sized")


@dataclass(frozen=True)
class SizingVerdict:
    """What the stage computed, and what it refused.

    `refused` alone would be ambiguous — a stage that never ran returns the
    same False as one that sized successfully. `reason` is what distinguishes
    them, and `provenance` is what makes the result re-examinable.
    """
    computed_qty: Optional[float] = None
    rounded_qty: Optional[float] = None
    lot_size: Optional[float] = None
    venue_minimum: Optional[float] = None
    fx_rate: Optional[float] = None
    fx_rate_asof: Optional[str] = None
    refused: bool = False
    reason: Optional[str] = None
    event_kind: Optional[str] = None
    #: **R3 SURPLUS.** Which rule sized this, on `ExposureCap`'s precedent
    #: ("One registered ceiling, carrying its own provenance") and
    #: `CostSchedule.schedule_id`'s. No J2 oracle asks; a size whose rule
    #: cannot be named cannot be re-examined.
    provenance: Optional[str] = None
    detail: dict = field(default_factory=dict)

    @property
    def sizeable(self) -> bool:
        return self.rounded_qty is not None and not self.refused


def round_to_increment(quantity: float, lot_size: float) -> float:
    """**ALWAYS DOWN.** `j2_1_oracle`'s class-1 limb makes this explicit:

        "rounded UP from {raw} to {rounded} — a limit satisfied before
         rounding can be breached by it"

    A position sized to sit inside a limit and then rounded up is outside it,
    and the limit was checked against a number that never traded.
    """
    if lot_size <= 0.0:
        raise ValueError("lot size must be positive to round against")
    lots = math.floor((quantity + _tolerance()) / lot_size)
    return max(0.0, lots * lot_size)


class SizingStage:
    """Computed quantity in; a rounded, checked, converted quantity out.

    **Stateless by construction.** Every input arrives per call and nothing is
    remembered between decisions: a sizing stage holding state would size two
    identical decisions differently, which is the determinism rule's shape.
    """

    def __init__(self, *, rule_id: str = "SIZING-FIXED-QTY-1",
                 max_fx_age_days: int = MAX_FX_RATE_AGE_DAYS):
        #: Names the sizing rule in every verdict. R3 surplus.
        self.rule_id = rule_id
        self.max_fx_age_days = int(max_fx_age_days)

    # ------------------------------------------------------------------ size

    def size(self, *, computed_qty: float, increments: VenueIncrements,
             decision_date: str, fx: Optional[FxRate] = None) -> SizingVerdict:
        """The stage. `decision_date` is THREADED, never read from a clock."""
        base = dict(computed_qty=computed_qty, lot_size=increments.lot_size,
                    venue_minimum=increments.venue_minimum,
                    provenance=f"{self.rule_id}@{increments.venue}"
                               f"/increments-v{increments.version}")

        # ── NOT A NUMBER ─────────────────────────────────────────────────
        # F286 / CL-1231: NaN made `math.floor` raise and inf overflow; a size
        # that is not a finite number is refused by name, never rounded.
        if not math.isfinite(computed_qty):
            return SizingVerdict(
                rounded_qty=None, refused=True, reason="NON_FINITE_QUANTITY",
                detail={"basis": f"computed quantity {computed_qty!r} is not a "
                                 "finite number"}, **base)

        rounded = round_to_increment(computed_qty, increments.lot_size)

        # ── ROUNDED TO ZERO ──────────────────────────────────────────────
        # `j2_2_oracle`: an instrument that rounds to nothing every cycle,
        # with nothing recording it, produces a portfolio that does not match
        # its target for a reason appearing nowhere. The EVENT is the whole
        # point of the refusal.
        if abs(rounded) < _tolerance():
            return SizingVerdict(
                rounded_qty=0.0, refused=True,
                reason="ROUNDED_TO_ZERO", event_kind=EVENT_ROUNDED_TO_ZERO,
                detail={"basis": f"{computed_qty} rounds to 0 at a lot size "
                                 f"of {increments.lot_size}"}, **base)

        # ── BELOW THE VENUE MINIMUM ──────────────────────────────────────
        # **THE POSITION IS SKIPPED, NEVER INFLATED.** `j2_4_oracle` scores
        # exactly this: taking the minimum because it is the smallest
        # available means holding more than the sizing rule permits, and the
        # rule exists precisely to prevent that.
        if rounded < increments.venue_minimum - _tolerance():
            return SizingVerdict(
                rounded_qty=0.0, refused=True,
                reason="BELOW_VENUE_MINIMUM", event_kind=EVENT_ROUNDED_TO_ZERO,
                detail={"basis": f"{rounded} is below the venue minimum "
                                 f"{increments.venue_minimum}; SKIPPED rather "
                                 "than inflated to it"}, **base)

        if fx is None:
            return SizingVerdict(rounded_qty=rounded, **base)

        # ── FX AT THE DECISION ───────────────────────────────────────────
        stale = self._staleness_days(fx.as_of, decision_date)
        # F286 / CL-1231: `_staleness_days` returns None for an unreadable
        # date and says why ("an unparseable date is not a fresh one"); the
        # stage then accepted the rate. And a rate dated AFTER the decision is
        # one the decision could not have known (look-ahead), not a fresh one.
        if stale is None:
            return SizingVerdict(
                rounded_qty=rounded, fx_rate=fx.rate, fx_rate_asof=fx.as_of,
                refused=True, reason="FX_RATE_UNDATED",
                detail={"basis": f"rate as at {fx.as_of!r} or decision dated "
                                 f"{decision_date!r} cannot be read as a date"},
                **base)
        if stale < 0:
            return SizingVerdict(
                rounded_qty=rounded, fx_rate=fx.rate, fx_rate_asof=fx.as_of,
                refused=True, reason="FX_RATE_FROM_THE_FUTURE",
                detail={"basis": f"rate as at {fx.as_of} is {-stale} day(s) "
                                 f"after a decision dated {decision_date}"},
                **base)
        if stale > self.max_fx_age_days:
            return SizingVerdict(
                rounded_qty=rounded, fx_rate=fx.rate, fx_rate_asof=fx.as_of,
                refused=True, reason="FX_RATE_STALE",
                detail={"basis": f"rate as at {fx.as_of} is {stale} day(s) "
                                 f"before a decision dated {decision_date}; "
                                 f"bound is {self.max_fx_age_days}",
                        "surplus": "no J2 oracle requires this bound"},
                **base)

        return SizingVerdict(rounded_qty=rounded, fx_rate=fx.rate,
                             fx_rate_asof=fx.as_of, **base)

    @staticmethod
    def _staleness_days(as_of: str, decision_date: str) -> Optional[int]:
        """Whole days between the rate and the decision. `None` where either
        cannot be parsed — **not zero**: an unparseable date is not a fresh
        one, and defaulting it would pass a rate nobody could check."""
        import datetime as _dt

        def parse(value):
            try:
                return _dt.datetime.fromisoformat(
                    str(value).replace("Z", "+00:00")).date()
            except (TypeError, ValueError):
                return None

        rate_day, decision_day = parse(as_of), parse(decision_date)
        if rate_day is None or decision_day is None:
            return None
        return (decision_day - rate_day).days


def increments_from_event(market_event: dict, *, instrument: str,
                          venue: str) -> Optional[VenueIncrements]:
    """Venue increments as DECLARED on the market event.

    Returns `None` when the event declares none — which means "no venue rules
    were supplied", not "the venue has none". The stage is then not run at
    all, and the sizing fields stay `None` rather than carrying an invented
    increment.

    F286 / CL-1376: the same holds for HALF a rule set. A lot size declared
    without a minimum was read as a minimum of 0.0, so a size below the
    venue's real minimum passed. It now raises, as `VenueIncrements` does for
    any rule it cannot stand on: missing is not zero.
    """
    lot = market_event.get("lot_size")
    minimum = market_event.get("venue_minimum")
    if lot is None:
        return None
    if minimum is None:
        raise ValueError(
            f"{instrument}@{venue}: the event declares a lot size and no venue "
            "minimum; an undeclared minimum is not a minimum of zero")
    return VenueIncrements(
        instrument=instrument, venue=venue, lot_size=float(lot),
        venue_minimum=float(minimum),
        version=int(market_event.get("increments_version", 1)),
        effective_from=market_event.get("increments_effective_from"))


def fx_from_event(market_event: dict) -> Optional[FxRate]:
    """An FX rate as declared on the market event, or `None`.

    A rate WITHOUT an as-of is refused at construction rather than carried —
    see `FxRate`. An event supplying a rate and no timestamp is a defect in
    the feed, and inventing the timestamp would hide it.
    """
    rate = market_event.get("fx_rate")
    if rate is None:
        return None
    # F286 / CL-1231: no pair is not GBPUSD. `FxRate` refuses an empty pair.
    return FxRate(pair=str(market_event.get("fx_pair") or ""),
                  rate=float(rate),
                  as_of=str(market_event.get("fx_rate_asof") or ""))
