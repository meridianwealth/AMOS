"""R-CL1436-1 gate (F341 / CL-1436): does crowding v2, wired as recommended (O-C: the
cell's comomentum ranked against its own prior phase-boundary values backfilled from the
series), tell a crowded-onset patch from a null one, without reading past-return selection
on an unmodelled trending factor as crowding?

R24 = {
    "red": [
        "plant A0: today's index, crowding None (term 1.0); D1 must fail",
        "plant P: OC without the benchmark subtraction; D2 must fail",
    ],
    "green": ["no plant: arm OC (the shipped crowding v2 functions, quintile against 15 "
              "prior boundary values) holds D1 and D2 on the seed; OF, K and the null "
              "share below 0.5 are reported, not bars"],
    "same_path": "the shipped crowding.rolling_residuals, comomentum, "
                 "mean_pairwise_correlation, quintile_score and crowding_index_term over the "
                 "same drawn patches for every arm (common random numbers)",
    "seeds": {"fixed": [1436, 91436], "fresh": "--seed"},
}

Pre-registered in research/R-CL1436-1-crowding-measure.md, section "4. Step 4a"
(commit 6a2c9f29). Worlds, arms and criteria are that section's; nothing here is tuned.

Usage: py -3.14 scripts/mc_r_cl1436_1_crowding_wiring.py --seed 1436 --prereg SHA [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import prereg_feasibility as PF  # noqa: E402
from adaptive_apex.prospecting import crowding as CR  # noqa: E402

R24 = {
    "red": [
        "plant A0: today's index, crowding None (term 1.0); D1 must fail",
        "plant P: OC without the benchmark subtraction; D2 must fail",
    ],
    "green": ["no plant: arm OC (the shipped crowding v2 functions, quintile against 15 "
              "prior boundary values) holds D1 and D2 on the seed; OF, K and the null "
              "share below 0.5 are reported, not bars"],
    "same_path": "the shipped crowding.rolling_residuals, comomentum, "
                 "mean_pairwise_correlation, quintile_score and crowding_index_term over the "
                 "same drawn patches for every arm (common random numbers)",
    "seeds": {"fixed": [1436, 91436], "fresh": "--seed"},
}

UNIVERSES = 50
PER_KIND = 4
KINDS = ("N", "S", "C", "K")
N_INST, N_SEL, T = 25, 10, 320
SIG_M, SIG_S, SIG_E = 0.02, 0.015, 0.02          # the harness's SIG_MARKET/SECTOR/IDIO
SIG_C = 0.6 * SIG_E                             # the harness's SIG_CROWD
SIG_H, DRIFT_H = 0.015, 0.005                   # world S's unmodelled trending factor
STEP, N_PRIOR, ONSET = 13, 15, 52
PLACEBO_DRAWS = 200
D1_FLOOR, D2_BAND = 0.75, (0.35, 0.65)


def draw_patch(rng, kind, market):
    """One patch: T x 25 returns and the selected column indices."""
    s = rng.normal(0, SIG_S, T)
    bm = rng.uniform(0.5, 1.5, N_INST)
    bs = rng.uniform(0.5, 1.5, N_INST)
    R = np.outer(market, bm) + np.outer(s, bs) + rng.normal(0, SIG_E, (T, N_INST))
    sel = np.arange(N_SEL)
    if kind == "S":
        h = rng.normal(0, SIG_H, T)
        h[T - ONSET:] += DRIFT_H
        R = R + np.outer(h, rng.uniform(0.0, 1.5, N_INST))
        sel = np.sort(np.argsort(-R[T - ONSET:].sum(axis=0))[:N_SEL])
    elif kind in ("C", "K"):
        start = T - ONSET if kind == "C" else 0
        c = rng.normal(0, SIG_C, T)
        R[start:, :N_SEL] += c[start:, None]
    return R, sel


def boundary_values(res, sel, bench, *, benchmark=True):
    """The cell's value at week T (current) and at the 15 prior boundaries T - 13k.
    `res` row j is week j + BETA_WINDOW (strictly trailing betas)."""
    out = []
    for k in range(N_PRIOR + 1):
        end = T - STEP * k - CR.BETA_WINDOW          # exclusive row index into res
        win = res[end - CR.COMOMENTUM_WINDOW:end]
        if benchmark:
            v, _ = CR.comomentum(win[:, sel], win[:, bench])
        else:
            v = CR.mean_pairwise_correlation(win[:, sel])
        out.append(v)
    return out[0], out[1:]


def arm_terms(rng, R, sel, market):
    bench = np.setdiff1d(np.arange(N_INST), sel)
    seg = R.mean(axis=1, keepdims=True)
    res = CR.rolling_residuals(R, np.hstack([market[:, None], seg]))
    terms = {"A0": CR.crowding_index_term(None)[0]}
    cur, hist = boundary_values(res, sel, bench)
    terms["OC"] = CR.crowding_index_term(CR.quintile_score(cur, hist)[0])[0]
    cur, hist = boundary_values(res, sel, bench, benchmark=False)
    terms["P"] = CR.crowding_index_term(CR.quintile_score(cur, hist)[0])[0]
    win = res[-CR.COMOMENTUM_WINDOW:]
    obs = CR.mean_pairwise_correlation(win[:, sel])
    draws = [CR.mean_pairwise_correlation(
        win[:, rng.choice(N_INST, N_SEL, replace=False)]) for _ in range(PLACEBO_DRAWS)]
    terms["OF"] = CR.crowding_index_term(sum(d < obs for d in draws) / PLACEBO_DRAWS)[0]
    return terms


def auc_lower(a, b):
    """P(a term < b term), ties counted half."""
    a, b = np.asarray(a), np.asarray(b)
    less = (a[:, None] < b[None, :]).sum()
    ties = (a[:, None] == b[None, :]).sum()
    return float((less + 0.5 * ties) / (len(a) * len(b)))


def run(seed):
    rng = np.random.default_rng(seed)
    terms = {k: {a: [] for a in ("A0", "OC", "P", "OF")} for k in KINDS}
    for _u in range(UNIVERSES):
        market = rng.normal(0, SIG_M, T)
        for kind in KINDS:
            for _p in range(PER_KIND):
                R, sel = draw_patch(rng, kind, market)
                for a, v in arm_terms(rng, R, sel, market).items():
                    terms[kind][a].append(v)
    arms = {}
    for a in ("A0", "OC", "P", "OF"):
        d1 = auc_lower(terms["C"][a], terms["N"][a])
        d2 = auc_lower(terms["S"][a], terms["N"][a])
        arms[a] = {"D1_auc": round(d1, 4), "D2_auc": round(d2, 4),
                   "D1": d1 >= D1_FLOOR, "D2": D2_BAND[0] <= d2 <= D2_BAND[1],
                   "K_vs_N_auc": round(auc_lower(terms["K"][a], terms["N"][a]), 4),
                   "mean_term": {k: round(float(np.mean(terms[k][a])), 4) for k in KINDS},
                   "null_share_below_half": round(float(np.mean(
                       np.asarray(terms["N"][a]) < 0.5)), 4)}
    return arms


def feasibility():
    n = UNIVERSES * PER_KIND
    return PF.require_inputs({"D1": PF.times_entry(n, 30), "D2": PF.times_entry(n, 30)})


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--prereg", required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    feas = feasibility()
    arms = run(a.seed)
    green = (arms["OC"]["D1"] and arms["OC"]["D2"] and not arms["A0"]["D1"]
             and not arms["P"]["D2"])
    rec = {"R24": R24, "seed": a.seed, "prereg": a.prereg, "universes": UNIVERSES,
           "patches_per_kind": UNIVERSES * PER_KIND, "feasibility": feas, "arms": arms,
           "verdict": "GREEN" if green else "RED"}
    text = json.dumps(rec, indent=2, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        print("record:", write_record(text + "\n", a.out))
    print(json.dumps({k: rec[k] for k in ("seed", "verdict", "arms")}, indent=1))
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
