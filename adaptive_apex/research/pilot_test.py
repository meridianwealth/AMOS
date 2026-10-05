"""The pilot — a cheap kill before an expensive one, with two outcomes only.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The spec's pilot node fixes the
window by rule — *"length = shortest span yielding the family's minimum
completed-trade count on this bar size; must span >= 2 regime labels; drawn
from inside in-sample, never the held-out; position fixed by rule (block
immediately before held-out start); counts as one trial"* — and R-CL-22 fixes
the outcomes: *"NO parameter change is permitted at the pilot; the only
outcomes are continue or kill."* Nothing implemented it.

WHAT THE PILOT KILLS ON, AND WHAT IT ONLY RECORDS
==================================================
The spec states the window rule precisely and the pass criterion not at all.
Under the protocol, an unstated threshold is not invented: **the pilot kills
only on DEFINED violations of its own window rule, verified ex post** —

  * the window produced fewer completed trades than the family minimum
    (the sizing estimate was bars x a-priori turnover; the pilot is where the
    ACTUAL count is verified, per R-CL-22's data-gate division of labour);
  * the window spanned fewer than two distinct regime labels (a rule tested
    inside one regime has not been tested for the question the loop asks).

Performance on the pilot window — Sharpe, net return — is **RECORDED with
`threshold: unruled`**, the same posture as g3 and g4: killing on a
performance number nobody ruled would be a threshold set by a build. When a
performance floor is ruled (R-CL-13 routes forward evidence here), the field
is already on the record waiting for it.

THE MINIMUM TRADE COUNT IS REQUIRED, NOT DEFAULTED
===================================================
It is on the spec's own `unmeasured_numbers` list, per family and bar size.
Addendum 104 measured the alternative folklore (the flat "30 trades" rule,
grade B/C, would admit a weak edge on ~0.4% of the evidence MinTRL demands)
and recommended MinTRL-linked sizing — but MinTRL needs an observed Sharpe,
which does not exist before the pilot runs. So the count arrives as an
argument with the caller's provenance, and there is NO default: a default
here would be the unmeasured number silently measured by this module.

THE PILOT'S TRIAL, AND THE ENUM MEMBER IT USES
===============================================
The window rule says the pilot *"counts as one trial"*. The registry's closed
enum carries `pilot adjustment` — a member whose original referent, mid-pilot
parameter adjustment, R-CL-22 has since ABOLISHED (continue or kill only). The
member would otherwise be dead vocabulary. **The pilot's own run is registered
under it**, and this paragraph is the record of that reading: with adjustments
outlawed, the pilot's one countable act is the run itself. Widening the enum
instead would have changed a ratified list to avoid writing a paragraph.

The trial is registered PROSPECTIVELY — before the pilot's returns are
examined — and resolved with the verdict in the same act, so the pool shows
the question preceding its answer.

REGIME LABELS ARE FILTERED, AND THE MARKING IS CHECKED
=======================================================
The two-regime condition counts distinct labels in `{ts: (state, "FILTERED")}`
form. A SMOOTHED label is refused — a pilot whose coverage was established
with hindsight labels would claim regime breadth the live loop will not have.

DETERMINISM
===========
No clock, no randomness, no I/O beyond the registry's own guarded appends.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

from adaptive_apex.research.spawn import SpawnedStrategy
from adaptive_apex.research.trial_registry import (
    Trial, TrialType, register, resolve)


class PilotRefused(Exception):
    """The pilot was asked to run in a way its own rule forbids."""


@dataclass(frozen=True)
class PilotVerdict:
    """Continue or kill — nothing else (R-CL-22). F22's record."""

    strategy_id: str
    #: "continue" | "kill". There is no third outcome and no amend path.
    outcome: str
    window_bars: int
    window_start_index: int
    window_end_index: int
    completed_trades: int
    minimum_trades: int
    regimes_spanned: int
    #: Recorded, threshold unruled — the same posture as g3/g4.
    pilot_sharpe: Optional[float]
    pilot_net_return: Optional[float]
    performance_threshold: str = "unruled"
    reason: str = ""


def window_bars_for(*, minimum_trades: int, trips_per_bar: float) -> int:
    """The shortest span expected to yield the minimum count.

    `trips_per_bar` is the family's measured turnover on this bar size
    (Phase 1's table; `scripts/phase1_measurements.py` re-derives it). The
    calendar falls out, as the spec says — nobody chooses a window length.
    """
    if minimum_trades < 1:
        raise PilotRefused(
            f"a minimum of {minimum_trades} trades sizes no window")
    if trips_per_bar <= 0:
        raise PilotRefused(
            "zero turnover: no span of any length yields a trade, and the "
            "data gate should have marked this family cannot-test here")
    return math.ceil(minimum_trades / trips_per_bar)


def _count_round_trips(returns: Sequence[float]) -> int:
    """Completed trades as in-market runs bounded by flat bars — the same
    approximation `phase1_measurements` documents, valid for the current
    long-only families and to be revisited if a reversing family is ratified.
    """
    active = [abs(r) > 1e-12 for r in returns]
    return sum(1 for i, a in enumerate(active) if a and not (i and active[i - 1]))


