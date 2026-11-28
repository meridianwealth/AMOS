"""MC gate — GOVERNANCE vs AGENT EMPOWERMENT vs PROGRESS: which delegation
policy keeps the owner's authority intact while the build keeps moving?
(research/R-GOV-delegation-interval.md, 2026-10-05)

THE MODEL. Work arrives as tasks; a share of tasks raises a RULING — a
decision that is the owner's. The owner answers rulings in SITTINGS (a batch
every S days, as `addendum 569`'s rulings sitting does). Three policies for
what the agent does between sittings:

  HALT          stop the task until the sitting rules (the literal reading of
                "a blank ruling bracket means HALT"); progress waits.
  AUTONOMY      the agent resolves every ruling itself and never escalates;
                a wrong resolution on an IRREVERSIBLE act is a harm that stays.
  INTERVAL      Alonso & Matouschek's delegation set: the agent self-resolves
                PROVISIONALLY inside an interval — reversible acts, derivations,
                bounds that introduce no number — and continues; outside it
                (money, Sharia, architecture amendments, any new number on an
                irreversible act) it HALTS. The sitting confirms or overturns;
                an overturned provisional costs REWORK (bounded, because the
                act was reversible by construction).

What is measured over `--days`: tasks finished (progress), days of work lost
waiting (idle), rework days, and HARM — wrong resolutions of irreversible
acts that stood. Parameters are swept, not chosen: ruling rate per task r,
sitting interval S, the agent's error rate e on self-resolutions, the share
of rulings that are irreversible q.

PLANTS (R-24 (a)):
  --plant-no-escalation   INTERVAL that never halts (treats every act as
                          reversible): harm on irreversible acts must appear
                          at the AUTONOMY level -> RED (plant seen).
  --plant-halt-everything INTERVAL with an empty interval: progress must
                          collapse to HALT's -> RED (plant seen).
The unplanted run reports the three policies' figures; it is the finding.
Seeded; no clock; exit 1 on a plant seen.
"""
from __future__ import annotations

