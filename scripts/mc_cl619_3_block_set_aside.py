"""Gate for R-CL619-3 (F149 / CL-616, session A13): how often does RP-BLIND-3's block qualify a reader of known
accuracy when its 10 runner failures are kept as failures (A2), set aside with the block filled to 100 completed
reads (A1'), or scored on the 90 completed reads (A3')?

Pre-registered in research/R-CL619-3-runner-failures-in-block-four-steps.md section 4 (commit 768ebada), BEFORE
this gate existed. Reads NO recorded grade: every read is simulated.

    py -3.14 scripts/mc_cl619_3_block_set_aside.py --seed <fresh int>

Runs seeds 6193 and 20261221 plus the fresh one (refused if equal to either). Deterministic per seed. Prints one
JSON document.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.governance.role_cases import wilson_lower  # noqa: E402

R24 = {"plants": ["P-PENALTY"], "twin": "T-BAR",
       "red": ["P-PENALTY: at some p in {0.70, 0.75, 0.80}, A2 qualifies the reader at least 0.10 less often than "
               "A1', on every seed"],
       "green": ["T-BAR: A1' qualifies a reader at p 0.60 in at most 5% of blocks, on every seed",
                 "VOID unless A1' qualifies a reader at p 0.55 in at most 5% of blocks, on every seed"],
       "same_path": "every arm is scored by the same qualifies() call, RP-BLIND-3's Wilson rule at bar 0.60",
       "seeds": {"fixed": [6193, 20261221], "fresh": "passed as --seed (pre-registered in the note's section 4.4)"}}

BAR = 0.60
PS = (0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85)
D = 20000
N_FAILED = 10


def _table(n):
    """qualifies[k] for k passes of n, RP-BLIND-3's rule."""
    return np.array([wilson_lower(k, n) >= BAR for k in range(n + 1)])


Q100, Q90 = _table(100), _table(90)


def run_seed(seed):
    rng = np.random.default_rng(seed)
    out = []
    for p in PS:
        k100 = rng.binomial(100, p, size=D)          # A1': 100 completed reads
        k90 = rng.binomial(90, p, size=D)            # the 90 completed reads A2 and A3' hold
        a1 = float(Q100[k100].mean())
        a2 = float(Q100[k90].mean())                 # 10 slots scored as failures: k of 100
        a3 = float(Q90[k90].mean())
        out.append({"p": p, "A1": a1, "A2": a2, "A3": a3, "A1_minus_A2": round(a1 - a2, 4)})
    get = {c["p"]: c for c in out}
    void = get[0.55]["A1"] > 0.05
    penalty = any(get[p]["A1_minus_A2"] >= 0.10 for p in (0.70, 0.75, 0.80))
    bar_ok = get[0.60]["A1"] <= 0.05
    return {"seed": seed, "void": void, "penalty_shown": penalty, "bar_ok": bar_ok, "cells": out}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    a = ap.parse_args()
    fixed = R24["seeds"]["fixed"]
    if a.seed in fixed:
        raise SystemExit(f"--seed must be fresh: {a.seed} is one of {fixed}")
    runs = [run_seed(s) for s in fixed + [a.seed]]
    void = any(r["void"] for r in runs)
    adopt = not void and all(r["penalty_shown"] and r["bar_ok"] for r in runs)
    print(json.dumps({"gate": "mc_cl619_3_block_set_aside", "R24": R24, "D": D,
                      "decision": "VOID" if void else ("A1 ADOPTED" if adopt else "A1 NOT SHOWN"),
                      "runs": runs}, indent=1))


if __name__ == "__main__":
    main()
