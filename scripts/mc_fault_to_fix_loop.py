"""MC gate — the FAULT-TO-FIX LOOP: which loop design drains what the checker
finds, ships fixes that stay fixed, and gets better at finding the next one?
(research/R-F2F-fault-to-fix-loop.md, 2026-10-05; nothing built.)

THE RECORD THIS MODELS (measured 2026-10-05): 785 work orders ever, 1 CLOSED,
550 superseded, 234 OPEN at a median age of 11 days; 782 of 787 closure-chain
rows at DIAGNOSED and no act ever applied; 97 of 99 fault-log rows read OPEN
although 14 of them point at a register row already BUILT; 74 of 99 name no
register row at all. Fixes happen through a FOURTH track — register rows
built by sessions — and none of the three finding stores learns when it does.

THE MODEL. Faults arrive at rate a per day; a share h are found by HUMANS
(late, after damage d_h days of exposure) and the rest by the CHECKER (early,
exposure d_c). A fix takes f days. A fix is WRONG with probability w (Yin et
al. 2011: 14.8–24.4% of fixes are incorrect; w = 0.2). Loop designs:

  TODAY        findings land in stores nobody drains; a session picks fixes
               from a SEPARATE queue it reads with probability p_read per
               fault; closing propagates to nothing (the finding stays open);
               fixes verified one-way by the fixer's own test: a wrong fix
               leaks until re-found by a human (exposure d_h again).
  ONE_QUEUE    the finding IS the row: every fault is in the fix queue at
               once; closing the row closes the finding. Still one-way.
  TWO_WAY      ONE_QUEUE + the RED plant and the GREEN twin written BEFORE the
               fix: a wrong fix is caught at proof time (cost: +0.5 day), never
               leaks. (Smith et al. 2015: one-way tests admit overfit patches.)
  LEARNING     TWO_WAY + every HUMAN-found fault becomes a planted class, so the
               share the checker finds first rises over time (h falls by a
               step per human-found fault, floored).

MEASURED over `--days`: open backlog at the end, mean detect→close days,
wrong fixes that shipped and stood, re-fixes, total exposure-days, the
human-found share in the last 30 days.

PLANTS (R-24 (a)):
  --plant-one-way-only  TWO_WAY with the twin removed must ship wrong fixes
                        at TODAY's rate -> RED (plant seen).
  --plant-split-queue   ONE_QUEUE with the propagation removed must leave the
                        backlog at TODAY's -> RED (plant seen).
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
    "red": ["--plant-one-way-only: a loop without the twin ships wrong fixes at the one-way rate -> RED (plant seen)",
            "--plant-split-queue: a one-queue loop without propagation keeps TODAY's backlog -> RED (plant seen)"],
    "green": ["the unplanted run: backlog, detect-to-close days, wrong fixes shipped, re-fixes, exposure and the human-found share per design; exit 0"],
    "same_path": "the same fault arrivals under each loop design",
    "seeds": {"fixed": [20261005], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_fault_to_fix_loop.json")
A_RATE = 1.2          # faults a day (a priori; the record filed ~20 findings a night, 1 in 15 a real new fault)
H0 = 0.45             # share found by humans at the start (the fault log: 28 of 89 rows "not a store's", found by reading)
D_HUMAN, D_CHECK = 12.0, 1.0   # exposure days before detection (the record: open-order median 11 days)
FIX_DAYS, PROOF_DAYS = 1.0, 0.5
W = 0.20              # wrong-fix probability (Yin et al. 2011)
P_READ = 0.3          # TODAY: a session reads a given finding store entry with this probability
CAPACITY = 1.0        # fixer-days per day


def simulate(rng, design, days, one_way=None, propagate=None):
    two_way = design in ("TWO_WAY", "LEARNING") if one_way is None else not one_way
    one_queue = design != "TODAY" if propagate is None else propagate
    learning = design == "LEARNING"
    h = H0
    queue = []            # (arrival_day, exposure_until_detect, is_human)
    open_findings = 0
    closed = []           # detect->close durations
    wrong_shipped = refix = 0
    exposure = 0.0
    recent_human = []
    capacity = 0.0
    t = 0
    while t < days:
        capacity += CAPACITY
        # arrivals
        n = sum(1 for _ in range(3) if rng.random() < A_RATE / 3)
        for _ in range(n):
            human = rng.random() < h
            detect_at = t + (D_HUMAN if human else D_CHECK)
            queue.append([t, detect_at, human, False])
            if learning and human:
                h = max(0.10, h - 0.01)
        # detected faults become fixable; TODAY's queue needs a session to READ it
        for item in queue:
            if item[1] <= t and not item[3]:
                if one_queue or rng.random() < P_READ:
                    item[3] = True        # in the fix queue
        # fix capacity
        fixable = [i for i in queue if i[3]]
        fixable.sort(key=lambda i: i[0])
        while fixable and capacity >= FIX_DAYS + (PROOF_DAYS if two_way else 0.0):
            item = fixable.pop(0)
            capacity -= FIX_DAYS + (PROOF_DAYS if two_way else 0.0)
            queue.remove(item)
            exposure += max(0.0, item[1] - item[0])
            wrong = rng.random() < W
            if wrong and two_way:
                refix += 1
                capacity -= FIX_DAYS * 0.5       # the proof caught it; fix again now
                wrong = False
            if wrong:
                wrong_shipped += 1
                # leaks until a human re-finds it
                queue.append([t, t + D_HUMAN, True, False])
                refix += 1
            closed.append(t - item[0])
            if item[2] and t >= days - 30:
                recent_human.append(1)
            elif t >= days - 30:
                recent_human.append(0)
        t += 1
    backlog = len(queue)
    return {"backlog": backlog,
            "detect_to_close": round(sum(closed) / len(closed), 1) if closed else None,
            "wrong_shipped": wrong_shipped, "refixes": refix,
            "exposure_days": round(exposure, 0),
            "human_share_last30": round(sum(recent_human) / len(recent_human), 2) if recent_human else None,
            "closed": len(closed)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261005)
    ap.add_argument("--days", type=int, default=365)
    ap.add_argument("--worlds", type=int, default=40)
    ap.add_argument("--plant-one-way-only", action="store_true")
    ap.add_argument("--plant-split-queue", action="store_true")
    args = ap.parse_args()
    rng = random.Random(args.seed)
    designs = ["TODAY", "ONE_QUEUE", "TWO_WAY", "LEARNING"]
    agg = {d: {} for d in designs}
    for d in designs:
        tot = {}
        for _ in range(args.worlds):
            kw = {}
            if args.plant_one_way_only and d == "TWO_WAY":
                kw["one_way"] = True
            if args.plant_split_queue and d == "ONE_QUEUE":
                kw["propagate"] = False
            res = simulate(rng, d, args.days, **kw)
            for k, v in res.items():
                if v is not None:
                    tot.setdefault(k, []).append(v)
        agg[d] = {k: round(sum(v) / len(v), 2) for k, v in tot.items()}
    print(f"seed {args.seed}; {args.days} days x {args.worlds} worlds; wrong-fix rate {W} (Yin 2011), "
          f"human exposure {D_HUMAN}d vs checker {D_CHECK}d")
    cols = ["backlog", "detect_to_close", "wrong_shipped", "refixes", "exposure_days", "human_share_last30", "closed"]
    print(f"{'design':10}" + "".join(f"{c:>19}" for c in cols))
    for d in designs:
        print(f"{d:10}" + "".join(f"{agg[d].get(c, '-'):>19}" for c in cols))
    red = False
    if args.plant_one_way_only:
        red = agg["TWO_WAY"]["wrong_shipped"] >= 0.7 * agg["TODAY"]["wrong_shipped"] and agg["TODAY"]["wrong_shipped"] > 0
        print("PLANT " + ("RED (plant seen): without the twin, wrong fixes ship at the one-way rate" if red else "MISSED"))
    if args.plant_split_queue:
        red = agg["ONE_QUEUE"]["backlog"] >= 0.8 * agg["TODAY"]["backlog"]
        print("PLANT " + ("RED (plant seen): without propagation the one queue keeps TODAY's backlog" if red else "MISSED"))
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
        json.dump(prev + [{"seed": args.seed, "days": args.days, "worlds": args.worlds,
                           "params": {"A_RATE": A_RATE, "H0": H0, "D_HUMAN": D_HUMAN, "D_CHECK": D_CHECK,
                                      "W": W, "P_READ": P_READ},
                           "plants": {"one_way_only": args.plant_one_way_only, "split_queue": args.plant_split_queue},
                           "summary": agg}], fh, indent=1)
    return 1 if red else 0


if __name__ == "__main__":
    raise SystemExit(main())
