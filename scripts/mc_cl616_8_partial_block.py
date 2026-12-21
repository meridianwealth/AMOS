"""Gate for R-CL616-8 (F149 / CL-616, session A13): how often does scoring RP-COORD-1's block on its recorded
half (days 1-7; days 8-14 carry no human turns) PASS a coordinator whose full 14-day S3 count FAILS the ruled
bar (at most 8 genuine chases)?

Pre-registered in research/R-CL616-8-coord-block-lost-evidence-four-steps.md section 4 (commit c03dd21e), BEFORE
this gate existed. Reads NO recorded event: S3 is simulated.

    py -3.14 scripts/mc_cl616_8_partial_block.py --seed <fresh int>

Runs seeds 6168 and 20261221 plus the fresh one (refused if equal to either). Deterministic per seed. Prints one
JSON document.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.governance.coord_speed import S3_PASS_MAX  # noqa: E402

R24 = {"plants": ["P-FLIP"], "twin": "T-QUIET",
       "red": ["P-FLIP: among truly failing blocks, scoring the recorded half passes at least 0.30 of them at some "
               "m in {10, 12, 16}, on every seed"],
       "green": ["T-QUIET: VOID unless the full block passes a coordinator at m 4 in at least 0.95 of blocks, on "
                 "every seed"],
       "same_path": "both arms count the same simulated chases and apply the same S3_PASS_MAX",
       "seeds": {"fixed": [6168, 20261221], "fresh": "passed as --seed (pre-registered in the note's section 4.4)"}}

MS = (4, 6, 8, 10, 12, 16, 20)
D = 50000


def run_seed(seed):
    rng = np.random.default_rng(seed)
    out = []
    for m in MS:
        first = rng.poisson(m / 2.0, size=D)       # days 1-7 (recorded)
        second = rng.poisson(m / 2.0, size=D)      # days 8-14 (lost)
        full_pass = (first + second) <= S3_PASS_MAX
        half_pass = first <= S3_PASS_MAX
        failing = ~full_pass
        flip = float(half_pass[failing].mean()) if failing.any() else None
        out.append({"m": m, "full_pass": float(full_pass.mean()), "half_pass": float(half_pass.mean()),
                    "pass_given_truly_failing": flip})
    get = {c["m"]: c for c in out}
    void = get[4]["full_pass"] < 0.95
    flip_shown = any((get[m]["pass_given_truly_failing"] or 0) >= 0.30 for m in (10, 12, 16))
    return {"seed": seed, "void": void, "flip_shown": flip_shown, "cells": out}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    a = ap.parse_args()
    fixed = R24["seeds"]["fixed"]
    if a.seed in fixed:
        raise SystemExit(f"--seed must be fresh: {a.seed} is one of {fixed}")
    runs = [run_seed(s) for s in fixed + [a.seed]]
    void = any(r["void"] for r in runs)
    adopt = not void and all(r["flip_shown"] for r in runs)
    print(json.dumps({"gate": "mc_cl616_8_partial_block", "R24": R24, "D": D, "S3_PASS_MAX": S3_PASS_MAX,
                      "decision": "VOID" if void else ("B3 ADOPTED" if adopt else "B3 NOT SHOWN"),
                      "runs": runs}, indent=1))


if __name__ == "__main__":
    main()
