"""CL-743 simulation, PRE-REGISTERED in research/R-CL743-cutover-close-or-second-read.md section 4
(committed before this script was first run): close CL-693 on its first read (R1), a naive second
read (R2), or one final non-inferiority read at a 15-point margin (R3)?

Uses the SHIPPED reader rule, `scripts/measure_cutover.py` `compare` (the bootstrap interval excludes
zero AND |diff| > |placebo|), for the first read and for R2. RESAMPLES is cut from 2,000 to 400 for
run time (stated in the note; it changes only the interval's tail precision).

R24 below names the plants, the healthy run and the seeds.

Run:  py -3.14 scripts/mc_cl743_second_read.py               # fixed seed 743
      py -3.14 scripts/mc_cl743_second_read.py --seed 20261117
      py -3.14 scripts/mc_cl743_second_read.py --plant-no-margin
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import measure_cutover as MC  # noqa: E402

R24 = {
    "red": [
        "--plant-no-margin: R3 with its margin removed, so any non-MOVED final read counts as reassurance "
        "(the wording R-CL693-1 used). Its wrong reassurance at Delta 15 must exceed 10% (I2 RED).",
    ],
    "healthy": "Delta = 0: R3 calls harm at most 10% of the time (I1).",
    "invariants": {
        "I1": "R3 false harm at Delta 0 <= 0.10 at every n2",
        "I2": "R3 wrong reassurance at Delta 15 <= 0.10 at every n2 (the margin protects)",
        "I3": "R1 and R2 are scored and reported, never gated: the decision rule reads them",
    },
    "seeds": {"fixed": [743]},
}
P_BASE = 0.36
N_BEFORE, N_PLACEBO, N1 = 66, 46, 42
N2S = (78, 150, 270)
DELTAS = (0.0, 0.10, 0.15, 0.25)
MARGIN = 0.15
WORLDS = 300
RUN_ON = "2026-11-17"


def draw(rng, n, p):
    p = min(max(p, 0.0), 1.0)
    return [1.0 if rng.random() < p else 0.0 for _ in range(n)]


def se(a, b):
    return math.sqrt(MC._var(a) / len(a) + MC._var(b) / len(b))


def world(rng, delta, n2, plant):
    before = draw(rng, N_BEFORE, P_BASE)
    placebo = MC._mean(before) - MC._mean(draw(rng, N_PLACEBO, P_BASE))
    after = draw(rng, n2, P_BASE + delta)                 # the first n1 are the first read's sessions
    first = MC.compare(before, after[:N1], placebo, rng)
    harm1 = first["verdict"] == "MOVED" and first["diff"] > 0
    out = {"R1_harm": harm1, "R1_reassure": first["verdict"] != "MOVED"}
    second = MC.compare(before, after, placebo, rng)
    harm2 = second["verdict"] == "MOVED" and second["diff"] > 0
    out["R2_harm"] = harm1 or harm2
    out["R2_reassure"] = not (first["verdict"] == "MOVED" or second["verdict"] == "MOVED")
    d, s = MC._mean(after) - MC._mean(before), se(before, after)
    harm3 = d - 2.576 * s > 0 and abs(d) > abs(placebo)   # look 2 at a 99% two-sided interval, plus the placebo leg
    upper = d + 1.645 * s                                 # one-sided 95% upper bound
    out["R3_harm"] = harm1 or harm3
    out["R3_reassure"] = (not harm3) if plant else (upper < MARGIN and not out["R3_harm"])
    return out


def run(seed, plant):
    rng = random.Random(seed)
    MC.RESAMPLES = 400
    res = {}
    for n2 in N2S:
        for delta in DELTAS:
            acc = {}
            for _ in range(WORLDS):
                for k, v in world(rng, delta, n2, plant).items():
                    acc[k] = acc.get(k, 0) + int(v)
            res[f"n2={n2} delta={delta:.2f}"] = {k: round(v / WORLDS, 3) for k, v in acc.items()}
    return res


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--seed", type=int, action="append")
    a.add_argument("--plant-no-margin", action="store_true")
    a.add_argument("--out")
    a = a.parse_args(argv)
    fails, allres = [], {}
    for seed in a.seed or R24["seeds"]["fixed"]:
        res = run(seed, a.plant_no_margin)
        allres[seed] = res
        for cell, r in res.items():
            print(f"seed {seed} {cell}: " + " ".join(f"{k} {v:.3f}" for k, v in sorted(r.items())))
            if "delta=0.00" in cell and r["R3_harm"] > 0.10:
                fails.append(f"I1 seed {seed} {cell}: {r['R3_harm']}")
            if "delta=0.15" in cell and r["R3_reassure"] > 0.10:
                fails.append(f"I2 seed {seed} {cell}: {r['R3_reassure']}")
    if a.out:
        from adaptive_apex.governance import gate_report
        text = json.dumps({"run_on": RUN_ON, "R24": R24, "plant": a.plant_no_margin, "results": allres}, indent=1)
        print(gate_report.write_record(text, a.out))
    print("RED: " + "; ".join(fails) if fails else "GREEN")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
