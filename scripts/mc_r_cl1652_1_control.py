"""R-CL1652-1 gate (F283 / CL-1652, session A2): can a randomised no-learning control show, at our
pace, whether creation's learner finds more than not learning?

Pre-registered in research/R-CL1652-1-learning-efficacy.md section 4 (commit b18288d0), before this
script and before any run. 15 arms, 13,040 looks a phase, 8 phases, worlds W+ (2 arms at 4.8e-04, 13 at
0), W+lo (13 at 3.1e-05), W0 (all at 2.18e-04), Wd (W+ with the good arms halved from phase 5). The
learner reads only its own looks, takes focus and shadow from hunt_allocation.focus_and_shadow, and
splits 0.90 over focus, 0.10 over shadow. The control takes share c of looks first, equally over arms.
c in {0.05, 0.10, 0.20}, 200 replicates per world, c and seed.
  (a) under W0, D's P_W8 <= 0.05 at every c, every seed;
  (b) the recommended c is the smallest with P_W8 >= 0.80 in W+ on every seed; if none, report each
      c's P_W8 and the extrapolated phase at which the best c reaches 0.80;
  (c) W+lo, Wd and P_H reported, no bar.
  RED --plant-c0: the reading is C0 (focus arms against shadow arms on the learner's own looks);
  under W0 its P_W8 must exceed 0.05 on at least one seed.

SAME PATH: health.learning_control (is_control, verdict), research.hunt_allocation.focus_and_shadow.

Readings stated here: each phase's realised control share is the shipped draw over 300 cells
(is_control(seed, tick, cell, c)), and the control looks are that share of the phase's looks split
equally over arms; finds are Binomial draws per arm per phase (the Bernoulli-per-look world, summed);
"WORKS by phase r" is the first read up to r that reads WORKS (the reads stop there); P_H is any HARMS
read in 8. Cost compares each replicate with the learner alone (c = 0) on its own draws.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import random
import statistics as st
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.health import learning_control as lc  # noqa: E402
from adaptive_apex.research.hunt_allocation import focus_and_shadow  # noqa: E402

R24 = {
    "red": ["--plant-c0: the reading grades focus against its own residual shadow; (a) must fail under W0"],
    "green": ["healthy: (a) holds under W0; (b) decides c, reported either way"],
    "same_path": "learning_control.is_control, learning_control.verdict, hunt_allocation.focus_and_shadow",
    "seeds": {"fixed": [1652, 2026], "fresh": "the run day as YYYYMMDD"},
}

ARMS = [f"a{i:02d}" for i in range(15)]
LOOKS = 13040
PHASES = 8
REPS = 200
CELLS = 300
SHADOW = 0.10
CS = (0.05, 0.10, 0.20)
GOOD = ("a00", "a01")


def rates(world, phase):
    if world == "W0":
        return {a: 2.18e-04 for a in ARMS}
    base = 3.1e-05 if world == "W+lo" else 0.0
    r = {a: base for a in ARMS}
    g = 4.8e-04 * (0.5 if world == "Wd" and phase >= 5 else 1.0)
    for a in GOOD:
        r[a] = g
    return r


def learner_split(fold, tick):
    tot_l = sum(v["looks"] for v in fold.values())
    pool = (sum(v["finds"] for v in fold.values()) / tot_l) if tot_l else 0.0
    focus, shadow, _ = focus_and_shadow(fold, pool, tick_ordinal=tick)
    if not shadow:
        return {a: 1.0 / len(ARMS) for a in ARMS}, focus
    w = {a: 0.0 for a in ARMS}
    for a in focus:
        w[a] += (1.0 - SHADOW) / len(focus)
    for a in shadow:
        w[a] += SHADOW / len(shadow)
    return w, focus


def one(rng, world, c, seed, rep, plant):
    fold = {a: {"looks": 0, "finds": 0} for a in ARMS}
    ctl = {"looks": 0, "finds": 0}
    first_works = None
    harms = False
    learned_finds = 0
    focus = list(ARMS)
    for ph in range(1, PHASES + 1):
        tick = rep * 100 + ph
        share = (sum(lc.is_control(seed, tick, f"cell{i}", c) for i in range(CELLS)) / CELLS) if c else 0.0
        n_c = int(round(share * LOOKS))
        n_l = LOOKS - n_c
        r = rates(world, ph)
        w, focus = learner_split(fold, tick)
        for a in ARMS:
            nl = int(round(w[a] * n_l))
            f = rng.binomialvariate(nl, r[a]) if nl else 0
            fold[a]["looks"] += nl
            fold[a]["finds"] += f
            learned_finds += f
            nc = n_c // len(ARMS)
            ctl["looks"] += nc
            ctl["finds"] += rng.binomialvariate(nc, r[a]) if nc else 0
        if first_works is not None:
            continue
        if plant:
            fa = [a for a in ARMS if a in focus] if len(focus) < len(ARMS) else []
            sh = [a for a in ARMS if a not in fa]
            if not fa:
                continue
            v = lc.verdict(sum(fold[a]["finds"] for a in fa), sum(fold[a]["looks"] for a in fa),
                           sum(fold[a]["finds"] for a in sh), sum(fold[a]["looks"] for a in sh))
        else:
            if not c:
                continue
            v = lc.verdict(sum(x["finds"] for x in fold.values()), sum(x["looks"] for x in fold.values()),
                           ctl["finds"], ctl["looks"])
        if v == lc.WORKS:
            first_works = ph
        elif v == lc.HARMS:
            harms = True
    return first_works, harms, learned_finds / PHASES


def run_seed(seed, plant):
    rng = random.Random(seed)
    out = {}
    for world in ("W+", "W+lo", "W0", "Wd"):
        res = {}
        base = [one(rng, world, 0.0, seed, rep, False)[2] for rep in range(REPS)]
        for c in CS:
            rows = [one(rng, world, c, seed, rep, plant) for rep in range(REPS)]
            fw = [r[0] for r in rows]
            res[str(c)] = {
                "P_W4": round(sum(1 for x in fw if x is not None and x <= 4) / REPS, 3),
                "P_W8": round(sum(1 for x in fw if x is not None) / REPS, 3),
                "P_H": round(sum(1 for r in rows if r[1]) / REPS, 3),
                "learned_finds_per_phase": round(st.fmean(r[2] for r in rows), 3),
                "cost_finds_per_phase": round(st.fmean(base) - st.fmean(r[2] for r in rows), 3)}
        res["learner_alone_finds_per_phase"] = round(st.fmean(base), 3)
        out[world] = res
    return out


def criteria(per):
    a = {s: all(r["W0"][str(c)]["P_W8"] <= 0.05 for c in CS) for s, r in per.items()}
    ok = [c for c in CS if all(r["W+"][str(c)]["P_W8"] >= 0.80 for r in per.values())]
    best = max(CS, key=lambda c: min(r["W+"][str(c)]["P_W8"] for r in per.values()))
    return {"a_every_seed": all(a.values()), "a": a, "recommended_c": ok[0] if ok else None,
            "best_c_min_P_W8": {"c": best, "P_W8": min(r["W+"][str(best)]["P_W8"] for r in per.values())}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", type=int, required=True)
    ap.add_argument("--plant-c0", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [a.fresh]
    per = {str(s): run_seed(s, a.plant_c0) for s in seeds}
    crit = criteria(per)
    if a.plant_c0:
        outcome = "RED-AS-EXPECTED" if not crit["a_every_seed"] else "RED-NOT-CAUGHT"
    else:
        outcome = "PASS" if crit["a_every_seed"] else "FAIL"
    rec = {"gate": "mc_r_cl1652_1_control", "outcome": outcome, "criteria": crit, "per_seed": per,
           "r24": R24, "plant_c0": a.plant_c0}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rec, indent=1) + "\n", a.out)
    print(json.dumps({"outcome": outcome, "criteria": crit}, indent=1))
    return 0 if outcome in ("PASS", "RED-AS-EXPECTED") else 1


if __name__ == "__main__":
    sys.exit(main())
