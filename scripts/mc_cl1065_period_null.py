"""MC GATE for R-CL1065-1, run 2 (F217 / CL-1065; session A10, 2026-12-04): does R-b2, a per-period null drawn
on the period's OWN bars, tell adaptive reuse of one held-out period from non-adaptive reuse, where run 1's
binomial count (scripts/mc_cl1065_holdout_wear.py) could not?

Governed by the pre-registration in `research/R-CL1065-holdout-wear-four-steps.md` section 6 (commit
2ec8c6d7). The world, arms and seeds are run 1's (section 4), with D = 100. Nothing here is chosen after that
commit.

    py -3.14 scripts/mc_cl1065_period_null.py --seed N > research/R-CL1065-gate/run_<sha>.json

Synthetic only; writes stdout only. Deterministic for a given seed; no clock (S8).
"""
from __future__ import annotations

import argparse
import json
import math
import sys

import numpy as np

#: R1 - BASIS: pre-registered at 2ec8c6d7 (note section 6); the world is run 1's (section 4.2, e098dabb).
H_BARS = 500
K_FEATURES = 10
USES = (20, 64, 200)
DRAWS = 100
NULL_SETS = 100
STEP_SD = 0.3
T_PASS = 1.645
NULL_Q = 0.99
FIXED_SEEDS = (1065, 20261204)
RUN1_FRESH = 2026120414
FRESH_MAX_FLAG = 0.05
WORN_MIN_FLAG = 0.90

R24 = {"plants": ["P-WORN"], "twin": "T-FRESH",
       "red": ["P-WORN: candidates steered by earlier held-out answers (best-so-far plus noise) must be flagged WORN by the per-period null in at least 90% of draws at U = 64 and U = 200"],
       "green": ["T-FRESH: the same number of non-adaptive uses must be flagged WORN in at most 5% of draws at every U"],
       "same_path": "both arms go through the same reading() call, against a null drawn on the same period",
       "seeds": {"fixed": [1065, 20261204], "fresh": "passed as --seed, distinct from 1065, 20261204 and run 1's 2026120414 (pre-registered at 2ec8c6d7)"}}


def t_stats(X: np.ndarray, r: np.ndarray, W: np.ndarray) -> np.ndarray:
    """One-sided t-statistics of sign(X @ w) * r for every column w of W."""
    R = np.sign(X @ W) * r[:, None]
    sd = R.std(axis=0, ddof=1)
    sd[sd == 0] = np.inf
    return R.mean(axis=0) / (sd / math.sqrt(len(r)))


def reading(k: int, uses: int, X: np.ndarray, r: np.ndarray, rng) -> bool:
    """R-b2: WORN when k exceeds the 99th percentile of the pass counts of NULL_SETS fresh use-sets drawn on
    this period's own bars and features."""
    W = rng.standard_normal((X.shape[1], uses * NULL_SETS))
    passes = (t_stats(X, r, W) > T_PASS).reshape(NULL_SETS, uses).sum(axis=1)
    return k > float(np.quantile(passes, NULL_Q))


def uses_on(X: np.ndarray, r: np.ndarray, rng, uses: int, adaptive: bool) -> int:
    if not adaptive:
        return int((t_stats(X, r, rng.standard_normal((X.shape[1], uses))) > T_PASS).sum())
    k = 0
    best_w, best_t = None, -math.inf
    for _ in range(uses):
        w = rng.standard_normal(X.shape[1]) if best_w is None else best_w + rng.normal(0.0, STEP_SD, X.shape[1])
        t = float(t_stats(X, r, w[:, None])[0])
        k += t > T_PASS
        if t > best_t:
            best_w, best_t = w, t
    return k


def run_seed(seed: int) -> dict:
    rng = np.random.default_rng(seed)
    out = {}
    for u in USES:
        flags = {"T-FRESH": 0, "P-WORN": 0}
        mean_k = {"T-FRESH": 0.0, "P-WORN": 0.0}
        for _ in range(DRAWS):
            for arm, adaptive in (("T-FRESH", False), ("P-WORN", True)):
                r = rng.standard_normal(H_BARS)
                X = rng.standard_normal((H_BARS, K_FEATURES))
                k = uses_on(X, r, rng, u, adaptive)
                flags[arm] += reading(k, u, X, r, rng)
                mean_k[arm] += k / DRAWS
        out[str(u)] = {"flag_share": {a: flags[a] / DRAWS for a in flags},
                       "mean_passes": {a: round(v, 2) for a, v in mean_k.items()}}
    rule1 = all(v["flag_share"]["T-FRESH"] <= FRESH_MAX_FLAG for v in out.values())
    rule2 = all(out[str(u)]["flag_share"]["P-WORN"] >= WORN_MIN_FLAG for u in (64, 200))
    return {"seed": seed, "uses": out, "twin_T-FRESH_green": rule1, "plant_P-WORN_red": rule2,
            "rule1": rule1, "rule2": rule2}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    a = ap.parse_args()
    if a.seed in FIXED_SEEDS or a.seed == RUN1_FRESH:
        print(json.dumps({"refused": f"fresh seed {a.seed} equals a fixed or run-1 seed"}))
        sys.exit(2)
    runs = [run_seed(s) for s in (*FIXED_SEEDS, a.seed)]
    adopt = all(r["rule1"] and r["rule2"] for r in runs)
    print(json.dumps({"gate": "mc_cl1065_period_null", "prereg": "2ec8c6d7", "R24": R24, "runs": runs,
                      "verdict": "ADOPT R-b2" if adopt else "NOT ADOPTED"}, indent=1))


if __name__ == "__main__":
    main()
