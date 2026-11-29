"""MC V-gate for the hunt-budget ruling (R-A). Seed 20260916.

Question: which rule for splitting the creation loop's nightly cell
budget across arms (asset class x interval) reaches paper FASTEST, under
a hard cost floor, WITHOUT permanently closing any arm?

Arms and their per-cell pass probabilities are MEASURED from the loop's
own ledgers (bg_progress / bg_failures / bg_passes) and passed in via
ARMS below; the defaults here are placeholders the R-record replaces
with the measured table before this gate is trusted. Every rule sees
the same random stream per day (common random numbers), so differences
are the rules', not the dice's.

Rules compared:
  uniform         — today's behaviour: every arm gets an equal share.
  daily_only      — the ban: intraday crypto gets 0.
  floor_eps       — budget follows measured passes; every arm keeps an
                    exploration floor EPS; re-ruled weekly.
  thompson        — Beta(1,1) prior per arm, sample p, allocate budget
                    proportional to sampled p, with the same floor EPS.
  sliding_thompson— thompson on a trailing WINDOW of days (non-stationary).

Two scenarios:
  stationary      — rates as measured, 120 days.
  regime_shift    — at day 60 the crypto cost floor drops (a cheaper
                    venue tier) and intraday crypto's pass rate rises
                    tenfold; the rule that RECOVERS fastest wins the
                    non-stationarity arm. A ban cannot recover at all.

Outputs, per rule x scenario: mean passes by day 30/60/90/120 and mean
day of the 20th pass (the paper width the pooled floor needs).
Exit 1 if the winner by day-90 passes is not also inside 10% of the best
recovery in the shift scenario — i.e. the gate refuses a rule that wins
only by closing doors.
"""
from __future__ import annotations

import json
import os
import random
import sys

import numpy as np
from typing import Dict, List

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SEED = 20260916
N_PATHS = 300
DAYS = 120
BUDGET_PER_DAY = 900        # cells/day, replaced by the measured figure
EPS = 0.10                  # exploration floor, chosen a priori
WINDOW = 14                 # days, sliding window for the non-stationary arm
REBALANCE_EVERY = 7         # days — weekly re-rule (H16 boundary cadence)

#: arm -> per-cell probability of a G1+KC4 PASS (measured; placeholders).
ARMS: Dict[str, float] = {
    "crypto@15m": 0.0, "crypto@1h": 0.0, "crypto@4h": 0.0, "crypto@8h": 0.0,
    "crypto@1d": 0.00010,
    "equity@1d": 0.00120,
    "forex@1d": 0.00080,
}
SHIFT_MULTIPLIER = {"crypto@15m": 30, "crypto@1h": 30, "crypto@4h": 20,
                    "crypto@8h": 20}   # what a cheaper venue would do
SHIFT_FLOOR = 0.0003                   # rate an intraday arm rises TO at least


CAPACITY: Dict[str, float] = {}
WIDENED_EQUITY_CAPACITY = None


def load_measured(path: str) -> None:
    """Optionally load the measured arm table written by the R-record."""
    global ARMS, BUDGET_PER_DAY, CAPACITY, WIDENED_EQUITY_CAPACITY
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        ARMS = {k: float(v) for k, v in d["arms"].items()}
        BUDGET_PER_DAY = int(d.get("budget_per_day", BUDGET_PER_DAY))
        CAPACITY = {k: float(v) for k, v in d.get("capacity_per_day", {}).items()}
        WIDENED_EQUITY_CAPACITY = d.get("widened_equity_capacity_per_day")


def _apply_capacity(shares: Dict[str, float], cap: Dict[str, float]) -> Dict[str, int]:
    """Cells per arm: the rule's shares, clipped to what each arm can absorb
    under the reask floor; the unabsorbed remainder is redistributed to
    arms with headroom in proportion to their shares (water-filling)."""
    arms = list(shares)
    want = {a: BUDGET_PER_DAY * shares[a] for a in arms}
    got = {a: 0.0 for a in arms}
    remaining = float(BUDGET_PER_DAY)
    open_arms = set(arms)
    for _ in range(10):
        if remaining <= 0 or not open_arms:
            break
        tot = sum(shares[a] for a in open_arms) or 1.0
        for a in list(open_arms):
            add = remaining * shares[a] / tot
            room = cap.get(a, 1e12) - got[a]
            take = min(add, max(0.0, room))
            got[a] += take
            if got[a] >= cap.get(a, 1e12) - 1e-9:
                open_arms.discard(a)
        remaining = BUDGET_PER_DAY - sum(got.values())
    return {a: int(round(got[a])) for a in arms}


