"""R-CL1655-1 gate: should T2 hold the venue account lock only through its checks and send (K1),
not through its fill wait (K0), and jointly with R-CL1334-1's wait rule O2'? (F268 / CL-1655;
pre-registered in research/R-CL1655-1-t2-lock-hold.md section 4 at 0572925d, the joint arm
re-registered in section 6 at 500d0e02, both before this file existed; re-registered unchanged
for run 2 in section 8 at d68cf899, after the restated step 3, and this file re-committed after it.)

World L: T2 holds p ~ U[1, 10] (checks and send; the REST timeout bounds it) then f ~ U[0, 32]
(fill wait); a bar order arrives at a ~ U(0, p + f), decided at a - u, u ~ U[0, 2]; under O2' it
waits to decision + 8 s, under O0 to min(a + 5, decision + 8); LOST if T2's hold has not ended.
World C: T2's order rests R s (taker U[0, 2]; resting U[60, 23400]); a peer entry arrives at
b ~ U[0, 3600], sends at max(b, hold); an UNNETTED send is one at a moment < R on a venue whose
cash read does not net a resting order.
H1 J = O2' + K1 loses <= 5%; H2 no peer send inside K1's check-and-send window; H3 resting regime,
K0's unnetted sends >= 90% of K1's. O2' + K0, O0 + K0 and O2' + K3 must red H1.

Usage: py -3.14 scripts/mc_cl1655_1_lock_hold.py [--seed N ...] [--out PATH]. No clock (S8)."""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

R24 = {"plants": ["a bar order arriving inside T2's full hold (world L)",
                  "a venue cash read that does not net a resting order (world C, resting and taker)"],
       "twin": "the same draws under the recommended joint arm J = O2' + K1",
       "red": ["O2' + K0 reds H1", "O0 + K0 reds H1", "O2' + K3 reds H1"],
       "green": ["J holds H1; K1 holds H2 and H3, on every seed"],
       "same_path": "the lock's hold and wait as pure functions of the senders' ruled constants "
                    "(FILL_WAIT_S, FILL_POLL_S, timeout_s, DEADLINE_SECONDS, GRACE_SECONDS); nothing built",
       "seeds": {"fixed": [1655, 20261225], "fresh": "passed as a third --seed and recorded"}}

N = 20000
BAR_LIFE = 8.0        # decision + DEADLINE_SECONDS 10 - GRACE_SECONDS 2 (R-CL1334-1)
O0_WAIT = 5.0         # account_lock.ACQUIRE_TIMEOUT_S
H1_BAR, H3_BAR = 0.05, 0.90
HOLDS = {"K1": lambda p, f: p, "K0": lambda p, f: p + f, "K3": lambda p, f: p + min(f, 10.0)}
ARMS = {"J": ("O2'", "K1"), "O2'+K0": ("O2'", "K0"), "O0+K1": ("O0", "K1"),
        "O0+K0": ("O0", "K0"), "O2'+K3": ("O2'", "K3")}
OUT = os.path.join(os.path.dirname(HERE), "artifacts", "mc_cl1655_1_lock_hold.json")


def lost(wait, hold, a, u):
    decision = a - u
    by = decision + BAR_LIFE if wait == "O2'" else min(a + O0_WAIT, decision + BAR_LIFE)
    return hold > by and hold > a          # arrived while held, and the hold outlives the wait


def world_l(seed):
    rng = random.Random(seed)
    n_lost = {k: 0 for k in ARMS}
    inside = 0
    for _ in range(N):
        p, f = rng.uniform(1, 10), rng.uniform(0, 32)
        a, u = rng.uniform(0, p + f), rng.uniform(0, 2)
        for k, (w, h) in ARMS.items():
            n_lost[k] += lost(w, HOLDS[h](p, f), a, u)
        send_at = max(a, HOLDS["K1"](p, f))           # a peer under K1 sends when the hold ends
        inside += 0 < send_at < p
    return {"lost_share": {k: v / N for k, v in n_lost.items()}, "k1_sends_inside_check": inside}


def world_c(seed, regime):
    rng = random.Random(seed * 7 + (1 if regime == "resting" else 2))
    un = {h: 0 for h in HOLDS}
    for _ in range(N):
        p, f = rng.uniform(1, 10), rng.uniform(0, 32)
        R = rng.uniform(0, 2) if regime == "taker" else rng.uniform(60, 23400)
        b = rng.uniform(0, 3600)
        for h, fn in HOLDS.items():
            un[h] += max(b, fn(p, f)) < R
    return {"unnetted": un, "k0_over_k1": (un["K0"] / un["K1"]) if un["K1"] else None}


def run(seeds):
    out = {"seeds": seeds, "per_seed": {}}
    ok = {"H1": True, "H2": True, "H3": True}
    reds = {"O2'+K0 reds H1": True, "O0+K0 reds H1": True, "O2'+K3 reds H1": True}
    for s in seeds:
        L = world_l(s)
        C = {r: world_c(s, r) for r in ("resting", "taker")}
        out["per_seed"][str(s)] = {"L": L, "C": C}
        ok["H1"] &= L["lost_share"]["J"] <= H1_BAR
        ok["H2"] &= L["k1_sends_inside_check"] == 0
        ok["H3"] &= (C["resting"]["k0_over_k1"] or 0) >= H3_BAR
        for k in ("O2'+K0", "O0+K0", "O2'+K3"):
            reds[f"{k} reds H1"] &= L["lost_share"][k] > H1_BAR
    out["recommended_holds"] = ok
    out["competing_arms_red"] = reds
    out["verdict"] = "GREEN" if all(ok.values()) and all(reds.values()) else "RED"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append", default=None)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    rec = run(a.seed or R24["seeds"]["fixed"])
    rec["gate"] = "mc_cl1655_1_lock_hold"
    text = json.dumps(rec, indent=2, sort_keys=True) + "\n"
    from adaptive_apex.governance.gate_report import write_record
    print(text, end="")
    print(f"record: {write_record(text, a.out)}")
    return 0 if rec["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
