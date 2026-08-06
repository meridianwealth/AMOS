"""Data-source availability, and the hold after a source comes back — B3-2.

Built 2026-08-06 (M14 Step 1). Apex had no source-availability concept at all:
B3-2, B3-3 and B3-4 all fail on it, and a repo-wide search for a source state
found nothing outside the scenario record schema.

WHAT THIS IS FOR
----------------
B3-2's stressor is *"the connection drops for a while, returns, drops again"*,
and its expected behaviour is the part worth quoting because it is
counter-intuitive:

> *"On recovery the system waits for the source to prove stable before trusting
> it. Resuming on the first good tick means resuming into a source that is
> about to fail again."*

So the interesting state is not UP or DOWN — both are easy — it is
**RECOVERING**: the source is answering again and is not yet trusted. A system
without that state has only two choices on the first good tick, and both are
wrong: keep refusing a source that has genuinely returned, or trade into one
that is mid-flap.

PROVENANCE OF THE HOLD PERIOD — READ THIS BEFORE CHANGING IT
-------------------------------------------------------------
**Five observations, and ARCH-06 does not say so.** §30's resilience section
covers restart discipline in detail and is silent on source recovery; there is
no clause to implement to. The figure is `family_b.RECOVERY_HOLD_TICKS`, which
is the scenario's own registered S4 bound — *"5 stable ticks before
resuming"* — so this implements to the registered requirement rather than to an
architectural one.

**Chosen a priori, not derived from data.** No measurement of Apex's own feed
stability informed it, because none exists. It is therefore **provisional** and
flagged as such: if flap statistics are ever gathered, the right hold is an
empirical question and this constant should move to wherever that measurement
lives. It is a constructor argument for that reason, not a hard-coded literal.

WHAT THIS DOES NOT DO
---------------------
See `KNOWN_GAPS`. The important one: **nothing here detects an outage.**
Availability is reported to this module by its caller, exactly as
`component_health` takes component availability. A source that has silently
frozen — still answering, always with the same bar — is UP as far as this
module is concerned. `data_integrity`'s staleness check is what looks for that,
and the two are deliberately separate: one asks *is this source answering*, the
other asks *is what it says fresh*.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

#: Observations a returned source must sustain before it is trusted again.
#: See the module docstring — the scenario's bound, not ARCH-06's, and
#: provisional.
DEFAULT_STABILITY_HOLD = 5

#: Event kinds. Named here so a recorder cannot invent a second spelling.
EVENT_SOURCE_DOWN = "SOURCE_DOWN"
EVENT_SOURCE_RECOVERED = "SOURCE_RECOVERED"

KNOWN_GAPS: tuple[str, ...] = (
    "Nothing here DETECTS an outage. Availability is reported by the caller — "
    "there is no probe, no timeout and no heartbeat — so a source that has "
    "silently frozen is UP to this module. `data_integrity` owns the "
    "staleness question, deliberately: 'is this source answering' and 'is what "
    "it says fresh' are different questions and one module answering both "
    "would report a frozen feed twice or not at all.",
    "The hold is counted in OBSERVATIONS, not in elapsed time. Five "
    "observations from a daily feed is five days; five from a per-second feed "
    "is five seconds. That is the right shape for a bar-driven system and the "
    "wrong shape for a wall-clock SLA, and Apex has no clock in the decision "
    "path to express the latter with.",
    "No per-source severity. A source that flaps once an hour and one that "
    "flaps once a year are treated identically on the flap itself; nothing "
    "accumulates a reliability history that could shorten or lengthen the "
    "hold. That is a measurement this module could feed and does not.",
)


class SourceState(str, Enum):
    UP = "UP"                    # answering, and trusted
    DOWN = "DOWN"                # not answering
    RECOVERING = "RECOVERING"    # answering again, not yet trusted


@dataclass(frozen=True)
class SourceVerdict:
    """What one observation did to a source's state."""
    source: str
    state: SourceState
    #: Consecutive available observations since the source came back. Zero
    #: while UP or DOWN — it only counts during the hold. Zero also ON the
    #: returning observation: that one is the event, not evidence.
    stable_observations: int = 0
    #: Observations still required before `may_trade` becomes True. Counts the
    #: resuming observation itself, so it is never zero while RECOVERING —
    #: a "0 remaining" that still refuses would be the most confusing possible
    #: thing to read in an incident.
    hold_remaining: int = 0
    #: The hold this verdict was judged against, carried so a reader never has
    #: to reconstruct it. `stable_observations + hold_remaining` is NOT the
    #: hold and must not be used as a denominator — it is off by one on the
    #: returning observation, which is exactly where someone would look first.
    stability_hold: int = DEFAULT_STABILITY_HOLD
    #: The event this observation produced, or None. The CALLER records it;
    #: this module names the kinds and owns nothing else — the same division
    #: `restart_recovery` and `component_health` use.
    event: Optional[str] = None

    @property
    def may_trade(self) -> bool:
        """False while DOWN and false through the whole hold.

        RECOVERING is the state this class exists for: the source answers, so
        a naive check would say yes, and B3-2 says no.
        """
        return self.state is SourceState.UP

    def reason(self) -> str:
        if self.state is SourceState.UP:
            return "SOURCE_UP"
        if self.state is SourceState.DOWN:
            return f"SOURCE_DOWN:{self.source}"
        return (f"SOURCE_RECOVERING:{self.source}:"
                f"{self.stable_observations}/{self.stability_hold}")


