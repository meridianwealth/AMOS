"""Gate for R-CL616-9 (F149 / CL-616, session A13): under C1 how often do interim block disclosures reach the
sitting before RP-BLIND-3's look, and under C4' how long does a held referral wait?

Pre-registered in research/R-CL616-9-unqualified-referral-four-steps.md section 4 (commit 854f69bc), BEFORE this
gate existed. Reads NO recorded event: arrivals are simulated.

    py -3.14 scripts/mc_cl616_9_referral_hold.py --seed <fresh int>

Runs seeds 6169 and 20261221 plus the fresh one (refused if equal to either). Deterministic per seed. Prints one
JSON document.
"""
from __future__ import annotations

import argparse
import json

import numpy as np

R24 = {"plants": ["P-DISCLOSE"], "twin": "T-HOLD",
       "red": ["P-DISCLOSE: under C1, P(at least one interim disclosure before the look) >= 0.90 in every cell, "
               "on every seed"],
       "green": ["T-HOLD: under C4', the 95th percentile of a held referral's wait <= 14 days in every cell, on "
                 "every seed",
                 "VOID unless the mean time to the look at r_read 2.4, R 12 is within 1 day of 5 days"],
       "same_path": "both arms read the same simulated look time and referral arrivals per draw",
       "seeds": {"fixed": [6169, 20261221], "fresh": "passed as --seed (pre-registered in the note's section 4.4)"}}

R_READ = (1.5, 2.4, 3.5)
R_LEFT = (12, 22)
R_REF = (1.0, 1.7, 2.5)
D = 20000


def run_seed(seed):
    rng = np.random.default_rng(seed)
    cells = []
    for rr in R_READ:
        for left in R_LEFT:
            look = rng.gamma(shape=left, scale=1.0 / rr, size=D)       # time until the block holds 100
            for rf in R_REF:
                n_ref = rng.poisson(rf * look)
                p_disclose = float((n_ref >= 1).mean())
                waits = []
                for t, k in zip(look, n_ref):
                    if k:
                        waits.append(t - rng.uniform(0.0, t, size=k))
                w = np.concatenate(waits) if waits else np.zeros(1)
                cells.append({"r_read": rr, "left": left, "r_ref": rf, "mean_look_days": round(float(look.mean()), 3),
                              "p_disclose_C1": round(p_disclose, 4),
                              "mean_disclosures_C1": round(float(n_ref.mean()), 3),
                              "wait_p95_C4": round(float(np.percentile(w, 95)), 3)})
    base = next(c for c in cells if c["r_read"] == 2.4 and c["left"] == 12)
    void = abs(base["mean_look_days"] - 5.0) > 1.0
    disclose = all(c["p_disclose_C1"] >= 0.90 for c in cells)
    hold_ok = all(c["wait_p95_C4"] <= 14.0 for c in cells)
    return {"seed": seed, "void": void, "disclose_shown": disclose, "hold_ok": hold_ok,
            "hold_fail_cells": [c for c in cells if c["wait_p95_C4"] > 14.0], "cells": cells}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    a = ap.parse_args()
    fixed = R24["seeds"]["fixed"]
    if a.seed in fixed:
        raise SystemExit(f"--seed must be fresh: {a.seed} is one of {fixed}")
    runs = [run_seed(s) for s in fixed + [a.seed]]
    void = any(r["void"] for r in runs)
    adopt = not void and all(r["disclose_shown"] and r["hold_ok"] for r in runs)
    print(json.dumps({"gate": "mc_cl616_9_referral_hold", "R24": R24, "D": D,
                      "decision": "VOID" if void else ("C4 ADOPTED" if adopt else "C4 NOT ADOPTED"),
                      "runs": runs}, indent=1))


if __name__ == "__main__":
    main()
