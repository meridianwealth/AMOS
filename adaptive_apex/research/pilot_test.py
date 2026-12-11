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

THE UNIT OF A TRADE — ONE DEFINITION, OWNED HERE (CL-37, CL-38; 2026-10-05)
==============================================================================
The pilot's minimum is stated in COMPLETED TRADES, and the window rule sizes
the span to hold that many. Both halves used a different unit before this
date, and the fault log measured the consequence:

  * **CL-37 — sizing.** Every caller computed `trips_per_bar` as position
    FLIPS per bar (`flips / len(posmap)`), and a round trip is TWO flips, so
    the window held ~15 round trips where the pilot then demanded 30.
    Re-measured 2026-10-05 over 24 cells of the four named families: true
    round trips completed inside the sized window 11 to 23, never 30
    (`scripts/measure_pilot_trade_unit.py`). In the pool, 23,360 pilot
    resolutions read "N completed trades against a minimum of 30" against
    5,808 continues, median N/M 0.57.
  * **CL-38 — counting.** `_count_round_trips` reads trips off the NET
    RETURN stream as runs of non-zero bars. A flat close inside a position
    splits one trip in two; the half-cost charged on an exit bar makes a
    flat bar non-zero and merges two trips. Measured full-series
    counted/true 0.73x to 2.15x (AMD/rsi_reversion 232 counted vs 108 true).

**The one definition is now the POSITION SEQUENCE.** `round_trips` counts a
trip OPENED where the position leaves flat and COMPLETED where it returns to
flat — or reverses, which completes one and opens another (the futures
glossaries' "round turn": a purchase and its liquidating sale). It is the
same definition for sizing (`trips_per_bar_from_positions`) and for
verification (`run_pilot(in_sample_positions=...)`), so the two halves of the
window rule cannot disagree about what a trade is. The return-runs
approximation is kept ONLY as the fallback for a caller that has no position
sequence, and a verdict reached that way SAYS SO in its reason and its
`count_basis`. It is not a second definition; it is a declared degradation.

What this does that the measurement did not require: a reversing family
(long/short) is counted correctly, which the runs approximation never could;
the respawn's `measured = completed_trades / window_bars` inherits a count
in the right unit; and `scripts/phase1_measurements.py`'s turnover table can
read the same function instead of restating the approximation (R-002).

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
    Trial, TrialType, join_regime_label, register, resolve)


#: F62 / CL-96: what a reservation MISMATCH does. "enforce" refuses (I46);
#: "record" states it on the verdict (R-L02-1's record-only use).
RESERVATION_MODES = ("enforce", "record")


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
    #: How `completed_trades` was counted — "positions" (the one definition) or
    #: "return runs (approximation)" when the caller supplied no positions.
    count_basis: str = "return runs (approximation)"
    #: F198 / CL-786: the window's trades in the other unit, from positions
    #: only (None on the return-runs approximation, which has no positions).
    window_flips: Optional[int] = None
    window_opened: Optional[int] = None


