"""MC gate for CL-926 part (3) (F250-IDLE-SESSION-WAKE): a mid-build check in code, a model only on a signal.

    py -3.14 scripts/mc_cl926_3_midbuild.py [--seed N] [--worlds N] [--plant-silence-only | --plant-model-every-check]

Pre-registered in research/R-CL926-3-midbuild-check.md section 6 (committed before this file). Policies D, T15,
T30, T60 and K over drawn weeks of 90 builds, a grid of r (residual-stall share) and m (wrong-declaration share).
Every number below is the pre-registration's, with its basis there. Reads no store and no clock; prints JSON and
exits 0 when every bar holds, 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys

R24 = {
    "red": [
        "--plant-silence-only: K ignores the declared state and names every episode silent 15 minutes; I3 must fail",
        "--plant-model-every-check: K wakes the assistant at every 5-minute check; I1 must fail",
    ],
    "green": ["no plant: I1 to I3 hold on every seed; I4 is the twice-run identity; I5 is reported, not a bar"],
    "same_path": "the same drawn builds and episodes under every policy, plant or not",
    "seeds": {"fixed": [926, 20261120], "fresh": "--seed"},
}
WEEK = 10080
BUILDS = 90
R_GRID = (0.05, 0.10, 0.20)
M_GRID = (0.0, 0.1, 0.2, 0.3, 0.5)
WORK = (62.3, 229.0)                       # step 1.2 working time: median, p90
STALL = (32.3, 148.7)                      # step 1.3 NEXT inside builds
WAITS = {"CLEAR": (68, 49.5, 488.2), "HUSSAIN": (37, 23.7, 603.9), "PEER": (143, 10.4, 47.8),
         "NONE": (146, 13.0, 82.3)}         # step 1.3: count, median, p90
WAIT_MEAN = sum(v[0] for v in WAITS.values()) / 87.0
DECLARED = {"RUNNABLE": "RUNNABLE", "CLEAR": "CLEAR", "HUSSAIN": "HUSSAIN", "PEER": "EVENT", "NONE": "EVENT"}
STATES = ("RUNNABLE", "HUSSAIN", "CLEAR", "EVENT")
WARM, COLD = 0.172, 4.588                  # step 1.5 medians
CACHE_MIN = 60.0
DAY_LO, DAY_HI = 10 * 60, 23 * 60          # warm from other work between 10:00 and 23:00 UTC
CHECK, SILENCE = 5, 15                     # step 3b, chosen a priori
TIMERS = (15, 30, 60)
Z90 = 1.2815515655446004


def lognorm(rng, med, p90):
    mu = math.log(med)
    return math.exp(rng.gauss(mu, (math.log(p90) - mu) / Z90))


def poisson(rng, lam):
    k, p, L = 0, 1.0, math.exp(-lam)
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1


def world(rng, r, m):
    """[(start, length, true_kind, declared)] for one week."""
    eps = []
    kinds = list(WAITS)
    weights = [WAITS[k][0] for k in kinds]
    for _ in range(BUILDS):
        t0 = rng.uniform(0, WEEK)
        work = lognorm(rng, *WORK)
        if rng.random() < r:
            eps.append((t0 + rng.uniform(0, work), lognorm(rng, *STALL), "RUNNABLE"))
        for _ in range(poisson(rng, WAIT_MEAN)):
            k = rng.choices(kinds, weights)[0]
            eps.append((t0 + rng.uniform(0, work), lognorm(rng, *WAITS[k][1:]), k))
    out = []
    for s, d, k in eps:
        dec = DECLARED[k]
        if rng.random() < m:
            dec = rng.choice([x for x in STATES if x != dec])
        out.append((s, d, k, dec))
    return out


def night(t):
    mod = t % 1440
    return not (DAY_LO <= mod < DAY_HI)


def price(wakes):
    usd, last = 0.0, None
    for w in sorted(wakes):
        if 0 <= w < WEEK:
            cold = night(w) and (last is None or w - last >= CACHE_MIN)
            usd += COLD if cold else WARM
        last = w
    return usd


def first_at_or_after(t, step):
    return math.ceil(t / step) * step


def run_policy(eps, name, plant):
    """(usd, stall delays, false-wake episodes)."""
    delays, false, wakes = [], 0, set()
    if name == "D":
        return 0.0, [d for s, d, k, _ in eps if k == "RUNNABLE"], 0
    for s, d, k, dec in eps:
        if name.startswith("T"):
            step = int(name[1:])
            w = first_at_or_after(s, step)
            named = dec == "RUNNABLE" and w < s + d
        else:
            w = first_at_or_after(s + SILENCE, CHECK)
            named = (dec == "RUNNABLE" or plant == "silence-only") and w < s + d
            if named:
                wakes.add(w)
        if k == "RUNNABLE":
            delays.append(w - s if named else d)
        if named and k in ("HUSSAIN", "CLEAR"):
            false += 1
    if name.startswith("T"):
        step = int(name[1:])
        usd = price(range(step, WEEK, step))
    elif plant == "model-every-check":
        usd = price(range(CHECK, WEEK, CHECK))
    else:
        usd = price(wakes)
    return usd, delays, false


def q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else None


def cell(seed, r, m, worlds, plant):
    rng = random.Random(f"{seed}:{r}:{m}")
    acc = {p: {"usd": 0.0, "delays": [], "false": 0, "false_worlds": 0} for p in ("D", "T15", "T30", "T60", "K")}
    for _ in range(worlds):
        eps = world(rng, r, m)
        for p in acc:
            usd, dl, fa = run_policy(eps, p, plant if p == "K" else None)
            acc[p]["usd"] += usd
            acc[p]["delays"] += dl
            acc[p]["false"] += fa
            acc[p]["false_worlds"] += 1 if fa else 0
    return {p: {"usd_week": round(v["usd"] / worlds, 2), "delay_p50": round(q(v["delays"], .5) or 0, 1),
                "delay_p90": round(q(v["delays"], .9) or 0, 1), "false_wakes": v["false"],
                "worlds_with_false": v["false_worlds"]} for p, v in acc.items()}


def gate(seed, worlds, plant):
    grid = {f"r={r} m={m}": cell(seed, r, m, worlds, plant) for r in R_GRID for m in M_GRID}
    fails = []
    for r in R_GRID:
        for m in M_GRID:
            c = grid[f"r={r} m={m}"]
            if m <= 0.2 and not c["K"]["usd_week"] < c["T30"]["usd_week"]:
                fails.append(f"I1 r={r} m={m}: K {c['K']['usd_week']} not below T30 {c['T30']['usd_week']}")
            if m == 0 and c["K"]["delay_p90"] > c["T30"]["delay_p90"]:
                fails.append(f"I2 r={r}: K p90 {c['K']['delay_p90']} above T30 {c['T30']['delay_p90']}")
            if m == 0 and c["K"]["worlds_with_false"]:
                fails.append(f"I3 r={r}: K false wakes in {c['K']['worlds_with_false']} worlds")
    crossing = {}
    for r in R_GRID:
        crossing[str(r)] = next((m for m in M_GRID if grid[f"r={r} m={m}"]["K"]["usd_week"]
                                 >= grid[f"r={r} m={m}"]["T30"]["usd_week"]), None)
    return {"seed": seed, "worlds": worlds, "plant": plant, "fails": fails,
            "verdict": "PASS" if not fails else "FAIL", "I5_smallest_m_K_reaches_T30_usd": crossing, "grid": grid}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--worlds", type=int, default=500)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plant-silence-only", action="store_true")
    g.add_argument("--plant-model-every-check", action="store_true")
    a = ap.parse_args(argv)
    plant = "silence-only" if a.plant_silence_only else "model-every-check" if a.plant_model_every_check else None
    seeds = [a.seed] if a.seed is not None else R24["seeds"]["fixed"]
    out = [gate(s, a.worlds, plant) for s in seeds]
    print(json.dumps(out, indent=1))
    return 0 if all(o["verdict"] == "PASS" for o in out) else 1


if __name__ == "__main__":
    sys.exit(main())