def run_pilot(pool_path, *, strategy: SpawnedStrategy,
              in_sample_returns: Sequence[float],
              holdout_start_index: int,
              minimum_trades: int,
              minimum_trades_provenance: str,
              trips_per_bar: float,
              regime_labels: Mapping,
              run_on: str,
              reservation=None) -> PilotVerdict:
    """Size the window, place it, verify it, and return continue-or-kill.

    `in_sample_returns` is the strategy's dated-order return sequence up to
    and excluding the holdout; `holdout_start_index` is where the holdout
    begins in that ordering, so the pilot block is placed immediately before
    it — position by rule, never chosen.

    **I46 (2026-10-05, research/R-I45-47-stage-contracts.md B2).** The pilot
    sees `index == len(in_sample)` on every honest call and on a leaked one
    alike, so it cannot tell the reserved boundary from the caller's say-so.
    `reservation` is the record written when the boundary was fixed
    (`research/holdout_reservation.py`): PRESENT and mismatched → REFUSED
    (the slice is not the reserved development span — a leak or a moved
    boundary); PRESENT and matching → the verdict says VERIFIED; ABSENT →
    the verdict says UNVERIFIED, never refused — a loop not yet wired to
    reserve is not halted by the check that asks it to. The record proves
    order and boundary, not that nothing peeked (Szollosi et al. 2020).
    """
    from adaptive_apex.research.holdout_reservation import check as _check_reservation
    res_state, res_reason = _check_reservation(
        reservation, holdout_start_index=holdout_start_index,
        n_in_sample=len(in_sample_returns))
    if res_state == "MISMATCH":
        raise PilotRefused(
            f"the holdout boundary the caller states is not the reserved one — {res_reason}. "
            "A pilot placed against an unreserved boundary may sit inside the holdout (CL-59).")
    if not (minimum_trades_provenance or "").strip():
        raise PilotRefused(
            "the minimum trade count is on the spec's unmeasured list; using "
            "one without stating its provenance would be the unmeasured "
            "number silently measured here (R1)")
    bars = window_bars_for(minimum_trades=minimum_trades,
                           trips_per_bar=trips_per_bar)
    if holdout_start_index > len(in_sample_returns):
        raise PilotRefused(
            "the holdout starts beyond the supplied in-sample series; the "
            "pilot cannot be placed against a boundary it cannot see")
    start = holdout_start_index - bars
    if start < 0:
        raise PilotRefused(
            f"the window rule needs {bars} bars immediately before the "
            f"holdout and only {holdout_start_index} exist. The remedy routes "
            "are the data gate's (pool wider, source longer, park) — the "
            "pilot does not shrink its own window to fit, which would be "
            "lowering a floor to fit available data.")

    window = list(in_sample_returns[start:holdout_start_index])

    # Regime coverage over the window, FILTERED labels only.
    ordered = sorted(regime_labels)
    if len(ordered) != len(in_sample_returns):
        raise PilotRefused(
            f"{len(ordered)} regime labels against {len(in_sample_returns)} "
            "bars: the labels must cover the in-sample series bar for bar, "
            "or the two-regime condition is counted over the wrong window")
    states = set()
    for ts in ordered[start:holdout_start_index]:
        value = regime_labels[ts]
        if not (isinstance(value, tuple) and len(value) == 2
                and value[1] == "FILTERED"):
            raise PilotRefused(
                f"label at {ts} is not marked FILTERED. A pilot whose regime "
                "coverage rests on hindsight labels claims breadth the live "
                "loop will not have — the same refusal regime_lag makes.")
        states.add(value[0])

    trades = _count_round_trips(window)
    mean = sum(window) / len(window) if window else 0.0
    var = (sum((x - mean) ** 2 for x in window) / (len(window) - 1)
           if len(window) > 1 else 0.0)
    sharpe = (mean / math.sqrt(var)) if var > 0 else None
    net = math.prod(1 + r for r in window) - 1 if window else None

    # The pilot IS one trial. Registered prospectively, resolved with the
    # verdict in the same act — the pool shows the question preceding the
    # answer.
    trial_id = f"{strategy.strategy_id}-PILOT"
    register(pool_path, Trial(
        trial_id=trial_id, date=run_on,
        trial_type=TrialType.PILOT_ADJUSTMENT,
        strategy_id=strategy.strategy_id, family=strategy.binding.family,
        instrument_bar_size=f"{strategy.instrument} {strategy.bar_size}",
        basis=(f"pilot window of {bars} bars immediately before the holdout "
               f"(position by rule); minimum {minimum_trades} trades "
               f"({minimum_trades_provenance}); turnover {trips_per_bar:.5f} "
               "trips/bar from the family measurement")))

    kills = []
    if trades < minimum_trades:
        kills.append(f"{trades} completed trades against a minimum of "
                     f"{minimum_trades} — the a-priori sizing over-estimated "
                     "turnover, and the actual count is the pilot's to verify")
    if len(states) < 2:
        kills.append(f"{len(states)} regime label(s) spanned — a rule tested "
                     "inside one regime has not been tested for the question "
                     "the loop asks")

    outcome = "kill" if kills else "continue"
    reason = ("; ".join(kills) if kills else (
        f"{trades} trades over {bars} bars spanning {len(states)} regimes; "
        "performance recorded, threshold unruled")) + f" || holdout boundary {res_state}: {res_reason}"
    resolve(pool_path, trial_id, result_summary=f"{outcome}: {reason}",
            date=run_on)
    return PilotVerdict(
        strategy_id=strategy.strategy_id, outcome=outcome, window_bars=bars,
        window_start_index=start, window_end_index=holdout_start_index,
        completed_trades=trades, minimum_trades=minimum_trades,
        regimes_spanned=len(states), pilot_sharpe=sharpe,
        pilot_net_return=net, reason=reason)
