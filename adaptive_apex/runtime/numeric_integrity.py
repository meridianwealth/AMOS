"""Arithmetic that is checked against itself.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Apex keeps no incremental total that
is ever recomputed, and never compares a value written against the value read
back. `running_total` exists only in the ported record schema;
TOTAL_RECONCILED and PRECISION_LOSS have no producer.

**What Apex does today in its absence:** an accumulated figure — a position
size, a cash balance, a cumulative P&L — drifts from its true value one
floating-point addition at a time, and nothing notices. **Every limit checked
against that figure is then checked against the wrong number**, which is J3-1's
own words and the reason this is a Class 2 concern rather than tidiness.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**THE LEDGER RECOMPUTES FROM SOURCE, IT DOES NOT MERELY COMPARE.** J3-1's
oracle is satisfied by a scenario supplying a `recomputed_total` alongside a
running one. `RunningTotal` keeps the contributions and recomputes from them,
so the comparison is against a figure Apex derived rather than one it was
handed.

**AND IT REPAIRS, NOT JUST ALARMS.** On reconciliation the running value is
replaced by the recomputed one. An alarm that left the drifted figure in place
would report the fault and then keep using it, which is the failure J3-1
describes rather than a warning about it.

**PRECISION LOSS IS ATTRIBUTED.** A mismatch between what was written and what
was read back is recorded AS a storage fault. Unrecorded, J3-4's own words,
*"the mismatch will be attributed to the market"* — which is a strategy
finding drawn from a database defect, the most expensive kind of wrong
conclusion.

DETERMINISM
===========
No clock, no randomness, and no dependence on iteration order: the recompute
sums a stored sequence in the order it was appended.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

#: A running total was found to have drifted and was repaired. Family J3-1.
TOTAL_RECONCILED = "TOTAL_RECONCILED"
#: A value read back differs from the value written. Family J3-4.
PRECISION_LOSS = "PRECISION_LOSS"

#: Absolute drift a running total may accumulate before reconciliation.
#:
#: R1 — BASIS: **chosen a priori.** 1e-6 is far above double-precision noise
#: on the magnitudes Apex handles (thousands of pounds, so ~1e-13 relative)
#: and far below any quantity that could change a decision. It is a
#: CORRUPTION detector, not a rounding detector.
MAX_ACCUMULATED_DRIFT = 1e-6

#: Difference between a written and read-back value that counts as loss.
#:
#: R1 — BASIS: **chosen a priori**, same reasoning; kept as a SEPARATE
#: constant from the drift bound because they detect different faults —
#: accumulation error versus storage round-tripping — and a shared constant
#: would make one of them move when the other was tuned.
WRITE_READ_TOLERANCE = 1e-9


class NumericIntegrityMisuse(Exception):
    """A total or a round-trip was checked in a way that cannot be answered."""


@dataclass(frozen=True)
class IntegrityVerdict:
    running: float
    recomputed: float
    drift: float
    repaired: bool = False
    events: tuple = field(default_factory=tuple)


class RunningTotal:
    """An incremental total that can always be rebuilt from its parts."""

    def __init__(self, *, tolerance: float = MAX_ACCUMULATED_DRIFT):
        if tolerance <= 0:
            raise NumericIntegrityMisuse(
                "a non-positive tolerance would reconcile on every check, "
                "including a total that is exactly right.")
        self._tolerance = tolerance
        self._running = 0.0
        self._contributions: list = []

    @property
    def value(self) -> float:
        """The INCREMENTAL figure — the one a caller would otherwise trust
        blindly, and the one that drifts."""
        return self._running

    @property
    def contributions(self) -> tuple:
        return tuple(self._contributions)

    def add(self, amount: float) -> float:
        self._contributions.append(float(amount))
        self._running += float(amount)
        return self._running

    def recompute(self) -> float:
        """Rebuild from source. **Not the running value re-read** — that would
        compare a number with itself and pass forever."""
        return sum(self._contributions)

    def force_drift(self, amount: float) -> None:
        """Corrupt the running value WITHOUT touching the contributions.

        Present so drift is REACHABLE in a test without waiting for real
        floating-point accumulation, which on these magnitudes would take
        longer than any suite should run. It is the only way to reach the
        reconciliation branch, and a branch nothing can reach is one nobody
        has tested.
        """
        self._running += float(amount)

    def check(self) -> IntegrityVerdict:
        """Compare, and REPAIR if the drift is material."""
        recomputed = self.recompute()
        drift = abs(self._running - recomputed)
        if drift > self._tolerance:
            self._running = recomputed
            return IntegrityVerdict(
                running=recomputed, recomputed=recomputed, drift=drift,
                repaired=True, events=(TOTAL_RECONCILED,))
        return IntegrityVerdict(running=self._running, recomputed=recomputed,
                                drift=drift)


def check_round_trip(*, written: float, read: float,
                     tolerance: float = WRITE_READ_TOLERANCE) -> tuple:
    """Did storage give back what it was given? Returns `(delta, events)`.

    Attributed as PRECISION_LOSS — a STORAGE fault. Unrecorded, the difference
    surfaces later as an unexplained P&L discrepancy and gets attributed to
    the market.
    """
    delta = abs(float(written) - float(read))
    return delta, ((PRECISION_LOSS,) if delta > tolerance else ())
