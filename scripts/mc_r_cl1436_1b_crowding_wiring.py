"""R-CL1436-1 gate, round 2 (F341 / CL-1436): round 1's gate (scripts/mc_r_cl1436_1_crowding_wiring.py,
blob 6901c186eea1de99e57b10275199f7ec56e90779, imported unchanged) plus world kind F2, a
common unmodelled factor switched on over the last 52 weeks on every instrument, which only
the benchmark subtraction nets. D2 is scored on F2 against N.

R24 = {
    "red": [
        "plant A0: today's index, crowding None (term 1.0); D1 must fail",
        "plant P: OC without the benchmark subtraction; D2 (F2 vs N) must fail",
    ],
    "green": ["no plant: arm OC holds D1 and D2 (F2 vs N) on the seed; round 1's S vs N, "
              "OF and K are reported, not bars"],
    "same_path": "round 1's arm_terms over the shipped crowding v2 functions, the same drawn "
                 "patches for every arm (common random numbers)",
    "seeds": {"fixed": [21436, 121436], "fresh": "--seed"},
}

Pre-registered in research/R-CL1436-1-crowding-measure.md, section "6. Step 4c" (commit d9a2bea0).

Usage: py -3.14 scripts/mc_r_cl1436_1b_crowding_wiring.py --seed 21436 --prereg SHA [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_r_cl1436_1_crowding_wiring as G1  # noqa: E402
from adaptive_apex.governance import prereg_feasibility as PF  # noqa: E402

R24 = {
    "red": [
        "plant A0: today's index, crowding None (term 1.0); D1 must fail",
        "plant P: OC without the benchmark subtraction; D2 (F2 vs N) must fail",
    ],
    "green": ["no plant: arm OC holds D1 and D2 (F2 vs N) on the seed; round 1's S vs N, "
              "OF and K are reported, not bars"],
    "same_path": "round 1's arm_terms over the shipped crowding v2 functions, the same drawn "
                 "patches for every arm (common random numbers)",
    "seeds": {"fixed": [21436, 121436], "fresh": "--seed"},
}

KINDS = G1.KINDS + ("F2",)
ARMS = ("A0", "OC", "P", "OF")


def draw_patch(rng, kind, market):
    if kind != "F2":
        return G1.draw_patch(rng, kind, market)
    R, sel = G1.draw_patch(rng, "N", market)
    h = np.zeros(G1.T)
    h[G1.T - G1.ONSET:] = rng.normal(0, G1.SIG_H, G1.ONSET)
    return R + np.outer(h, rng.uniform(0.0, 1.5, G1.N_INST)), sel


def run(seed):
    rng = np.random.default_rng(seed)
    terms = {k: {a: [] for a in ARMS} for k in KINDS}
    for _u in range(G1.UNIVERSES):
        market = rng.normal(0, G1.SIG_M, G1.T)
        for kind in KINDS:
            for _p in range(G1.PER_KIND):
                R, sel = draw_patch(rng, kind, market)
                for a, v in G1.arm_terms(rng, R, sel, market).items():
                    terms[kind][a].append(v)
    arms = {}
    for a in ARMS:
        d1 = G1.auc_lower(terms["C"][a], terms["N"][a])
        d2 = G1.auc_lower(terms["F2"][a], terms["N"][a])
        arms[a] = {"D1_auc": round(d1, 4), "D2_auc": round(d2, 4),
                   "D1": d1 >= G1.D1_FLOOR, "D2": G1.D2_BAND[0] <= d2 <= G1.D2_BAND[1],
                   "S_vs_N_auc": round(G1.auc_lower(terms["S"][a], terms["N"][a]), 4),
                   "K_vs_N_auc": round(G1.auc_lower(terms["K"][a], terms["N"][a]), 4),
                   "mean_term": {k: round(float(np.mean(terms[k][a])), 4) for k in KINDS},
                   "null_share_below_half": round(float(np.mean(
                       np.asarray(terms["N"][a]) < 0.5)), 4)}
    return arms


def feasibility():
    n = G1.UNIVERSES * G1.PER_KIND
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
    rec = {"R24": R24, "seed": a.seed, "prereg": a.prereg, "universes": G1.UNIVERSES,
           "patches_per_kind": G1.UNIVERSES * G1.PER_KIND, "feasibility": feas,
           "arms": arms, "verdict": "GREEN" if green else "RED"}
    text = json.dumps(rec, indent=2, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        print("record:", write_record(text + "\n", a.out))
    print(json.dumps({k: rec[k] for k in ("seed", "verdict", "arms")}, indent=1))
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