def window_bars_for(*, minimum_trades: int, trips_per_bar: float) -> int:
    """The shortest span expected to yield the minimum count.

    `trips_per_bar` is the family's measured turnover on this bar size, **in
    COMPLETED ROUND TRIPS per bar** — the unit `minimum_trades` is stated in.
    Derive it with `trips_per_bar_from_positions`; a caller passing position
    FLIPS per bar sizes a window that holds half the trades it will then be
    asked to verify (CL-37). The calendar falls out, as the spec says —
    nobody chooses a window length.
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
    """THE APPROXIMATION — in-market runs bounded by flat bars, read off NET
    returns. **Wrong in both directions and kept only as the declared
    fallback** (CL-38, measured 0.73x to 2.15x of the true count): an
    unchanged close inside a position reads flat and splits a trip; the
    half-cost on an exit bar makes a flat bar non-zero and merges two. Use
    `round_trips` on the position sequence wherever one exists.
    """
    active = [abs(r) > 1e-12 for r in returns]
    return sum(1 for i, a in enumerate(active) if a and not (i and active[i - 1]))


def _sign(p) -> int:
    return 0 if not p else (1 if p > 0 else -1)


def round_trips(positions: Sequence, *, prior=0) -> tuple:
    """(opened, completed) round trips in a position sequence — THE definition.

    A trip OPENS where the position leaves flat and COMPLETES where it
    returns to flat. A reversal (long to short, or back) completes one trip
    and opens another in the same bar. `prior` is the position held before
    the first element, so a window cut out of a longer sequence counts the
    transition INTO its first bar — without it, a trip that completes on the
    window's first bar would be invisible.

    Only the SIGN of a position is read, so a scaled position (0.5, 1.0) is
    one trip until it goes flat; a sizing change is not a trade.
    """
    opened = completed = 0
    prev = _sign(prior)
    for p in positions:
        cur = _sign(p)
        if cur != prev:
            if prev:
                completed += 1
            if cur:
                opened += 1
        prev = cur
    return opened, completed


def trips_per_bar_from_positions(positions: Sequence, *, prior=0) -> float:
    """COMPLETED round trips per bar over a position sequence — the figure
    `window_bars_for` wants. The loop's former `flips / len(posmap)` is
    `(opened + completed) / n`, twice this for a long-only rule (CL-37).
    """
    n = len(positions)
    if n == 0:
        return 0.0
    _opened, completed = round_trips(positions, prior=prior)
    return completed / n


@dataclass(frozen=True)
class TradeUnit:
    """A position sequence's trades in BOTH units (F198 / CL-37, CL-786).

    `flips` counts every change of the position the return engine charges a
    half cost on (`run_specifications.single_returns`: ``positions[i] !=
    held``), a size change included; `opened` and `completed` are
    `round_trips` (sign only). For a 0/1 rule flips == opened + completed; a
    sequence where it is not (a scaled rule, an over-counted series) is what
    the health track's K08 `count` relation reads (ledger addendum 545 §2,
    item 2). One copy: the cell pipeline sizes from it, the pilot counts with
    it, and the judged and pilot rows record it.
    """
    bars: int
    flips: int
    opened: int
    completed: int

    @property
    def trips_per_bar(self) -> float:
        """COMPLETED round trips per bar: the unit `window_bars_for` and
        `fold_refit.capture_per_trip` take."""
        return self.completed / self.bars if self.bars else 0.0

    def record(self) -> dict:
        return {"bars": self.bars, "flips": self.flips,
                "round_trips_opened": self.opened,
                "round_trips_completed": self.completed,
                "trips_per_bar": self.trips_per_bar,
                "unit": ("trips_per_bar is COMPLETED round trips per bar; flips "
                         "are position changes, size changes included")}


def trade_unit(positions: Sequence, *, prior=0) -> TradeUnit:
    """`TradeUnit` of `positions`; `prior` is the position held before the
    first, so a slice counts the transition into its first bar."""
    flips, prev = 0, prior
    for p in positions:
        if p != prev:
            flips += 1
        prev = p
    opened, completed = round_trips(positions, prior=prior)
    return TradeUnit(bars=len(positions), flips=flips, opened=opened,
                     completed=completed)


def rule_positions(series: Sequence, fn, params, *, warmup: int) -> dict:
    """{bar index: position} of a fixed rule walked causally over `series`
    from `warmup` (F240 / CL-895): the loop's own positions pass
    (`loop_background.run_cell_pipeline`), one copy for the callers outside
    it. `fn(view, i, params, pos)` sees only bars up to `i`."""
    from adaptive_apex.research.stepping_view import StepView
    pos, out = 0, {}
    for i in range(warmup, len(series)):
        pos = fn(StepView(series, i), i, params, pos)
        out[i] = pos
    return out


def dev_trade_unit(positions: Mapping, dev_indices: Sequence[int]) -> tuple:
    """(development positions, `TradeUnit`) over the bar indices of the
    DEVELOPMENT span only (F240 / CL-895; F198 wired the same lines inline in
    the loop). The positions are aligned bar for bar with `dev_indices`, the
    list `run_pilot(in_sample_positions=...)` takes; the prior is the
    position held on the bar before the first, so the transition into the
    span is counted. Holdout bars are never read: turnover measured on them
    would reach a development-time gate (F198 G3)."""
    dev_positions = [positions.get(i, 0) for i in dev_indices]
    prior = positions.get(dev_indices[0] - 1, 0) if dev_indices else 0
    return dev_positions, trade_unit(dev_positions, prior=prior)


def cell_dev_unit(series: Sequence, fn, params, dev_dates: Sequence, *,
                  warmup: int) -> tuple:
    """(development positions, `TradeUnit`) of a fixed rule over `dev_dates`
    (the dates of the `in_sample` a caller hands `run_pilot`, in order), for
    the pilot callers outside the live loop (F240 / CL-895): size the window
    from `unit.trips_per_bar` and hand the positions as
    `in_sample_positions`, as `run_cell_pipeline` does since F198."""
    posmap = rule_positions(series, fn, params, warmup=warmup)
    idx = {d: i for i, (d, _) in enumerate(series)}
    return dev_trade_unit(posmap, [idx[d] for d in dev_dates])


def dev_trips_per_bar(series: Sequence, fn, params, *, warmup: int,
                      labels: Mapping) -> float:
    """COMPLETED round trips per bar of a fixed rule over its DEVELOPMENT
    span, the span `judge_survivor` and the loop read: labelled bars from
    `warmup`, cut at `holdout.boundary_for_dated`. The figure a re-judge
    hands `judge_survivor` as `trips` (F240 / CL-895). 0.0 where the rule
    completes no trip there: the true count, never a table's."""
    from adaptive_apex.research.holdout import boundary_for_dated
    posmap = rule_positions(series, fn, params, warmup=warmup)
    dated = [(series[i][0], 0.0) for i in range(warmup, len(series))
             if series[i][0] in labels]
    if not dated:
        return 0.0
    dev_n = boundary_for_dated(dated).index
    idx = {d: i for i, (d, _) in enumerate(series)}
    _pos, unit = dev_trade_unit(posmap, [idx[d] for d, _ in dated[:dev_n]])
    return unit.trips_per_bar


