"""Gate for CL-1143's surfacing rule, TRIAL 2 (F13, session A10): the RANK rule,
Spearman r_s with Fisher's z at Fieller-Hartley-Pearson's variance 1.06/(n-3),
lower 95% bound above CLUSTER_LINKAGE. Trial 1 (the Pearson bound,
scripts/mc_cl1143_same_exposure.py, run at bfbbbc3c) was NOT ADOPTED. Same
worlds, same plants, same decision criteria; only the rule differs.

Pre-registered in research/R-CL1143-CL1144-exposure-and-coverage.md section 14,
landed in the same commit as this gate, before any run.

    py -3.14 scripts/mc_cl1143_same_exposure_rank.py --seed <fresh int>

Runs seeds 1143 and 20261210 plus the fresh one (refused if equal to either).
Deterministic per seed. Prints one JSON document.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.compliance.shortlist import CLUSTER_LINKAGE  # noqa: E402
from adaptive_apex.testing.exposure_overlap import _pearson, rank_lower, spearman  # noqa: E402

R24 = {"plants": ["P-COPY"], "twin": "T-SECTOR",
       "red": ["P-COPY: rho 0.99, T3, n 26 must be surfaced in at least 95% of draws, else the run is VOID"],
       "green": ["T-SECTOR: rho 0.6, T3, n 26 must be surfaced in at most 5% of draws",
                 "decision: surfacing rate at most 0.10 in every world with rho <= 0.70, and at least 0.95 in every world with rho >= 0.95, on every seed"],
       "same_path": "plant and twin are drawn by the same draw_pair() and judged by the same surfaced() call, same tail model and n",
       "seeds": {"fixed": [1143, 20261210], "fresh": "passed as --seed, distinct from both and from trial 1's 2026121021 (pre-registered in the note's section 14)"}}

TAILS = ("N", "T3", "SHOCK")
NS = (26, 29, 60)
RHOS = (0.0, 0.5, 0.6, 0.7, 0.95, 0.99)
D = 4000


def _t3(rng):
    # Student t, 3 df, scaled to unit variance (var of t3 is 3)
    z = rng.gauss(0.0, 1.0)
    chi = sum(rng.gauss(0.0, 1.0) ** 2 for _ in range(3))
    return z / math.sqrt(chi / 3.0) / math.sqrt(3.0)


def _draw(rng, tail):
    return _t3(rng) if tail == "T3" else rng.gauss(0.0, 1.0)


def draw_pair(rng, rho, n, tail):
    a, b = math.sqrt(rho), math.sqrt(1.0 - rho)
    shock_days = set(rng.sample(range(n), 2)) if tail == "SHOCK" else set()
    xs, ys = [], []
    for i in range(n):
        f = _draw(rng, tail) + (6.0 if i in shock_days else 0.0)
        xs.append(a * f + b * _draw(rng, tail))
        ys.append(a * f + b * _draw(rng, tail))
    return xs, ys


def surfaced(xs, ys):
    rs = spearman(xs, ys)
    r = _pearson(xs, ys)
    if rs is None or r is None:
        return False, False
    lo = rank_lower(rs, len(xs))
    return (lo is not None and lo > CLUSTER_LINKAGE), r >= CLUSTER_LINKAGE


def run(seed):
    rng = random.Random(seed)
    cells = {}
    for tail in TAILS:
        for n in NS:
            for rho in RHOS:
                hit = point = 0
                for _ in range(D):
                    s, p = surfaced(*draw_pair(rng, rho, n, tail))
                    hit += s
                    point += p
                cells[f"{tail}|n{n}|rho{rho}"] = {"rule": hit / D, "point_r_ge_0.70": point / D}
    plant = cells["T3|n26|rho0.99"]["rule"]
    twin = cells["T3|n26|rho0.6"]["rule"]
    void = plant < 0.95
    low_fail = [k for k, v in cells.items() if float(k.split("rho")[1]) <= 0.70 and v["rule"] > 0.10]
    high_fail = [k for k, v in cells.items() if float(k.split("rho")[1]) >= 0.95 and v["rule"] < 0.95]
    return {"seed": seed, "void": void, "plant_P_COPY": plant, "twin_T_SECTOR": twin,
            "twin_green": twin <= 0.05, "low_fail": low_fail, "high_fail": high_fail,
            "cells": cells}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    a = ap.parse_args()
    fixed = R24["seeds"]["fixed"]
    if a.seed in fixed or a.seed == 2026121021:
        sys.exit(f"REFUSED: the fresh seed {a.seed} equals a fixed seed {fixed}")
    runs = [run(s) for s in fixed + [a.seed]]
    adopt = all(not r["void"] and r["twin_green"] and not r["low_fail"] and not r["high_fail"]
                for r in runs)
    print(json.dumps({"gate": "mc_cl1143_same_exposure_rank", "trial": 2, "R24": R24, "D": D,
                      "linkage": CLUSTER_LINKAGE, "runs": runs,
                      "verdict": "ADOPT" if adopt else "NOT ADOPTED"}, indent=1))


if __name__ == "__main__":
    main()
