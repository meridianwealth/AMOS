"""Gate for R-CL1398-1 (F13 / CL-1398, session A13): TRIAL 3 of the cross-instrument surfacing rule. Trial 2's
rank rule (Spearman r_s, Fisher z at variance 1.06/(n-3), lower 95% bound above CLUSTER_LINKAGE) read on 252
instrument returns instead of 26-34 paper days. Trial 2's bar unchanged; a REGIME world added.

Pre-registered in research/R-CL1398-1-cross-instrument-exposure-four-steps.md section 4 (commit 3b890552),
BEFORE this gate existed.

    py -3.14 scripts/mc_cl1398_long_history_lens.py --seed <fresh int>

Runs seeds 1398 and 20261221 plus the fresh one (refused if equal to either or to trials 1-2's seeds).
Deterministic per seed. Prints one JSON document.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.compliance.shortlist import CLUSTER_LINKAGE  # noqa: E402
from adaptive_apex.testing.exposure_overlap import rank_lower, spearman  # noqa: E402

R24 = {"plants": ["P-COPY", "P-REGIME"], "twin": "T-SECTOR",
       "red": ["P-COPY: rho 0.99, T3, n 252 must be surfaced in at least 95% of draws, else the run is VOID",
               "P-REGIME: rho 0.6, REGIME: the 26-day contrast must surface it in at least 50% of draws, else "
               "the run is VOID"],
       "green": ["T-SECTOR: rho 0.6, T3, n 252 must be surfaced in at most 5% of draws",
                 "decision: surfacing rate at most 0.10 in every world with rho <= 0.70 (REGIME included), and "
                 "at least 0.95 in every world with rho >= 0.95, on every seed"],
       "same_path": "plant, twin and every world are drawn by the same draw_pair() and judged by the same "
                    "surfaced() call",
       "seeds": {"fixed": [1398, 20261221],
                 "refused": [1143, 20261210, 2026121021, 2026121022],
                 "fresh": "passed as --seed (pre-registered in the note's section 4.4)"}}

TAILS = ("N", "T3", "SHOCK", "REGIME")
N = 252
RECENT = 26
RHOS = (0.0, 0.5, 0.6, 0.7, 0.95, 0.99)
D = 2000


def _noise(rng, tail, size):
    if tail == "T3":
        return rng.standard_t(3, size=size) / math.sqrt(3.0)
    return rng.standard_normal(size)


def draw_pair(rng, rho, tail):
    f, e1, e2 = (_noise(rng, tail, N) for _ in range(3))
    if tail == "SHOCK":
        f[rng.choice(N, size=2, replace=False)] += 6.0
    rv = np.full(N, rho)
    scale = np.ones(N)
    if tail == "REGIME":
        rv[-RECENT:] = 0.95
        scale[-RECENT:] = 2.0
    a, b = np.sqrt(rv), np.sqrt(1.0 - rv)
    x = scale * (a * f + b * e1)
    y = scale * (a * f + b * e2)
    return x.tolist(), y.tolist()


def surfaced(x, y):
    r = spearman(x, y)
    if r is None:
        return False
    lo = rank_lower(r, len(x))
    return lo is not None and lo > CLUSTER_LINKAGE


def run_seed(seed):
    rng = np.random.default_rng(seed)
    cells = []
    for tail in TAILS:
        for rho in RHOS:
            hit = contrast = 0
            for _ in range(D):
                x, y = draw_pair(rng, rho, tail)
                hit += surfaced(x, y)
                contrast += surfaced(x[-RECENT:], y[-RECENT:])
            cells.append({"tail": tail, "rho": rho, "rate": hit / D, "contrast_26d": contrast / D})
    get = {(c["tail"], c["rho"]): c for c in cells}
    p_copy = get[("T3", 0.99)]["rate"]
    t_sector = get[("T3", 0.6)]["rate"]
    p_regime = get[("REGIME", 0.6)]["contrast_26d"]
    void = p_copy < 0.95 or p_regime < 0.50
    low_fail = [c for c in cells if c["rho"] <= 0.70 and c["rate"] > 0.10]
    high_fail = [c for c in cells if c["rho"] >= 0.95 and c["rate"] < 0.95]
    return {"seed": seed, "P-COPY": p_copy, "T-SECTOR": t_sector, "P-REGIME_contrast": p_regime,
            "void": void, "low_fail": low_fail, "high_fail": high_fail, "cells": cells}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    a = ap.parse_args()
    fixed = R24["seeds"]["fixed"]
    if a.seed in fixed or a.seed in R24["seeds"]["refused"]:
        raise SystemExit(f"--seed must be fresh: {a.seed} is a fixed or earlier trial's seed")
    runs = [run_seed(s) for s in fixed + [a.seed]]
    void = any(r["void"] for r in runs)
    adopt = not void and all(not r["low_fail"] and not r["high_fail"] for r in runs)
    print(json.dumps({"gate": "mc_cl1398_long_history_lens", "trial": 3, "R24": R24, "D": D, "N": N,
                      "decision": "VOID" if void else ("ADOPT" if adopt else "NOT ADOPTED"),
                      "runs": runs}, indent=1))


if __name__ == "__main__":
    main()
