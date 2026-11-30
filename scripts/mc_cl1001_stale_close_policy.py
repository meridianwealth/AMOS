"""R-CL1001-1 step 4 gate (F265 / CL-1001, session A2): who ends a stale queued close and where its hand goes.

Pre-registered in research/R-CL1001-1-stale-close-authority.md section 5 (committed 7faaf406) before this file.
Pure simulation: reads no store, prints to stdout only, writes no file. Policies S, A, B, B+R3, C, D; metrics
M1-M4; criteria C1-C5; plants P1-P3; seeds 1001 and 20261130 (200 worlds each), a fresh one with --seed.

    py -3.14 scripts/mc_cl1001_stale_close_policy.py [--seed N] [--worlds N]
"""
from __future__ import annotations

import argparse
import math
import random
import statistics
import sys

R24 = {
    "red": ["P2: with every reading disputed, B cancels every sound close (M3 == its events)",
            "C4: B and D make wrong cancels wherever delta > 0"],
    "green": ["P1: delta 0 and every owner free, A equals S and A cancels nothing",
              "P3: with no queue, B+R3 and B cost the close the same"],
    "same_path": "simulate()",
    "seeds": {"fixed": [1001, 20261130], "fresh": "--seed"},
}

DAYS = 60
BASE = {"rate": 1.5, "p_free": 1 / 15, "busy": 48.0, "pool": 12.0, "assistant": 2.0, "hussain": 24.0,
        "runner": 0.5, "build": 8.0, "wq_median": 84.0, "wq_p90": 268.0, "delta": 0.05}
SWEEP = {"busy": (24.0, 48.0, 96.0), "pool": (6.0, 12.0, 48.0), "hussain": (8.0, 24.0, 72.0),
         "delta": (0.0, 0.05, 0.2)}
POLICIES = ("S", "A", "B", "B+R3", "C", "D")
TOL = 2.0


def _wq(rng, p):
    if p["wq_median"] <= 0:
        return 0.0
    sigma = math.log(p["wq_p90"] / p["wq_median"]) / 1.2816
    return rng.lognormvariate(math.log(p["wq_median"]), sigma)


def _exp(rng, mean):
    return rng.expovariate(1.0 / mean) if mean > 0 else 0.0


def events(rng, p):
    """One world's stale events, drawn once and shared by every policy (common random numbers)."""
    out, t = [], 0.0
    while True:
        t += rng.expovariate(p["rate"] / 24.0)
        if t > DAYS * 24:
            return out
        out.append({"t": t, "free": rng.random() < p["p_free"], "busy": _exp(rng, p["busy"]),
                    "pool": _exp(rng, p["pool"]), "asst": _exp(rng, p["assistant"]),
                    "hus": _exp(rng, p["hussain"]), "wq": _wq(rng, p), "wq2": _wq(rng, p),
                    "disputed": rng.random() < p["delta"]})


def outcome(pol, e, p):
    """(M1 hours or None, M2 hours, wrong cancel 0/1, asks 0/1) for one event under one policy."""
    t0 = e["t"] + e["wq"]
    if pol in ("S",) or (pol == "A" and (e["free"] or e["disputed"])):
        if e["disputed"]:
            return None, 0.0, 0, 0
        start = e["t"] + (0.0 if e["free"] else e["busy"])
        ready = start + p["build"]
        return start - e["t"], max(ready, t0) - t0, 0, 0
    react = {"A": e["asst"], "B": e["asst"], "B+R3": e["asst"], "C": e["hus"], "D": p["runner"]}[pol]
    cancel = e["t"] + react
    keep = pol in ("A", "B+R3")
    if e["disputed"]:                      # nothing to build: the sound close is resubmitted after the pickup
        ready = cancel + e["pool"]
        start_close = max(ready, t0) if keep else ready + e["wq2"]
        return None, start_close - t0, 1, int(pol == "C")
    start = cancel + e["pool"]
    ready = start + p["build"]
    start_close = max(ready, t0) if keep else ready + e["wq2"]
    return start - e["t"], start_close - t0, 0, int(pol == "C")


def simulate(p, seed, worlds):
    rng = random.Random(seed)
    agg = {k: {"m1": [], "m2": [], "m3": 0, "m4": 0, "n": 0} for k in POLICIES}
    for _w in range(worlds):
        ev = events(rng, p)
        for pol in POLICIES:
            a = agg[pol]
            for e in ev:
                m1, m2, m3, m4 = outcome(pol, e, p)
                if m1 is not None:
                    a["m1"].append(m1)
                a["m2"].append(m2)
                a["m3"] += m3
                a["m4"] += m4
                a["n"] += 1
    return {k: {"m1": statistics.median(v["m1"]) if v["m1"] else 0.0,
                "m2": statistics.fmean(v["m2"]) if v["m2"] else 0.0,
                "m3": v["m3"], "m4": v["m4"], "n": v["n"]} for k, v in agg.items()}


def plants(seed):
    ok = []
    p1 = dict(BASE, delta=0.0, p_free=1.0)
    r = simulate(p1, seed, 20)
    ok.append(("P1", r["A"]["m1"] == r["S"]["m1"] and r["A"]["m2"] == r["S"]["m2"] and r["A"]["m3"] == 0))
    p2 = dict(BASE, delta=1.0)
    r = simulate(p2, seed, 20)
    ok.append(("P2", r["A"]["m3"] == 0 and r["B"]["m3"] == r["B"]["n"]))
    p3 = dict(BASE, wq_median=0.0)
    r = simulate(p3, seed, 20)
    ok.append(("P3", abs(r["B+R3"]["m2"] - r["B"]["m2"]) < 1e-9))
    return ok


def score(seed, worlds):
    points = [("base", dict(BASE))] + [(f"{k}={v}", dict(BASE, **{k: v}))
                                       for k, vals in SWEEP.items() for v in vals if v != BASE[k]]
    fails = []
    for name, p in points:
        r = simulate(p, seed, worlds)
        a, b, br3, c, d = r["A"], r["B"], r["B+R3"], r["C"], r["D"]
        print(f"  {name:<14} " + "  ".join(f"{k}: M1 {v['m1']:6.1f} M2 {v['m2']:6.1f} M3 {v['m3']:4d} M4 {v['m4']:4d}"
                                          for k, v in r.items()))
        crit = {"C1": a["m1"] <= b["m1"] + TOL, "C2": a["m2"] < b["m2"], "C3": a["m2"] <= br3["m2"] + TOL,
                "C4": a["m3"] == 0 and (p["delta"] == 0 or (b["m3"] > 0 and d["m3"] > 0)),
                "C5": a["m4"] == 0 and c["m4"] == c["n"]}
        fails += [f"{c_} at {name}" for c_, v in crit.items() if not v]
    return fails


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--worlds", type=int, default=200)
    a = ap.parse_args(argv)
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    bad = 0
    for s in seeds:
        pl = plants(s)
        print(f"seed {s}: plants " + ", ".join(f"{n} {'ok' if v else 'FAILED'}" for n, v in pl))
        if not all(v for _n, v in pl):
            print(f"seed {s}: PLANTS FAILED, nothing scored")
            bad += 1
            continue
        fails = score(s, a.worlds)
        print(f"seed {s}: " + ("C1-C5 ALL HOLD" if not fails else "FAILED: " + "; ".join(fails)))
        bad += bool(fails)
    print("GREEN" if not bad else "RED")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
