"""Rebalance timing luck: the same calendar rule, its calendar shifted by k trading days.

F303 / CL-1310 (session A7, 2026-12-24; research/R-F303-stress-scenarios.md). THE GAP (R3): a rule
that acts on a calendar (the turn of the month, the option-expiry week, November to April) was
judged on ONE alignment of that calendar, the series' own, and nothing re-ran it with the calendar
moved. A result that belongs to one alignment could pass as edge, and nothing said which.

WHAT THIS DOES. `reading` re-steps the judged rule over the SAME prices with every bar's date label
lagged by k bars (`lagged`): bar i is shown the date of bar i-k, so every calendar decision falls k
trading days later. Prices, warm-up and cost are untouched. A lag only ever shows an EARLIER date,
so no offset reads anything the rule could not have known at bar i (the stepping view still clips
the series at i). One run per offset over the rule's own cycle, and the record carries, per window
(development and holdout, split at the judged boundary's DATE):

  * each offset's per-bar Sharpe, mean and total log return, and max drawdown;
  * their spread (max - min) and standard deviation across offsets: the timing-luck figure
    (Hoffstein, Faber & Braun, the spread across offsets of the same rule);
  * the base alignment's rank among the offsets (`base_share_at_or_below`): for a calendar-effect
    rule the shifted runs are a PLACEBO, so a base that sits among its own shifts is a calendar
    alignment, not an effect.

WHICH RULES. A rule is measured only when (1) the series is daily, because a k-bar lag on a sub-day
series moves the hour, not the day; (2) the family declares its cycle in `CYCLE_BARS`; and (3) a
one-bar lag changes its positions (`_moves`). A family that does not move is CALENDAR_FREE (no
rebalance calendar to be lucky in; one shifted run shown to change nothing). A family that moves but
declares no cycle is UNDECLARED: it reads something keyed by date (an aux series, a range cache) or a
calendar nobody declared, and a lag would stale its inputs rather than move its calendar, so it is
NOT swept and the record says so. That case is a finding, not a measurement.

A RECORD. `gates` is False on every block and no verdict reads it. A threshold on the spread or the
rank would be a governance figure (the row's own words: "a ruling only if it is made to decide a
verdict"). Pure: no clock, no store, no randomness.

FIGURES, each with its basis (R1). `CYCLE_BARS` 21 for a monthly calendar: 252 / 12, the estate's
`bars_per_year` over the months, CHOSEN A PRIORI (a month holds 19-23 trading days; 21 offsets visit
every alignment of a 21-day cycle once). 252 for an annual calendar, swept at 21-bar steps (12
offsets: one per month of the cycle), chosen a priori for cost. `MIN_BARS` 30 per window: the
estate's 30-observation floor (forward_judge), chosen a priori, not re-derived.
"""
from __future__ import annotations

import math
from typing import Callable, Dict, List, Optional, Sequence, Tuple

#: family -> its calendar's cycle in bars (daily). A family absent here is never swept.
CYCLE_BARS: Dict[str, int] = {
    "seasonality": 21,      # turn of the month (run_specifications.r_seasonality)
    "opex_week": 21,        # the third-Friday week (rule_library.r_opex_week)
    "halloween": 252,       # November to April (rule_library.r_halloween)
}
#: the step between offsets for a cycle longer than a month.
ANNUAL_STEP = 21
MIN_BARS = 30
DAILY = ("1d",)

ROLE = {"role": "record", "gates": False}


def offsets_for(cycle: int) -> List[int]:
    """0..cycle-1 for a monthly cycle; every ANNUAL_STEP-th lag for a longer one."""
    if cycle <= ANNUAL_STEP:
        return list(range(cycle))
    return list(range(0, cycle, ANNUAL_STEP))


def lagged(series: Sequence, k: int) -> list:
    """The series with bar i labelled by bar i-k's date (bars before k keep bar 0's).

    Only the label moves: every other field of bar i is bar i's. k >= 0 only: a lead would show a
    later date than the bar's own."""
    if k < 0:
        raise ValueError(f"lag {k}: a lead would label a bar with a later date")
    if k == 0:
        return list(series)
    out = []
    for i, bar in enumerate(series):
        j = i - k if i >= k else 0
        out.append((series[j][0],) + tuple(bar[1:]))
    return out


def _window_stats(rets: Sequence[float]) -> Optional[dict]:
    n = len(rets)
    if n < MIN_BARS:
        return None
    m = sum(rets) / n
    sd = math.sqrt(sum((r - m) ** 2 for r in rets) / (n - 1)) if n > 1 else 0.0
    eq, peak, mdd = 0.0, 0.0, 0.0
    for r in rets:
        eq += r
        peak = max(peak, eq)
        mdd = max(mdd, 1.0 - math.exp(eq - peak))
    return {"n": n, "mean": m, "sharpe": (m / sd if sd > 0 else None),
            "total_log": sum(rets), "max_drawdown": mdd}


def _summary(per: Dict[int, Optional[dict]], base: int = 0) -> dict:
    sh = {k: v["sharpe"] for k, v in per.items() if v and v["sharpe"] is not None}
    tot = {k: v["total_log"] for k, v in per.items() if v}
    if len(sh) < 2 or base not in sh:
        return {"state": "UNMEASURED",
                "reason": f"{len(sh)} offsets with a Sharpe (need 2, base included)"}
    vals = list(sh.values())
    mu = sum(vals) / len(vals)
    sd = math.sqrt(sum((v - mu) ** 2 for v in vals) / (len(vals) - 1))
    return {"state": "MEASURED", "offsets": len(vals),
            "sharpe_base": sh[base], "sharpe_min": min(vals), "sharpe_max": max(vals),
            "sharpe_spread": max(vals) - min(vals), "sharpe_sd": sd,
            "sharpe_mean_over_offsets": mu,
            "total_log_spread": (max(tot.values()) - min(tot.values())) if tot else None,
            # the base's place among its own shifts: 1.0 = the best alignment, 1/n = the worst
            "base_share_at_or_below": sum(v <= sh[base] for v in vals) / len(vals),
            "best_offset": max(sh, key=sh.get), "worst_offset": min(sh, key=sh.get)}


