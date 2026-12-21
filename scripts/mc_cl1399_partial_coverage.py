"""Gate for R-CL1399-1 (F13 / CL-1399, session A13): does the SUBSET verdict on a partial pair set (O2, as
built) disagree with the complete-data verdict, and are O1' (fail partial as UNMEASURABLE) and O4' (bounds)
ever wrong?

Pre-registered in research/R-CL1399-1-partial-coverage-four-steps.md section 4 (commit 3b890552), BEFORE this
gate existed.

    py -3.14 scripts/mc_cl1399_partial_coverage.py --seed <fresh int>

Runs seeds 1399 and 20261221 plus the fresh one (refused if equal to either). Deterministic per seed. Prints
one JSON document. The numpy pair loop is checked against the library (`shortlist.mean_pairwise_correlation`,
`pair_coverage`, on real ISO weekday dates) on the first draws of every cell; a mismatch aborts the run.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.compliance import shortlist as sl  # noqa: E402

R24 = {"plants": ["P-WRONG"], "twin": "T-SOUND",
       "red": ["P-WRONG: O2 (the subset verdict, as built) is wrong against the complete-data verdict in at "
               "least 5% of draws in at least one cell where age and correlation are related, on every seed"],
       "green": ["T-SOUND: O1' and O4' are wrong in 0 draws in every cell on every seed, else the run is VOID"],
       "same_path": "every arm reads the same truncated draw; truth is the evaluate rule on the same draw before "
                    "truncation",
       "seeds": {"fixed": [1399, 20261221], "fresh": "passed as --seed, distinct from both (pre-registered in "
                                                     "the note's section 4.4)"}}

MS = (5, 12, 30)
QS = (0.2, 0.5)
LOADINGS = ((0.2, 0.2), (0.2, 0.8), (0.6, 0.2), (0.4, 0.6))   # (b_old^2, b_young^2)
OLD_LEN = 500
YOUNG_LO, YOUNG_HI = 20, 120
D = 400
CHECK_DRAWS = 2   # per cell, against the library
WRONG_BAR = 0.05


def _dates(n):
    out, d = [], _dt.date(2024, 1, 1)
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += _dt.timedelta(days=1)
    return out


DATES = _dates(OLD_LEN)


def draw(rng, m, q, b2o, b2y):
    n_young = max(1, int(round(q * m)))
    young = np.zeros(m, dtype=bool)
    young[:n_young] = True
    b = np.where(young, np.sqrt(b2y), np.sqrt(b2o))
    f = rng.standard_normal(OLD_LEN)
    e = rng.standard_normal((m, OLD_LEN))
    x = b[:, None] * f[None, :] + np.sqrt(1.0 - b ** 2)[:, None] * e
    lens = np.where(young, rng.integers(YOUNG_LO, YOUNG_HI + 1, size=m), OLD_LEN)
    return x, lens


def verdict(m, rho):
    try:
        return "MET" if sl.effective_count(m, rho) >= sl.MIN_EFFECTIVE_INSTRUMENTS else "NOT MET"
    except sl.ShortlistMisuse:
        return "NOT MET"


def pairwise(x, lens):
    """(mean over measured pairs or None, measured, total, sum of measured r)."""
    m = x.shape[0]
    vals = []
    for i in range(m):
        for j in range(i + 1, m):
            k = int(min(lens[i], lens[j]))
            if k < sl.MIN_OVERLAP:
                continue
            a, c = x[i, -k:], x[j, -k:]
            vals.append(float(np.corrcoef(a, c)[0, 1]))
    total = m * (m - 1) // 2
    return (sum(vals) / len(vals) if vals else None), len(vals), total, sum(vals)


def library_check(x, lens, rho_np, measured_np):
    series = {f"S{i:02d}": {DATES[OLD_LEN - lens[i] + t]: float(x[i, OLD_LEN - lens[i] + t])
                            for t in range(int(lens[i]))} for i in range(x.shape[0])}
    cov = sl.pair_coverage(series)
    try:
        rho_lib = sl.mean_pairwise_correlation(series)
    except sl.ShortlistMisuse:
        rho_lib = None
    if cov.measured != measured_np or (rho_lib is None) != (rho_np is None) or (
            rho_lib is not None and abs(rho_lib - rho_np) > 1e-9):
        raise SystemExit(f"LIBRARY MISMATCH: numpy {measured_np} pairs rho {rho_np}; "
                         f"library {cov.measured} pairs rho {rho_lib}")


def run_seed(seed):
    rng = np.random.default_rng(seed)
    cells = []
    for m in MS:
        for q in QS:
            for b2o, b2y in LOADINGS:
                w = {"O2": 0, "O1": 0, "O4": 0}
                ab = {"O2": 0, "O1": 0, "O4": 0}
                partial = 0
                for d in range(D):
                    x, lens = draw(rng, m, q, b2o, b2y)
                    full = np.full(m, OLD_LEN)
                    rho_t, _, _, _ = pairwise(x, full)
                    truth = verdict(m, rho_t)
                    rho, k, total, s = pairwise(x, lens)
                    if d < CHECK_DRAWS:
                        library_check(x, lens, rho, k)
                    complete = k == total
                    partial += 0 if complete else 1
                    o2 = None if rho is None else verdict(m, rho)
                    o1 = o2 if complete else None
                    if complete:
                        o4 = o2
                    else:
                        hi = (s + (total - k)) / total
                        lo = (s - (total - k)) / total
                        if verdict(m, hi) == "MET":
                            o4 = "MET"
                        elif lo > 0 and verdict(m, lo) == "NOT MET":
                            o4 = "NOT MET"
                        else:
                            o4 = None
                    for arm, v in (("O2", o2), ("O1", o1), ("O4", o4)):
                        if v is None:
                            ab[arm] += 1
                        elif v != truth:
                            w[arm] += 1
                cells.append({"m": m, "q": q, "b2_old": b2o, "b2_young": b2y, "related": b2o != b2y,
                              "partial_rate": partial / D,
                              "wrong": {k: v / D for k, v in w.items()},
                              "abstain": {k: v / D for k, v in ab.items()}})
    sound = all(c["wrong"]["O1"] == 0 and c["wrong"]["O4"] == 0 for c in cells)
    o2_cells = [c for c in cells if c["related"] and c["wrong"]["O2"] >= WRONG_BAR]
    return {"seed": seed, "void": not sound, "o2_wrong_cells": len(o2_cells),
            "max_o2_wrong": max(c["wrong"]["O2"] for c in cells), "cells": cells}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    a = ap.parse_args()
    fixed = R24["seeds"]["fixed"]
    if a.seed in fixed:
        raise SystemExit(f"--seed must be fresh: {a.seed} is one of {fixed}")
    runs = [run_seed(s) for s in fixed + [a.seed]]
    void = any(r["void"] for r in runs)
    shown = all(r["o2_wrong_cells"] >= 1 for r in runs)
    decision = ("VOID" if void else "O1 ADOPTED (O2's defect shown)" if shown
                else "O2's defect NOT SHOWN in simulation")
    print(json.dumps({"gate": "mc_cl1399_partial_coverage", "R24": R24, "D": D, "decision": decision,
                      "runs": runs}, indent=1))


if __name__ == "__main__":
    main()