def run_pilot(pool_path, *, strategy: SpawnedStrategy,
              in_sample_returns: Sequence[float],
              holdout_start_index: int,
              minimum_trades: int,
              minimum_trades_provenance: str,
              trips_per_bar: float,
              regime_labels: Mapping,
              run_on: str,
              reservation=None,
              in_sample_positions: Optional[Sequence] = None,
              reservation_mode: str = "enforce",
              located=None) -> PilotVerdict:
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

    **F62 / CL-96 (2026-11-19).** `reservation_mode="record"` states a
    MISMATCH on the verdict instead of refusing it: R-L02-1 (ledger 1f14895b)
    ruled the creation loop's reservation RECORDING only, and the loop's
    boundary rolls with the series while the record is fixed at the first
    visit, so enforcing would refuse about 96% of daily revisits (measured,
    research/R-CL96-boundary-owner-callers.md). The default, "enforce", is
    I46's contract unchanged.

    **CL-37 / CL-38 (2026-10-05).** `in_sample_positions`, aligned bar for
    bar with `in_sample_returns` (the position AT each bar; its return is the
    one earned by the position held at the bar before), is the ONE definition
    of a trade: completed trades are counted by `round_trips` on the window's
    slice with the bar before the window as `prior`. A caller that supplies
    none gets the return-runs approximation and a verdict whose `count_basis`
    and reason say so — a loop not yet wired to pass positions is not halted
    by the check that asks it to, and is not allowed to look verified either.
    A positions sequence of the wrong length is REFUSED: a misaligned count
    is worse than an absent one.

    **F62 / CL-1269 (addendum 1743).** `located` is the visit's
    `holdout.VisitBoundary`, handed to the reservation check: a boundary the
    reservation's DATE placed on today's series reads LOCATED, with its offset
    from the recorded index, never a MISMATCH. None is the check as before.
    """
    from adaptive_apex.research.holdout_reservation import check as _check_reservation
    if in_sample_positions is not None and len(in_sample_positions) != len(in_sample_returns):
        raise PilotRefused(
            f"{len(in_sample_positions)} positions against {len(in_sample_returns)} "
            "returns: the position sequence must cover the in-sample series bar "
            "for bar, or the trade count is taken over the wrong window")
    if reservation_mode not in RESERVATION_MODES:
        raise PilotRefused(
            f"reservation_mode {reservation_mode!r} is not one of {RESERVATION_MODES}: "
            "a mode nobody defined would decide what a moved boundary does by accident")
    res_state, res_reason = _check_reservation(
        reservation, holdout_start_index=holdout_start_index,
        n_in_sample=len(in_sample_returns), located=located)
    if res_state == "MISMATCH" and reservation_mode == "record":
        # F62 / CL-96: R-L02-1 ruled the reservation RECORDING only, so the
        # creation loop states a moved boundary and is not halted by it.
        # Whether a MISMATCH should refuse is R-CL96-1, Hussain's.
        res_reason = (f"{res_reason} (recorded only, R-L02-1: the pilot ran on the "
                      "caller's boundary; refusing it is R-CL96-1's ruling)")
    elif res_state == "MISMATCH":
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

    if in_sample_positions is not None:
        prior = in_sample_positions[start - 1] if start > 0 else 0
        # F198 / CL-786: the window in BOTH units, one copy (`trade_unit`).
        _wu = trade_unit(in_sample_positions[start:holdout_start_index],
                         prior=prior)
        trades, w_opened, w_flips = _wu.completed, _wu.opened, _wu.flips
        count_basis = "positions"
    else:
        trades = _count_round_trips(window)
        w_opened = w_flips = None
        count_basis = "return runs (approximation)"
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
        # F06 (CL-55): the FILTERED composition of exactly the window the
        # pilot counts its regimes over — already checked bar for bar above.
        # An empty window has no composition and the slot stays blank.
        regime_label=(join_regime_label(
            regime_labels, ordered[start:holdout_start_index])
            if ordered[start:holdout_start_index] else None),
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
        "performance recorded, threshold unruled")) + (
        f" || trades counted from {count_basis}"
        + (f" ({trades} completed, {w_opened} opened, {w_flips} flips)"
           if w_flips is not None else "")
        + f" || holdout boundary {res_state}: {res_reason}")
    resolve(pool_path, trial_id, result_summary=f"{outcome}: {reason}",
            date=run_on)
    return PilotVerdict(
        strategy_id=strategy.strategy_id, outcome=outcome, window_bars=bars,
        window_start_index=start, window_end_index=holdout_start_index,
        completed_trades=trades, minimum_trades=minimum_trades,
        regimes_spanned=len(states), pilot_sharpe=sharpe,
        pilot_net_return=net, reason=reason, count_basis=count_basis,
        window_flips=w_flips, window_opened=w_opened)
