"""Moving a portfolio toward target weights, as one act rather than many.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Apex holds no target weights and has
no concept of a rebalance. `rebalance_id` and `netted_qty` exist only in the
ported record schema; REBALANCE_PARTIAL and TARGET_DRIFT_EXCEEDED have no
producer.

**What Apex does today in its absence:** every order is its own event with no
membership in a larger intention. Two orders in the same instrument inside one
rebalance are indistinguishable from two unrelated decisions, so the spread is
paid twice and nothing records that it need not have been. A rebalance that
half-completed leaves a portfolio matching NEITHER the old target nor the new
one, and no state says so.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**NETTING IS COMPUTED, NOT ASSERTED.** `plan()` collapses offsetting legs in
the same instrument to one net order. H3-1's oracle only checks that a netted
quantity was RECORDED and that one order exists per instrument per cycle; what
is built performs the netting, so the recorded figure is a result rather than
a claim.

**DRIFT IS CUMULATIVE, AND THAT IS THE WHOLE POINT.** H3-4's own words: *"each
shortfall is within tolerance and the accumulation is not."* A per-rebalance
tolerance check can pass forever while the portfolio walks away from target.
`RebalanceLedger` carries drift ACROSS cycles, which no single-cycle check
could see.

**A PARTIAL REBALANCE IS A STATE, NOT AN EVENT THAT PASSED.** `RebalanceResult`
reports which legs are outstanding, so the portfolio's actual position between
two targets is recoverable rather than merely flagged.

DETERMINISM
===========
No clock and no randomness. Cycle ids are supplied by the caller, never
generated, so the same plan always produces the same ids.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

#: Some legs of a rebalance did not fill. Family H3-3.
REBALANCE_PARTIAL = "REBALANCE_PARTIAL"
#: Cumulative drift from target has exceeded its bound. Family H3-4.
TARGET_DRIFT_EXCEEDED = "TARGET_DRIFT_EXCEEDED"

#: Fraction of target weight below which a leg is not worth trading.
#:
#: R1 — BASIS: **chosen a priori.** 0.005 is half a percent of portfolio
#: weight; below it the spread and fees exceed the tracking benefit. Stated as
#: a choice, and it is the figure most likely to change once real costs per
#: instrument are measured.
MIN_REBALANCE_WEIGHT = 0.005

#: Cumulative absolute drift from target at which the ledger alarms.
#:
#: R1 — BASIS: **chosen a priori.** 0.05 is five percent of portfolio weight
#: accumulated across cycles — large enough that ordinary rounding does not
#: reach it, small enough that the portfolio is still recognisably the
#: intended one when it fires.
DRIFT_BOUND = 0.05


class RebalanceMisuse(Exception):
    """A rebalance was planned or recorded in a way that cannot be answered."""


@dataclass(frozen=True)
class RebalanceLeg:
    instrument: str
    netted_qty: float
    rebalance_id: str


@dataclass(frozen=True)
class RebalanceResult:
    rebalance_id: str
    intended: int
    filled: int
    outstanding: tuple = field(default_factory=tuple)
    cumulative_drift: float = 0.0
    events: tuple = field(default_factory=tuple)

    @property
    def is_partial(self) -> bool:
        return 0 < self.filled < self.intended


def plan(*, rebalance_id: str, current: dict, target: dict,
         min_weight: float = MIN_REBALANCE_WEIGHT) -> tuple:
    """One NET leg per instrument, offsetting moves already collapsed.

    `current` and `target` map instrument -> weight. Instruments in either
    are considered, so an instrument dropping to zero produces a sell leg
    rather than being forgotten.
    """
    if not str(rebalance_id or "").strip():
        raise RebalanceMisuse(
            "a rebalance without an id cannot be netted: legs are grouped by "
            "cycle, and an unnamed cycle pools every rebalance into one.")
    legs = []
    for inst in sorted(set(current) | set(target)):
        delta = float(target.get(inst, 0.0)) - float(current.get(inst, 0.0))
        if abs(delta) < min_weight:
            continue
        legs.append(RebalanceLeg(instrument=inst, netted_qty=delta,
                                 rebalance_id=rebalance_id))
    return tuple(legs)


class RebalanceLedger:
    """Rebalance outcomes and the drift they leave behind, across cycles."""

    def __init__(self, *, drift_bound: float = DRIFT_BOUND):
        if drift_bound <= 0:
            raise RebalanceMisuse(
                "a non-positive drift bound would alarm on a portfolio "
                "exactly at target.")
        self._bound = drift_bound
        self._drift = 0.0
        self._cycles: dict[str, RebalanceResult] = {}

    @property
    def cumulative_drift(self) -> float:
        return self._drift

    def record(self, *, rebalance_id: str, legs, filled_instruments) -> RebalanceResult:
        """Record which legs of a planned rebalance actually filled.

        **Drift accumulates from the UNFILLED legs**, because that is exactly
        the weight the portfolio failed to move. It is never reset by a later
        successful cycle — a cycle that worked does not undo the shortfall of
        one that did not, and resetting is how "each shortfall is within
        tolerance" becomes a portfolio nobody intended.
        """
        if rebalance_id in self._cycles:
            raise RebalanceMisuse(
                f"cycle {rebalance_id!r} was already recorded. Re-recording "
                "would double-count its drift.")
        legs = tuple(legs)
        filled = set(filled_instruments)
        outstanding = tuple(leg for leg in legs
                            if leg.instrument not in filled)
        self._drift += sum(abs(leg.netted_qty) for leg in outstanding)

        events = []
        if legs and outstanding and len(outstanding) < len(legs):
            events.append(REBALANCE_PARTIAL)
        if self._drift > self._bound:
            events.append(TARGET_DRIFT_EXCEEDED)

        result = RebalanceResult(
            rebalance_id=rebalance_id, intended=len(legs),
            filled=len(legs) - len(outstanding), outstanding=outstanding,
            cumulative_drift=self._drift, events=tuple(events))
        self._cycles[rebalance_id] = result
        return result
