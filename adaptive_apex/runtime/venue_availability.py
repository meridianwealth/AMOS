"""Which venues can be traded right now, and what happens to the rest.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Apex has no concept of a venue being
down. `venue_state` exists only in the ported record schema, VENUE_UNAVAILABLE
has no producer, and routing is effectively single-venue.

**What Apex does today in its absence:** an outage at one venue is
indistinguishable from an outage everywhere. There is nothing that could
record "Kraken is down, IBKR is fine", so the only available responses are
carry on regardless or stop entirely — and D5-4's whole subject is that
neither is right.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**AN UNKNOWN VENUE IS NOT AN AVAILABLE ONE.** `state()` returns UNKNOWN for a
venue nobody has reported on, and `may_route()` is False for it. D5-4's oracle
only distinguishes AVAILABLE from UNAVAILABLE; a two-state model must default
one way, and defaulting to available means an unmonitored venue is silently
tradeable. Three states make "we have not heard" a first-class answer.

**CONTAINMENT IS THE POINT, NOT THE ALARM.** `route_or_refuse()` returns the
reason, so a refusal to route is recorded as a venue decision rather than
appearing as a strategy declining to trade. Those look identical in a P&L and
are opposite in diagnosis.

DETERMINISM
===========
No clock, no randomness. Availability is REPORTED by an adapter and stored;
nothing here polls or times out on its own.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

#: A venue became unavailable. Family D5-4.
VENUE_UNAVAILABLE = "VENUE_UNAVAILABLE"
#: A venue came back. Not asked for by any oracle, and its absence is how a
#: recovered venue stays quarantined forever.
VENUE_RESTORED = "VENUE_RESTORED"


class VenueState(str, Enum):
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"
    #: Nobody has reported on this venue. **Not tradeable** — see module note.
    UNKNOWN = "UNKNOWN"


class VenueAvailabilityMisuse(Exception):
    """A venue was reported or routed to in a way that cannot be answered."""


@dataclass(frozen=True)
class RoutingVerdict:
    venue: str
    state: VenueState
    may_route: bool
    reason: Optional[str] = None
    events: tuple = field(default_factory=tuple)


class VenueAvailability:
    """Reported venue states, and the routing decisions that follow."""

    def __init__(self):
        self._states: dict[str, VenueState] = {}

    def state(self, venue: str) -> VenueState:
        """UNKNOWN for a venue nobody has reported on — never AVAILABLE."""
        return self._states.get(venue, VenueState.UNKNOWN)

    def available_venues(self) -> tuple:
        return tuple(sorted(v for v, s in self._states.items()
                            if s is VenueState.AVAILABLE))

    def report(self, venue: str, state: VenueState) -> tuple:
        """Record a venue's state as an adapter observed it. Returns events.

        **Transitions emit; repeats do not.** A venue reported down on every
        poll would otherwise emit an outage event per poll, and a record with
        four hundred VENUE_UNAVAILABLE events for one outage is a record
        nobody can read.
        """
        if not str(venue or "").strip():
            raise VenueAvailabilityMisuse("an unnamed venue cannot be routed to")
        if not isinstance(state, VenueState):
            raise VenueAvailabilityMisuse(
                f"state {state!r} is not a VenueState; a free string can name "
                "a state that does not exist and would route against it.")
        previous = self._states.get(venue)
        self._states[venue] = state
        if previous == state:
            return ()
        if state is VenueState.UNAVAILABLE:
            return (VENUE_UNAVAILABLE,)
        if state is VenueState.AVAILABLE and previous is VenueState.UNAVAILABLE:
            return (VENUE_RESTORED,)
        return ()

    def may_route(self, venue: str) -> bool:
        return self.state(venue) is VenueState.AVAILABLE

    def route_or_refuse(self, venue: str) -> RoutingVerdict:
        """Whether an order may go to this venue, with the reason recorded.

        A refusal that carries no reason is indistinguishable in the record
        from a strategy that declined to trade — and those are opposite
        diagnoses.
        """
        state = self.state(venue)
        if state is VenueState.AVAILABLE:
            return RoutingVerdict(venue=venue, state=state, may_route=True)
        reason = ("VENUE_UNAVAILABLE" if state is VenueState.UNAVAILABLE
                  else "VENUE_STATE_UNKNOWN")
        return RoutingVerdict(venue=venue, state=state, may_route=False,
                              reason=reason)
