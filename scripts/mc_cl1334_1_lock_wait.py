"""R-CL1334-1 gate: how long should an order sender wait for the venue account lock a peer holds?
(F268 / CL-1334; pre-registered in research/R-CL1334-1-account-lock-wait.md section 4, committed at
a34018f9 before this file existed; re-registered unchanged at 9f479371 after steps 2 and 3 were
restated in their own commits, and this file re-committed after it, logic unchanged.)

World: a holder takes the lock at 0 and holds h s; a second sender arrives at a in (0, h); its order
is sendable until s after arrival (a bar order: decision + 8 s; a T2 order: unbounded). An arm
waits w(kind); the order is SENT iff the lock frees within w (at h - a) and the order is still
sendable then; SENT-DEAD iff sent after its life (the venue rejects it); LOST otherwise.
Avoidable loss: LOST although the lock freed before the order's last sendable moment.

Usage: py -3.14 scripts/mc_cl1334_1_lock_wait.py [--seed N ...] [--out PATH]. No clock (S8)."""
from __future__ import annotations

import argparse
import ast
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

R24 = {"plants": ["hung holder (h = 300 s)", "bar arrival late in a T2 hold"],
       "twin": "holders inside their constants' worst case, arrivals uniform in the hold",
       "red": ["O0 reds H1", "O1 reds H2"],
       "green": ["O2' holds H1 H2 H3 H4 on every seed"],
       "same_path": "the acquire-wait-send rule of loop_bars.send and t2_live_run._live_order as a "
                    "pure function of the ruled constants; nothing built",
       "seeds": {"fixed": [1334, 20261224], "fresh": "passed as a third --seed and recorded"}}

FILL_WAIT_S, FILL_POLL_S = 30.0, 2.0          # scripts/t2_live_run.py
DEADLINE_SECONDS, GRACE_SECONDS = 10.0, 2.0   # bar_orders / submit_resolution
ACQUIRE_TIMEOUT_S = 5.0                       # account_lock
T2_WAIT = FILL_WAIT_S + FILL_POLL_S + DEADLINE_SECONDS + GRACE_SECONDS   # 44 s, derived
BAR_LIFE = DEADLINE_SECONDS - GRACE_SECONDS                              # 8 s after decision
N = 20000
HOLDERS = {"T2": (2.0, FILL_WAIT_S + FILL_POLL_S), "BAR": (1.0, DEADLINE_SECONDS + GRACE_SECONDS)}
OUT = os.path.join(ROOT, "artifacts", "mc_cl1334_1_lock_wait.json")


def wait_of(arm, kind, s):
    if arm == "O0":
        return ACQUIRE_TIMEOUT_S
    if arm == "O1":
        return 40.0
    return s if kind == "BAR" else T2_WAIT          # O2'


def outcome(arm, kind, a, h, s):
    """SENT | SENT-DEAD | LOST, and whether a LOST was avoidable."""
    free_in = h - a
    w = wait_of(arm, kind, s)
    if free_in > w:
        return "LOST", free_in <= s
    if free_in > s:
        return "SENT-DEAD", False
    return "SENT", False


def world(rng, hk, ak, hung=False):
    lo, hi = HOLDERS[hk]
    h = 300.0 if hung else rng.uniform(lo, hi)
    a = rng.uniform(0.0, h)
    if ak == "BAR":
        u = rng.uniform(0.0, 2.0)                    # decided u s before arrival
        s = BAR_LIFE - u
    else:
        s = math.inf
    return a, h, s


def h4_startup_passes_no_timeout():
    """The CL-122 start-up runners keep ACQUIRE_TIMEOUT_S: none passes a timeout."""
    bad = []
    for rel in ("adaptive_apex/run_live_bot.py", "adaptive_apex/run_live_loop.py",
                "adaptive_apex/run_paper_live_loop.py"):
        tree = ast.parse(open(os.path.join(ROOT, rel), encoding="utf-8").read())
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "AccountLock":
                if any(k.arg == "timeout" for k in node.keywords):
                    bad.append(rel)
    return bad


def run(seeds):
    out = {"arms": {}, "seeds": seeds, "derived": {"T2_WAIT": T2_WAIT, "BAR_LIFE": BAR_LIFE}}
    h4_bad = h4_startup_passes_no_timeout()
    for arm in ("O2'", "O0", "O1"):
        tally = {}
        avoidable = dead = hung_unbounded = 0
        for seed in seeds:
            rng = random.Random(seed)
            for hk in HOLDERS:
                for ak in ("BAR", "T2"):
                    key = f"{hk}->{ak}"
                    t = tally.setdefault(key, {"SENT": 0, "SENT-DEAD": 0, "LOST": 0, "avoidable": 0})
                    for _ in range(N):
                        a, h, s = world(rng, hk, ak)
                        o, av = outcome(arm, ak, a, h, s)
                        t[o] += 1
                        t["avoidable"] += av
                        avoidable += av
                        dead += o == "SENT-DEAD"
                    for _ in range(N // 10):                       # hung-holder plants
                        a, h, s = world(rng, hk, ak, hung=True)
                        w = wait_of(arm, ak, s)
                        hung_unbounded += not math.isfinite(w)
                        o, _ = outcome(arm, ak, a, h, s)
                        # bounded: refused exactly when the hung lock outlasts the finite wait
                        hung_unbounded += (o == "LOST") != ((h - a) > w)
        holds = {"H1": avoidable == 0, "H2": dead == 0, "H3": hung_unbounded == 0,
                 "H4": not h4_bad}
        out["arms"][arm] = {"pairs": tally, "avoidable_losses": avoidable, "sent_dead": dead,
                            "hung_not_refused": hung_unbounded, "holds": holds}
    out["h4_startup_sites_passing_timeout"] = h4_bad
    a = out["arms"]
    out["recommended_holds"] = a["O2'"]["holds"]
    out["competing_arms_red"] = {"O0 reds H1": not a["O0"]["holds"]["H1"],
                                 "O1 reds H2": not a["O1"]["holds"]["H2"]}
    out["verdict"] = ("GREEN" if all(out["recommended_holds"].values())
                      and all(out["competing_arms_red"].values()) else "RED")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append", default=None)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    seeds = a.seed or R24["seeds"]["fixed"]
    rec = run(seeds)
    rec["gate"] = "mc_cl1334_1_lock_wait"
    text = json.dumps(rec, indent=2, sort_keys=True, default=str) + "\n"
    from adaptive_apex.governance.gate_report import write_record
    print(text, end="")
    print(f"record: {write_record(text, a.out)}")
    return 0 if rec["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
