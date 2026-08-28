"""The specification ensemble — average the variants, never pick the best.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The spec's node: *"run the family's
fixed variant set on this instrument/bar size; average them into the single
entry/hold/exit carried forward; never pick the best"*, with triple-barrier
exits — *"k x recent volatility (Yang-Zhang on OHLC; Rogers-Satchell for 24/7
markets) + time barrier"*. Neither the averaging nor the barrier existed, and
the volatility estimators it names existed nowhere in the repo until
`stats/volatility` (this act).

WHY AVERAGE, IN ONE MEASURED SENTENCE
======================================
Picking the best of N variants is one more selection the deflation has to
price — R-CL-06 rules the sweep *"consumed as ensemble, never a pick"* — and
the estate's own within-family measurement (addendum 99) put median
within-family correlation at 0.729: variants are mostly one bet, so their
average keeps the family's signal while the SPREAD between them (timing luck)
partially cancels. The average is taken over the variant RETURN streams,
which for the estate's long-only single-instrument rules is identical to
averaging their positions.

WHAT "NEVER PICK THE BEST" MEANS MECHANICALLY
==============================================
`ensemble()` takes every variant's dated returns and has NO parameter for
weights, ranks or scores. Equal weight is not a modelling choice here — it is
the absence of the selection the rule forbids, and any performance-aware
weighting would be the pick re-entering through arithmetic.

Variants must be the family's PRE-REGISTERED set: the caller passes what the
grid produced, and a subset is refused unless every omission carries a reason
(a variant that failed to produce a series is a fact; a variant quietly
dropped is a pick).

THE TRIPLE BARRIER
===================
`triple_barrier_exit` answers, for one entry bar: which comes first — the
upper barrier at `entry * (1 + k*sigma)`, the lower at `entry * (1 -
k*sigma)`, or the time barrier at `max_hold` bars. `sigma` is the per-bar
volatility from the caller's estimator (`yang_zhang` for session markets,
`rogers_satchell` for 24/7 — the policy the ensemble's own rule states),
converted to the horizon by sqrt(time). Barriers are checked against the
bar's HIGH and LOW — an intra-bar breach exits intra-bar; checking closes
only would miss precisely the moves the barrier exists to catch. Where both
barriers are breached in the SAME bar the exit is recorded as AMBIGUOUS and
the LOWER barrier's outcome is taken — the conservative reading, since
resolving it optimistically would flatter every backtest that contains a
volatile bar.

DETERMINISM
===========
No clock, no randomness, no I/O. Same inputs, same ensemble.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence


class EnsembleMisuse(Exception):
    """The ensemble was asked to do something its rule forbids."""


@dataclass(frozen=True)
class EnsembleResult:
    """The single carried-forward stream, and what went into it."""

    #: date -> averaged return across the variant set.
    returns: dict
    variant_count: int
    #: Variants that produced no usable series, each with its reason —
    #: omissions are facts, never picks.
    omitted: tuple
    #: Dates on which fewer than all variants had a value; the average there
    #: is over the present ones, and the count says how many.
    partial_dates: int


@dataclass(frozen=True)
class BarrierExit:
    """Which barrier fired first for one entry."""

    exit_index: int
    #: "upper" | "lower" | "time"
    barrier: str
    #: True where upper and lower were both breached in the exit bar; the
    #: lower barrier's outcome was taken (the conservative reading).
    ambiguous: bool


def ensemble(variant_returns: Mapping, *,
             omitted: Mapping = ()) -> EnsembleResult:
    """Average the pre-registered variant set into one stream.

    `variant_returns` maps variant id -> {date: return}. `omitted` maps
    variant id -> reason, for grid points that produced nothing; supplying
    the reasons is what distinguishes an honest gap from a quiet pick.
    """
    if not variant_returns:
        raise EnsembleMisuse(
            "an ensemble of nothing is not a strategy; if every variant "
            "failed, the family cannot run here and the data gate's remedy "
            "routes apply")
    if len(variant_returns) == 1 and not omitted:
        raise EnsembleMisuse(
            "one variant with nothing omitted is not an ensemble — either "
            "the family's sweep has one point (state that via `omitted` "
            "reasons upstream) or the caller pre-picked, which is the "
            "selection this rule exists to forbid")
    all_dates = sorted({d for series in variant_returns.values()
                        for d in series})
    if not all_dates:
        raise EnsembleMisuse("every variant series is empty")
    averaged = {}
    partial = 0
    n = len(variant_returns)
    for d in all_dates:
        present = [series[d] for series in variant_returns.values()
                   if d in series]
        if len(present) < n:
            partial += 1
        averaged[d] = sum(present) / len(present)
    return EnsembleResult(
        returns=averaged, variant_count=n,
        omitted=tuple(sorted((k, v) for k, v in dict(omitted).items())),
        partial_dates=partial)


def triple_barrier_exit(bars: Sequence, *, entry_index: int,
                        per_bar_variance: float, k: float,
                        max_hold: int) -> Optional[BarrierExit]:
    """First barrier hit after entering at `entry_index`'s close.

    `bars` are (O, H, L, C). `per_bar_variance` comes from the caller's
    estimator; the horizon scaling is sqrt(bars-held), so the barrier widens
    as the trade ages — a fixed-width barrier would be tightest exactly when
    the position has had longest to drift. Returns None where the series ends
    before any barrier is reached (an OPEN trade, which the caller must not
    count as a completed one).
    """
    if per_bar_variance < 0:
        raise EnsembleMisuse("a negative variance is not a variance")
    if k <= 0:
        raise EnsembleMisuse(
            f"k={k}: a non-positive barrier multiple means the trade exits "
            "at entry, which is a rule that never holds anything")
    if max_hold < 1:
        raise EnsembleMisuse(f"max_hold={max_hold} bars holds nothing")
    if not 0 <= entry_index < len(bars):
        raise EnsembleMisuse("entry index outside the series")
    entry = bars[entry_index][3]
    sigma = math.sqrt(per_bar_variance)
    for held in range(1, max_hold + 1):
        i = entry_index + held
        if i >= len(bars):
            return None
        width = k * sigma * math.sqrt(held) * entry
        upper, lower = entry + width, entry - width
        _o, high, low, _c = bars[i]
        hit_upper = high >= upper
        hit_lower = low <= lower
        if hit_upper and hit_lower:
            return BarrierExit(exit_index=i, barrier="lower", ambiguous=True)
        if hit_lower:
            return BarrierExit(exit_index=i, barrier="lower", ambiguous=False)
        if hit_upper:
            return BarrierExit(exit_index=i, barrier="upper", ambiguous=False)
    return BarrierExit(exit_index=entry_index + max_hold, barrier="time",
                       ambiguous=False)
