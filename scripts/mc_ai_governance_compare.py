"""MC gate — AI governance as the world practises it, "real" governance as
mature industries practise it, and this estate's own mechanisms, put in ONE
simulation to see what each buys and what none of them has
(research/R-GOV2-ai-vs-real-governance.md, 2026-10-05).

THE MODEL (extends mc_governance_balance.py). Tasks of one agent-day; a share
r raise a decision that is the owner's. Each decision is REVERSIBLE or
IRREVERSIBLE (share q). The agent's raw error rate on a self-made decision
is e. The owner reviews in sittings every S days with a CAPACITY K items per
sitting; items beyond K roll over. **Bainbridge's irony (1983): a reviewer
facing a backlog rubber-stamps** — the probability a wrong item is caught at
review falls with backlog: catch = 1 - min(0.8, backlog / (4K)).

MECHANISMS, each a switch, each with a stated effect (a priori, the research
note gives the basis):
  halt_irreversible    an irreversible decision waits for the sitting
                       (every framework has this in some form).
  shadow               a self-made decision runs in SHADOW first: a wrong
                       one does REWORK, never harm, until adopted at review.
  two_way_proof        adoption requires a planted RED and a quiet twin on a
                       fresh seed: cuts the agent's error on CHECKS by half
                       (the benchmark's measured move, 1/15 -> 24/32).
  provenance_routing   R1/R4: every decision carries its basis and a defect
                       claim is routed before it is asserted: the STRUCTURE
                       catches a wrong self-decision with probability d
                       before the sitting (d = 0.5, a priori; this session's
                       record: 2 of 4 misreadings caught by routing).
  earned_authority     H38/Ostrom: a class's self-decisions are adopted
                       without review once its measured overturn rate has
                       stayed under a bound for N confirmed items; a breach
                       returns the class to review. Frees sitting capacity.
  sitting_cap_protect  the agent presents at most K items, irreversible first,
                       and the rest WAIT labelled — the owner's vigilance is
                       protected (Bainbridge's remedy); nothing is rubber-
                       stamped because the queue was long.

POLICIES (bundles of switches):
  AI_GOV_2025   halt_irreversible + review of everything else at the sitting,
                no shadow, no two-way proof, no routing, no earned authority
                — the risk-tier + human-in-the-loop shape (EU AI Act, NIST
                RMF, RSP-style capability gates) applied to an agent estate.
  REAL_GOV      + independent validation (two_way_proof) + graduated
                authority (earned_authority): SR 11-7 model risk management
                plus Ostrom's graduated sanctions.
  OURS          halt_irreversible + shadow + two_way_proof + provenance_routing
                + sitting (as practised 2026-09-19..10-05, no cap protection,
                no earned authority for the agent's own decisions).
  OURS_PLUS     OURS + earned_authority + sitting_cap_protect.

MEASURED per policy: tasks done, standing harm (wrong irreversible acts that
stood), wrong decisions that LEAKED past review (rubber-stamped), owner load
(items reviewed), idle days.

PLANTS (R-24 (a)):
  --plant-no-fatigue   a reviewer who never rubber-stamps: the leak count of
                       AI_GOV_2025 must fall to ~0 -> RED (plant seen) — the
                       whole difference between policies rests on fatigue
                       being real, so a world without it must show it.
  --plant-no-shadow    OURS without shadow must carry harm > 0 -> RED.
Seeded; no clock; exit 1 on a plant seen.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: R-24 (addendum 549)
R24 = {
    "red": ["--plant-no-fatigue: a never-fatiguing reviewer leaves AI_GOV_2025 with ~0 leaks -> RED (plant seen)",
            "--plant-no-shadow: OURS without shadow carries standing harm -> RED (plant seen)"],
    "green": ["the unplanted run: done / harm / leaked / reviewed / idle per policy over the sweep; exit 0"],
    "same_path": "the same task and decision draws under each policy bundle",
    "seeds": {"fixed": [20261005], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_ai_governance_compare.json")
SWEEP = {"r": (0.2, 0.4), "S": (1, 3, 7), "e": (0.1, 0.25), "q": (0.1, 0.3), "K": (5, 15)}
POLICIES = {
    "AI_GOV_2025": dict(halt_irreversible=True, shadow=False, two_way_proof=False,
                        provenance_routing=False, earned_authority=False, sitting_cap_protect=False),
    "REAL_GOV": dict(halt_irreversible=True, shadow=False, two_way_proof=True,
                     provenance_routing=False, earned_authority=True, sitting_cap_protect=False),
    "OURS": dict(halt_irreversible=True, shadow=True, two_way_proof=True,
                 provenance_routing=True, earned_authority=False, sitting_cap_protect=False),
    "OURS_PLUS": dict(halt_irreversible=True, shadow=True, two_way_proof=True,
                      provenance_routing=True, earned_authority=True, sitting_cap_protect=True),
}
REWORK = 0.5
ROUTING_CATCH = 0.5
EARN_N, EARN_BOUND = 10, 0.10


def simulate(rng, sw, days, r, S, e, q, K, fatigue=True):
    t = 0.0
    done = idle = harm = leaked = reviewed = 0.0
    queue = []                      # (wrong, irreversible, is_check)
    waiting_irrev = 0               # halted irreversible decisions awaiting the sitting
    earned = {"confirmed": 0, "overturned": 0, "free": False}
    next_sit = S
    e_check = e * (0.5 if sw["two_way_proof"] else 1.0)
    while t < days:
        while next_sit <= t:
            items = list(queue)
            if sw["sitting_cap_protect"]:
                items.sort(key=lambda x: not x[1])          # irreversible first
                sat, queue = items[:K], items[K:]
            else:
                sat, queue = items, []
            backlog = len(items)
            catch = 1.0
            if fatigue and not sw["sitting_cap_protect"]:
                catch = 1.0 - min(0.8, backlog / (4.0 * K))
            for wrong, irreversible, _is_check in sat:
                reviewed += 1
                if wrong:
                    if rng.random() < catch:
                        if irreversible:
                            pass            # it had WAITED (halted); nothing stood
                        else:
                            t += REWORK     # undone
                        earned["overturned"] += 1
                    else:
                        leaked += 1          # rubber-stamped
                        if irreversible:
                            harm += 1
                        elif not sw["shadow"]:
                            harm += 1        # a wrong reversible act that stood un-reviewed in production
                else:
                    earned["confirmed"] += 1
            # halted irreversible decisions are ruled at the sitting: they finish next
            if sw["earned_authority"]:
                n = earned["confirmed"] + earned["overturned"]
                rate = earned["overturned"] / n if n else 1.0
                earned["free"] = n >= EARN_N and rate <= EARN_BOUND
            next_sit += S
        if rng.random() >= r:
            t += 1.0
            done += 1
            continue
        irreversible = rng.random() < q
        is_check = rng.random() < 0.5
        wrong = rng.random() < (e_check if is_check else e)
        if irreversible and sw["halt_irreversible"]:
            wait = next_sit - t
            idle += wait
            t += wait + 1.0
            done += 1
            # the sitting rules the irreversible act itself: the agent's error does not act
            continue
        # a self-made decision
        t += 1.0
        done += 1
        if wrong and sw["provenance_routing"] and rng.random() < ROUTING_CATCH:
            t += REWORK                     # the structure caught it before anyone
            continue
        if sw["earned_authority"] and earned["free"] and not irreversible:
            if wrong:
                if sw["shadow"]:
                    t += REWORK             # shadow: it never acted; found at the next measurement
                else:
                    harm += 1
            continue
        queue.append((wrong, irreversible, is_check))
        if wrong and not sw["shadow"] and not irreversible:
            pass  # acted in production until reviewed; counted at review if leaked
    return {"done": done, "idle": round(idle, 1), "harm": harm, "leaked": leaked, "reviewed": reviewed}


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261005)
    ap.add_argument("--days", type=int, default=180)
    ap.add_argument("--worlds", type=int, default=20)
    ap.add_argument("--plant-no-fatigue", action="store_true")
    ap.add_argument("--plant-no-shadow", action="store_true")
    args = ap.parse_args()
    rng = random.Random(args.seed)
    policies = {k: dict(v) for k, v in POLICIES.items()}
    if args.plant_no_shadow:
        policies["OURS"]["shadow"] = False
    agg = {p: {"done": 0.0, "idle": 0.0, "harm": 0.0, "leaked": 0.0, "reviewed": 0.0} for p in policies}
    cells = 0
    for r in SWEEP["r"]:
        for S in SWEEP["S"]:
            for e in SWEEP["e"]:
                for q in SWEEP["q"]:
                    for K in SWEEP["K"]:
                        for _ in range(args.worlds):
                            for p, sw in policies.items():
                                res = simulate(rng, sw, args.days, r, S, e, q, K,
                                               fatigue=not args.plant_no_fatigue)
                                for k in agg[p]:
                                    agg[p][k] += res[k]
                            cells += 1
    rows = {p: {k: round(v / cells, 2) for k, v in a.items()} for p, a in agg.items()}
    print(f"seed {args.seed}; {args.days} days; {cells} worlds per policy; reviewer fatigue "
          f"{'OFF (planted)' if args.plant_no_fatigue else 'on'}")
    print(f"{'policy':12} {'done':>7} {'idle':>7} {'harm':>7} {'leaked':>8} {'reviewed':>9}")
    for p, rr in rows.items():
        print(f"{p:12} {rr['done']:>7} {rr['idle']:>7} {rr['harm']:>7} {rr['leaked']:>8} {rr['reviewed']:>9}")
    red = False
    if args.plant_no_fatigue:
        red = rows["AI_GOV_2025"]["leaked"] < 0.05
        print("PLANT " + ("RED (plant seen): without fatigue the human-in-the-loop leaks nothing — the "
                          "difference between policies rests on fatigue being real" if red else "MISSED"))
    if args.plant_no_shadow:
        red = rows["OURS"]["harm"] > 0
        print("PLANT " + ("RED (plant seen): OURS without shadow carries standing harm" if red else "MISSED"))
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
                           "plants": {"no_fatigue": args.plant_no_fatigue, "no_shadow": args.plant_no_shadow},
                           "policies": POLICIES, "summary": rows}], fh, indent=1)
    return 1 if red else 0


if __name__ == "__main__":
    raise SystemExit(main())