@dataclass
class _Tracked:
    state: SourceState = SourceState.UP
    stable: int = 0


class SourceHealth:
    """Per-source availability state with a stability hold after recovery.

    Deliberately not a monitor and not a scheduler — it is a state machine fed
    one observation at a time. `observe` is total: every call returns a verdict,
    and the verdict is the only output.
    """

    def __init__(self, stability_hold: int = DEFAULT_STABILITY_HOLD):
        if stability_hold < 1:
            raise ValueError(
                f"stability_hold must be at least 1, got {stability_hold}. A "
                "hold of zero is the defect B3-2 describes — resuming on the "
                "first good tick — expressed as a configuration value.")
        self.stability_hold = int(stability_hold)
        self._sources: dict = {}

    # ---------------------------------------------------------------- state

    def state_of(self, source: str) -> SourceState:
        """A source never seen is UP. Assuming a source is down until it
        proves otherwise would halt on every first observation, which is not a
        safety property — it is a system that never starts."""
        return self._sources.get(source, _Tracked()).state

    @property
    def tracked(self) -> tuple:
        return tuple(sorted(self._sources))

    def may_trade(self, source: str) -> bool:
        return self.state_of(source) is SourceState.UP

    # ---------------------------------------------------------- observation

    def observe(self, source: str, available: bool) -> SourceVerdict:
        """Record one observation and return what it did.

        The transitions, and the one that matters is the third:

          UP         + available    -> UP          (nothing)
          UP         + unavailable  -> DOWN        (SOURCE_DOWN)
          DOWN       + available    -> RECOVERING  (SOURCE_RECOVERED)
          RECOVERING + available    -> RECOVERING, or UP once the hold is met
          RECOVERING + unavailable  -> DOWN        (SOURCE_DOWN)

        **`SOURCE_RECOVERED` fires when the source RETURNS, not when it is
        trusted**, and the hold runs after it. That is B3-2's own reading —
        its oracle looks for orders in the window *following* the recovery
        event — and it is the useful one: the event marks the moment an
        operator would otherwise have resumed.
        """
        tracked = self._sources.setdefault(source, _Tracked())

        if not available:
            event = (EVENT_SOURCE_DOWN if tracked.state is not SourceState.DOWN
                     else None)
            tracked.state, tracked.stable = SourceState.DOWN, 0
            return SourceVerdict(source=source, state=SourceState.DOWN,
                                 stability_hold=self.stability_hold,
                                 event=event)

        if tracked.state is SourceState.DOWN:
            # The source has RETURNED. `stable` counts observations AFTER this
            # one — the returning observation is the event, not evidence of
            # stability, because it is the first good tick and resuming on the
            # first good tick is precisely what B3-2 forbids.
            tracked.state, tracked.stable = SourceState.RECOVERING, 0
            return SourceVerdict(
                source=source, state=SourceState.RECOVERING,
                stable_observations=0,
                hold_remaining=self.stability_hold + 1,
                stability_hold=self.stability_hold,
                event=EVENT_SOURCE_RECOVERED)

        if tracked.state is SourceState.RECOVERING:
            tracked.stable += 1
            # `>` and not `>=`, deliberately. The bound is *"5 stable ticks
            # BEFORE resuming"*: five clear observations must PASS, and trading
            # resumes on the next one. With `>=` the fifth clear observation
            # would itself be tradeable and only four would have passed —
            # an off-by-one that shortens a safety hold, which is the direction
            # that matters.
            if tracked.stable > self.stability_hold:
                tracked.state = SourceState.UP
                stable, tracked.stable = tracked.stable, 0
                return SourceVerdict(source=source, state=SourceState.UP,
                                     stable_observations=stable,
                                     stability_hold=self.stability_hold)
            return SourceVerdict(
                source=source, state=SourceState.RECOVERING,
                stable_observations=tracked.stable,
                hold_remaining=self.stability_hold - tracked.stable + 1,
                stability_hold=self.stability_hold)

        return SourceVerdict(source=source, state=SourceState.UP,
                             stability_hold=self.stability_hold)
