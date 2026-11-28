"""F190 ceiling options — step 4 of the four-step method (break-test, research at the breaks, refine, simulate).

    py -3.14 research/R-F190-ceiling-options-sim.py            # seeds 20261117 and 20261118

Research script, not a gate: it decides nothing and is cited from research/R-F190-budget-trigger.md,
section 6 (dated addition, 2026-11-17). One run of `claude -p` is the shipped model's own
`scripts/mc_f190_budget_trigger.world` (the documented trigger mechanism: the CLI checks the budget after
each response, so a run stops on the first response that crosses it).

POLICIES (RUN = USD 1.00 a run, DAY = USD 10.00 a day, ruling (c); H = the largest LATER response, 0.12,
derived from data; F = the largest FIRST response, 0.5453, derived from data):
  gate       today: start while spent < DAY; trigger RUN.
  A          headroom under the run trigger: trigger RUN - H; the day as today.
  B          day trigger: trigger min(RUN, DAY - spent); start while spent < DAY.
  C          A and B combined: trigger min(RUN - H, DAY - spent - H); start while that is > 0.
  D          refined (reserve before start): start only if DAY - spent >= RUN + H, the run's own worst
             case; trigger RUN. A run's worst case is reserved before it starts, so the day cannot be
             crossed while the bounds hold.
  D2         D with the run also held under RUN: start only if DAY - spent >= RUN; trigger RUN - H.

MEASURED per policy: days over DAY, the worst and p95 overshoot, the mean USD left unused on days where
demand exceeded the budget, runs over RUN, and "stub" runs (a trigger below the first response, so the run
pays a whole first response and is stopped after it).

STRESS: the bounds H and F come from 14 real asks (small N). The stress arm draws later responses from
0.07-0.20 and first responses from 0.43-0.75, i.e. above the measured maxima, to see how each policy fails
when the bound is wrong.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.mc_f190_budget_trigger as M  # noqa: E402

RUN, DAY = 1.00, 10.00
H = M.LATER[1]
F = M.FIRST[1]
DAYS = 2000
POLICIES = ("gate", "A", "B", "C", "D", "D2")


def plan(policy: str, spent: float):
    """(start?, trigger) for the next run, given what the day has spent."""
    left = DAY - spent
    if policy == "gate":
        return spent < DAY, RUN
    if policy == "A":
        return spent < DAY, RUN - H
    if policy == "B":
        return spent < DAY, min(RUN, left)
    if policy == "C":
        t = min(RUN - H, left - H)
        return t > 0, t
    if policy == "D":
        return left >= RUN + H, RUN
    if policy == "D2":
        return left >= RUN, RUN - H
    raise ValueError(policy)


def simulate(seed: int, asks_a_day: int, stress: bool) -> dict:
    saved = (M.FIRST, M.LATER)
    if stress:
        M.FIRST, M.LATER = (0.43, 0.75), (0.07, 0.20)
    try:
        out = {}
        for policy in POLICIES:
            r = random.Random(f"{seed}:{policy}:{asks_a_day}:{stress}")
            overs, unused, run_over, stubs, served = [], [], 0, 0, 0
            for _ in range(DAYS):
                spent, refused = 0.0, False
                for _ in range(asks_a_day):
                    go, trig = plan(policy, spent)
                    if not go:
                        refused = True
                        break
                    w = M.world(r, trig)
                    cost = float(w["d"]["total_cost_usd"])
                    served += 1
                    if cost > RUN + 1e-12:
                        run_over += 1
                    if trig < M.FIRST[0] and w["truth"] == "budget" and int(w["d"]["num_turns"]) == 1:
                        stubs += 1
                    spent += cost
                overs.append(max(0.0, spent - DAY))
                if refused:
                    unused.append(max(0.0, DAY - spent))
            overs.sort()
            out[policy] = {
                "days_over": sum(1 for o in overs if o > 1e-12),
                "worst_over": round(overs[-1], 4),
                "p95_over": round(overs[int(0.95 * (len(overs) - 1))], 4),
                "unused_when_refused": round(sum(unused) / len(unused), 3) if unused else None,
                "runs_over_run": run_over,
                "stub_runs": stubs,
                "runs_served": served,
            }
        return out
    finally:
        M.FIRST, M.LATER = saved


def main() -> int:
    for seed in (20261117, 20261118):
        for asks, stress in ((14, False), (25, False), (25, True)):
            res = simulate(seed, asks, stress)
            print(f"seed {seed} asks/day {asks} stress {stress}")
            for p, v in res.items():
                print(f"  {p:5s} {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
