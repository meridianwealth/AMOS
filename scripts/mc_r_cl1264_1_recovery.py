"""Gate for R-CL1264-1 (F203 / CL-1264, session A6): which reading of ARCH-06 §28's recovery clause holds an ARMED
order path after a fault-caused restart, without holding the paper loops? Pre-registered in
`research/R-CL1264-1-recovery-after-reboot.md` section 5 BEFORE this file existed. Reads no store and no clock,
prints to stdout and writes nothing; `random.Random(seed)` only.

    py -3.14 scripts/mc_r_cl1264_1_recovery.py
"""
from __future__ import annotations

import json
import random

R24 = {
    "red": ["K0: under O0 (status quo) an armed probe sends at authority a fault restored, V > 0"],
    "green": ["K1: O2c V = 0 everywhere", "K2: O2c holds no paper hour", "K3: O2c asks fewer re-grants than O2b",
              "K4: O2a (boot only) misses a crash self-heal", "K5: no-fault twin: O2c V = G = P = 0"],
    "same_path": "simulate(policy, ...) for every policy and the twin",
    "seeds": {"fixed": [1264], "fresh": [20261224]},
}

HOURS = 26 * 7 * 24
WEEK = 7 * 24
LBS = (0.8, 1.6, 3.2)            # boots per week: 16-episode mean, last five weeks (derived from data); stress (a priori)
LCS = (1 / 6, 1 / 2, 2.0)        # probe crash self-heals per week: n = 1 measured; two a priori (one event is not a rate)
LA = 0.5                         # adopts per week, derived from data (three releases in six weeks)
WORLDS = 1000
POLICIES = ("O0", "O1", "O2a", "O2b", "O2c")


def _poisson_hours(rng: random.Random, rate_per_week: float) -> list:
    out, t = [], 0.0
    if rate_per_week <= 0:
        return out
    while True:
        t += rng.expovariate(rate_per_week / WEEK)
        if t >= HOURS:
            return out
        out.append(int(t))


def world(rng: random.Random, lb: float, lc: float) -> list:
    """Sorted (hour, kind) events: boot, crash (the probe's self-heal), adopt."""
    ev = [(h, "boot") for h in _poisson_hours(rng, lb)]
    ev += [(h, "crash") for h in _poisson_hours(rng, lc)]
    ev += [(h, "adopt") for h in _poisson_hours(rng, LA)]
    return sorted(ev)


def simulate(policy: str, events: list, rng: random.Random) -> dict:
    """One armed-probe world under `policy`, stepped event to event. V, P, G as pre-registered.

    A hold is a RECOVERY entry: the probe may not send until it ends, and its end is a person's re-grant, which
    clears the taint. A later fault while held never shortens the hold (max). Under O1 the paper loops are held
    for the same span, so P is the hold's length; under every other policy paper is never held.
    """
    tainted = False            # the probe's process last started after a fault with no person's act since
    held = None                # the hour the open hold ends (the re-grant), or None
    held_from = None
    last_live = None
    V = P = G = 0
    next_cycle = 0.0
    i, n = 0, len(events)

    def open_hold(t):
        nonlocal held, held_from, G
        G += 1
        end = t + rng.uniform(1, 24)
        if held is None:
            held, held_from = end, t
        else:
            held = max(held, end)

    while True:
        cands = [events[i][0] if i < n else HOURS, next_cycle]
        if held is not None:
            cands.append(held)
        t = min(cands)
        if t >= HOURS:
            break
        starts = False
        while i < n and events[i][0] == t:
            k = events[i][1]
            i += 1
            starts = True
            if k == "adopt":
                tainted = False                         # his recorded act; restart on adopted authority
                if policy == "O2b":
                    open_hold(t)
                continue
            tainted = True                              # boot or crash: a fault-caused restart
            if policy in ("O1", "O2b", "O2c") or (policy == "O2a" and k == "boot"):
                open_hold(t)
        if held is not None and t >= held:
            if policy == "O1":
                P += held - held_from
            held, held_from, tainted = None, None, False   # the re-grant is a person's act
        if starts or t >= next_cycle:
            next_cycle = t + WEEK
            if (last_live is None or t - last_live >= WEEK) and held is None:
                last_live = t
                if tainted:
                    V += 1
    if held is not None and policy == "O1":
        P += HOURS - held_from
    return {"V": V, "P": P, "G": G}


def run(seed: int) -> dict:
    rng = random.Random(seed)
    cells = {}
    for lb in LBS:
        for lc in LCS:
            res = {p: [] for p in POLICIES}
            for _ in range(WORLDS):
                ev = world(rng, lb, lc)
                for p in POLICIES:
                    res[p].append(simulate(p, ev, random.Random(rng.random())))
            cells[(lb, lc)] = res
    twin_rng = random.Random(seed + 1)
    twin = [simulate("O2c", world(twin_rng, 0.0, 0.0), random.Random(twin_rng.random())) for _ in range(WORLDS)]

    def frac(rows, key):
        return sum(1 for r in rows if r[key] > 0) / len(rows)

    def mean(rows, key):
        return sum(r[key] for r in rows) / len(rows)

    k0 = all(frac(c["O0"], "V") >= 0.95 for c in cells.values())
    k1 = all(r["V"] == 0 for c in cells.values() for r in c["O2c"])
    k2 = all(r["P"] == 0 for c in cells.values() for r in c["O2c"])
    k3 = all(mean(c["O2c"], "G") < mean(c["O2b"], "G") for c in cells.values())
    k4 = frac(cells[(1.6, 1 / 2)]["O2a"], "V") > 0
    k5 = all(r["V"] == 0 and r["G"] == 0 and r["P"] == 0 for r in twin)
    table = {f"LB={lb} LC={lc:.3f}": {p: {"V>0": round(frac(c[p], "V"), 3), "meanV": round(mean(c[p], "V"), 2),
                                           "meanP_h": round(mean(c[p], "P"), 1), "meanG": round(mean(c[p], "G"), 2)}
                                       for p in POLICIES}
             for (lb, lc), c in cells.items()}
    ks = {"K0": k0, "K1": k1, "K2": k2, "K3": k3, "K4": k4, "K5": k5}
    return {"seed": seed, "criteria": ks, "cells": table,
            "verdict": "GREEN" if all(ks.values()) else f"RED ({sum(ks.values())} of 6)"}


if __name__ == "__main__":
    out = [run(s) for s in R24["seeds"]["fixed"] + R24["seeds"]["fresh"]]
    print(json.dumps(out, indent=1))
    print("GATE:", "GREEN" if all(o["verdict"] == "GREEN" for o in out) else "RED")