def _moves(step: Callable[[list], List[float]], series: Sequence) -> bool:
    return step(lagged(series, 1)) != step(list(series))


def reading(*, family: str, interval: str, series: Sequence,
            step: Callable[[list], List[float]], first_index: int,
            dates: Sequence[str], dev_end_date: Optional[str]) -> dict:
    """The timing-luck record for one judged rule.

    `step(series) -> net returns` re-steps the judged rule (its own params and cost) over a series
    and returns one net return per bar from `first_index` on, as `run_specifications.single_returns`
    does. `dates` are the judged dates (the windows are read on these and nothing else);
    `dev_end_date` the first holdout date (None: no holdout window)."""
    base = {**ROLE, "family": family, "interval": interval, "basis": (
        "F303 / CL-1310: the same rule, prices and cost, with every bar's date label lagged k bars; "
        "per-offset Sharpe per bar at the step's own pricing (the judge passes the cell's fill plan; "
        "the lag moves labels only, so bar indices and the plan stay aligned), split at the judged "
        "boundary date. A record, never a gate.")}
    if interval not in DAILY:
        return {**base, "state": "NOT_MEASURED",
                "reason": f"interval {interval}: a lag of k bars is not a k-day calendar shift"}
    try:
        moves = _moves(step, series)
    except Exception as exc:                                    # noqa: BLE001
        return {**base, "state": "RAISED", "reason": f"{type(exc).__name__}: {str(exc)[:300]}"}
    if not moves:
        return {**base, "state": "CALENDAR_FREE",
                "reason": "a one-bar lag of the calendar changes no return: no rebalance calendar"}
    cycle = CYCLE_BARS.get(family)
    if cycle is None:
        return {**base, "state": "UNDECLARED",
                "reason": ("a one-bar lag changes the returns but the family declares no cycle: it "
                           "reads data keyed by date or an undeclared calendar; NOT swept")}
    want = set(dates)
    dev_end = dev_end_date or "9999"
    per_dev: Dict[int, Optional[dict]] = {}
    per_hold: Dict[int, Optional[dict]] = {}
    offs = offsets_for(cycle)
    try:
        for k in offs:
            net = step(lagged(series, k))
            pairs = [(series[first_index + j][0], r) for j, r in enumerate(net)
                     if first_index + j < len(series)]
            pairs = [(d, r) for d, r in pairs if d in want]
            per_dev[k] = _window_stats([r for d, r in pairs if d < dev_end])
            per_hold[k] = _window_stats([r for d, r in pairs if d >= dev_end])
    except Exception as exc:                                    # noqa: BLE001
        return {**base, "state": "RAISED", "reason": f"{type(exc).__name__}: {str(exc)[:300]}"}
    return {**base, "state": "SWEPT", "cycle_bars": cycle, "offsets": offs,
            "development": {**_summary(per_dev),
                            "per_offset_sharpe": {str(k): (v["sharpe"] if v else None)
                                                  for k, v in per_dev.items()}},
            "holdout": {**_summary(per_hold),
                        "per_offset_sharpe": {str(k): (v["sharpe"] if v else None)
                                              for k, v in per_hold.items()},
                        "per_offset_max_drawdown": {str(k): (v["max_drawdown"] if v else None)
                                                    for k, v in per_hold.items()}}}


def phase_sweep(*, path_for: Callable[[int], Sequence[float]], every: int, base_phase: int,
                dev_n: int) -> dict:
    """The same record for an object whose cadence is a bar count, not a calendar: a basket
    rebalanced every `every` bars at `base_phase` (`basket_hold.rebalanced`'s own `phase`).

    `path_for(phase) -> log returns` re-judges the object at that phase over the same dates; the
    windows split at bar `dev_n`. Every phase 0..every-1 is run (one per distinct schedule, as the
    sources do). A record, never a gate; it never raises."""
    base = {**ROLE, "state": "SWEPT", "cycle_bars": every, "base_phase": base_phase,
            "basis": ("F303 / CL-1310: the same basket, members and fees, rebalanced at every "
                      "phase of its cycle; per-phase Sharpe per bar, split at the judged "
                      "boundary. A record, never a gate.")}
    per_dev: Dict[int, Optional[dict]] = {}
    per_hold: Dict[int, Optional[dict]] = {}
    try:
        for k in range(every):
            rets = list(path_for(k))
            per_dev[k] = _window_stats(rets[:dev_n])
            per_hold[k] = _window_stats(rets[dev_n:])
    except Exception as exc:                                    # noqa: BLE001
        return {**ROLE, "state": "RAISED", "reason": f"{type(exc).__name__}: {str(exc)[:300]}"}
    return {**base, "offsets": list(range(every)),
            "development": {**_summary(per_dev, base_phase),
                            "per_offset_sharpe": {str(k): (v["sharpe"] if v else None)
                                                  for k, v in per_dev.items()}},
            "holdout": {**_summary(per_hold, base_phase),
                        "per_offset_sharpe": {str(k): (v["sharpe"] if v else None)
                                              for k, v in per_hold.items()}}}


__all__ = ["ANNUAL_STEP", "CYCLE_BARS", "MIN_BARS", "lagged", "offsets_for", "phase_sweep",
           "reading"]
