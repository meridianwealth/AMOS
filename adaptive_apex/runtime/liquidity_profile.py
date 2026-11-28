"""Liquidity across the universe, not liquidity over time.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Apex classifies no name as liquid or
thin. `spread_bps` arrives per instrument and reaches the feature engine, and
`liquidity_regime.classify` turns one spread into one state — but nothing holds
the universe's SHAPE: how many names are tight, how many wide, and what that
composition was yesterday. `LIQUIDITY_PROFILE_CHANGED` has no producer.

**What Apex does today in its absence:** a spread is an input to one sizing
calculation per instrument and is then forgotten. When the thin names stop
reporting, the universe that remains is easier to trade and smaller, and
nothing records that the tradeable profile moved — so, in B2-2's own words,
*"sizing still assumes the instruments that disappeared."*

**THIS IS NOT `liquidity_regime.py`, AND THE AXIS IS THE DIFFERENCE.** That
module asks *what state is this market in, and has it persisted* — one
instrument, across time. This one asks *what does the universe look like right
now* — many instruments, at one moment. Same word, perpendicular questions.
The separation follows the one already drawn between `universe_state.py` and
`cross_sectional.py` on the same reasoning.

**AND IT NEVER RE-DERIVES A THRESHOLD.** The tier for a single name comes from
`liquidity_regime.classify`, called, never copied. `TIGHT_BELOW_BPS` and
`WIDE_ABOVE_BPS` are ruled figures with one home; a second module applying its
own cutoffs would be two answers to "is this name thin", which is R-002's
shape.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
`b2_2_oracle` asks for one thing: that a `LIQUIDITY_PROFILE_CHANGED` event
exists, and that no order after it exceeds a cap the scenario supplies. A flag
set on any difference would satisfy it. The surplus:

**MEMBERSHIP CHANGE AND RECLASSIFICATION ARE REPORTED APART.** A profile can
move because names LEFT, or because a name that stayed got wider. Those demand
different responses — the first is a universe problem, the second a market one
— and a single "the profile changed" conflates them into a number that cannot
be acted on. `ProfileChange` names both, and either alone fires the event.

**AN UNPRICED NAME IS NOT A THIN NAME.** `classify(None)` is a missing
observation, and this module keeps those in their own bucket rather than
folding them into WIDE. A universe whose spreads stopped arriving would
otherwise read as a universe that became illiquid, and the response to those
two is not the same.

**THE PROFILE IS A COMPOSITION, NOT A SCALAR.** No oracle here reads the
per-tier counts. They exist because "the profile changed" is unfalsifiable
without them: a reader cannot check a change they cannot see the shape of.

DETERMINISM
===========
No clock and no randomness. The caller supplies the observation; ordering is
the caller's ordering; nothing is generated.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional

from adaptive_apex.runtime.liquidity_regime import LiquidityState, classify

#: The universe's liquidity composition moved. Family B2-2.
LIQUIDITY_PROFILE_CHANGED = "LIQUIDITY_PROFILE_CHANGED"

#: Names whose spread did not arrive. **Held apart from every tier**, because
#: a missing observation is not a wide one — see the module note.
UNPRICED = "UNPRICED"


class LiquidityProfileMisuse(Exception):
    """A profile was asked for in a way that cannot be answered."""


@dataclass(frozen=True)
class LiquidityProfile:
    """The universe's liquidity composition at one moment."""

    #: instrument -> tier, one entry per member offered.
    tiers: Mapping[str, str]

    @property
    def composition(self) -> dict:
        """How many names in each tier, including `UNPRICED`.

        Reported as counts rather than fractions: a fraction hides whether the
        universe shrank, and shrinking is precisely what B2-2 is about.
        """
        counts: dict = {}
        for tier in self.tiers.values():
            counts[tier] = counts.get(tier, 0) + 1
        return counts

    @property
    def members(self) -> frozenset:
        return frozenset(self.tiers)

    def tier_of(self, instrument: str) -> str:
        try:
            return self.tiers[instrument]
        except KeyError:
            raise LiquidityProfileMisuse(
                f"{instrument} is not in this profile; reporting a tier for a "
                "name the universe never held would answer a question nobody "
                "could have asked") from None


@dataclass(frozen=True)
class ProfileChange:
    """What moved between two profiles, with the two causes held apart."""

    departed: frozenset
    arrived: frozenset
    #: instrument -> (was, now), for names present in BOTH profiles whose tier
    #: moved. Membership changes are never reported here.
    reclassified: Mapping[str, tuple]
    previous: LiquidityProfile
    current: LiquidityProfile

    @property
    def membership_changed(self) -> bool:
        return bool(self.departed or self.arrived)

    @property
    def changed(self) -> bool:
        return self.membership_changed or bool(self.reclassified)

    @property
    def events(self) -> tuple:
        return (LIQUIDITY_PROFILE_CHANGED,) if self.changed else ()

    def detail(self) -> dict:
        return {
            "departed": sorted(self.departed),
            "arrived": sorted(self.arrived),
            "reclassified": {k: list(v) for k, v in
                             sorted(self.reclassified.items())},
            "previous_composition": self.previous.composition,
            "current_composition": self.current.composition,
        }


def profile(spreads: Mapping[str, Optional[float]]) -> LiquidityProfile:
    """Classify every member of the universe by its observed spread.

    A name whose spread is `None` is UNPRICED, never WIDE.
    """
    if spreads is None:
        raise LiquidityProfileMisuse(
            "a universe with no spread mapping has no profile; an empty "
            "mapping is a universe with no members and is answerable, but "
            "None is a question that was never asked")
    tiers = {}
    for instrument, spread in spreads.items():
        if spread is None:
            tiers[instrument] = UNPRICED
            continue
        state = classify(spread)
        tiers[instrument] = (state.value if isinstance(state, LiquidityState)
                             else str(state))
    return LiquidityProfile(tiers=tiers)


def compare(previous: Optional[LiquidityProfile],
            current: LiquidityProfile) -> Optional[ProfileChange]:
    """What moved, or `None` where there is nothing to compare against.

    `previous=None` returns `None`: the first profile of a run is not a
    change, and reporting one would say the universe moved from nothing.
    The same rule `regime_events.detect` applies to the first call, for the
    same reason.
    """
    if previous is None:
        return None
    departed = previous.members - current.members
    arrived = current.members - previous.members
    reclassified = {
        name: (previous.tiers[name], current.tiers[name])
        for name in sorted(previous.members & current.members)
        if previous.tiers[name] != current.tiers[name]
    }
    return ProfileChange(departed=frozenset(departed),
                         arrived=frozenset(arrived),
                         reclassified=reclassified,
                         previous=previous, current=current)