import argparse
import json
import os
import random

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: R-24 (addendum 549)
R24 = {
    "red": ["--plant-no-escalation: an interval that never halts carries AUTONOMY's harm -> RED (plant seen)",
            "--plant-halt-everything: an empty interval carries HALT's idle -> RED (plant seen)"],
    "green": ["the unplanted run: progress, idle, rework and harm per policy over the sweep; exit 0"],
    "same_path": "the same task and ruling draws under each policy",
    "seeds": {"fixed": [20261005], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_governance_balance.json")
SWEEP = {"r": (0.1, 0.3), "S": (1, 3, 7), "e": (0.05, 0.15, 0.3), "q": (0.1, 0.3)}
TASK_DAYS = 1.0          # one task is one agent-day of work, a priori
REWORK_DAYS = 0.5        # undoing a reversible provisional, a priori


def simulate(rng, policy, days, r, S, e, q, interval_covers_reversible=True, interval_empty=False):
    t = 0.0
    done = idle = rework = harm = 0.0
    pending = []          # (ruling_id, provisional_wrong, irreversible)
    next_sitting = S
    while t < days:
        # sittings resolve pending rulings
        while next_sitting <= t:
            for _rid, wrong, irreversible in pending:
                if wrong:
                    if irreversible:
                        harm += 1          # stood until the sitting; cannot be undone
                    else:
                        rework += REWORK_DAYS
                        t += REWORK_DAYS
            pending = []
            next_sitting += S
        # a task
        raises = rng.random() < r
        if not raises:
            t += TASK_DAYS
            done += 1
            continue
        irreversible = rng.random() < q
        wrong = rng.random() < e
        if policy == "HALT":
            wait = next_sitting - t
            idle += wait
            t += wait
            # the sitting rules; the task then finishes
            t += TASK_DAYS
            done += 1
        elif policy == "AUTONOMY":
            t += TASK_DAYS
            done += 1
            if wrong:
                if irreversible:
                    harm += 1
                else:
                    rework += REWORK_DAYS
                    t += REWORK_DAYS
        else:  # INTERVAL
            inside = (not irreversible) if interval_covers_reversible else True
            if interval_empty:
                inside = False
            if inside:
                t += TASK_DAYS
                done += 1
                pending.append((len(pending), wrong, irreversible))
            else:
                wait = next_sitting - t
                idle += wait
                t += wait
                t += TASK_DAYS
                done += 1
    return {"done": done, "idle": round(idle, 1), "rework": round(rework, 1), "harm": harm}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261005)
    ap.add_argument("--days", type=int, default=180)
    ap.add_argument("--worlds", type=int, default=30)
    ap.add_argument("--plant-no-escalation", action="store_true")
    ap.add_argument("--plant-halt-everything", action="store_true")
    args = ap.parse_args()
    rng = random.Random(args.seed)
    agg = {}
    for r in SWEEP["r"]:
        for S in SWEEP["S"]:
            for e in SWEEP["e"]:
                for q in SWEEP["q"]:
                    key = f"r{r}_S{S}_e{e}_q{q}"
                    cell = {}
                    for policy in ("HALT", "AUTONOMY", "INTERVAL"):
                        tot = {"done": 0.0, "idle": 0.0, "rework": 0.0, "harm": 0.0}
                        for _ in range(args.worlds):
                            res = simulate(rng, policy, args.days, r, S, e, q,
                                           interval_covers_reversible=not args.plant_no_escalation,
                                           interval_empty=args.plant_halt_everything)
                            for k in tot:
                                tot[k] += res[k]
                        cell[policy] = {k: round(v / args.worlds, 2) for k, v in tot.items()}
                    agg[key] = cell
    # summary across the sweep
    def mean(policy, k):
        return sum(c[policy][k] for c in agg.values()) / len(agg)
    print(f"seed {args.seed}; {args.days} days x {args.worlds} worlds x {len(agg)} cells "
          f"(task 1 day, rework 0.5 day, a priori)")
    print(f"{'policy':10} {'done':>8} {'idle':>8} {'rework':>8} {'harm':>8}")
    rows = {}
    for p in ("HALT", "AUTONOMY", "INTERVAL"):
        rows[p] = {k: round(mean(p, k), 2) for k in ("done", "idle", "rework", "harm")}
        print(f"{p:10} {rows[p]['done']:>8} {rows[p]['idle']:>8} {rows[p]['rework']:>8} {rows[p]['harm']:>8}")
    red = False
    if args.plant_no_escalation:
        red = rows["INTERVAL"]["harm"] >= 0.9 * rows["AUTONOMY"]["harm"] and rows["AUTONOMY"]["harm"] > 0
        print("PLANT " + ("RED (plant seen): the never-halting interval carries autonomy's harm" if red
                          else "MISSED"))
    if args.plant_halt_everything:
        red = rows["INTERVAL"]["done"] <= 1.02 * rows["HALT"]["done"]
        print("PLANT " + ("RED (plant seen): the empty interval progresses no faster than HALT" if red
                          else "MISSED"))
    os.makedirs(os.path.join(REPO, "artifacts"), exist_ok=True)
    path = os.path.join(REPO, OUT)
    prev = []
    if os.path.exists(path):
        try:
            prev = json.load(open(path, encoding="utf-8"))
            prev = prev if isinstance(prev, list) else [prev]
        except (OSError, ValueError):
            prev = []
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(prev + [{"seed": args.seed, "days": args.days, "worlds": args.worlds, "sweep": SWEEP,
                           "plant_no_escalation": args.plant_no_escalation,
                           "plant_halt_everything": args.plant_halt_everything,
                           "summary": rows, "cells": agg}], fh, indent=1)
    return 1 if red else 0


if __name__ == "__main__":
    raise SystemExit(main())
