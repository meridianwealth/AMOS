"""MC GATE for R-CL799-1 (F13 / CL-799; session A10, 2026-12-03): does B_w = (sum u)^2 / u'Ru, estimated
from a finite sample, recover a weighted book's TRUE breadth in the sense `detectability.years_to_evidence`
consumes, and does the representative rank (the reading in force, addendum 1327)?

Governed by the pre-registration in `research/R-CL799-1-measured-breadth-four-steps.md` section 4
(commit d1180f36), which fixes the worlds, measures, plants, seeds and decision rule. Nothing here is
chosen after that commit.

    py -3.14 scripts/mc_cl799_breadth_form.py --seed N [--live ROOT] > research/R-CL799-1-gate/run_<sha>.json

Reads the live held book read-only (the replay leg, reported and not a criterion); writes stdout only.
Deterministic for a given seed; no clock (S8).
"""
from __future__ import annotations

import argparse
import json
import math
import statistics as st
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import breadth_admission as ba  # noqa: E402

#: R1 — BASIS: pre-registered at d1180f36 (note section 4.2): T = the held book's common window
#: (step 1's log), D chosen a priori for run time.
T_BARS = 2886
DRAWS = 100
FIXED_SEEDS = (799, 20261203)
TOL_GREEN = math.log(1.10)
TOL_RED = math.log(1.5)
BEAT_SHARE = 0.95

R24 = {"plants": ["P-REPRANK-W2"], "twin": "T-BW-W2",
       "red": ["P-REPRANK-W2: the representative rank in W2 (n 24, one factor, rho 0.15) must read median |log err| above log 1.5, else the run is VOID"],
       "green": ["T-BW-W2: B_w in W2 must read median |log err| at most log 1.10",
                 "decision: B_w median |log err| at most log 1.10 in every world, and below the representative rank's in at least 95% of draws where n >= 12, on every seed"],
       "same_path": "plant and twin are the same draws of the same world W2, through the same estimate() call",
       "seeds": {"fixed": [799, 20261203], "fresh": "passed as --seed, distinct from both (pre-registered at d1180f36)"}}

WORLDS = {
    "W1": {"n": 24, "kind": "factor", "rho": 0.05},
    "W2": {"n": 24, "kind": "factor", "rho": 0.15},
    "W3": {"n": 24, "kind": "factor", "rho": 0.30},
    "W4": {"n": 12, "kind": "factor", "rho": 0.15},
    "W5": {"n": 5, "kind": "factor", "rho": 0.15},
    "W6": {"n": 24, "kind": "cluster", "within": 0.6, "between": 0.1, "block": 4},
}


def true_corr(w):
    n = w["n"]
    if w["kind"] == "factor":
        R = np.full((n, n), w["rho"])
    else:
        R = np.full((n, n), w["between"])
        for b in range(0, n, w["block"]):
            R[b:b + w["block"], b:b + w["block"]] = w["within"]
    np.fill_diagonal(R, 1.0)
    return R


def draw(w, rng):
    n = w["n"]
    sharpe = rng.uniform(0.3, 1.2, n)
    sigma = rng.uniform(0.005, 0.02, n)
    weight = rng.lognormal(0.0, 0.8, n)
    L = np.linalg.cholesky(true_corr(w))
    z = rng.standard_normal((T_BARS, n)) @ L.T
    X = z * sigma + sharpe / math.sqrt(252) * sigma
    return X, sigma, weight


def b_w(u, R):
    return float(u.sum() ** 2 / (u @ R @ u))


def estimate(X, weight):
    """(B_w, n^2/1'R1, representative rank) from the sample, the same call for plant and twin."""
    R = np.corrcoef(X, rowvar=False)
    u = weight * X.std(axis=0)
    n = X.shape[1]
    streams = {f"s{i:02d}": X[:, i].tolist() for i in range(n)}
    return b_w(u, R), float(n * n / R.sum()), float(ba.representative_rank(streams))


def run_seed(seed):
    rng = np.random.default_rng(seed)
    out = {}
    for name, w in WORLDS.items():
        R_true = true_corr(w)
        errs = {"B_w": [], "count18": [], "rep_rank": []}
        beats = 0
        for _ in range(DRAWS):
            X, sigma, weight = draw(w, rng)
            truth = b_w(weight * sigma, R_true)
            est = estimate(X, weight)
            e = [abs(math.log(v / truth)) for v in est]
            for k, v in zip(errs, e):
                errs[k].append(v)
            beats += e[0] < e[2]
        out[name] = {"n": w["n"], "median_abs_log_err": {k: round(st.median(v), 4) for k, v in errs.items()},
                     "p90_abs_log_err": {k: round(sorted(v)[int(0.9 * len(v)) - 1], 4) for k, v in errs.items()},
                     "B_w_beats_rep_rank_share": beats / DRAWS}
    w2 = out["W2"]["median_abs_log_err"]
    plant_red = w2["rep_rank"] > TOL_RED
    twin_green = w2["B_w"] <= TOL_GREEN
    rule1 = all(v["median_abs_log_err"]["B_w"] <= TOL_GREEN for v in out.values())
    rule2 = all(v["B_w_beats_rep_rank_share"] >= BEAT_SHARE for v in out.values() if v["n"] >= 12)
    return {"seed": seed, "worlds": out, "plant_P-REPRANK-W2_red": plant_red, "twin_T-BW-W2_green": twin_green,
            "rule1": rule1, "rule2": rule2, "void": not plant_red}


def replay(live):
    from adaptive_apex.research.held_book import load_held_book
    book, rep = load_held_book(str(live))
    series = {sid: r for sid, r, wt in book}
    weight = {sid: wt for sid, r, wt in book}
    ids = sorted(series)
    common = sorted(set.intersection(*[set(series[s]) for s in ids]))
    X = np.array([[series[s][d] for s in ids] for d in common])
    est = estimate(X, np.array([weight[s] for s in ids]))
    return {"members": len(ids), "common_dates": len(common), "B_w": round(est[0], 3),
            "count18": round(est[1], 3), "rep_rank": round(est[2], 3), "step3_B_w": 4.043}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--live", default=r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    a = ap.parse_args()
    if a.seed in FIXED_SEEDS:
        print(json.dumps({"refused": f"fresh seed {a.seed} equals a fixed seed {FIXED_SEEDS}"}))
        sys.exit(2)
    runs = [run_seed(s) for s in (*FIXED_SEEDS, a.seed)]
    adopt = all(r["rule1"] and r["rule2"] and not r["void"] for r in runs)
    print(json.dumps({"gate": "mc_cl799_breadth_form", "prereg": "d1180f36", "R24": R24, "runs": runs,
                      "verdict": "ADOPT R-b" if adopt else "NOT ADOPTED",
                      "replay": replay(a.live)}, indent=1))


if __name__ == "__main__":
    main()
