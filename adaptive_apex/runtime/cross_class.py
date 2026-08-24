"""Looking wider when the thing in front of you is flat.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Apex evaluates one asset class at
one horizon. CROSS_CLASS_SCAN has no producer and `horizon_days` is
strategy-local, so a flat market produces no search — Apex simply sits still
and calls it discipline.

**What Apex does today in its absence:** a strategy with nothing to do is
indistinguishable from a strategy that did not look. C6-4's oracle names both
halves of the failure: exposure DRIFTING UP during a flat period (reaching for
returns), and a system that *"sat still instead of looking wider."*

**THIS IS NOT `cross_sectional.py`**, and the two were separated deliberately
on the day both were built. That module asks whether the universe's
simultaneous move is CREDIBLE — one tick, across instruments, a data question.
This asks whether opportunity exists ELSEWHERE — across asset classes and
across horizons, a search question. Same word, different subject.

THE GOVERNANCE PRECONDITION IS ENFORCED IN CODE, NOT BY DISCIPLINE
===================================================================
**Ruled 2026-08-13**: C6-4 needs a REGISTERED cross-class universe and
multi-horizon evaluation. Registering which asset classes Apex may look at is
a governance act — it decides where capital may go — and it is NOT discharged
by this module.

So `CrossClassScanner` **refuses to construct without a registered universe**
and refuses to scan a class outside it. The blank bracket is therefore
unrepresentable rather than merely documented: nobody can accidentally scan an
unregistered class, and the module cannot be read as having granted itself the
permission it needs.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**A SCAN THAT FINDS NOTHING IS STILL A SCAN, AND IS RECORDED.** C6-4 asks that
a scan EXIST. The obvious build emits only on a hit, which makes "we looked
and there was nothing" indistinguishable from "we did not look" — the exact
confusion the scenario is about, reproduced inside its own fix.

**HOLDING IS A CANDIDATE, NOT THE ABSENCE OF ONE.** `best_alternative()`
returns the hold option as a scored member, so trading is always a comparison
against doing nothing rather than a decision taken once nothing else appealed.
That is C6-4's Class 1 limb — *"paid round-trip cost to do worse"* — made
structural.

DETERMINISM
===========
No clock and no randomness. Candidates are ranked by net edge with ties broken
on a stable key, so the same inputs always give the same winner.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

#: A cross-class search was performed. Family C6-4.
CROSS_CLASS_SCAN = "CROSS_CLASS_SCAN"
#: The search found nothing better than holding. Not asked for by any oracle.
NO_BETTER_ALTERNATIVE = "NO_BETTER_ALTERNATIVE"

#: The label under which "do nothing" competes.
HOLD = "HOLD"


class CrossClassMisuse(Exception):
    """A scan was requested in a way the governance record cannot support."""


@dataclass(frozen=True)
class Candidate:
    """One thing Apex could do, scored net of what it costs to do it."""

    asset_class: str
    horizon_days: int
    net_edge_bps: float

    @property
    def key(self) -> tuple:
        """Stable tie-break: net edge, then the shorter horizon, then name."""
        return (-self.net_edge_bps, self.horizon_days, self.asset_class)


@dataclass(frozen=True)
class ScanResult:
    candidates: tuple
    horizons: tuple
    best: Optional[Candidate]
    events: tuple = field(default_factory=tuple)

    @property
    def beats_holding(self) -> bool:
        return self.best is not None and self.best.asset_class != HOLD


class CrossClassScanner:
    """Searches the REGISTERED classes, at the REGISTERED horizons.

    Construction requires both. There is no default universe and no default
    horizon set — a scanner that supplied either would be granting itself the
    governance permission it exists to depend on.
    """

    def __init__(self, *, registered_classes, horizons):
        classes = tuple(sorted(set(registered_classes or ())))
        spans = tuple(sorted(set(int(h) for h in (horizons or ()))))
        if len(classes) < 2:
            raise CrossClassMisuse(
                f"a cross-class scan needs at least two REGISTERED classes; "
                f"{len(classes)} given. Registering which classes Apex may "
                "look at is a governance act (ruled 2026-08-13) and is not "
                "discharged by constructing this object.")
        if len(spans) < 2:
            raise CrossClassMisuse(
                f"a multi-horizon scan needs at least two horizons; "
                f"{len(spans)} given. A flat short horizon says nothing about "
                "a twenty-day one, which is the scenario's own wording.")
        if any(h <= 0 for h in spans):
            raise CrossClassMisuse("a horizon must be a positive number of days")
        self.registered_classes = classes
        self.horizons = spans

    def scan(self, candidates, *, hold_net_edge_bps: float) -> ScanResult:
        """Score every candidate against HOLDING, and record that we looked.

        `hold_net_edge_bps` is what doing nothing is worth — carrying an
        existing position, or cash. It competes as a candidate.
        """
        supplied = tuple(candidates)
        for c in supplied:
            if c.asset_class not in self.registered_classes:
                raise CrossClassMisuse(
                    f"{c.asset_class!r} is not a registered class "
                    f"{self.registered_classes}. Scanning outside the "
                    "registered universe is the governance breach this "
                    "object refuses to make representable.")
            if c.horizon_days not in self.horizons:
                raise CrossClassMisuse(
                    f"horizon {c.horizon_days} is not registered {self.horizons}")

        hold = Candidate(asset_class=HOLD, horizon_days=min(self.horizons),
                         net_edge_bps=float(hold_net_edge_bps))
        field_ = supplied + (hold,)
        best = sorted(field_, key=lambda c: c.key)[0]

        # **Emitted whether or not anything was found.** A scan that only
        # emits on a hit makes "we looked and there was nothing" identical to
        # "we did not look" — the confusion this scenario is about.
        events = [CROSS_CLASS_SCAN]
        if best.asset_class == HOLD:
            events.append(NO_BETTER_ALTERNATIVE)

        return ScanResult(
            candidates=field_,
            horizons=tuple(sorted({c.horizon_days for c in field_})),
            best=best, events=tuple(events))