def _shares(rule: str, stats: Dict[str, List[int]], rng: random.Random,
            day: int, history: List[Dict[str, List[int]]]) -> Dict[str, float]:
    arms = list(ARMS)
    n = len(arms)
    if rule == "uniform":
        return {a: 1.0 / n for a in arms}
    if rule == "shipped":
        # The rule the daemon runs (build order line 6, 2026-09-18):
        # research/hunt_allocation — MVT focus, 10% shadow OUTSIDE focus,
        # index-proportional shares, the same water-filling below. Added
        # so the gate grades the shipped rule, not a stand-in.
        from adaptive_apex.research.hunt_allocation import mc_shares
        return mc_shares(stats, tick_ordinal=day // REBALANCE_EVERY)
    if rule == "daily_only":
        keep = [a for a in arms if not (a.startswith("crypto") and "1d" not in a)]
        return {a: (1.0 / len(keep) if a in keep else 0.0) for a in arms}
    if rule in ("floor_eps", "sliding_floor", "thompson", "sliding_thompson"):
        if rule in ("sliding_thompson", "sliding_floor"):
            agg = {a: [0, 0] for a in arms}
            for h in history[-WINDOW:]:
                for a in arms:
                    agg[a][0] += h[a][0]
                    agg[a][1] += h[a][1]
            src = agg
        else:
            src = stats
        if rule in ("floor_eps", "sliding_floor"):
            score = {a: (src[a][0] / src[a][1]) if src[a][1] else 0.0
                     for a in arms}
        else:
            score = {a: rng.betavariate(1 + src[a][0],
                                        1 + max(0, src[a][1] - src[a][0]))
                     for a in arms}
        total = sum(score.values())
        base = ({a: score[a] / total for a in arms} if total > 0
                else {a: 1.0 / n for a in arms})
        return {a: EPS / n + (1 - EPS) * base[a] for a in arms}
    raise ValueError(rule)


def simulate(rule: str, scenario: str, seed: int) -> Dict[str, object]:
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    stats = {a: [0, 0] for a in ARMS}          # passes, cells
    history: List[Dict[str, List[int]]] = []
    passes_by_day = []
    total = 0
    day20 = None
    shares = _shares(rule, stats, rng, 0, history)
    for day in range(1, DAYS + 1):
        if day % REBALANCE_EVERY == 1 and day > 1:
            shares = _shares(rule, stats, rng, day, history)
        rates = dict(ARMS)
        cap = dict(CAPACITY)
        if scenario == "regime_shift" and day > 60:
            for a, m in SHIFT_MULTIPLIER.items():
                rates[a] = max(rates[a] * m, SHIFT_FLOOR)
        if scenario == "widened_universe" and WIDENED_EQUITY_CAPACITY:
            cap["equity@1d"] = float(WIDENED_EQUITY_CAPACITY)
        alloc = _apply_capacity(shares, cap) if cap else {
            a: int(round(BUDGET_PER_DAY * shares[a])) for a in ARMS}
        today = {a: [0, 0] for a in ARMS}
        for a in ARMS:
            cells = alloc[a]
            # binomial draw with common seed stream
            p = rates[a]
            k = int(nrng.binomial(cells, p)) if (p > 0 and cells > 0) else 0
            stats[a][0] += k
            stats[a][1] += cells
            today[a] = [k, cells]
            total += k
        history.append(today)
        passes_by_day.append(total)
        if day20 is None and total >= 20:
            day20 = day
    return {"p30": passes_by_day[29], "p60": passes_by_day[59],
            "p90": passes_by_day[89], "p120": passes_by_day[-1],
            "day20": day20}


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    load_measured(os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "data", "loop_state",
        "hunt_arm_rates_measured.json"))
    rules = ("uniform", "daily_only", "floor_eps", "sliding_floor",
             "thompson", "sliding_thompson", "shipped")
    out: Dict[str, Dict[str, Dict[str, float]]] = {}
    for scenario in ("stationary", "regime_shift", "widened_universe"):
        out[scenario] = {}
        for rule in rules:
            runs = [simulate(rule, scenario, SEED + i) for i in range(N_PATHS)]
            agg = {k: sum((r[k] or DAYS + 1) for r in runs) / N_PATHS
                   for k in ("p30", "p60", "p90", "p120", "day20")}
            out[scenario][rule] = agg
    print(f"MC HUNT-ALLOCATION seed {SEED} N={N_PATHS} budget/day="
          f"{BUDGET_PER_DAY} eps={EPS}")
    for scenario, rows in out.items():
        print(f"--- {scenario} ---")
        print(f"{'rule':18} {'p30':>6} {'p60':>6} {'p90':>6} {'p120':>6} "
              f"{'day20':>7}")
        for rule, agg in rows.items():
            print(f"{rule:18} {agg['p30']:6.1f} {agg['p60']:6.1f} "
                  f"{agg['p90']:6.1f} {agg['p120']:6.1f} {agg['day20']:7.1f}")
    best_stat = max(rules, key=lambda r: out["stationary"][r]["p90"])
    gain = {r: (out["regime_shift"][r]["p120"] - out["regime_shift"][r]["p60"])
               - (out["stationary"][r]["p120"] - out["stationary"][r]["p60"])
            for r in rules}
    best_shift = max(rules, key=lambda r: gain[r])
    ok = gain[best_stat] >= 0.9 * gain[best_shift] and gain[best_stat] > 0
    print("post-shift GAIN (days 61-120, shift minus stationary): " +
          ", ".join(f"{r}={gain[r]:.1f}" for r in rules))
    print(f"winner by day-90 passes (stationary): {best_stat}; best recovery "
          f"after the shift: {best_shift}; winner within 10% of best "
          f"recovery and positive: {ok}")
    if not ok:
        print("MC HUNT-ALLOCATION RED — the stationary winner wins by closing "
              "doors and cannot recover a reopened arm")
        return 1
    print("MC HUNT-ALLOCATION GREEN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
