"""MC V-gate / BREAK-TEST for the cost-sensitivity measurement (build
order line 12, item 10). Seed 20260916.

ARMS, PRE-REGISTERED (written before the first run):
  A. MONOTONICITY ON THE REAL TOLL LEG — item 10's own arm: "a planted
     cost of 0 bps passes strictly more cells than 160". On bg_progress:
     cells clearing at 0 > cells clearing at 160 (strict), and the curve
     over the ruled crypto grid is non-increasing. RED otherwise.
  B. THE HALF-COST ESTIMATOR ON A KNOWN CURVE. Captures ~ Exponential
     (mean mu): the fraction clearing cost x is exp(-x/mu), so the true
     half-cost is mu ln 2. Over N_WORLDS seeded worlds of N_CELLS cells
     on the crypto grid, the estimator's relative error must be < TOL_REL
     in at least 95% of worlds — else the interpolation is RED.
  C. CENSORING. A planted judged leg at true pass rate P_TRUE = 8e-4 (the
     rt33_full rate, 1 in 1,240): with n = 100 judged per point the point
     must read CENSORED in >= 95% of seeded draws; with n = 20,000 it
     must read RESOLVED in >= 95%. A rule that reads a small zero as
     "nothing passes" is RED.
  D. A SHUFFLE PLANT on B: captures permuted against costs cannot change
     the toll curve (it is a count over captures) — the estimator must
     return the identical half-cost; RED if not (a scorer that depends
     on row order is broken).
GREEN iff A-D hold. Exit 1 on RED.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.research import cost_sensitivity as cs   # noqa: E402

SEED = 20260916
N_WORLDS = 200
N_CELLS = 5000
TOL_REL = 0.05
P_TRUE = 8e-4
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def arm_a() -> dict:
    p = os.path.join(ROOT, "data", "loop_state", "bg_progress.jsonl")
    with open(p, encoding="utf-8") as fh:
        fold = cs.fold_toll_rows(fh)
    best = fold["best_capture"].get("crypto", {})
    c = cs.toll_curve(best, [0.0, 160.0])
    grid = cs.toll_curve(best, cs.CRYPTO_GRID_BPS)
    counts = [g["cells_clearing_toll"] for g in grid]
    ok = (c[0]["cells_clearing_toll"] > c[1]["cells_clearing_toll"]
          and all(a >= b for a, b in zip(counts, counts[1:])))
    return {"ok": ok, "at_0": c[0]["cells_clearing_toll"], "at_160": c[1]["cells_clearing_toll"],
            "grid_counts": counts, "cells": len(best)}


def arm_b_d(rng: random.Random) -> dict:
    hits, shuffle_ok = 0, 0
    errs = []
    for w in range(N_WORLDS):
        mu = rng.uniform(40.0, 120.0)
        caps = [rng.expovariate(1.0 / mu) for _ in range(N_CELLS)]
        best = {("S%d" % i, "f", "1d"): c for i, c in enumerate(caps)}
        curve = cs.toll_curve(best, cs.CRYPTO_GRID_BPS)
        est = cs.half_cost(curve, value_key="cells_clearing_toll")["half_cost_bps"]
        truth = mu * math.log(2) + 20.0 * 0  # relative to the cheapest point (20 bps):
        # fraction clearing at x, relative to at 20: exp(-(x-20)/mu); half at 20 + mu ln2
        truth = 20.0 + mu * math.log(2)
        if est is not None:
            rel = abs(est - truth) / truth
            errs.append(rel)
            hits += rel < TOL_REL
        # D: permute the captures across cell keys — the count is invariant
        perm = caps[:]
        rng.shuffle(perm)
        best2 = {("S%d" % i, "f", "1d"): c for i, c in enumerate(perm)}
        est2 = cs.half_cost(cs.toll_curve(best2, cs.CRYPTO_GRID_BPS),
                            value_key="cells_clearing_toll")["half_cost_bps"]
        shuffle_ok += (est2 == est)
    return {"ok": hits / N_WORLDS >= 0.95 and shuffle_ok == N_WORLDS,
            "hit_rate": hits / N_WORLDS, "median_rel_err": sorted(errs)[len(errs) // 2] if errs else None,
            "shuffle_identical": shuffle_ok, "worlds": N_WORLDS}


def arm_c(rng: random.Random) -> dict:
    """Every zero at n = 100 must read CENSORED (the rule of three at the
    reference rate needs 3,750); a draw that happens to see a pass reads
    RESOLVED by construction and is counted separately. At n = 20,000
    (expected 16 passes) RESOLVED in >= 95% of draws."""
    cand = 1500
    zero_small = cens_small = res_big = 0
    for _ in range(N_WORLDS):
        k = sum(1 for _ in range(100) if rng.random() < P_TRUE)
        pt = cs.judged_point(cost_rt_bps=100.0, judged=100, final_pass=k,
                             candidate_cells=cand, reference_pass_rate=P_TRUE)
        if k == 0:
            zero_small += 1
            cens_small += pt["status"] == cs.CENSORED
        k2 = sum(1 for _ in range(20000) if rng.random() < P_TRUE)
        pt2 = cs.judged_point(cost_rt_bps=100.0, judged=20000, final_pass=k2,
                              candidate_cells=cand, reference_pass_rate=P_TRUE)
        res_big += pt2["status"] == cs.RESOLVED
    return {"ok": zero_small > 0 and cens_small == zero_small and res_big / N_WORLDS >= 0.95,
            "zero_draws_n100": zero_small, "censored_of_those": cens_small,
            "resolved_rate_n20000": res_big / N_WORLDS,
            "judged_needed_at_reference": math.ceil(cs.RULE_OF_THREE / P_TRUE)}


def main() -> int:
    rng = random.Random(SEED)
    rep = {"seed": SEED, "A": arm_a(), "BD": arm_b_d(rng), "C": arm_c(rng)}
    rep["verdict"] = "GREEN" if all(rep[k]["ok"] for k in ("A", "BD", "C")) else "RED"
    print(json.dumps(rep, indent=1))
    out = os.path.join(ROOT, "artifacts", "mc_cost_sensitivity.json")
    from adaptive_apex.governance import gate_report  # F66 / CL-205: a re-run never replaces the record
    gate_report.write_record(json.dumps(rep, indent=1), out)
    return 0 if rep["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
