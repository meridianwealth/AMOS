"""Restated gate for R-CL1192-1 (F68 / CL-1192, session A2): the asymmetric-harm bars K1 and K2.

Pre-registered at 4bd1cec5 (research/R-CL1192-1-adv-window-and-currency.md section 8) before this file
existed. Runs the EXISTING gate scripts/mc_cl1192_adv_window.py (blob 38805941) unchanged and applies the
restated bars. Usage: py -3.14 scripts/mc_cl1192_adv_window_r2.py --seed N [--timelines 300]
Exit 0 when K1, K2 hold, every plant is RED and the twin GREEN; 1 otherwise. No clock; seeded.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mc_cl1192_adv_window as base  # noqa: E402

R24 = {"plants": base.R24["plants"], "twin": base.R24["twin"], "red": base.R24["red"],
       "green": ["K1: OVER(W20) <= min(OVER(W63), OVER(W250)) + 0.005 in every TYPICAL world",
                 "K2: OVER(W20) <= 0.5 x OVER(W63) in TYPICAL D"],
       "same_path": base.R24["same_path"],
       "seeds": {"fixed": [31192, 41192], "fresh": "passed as --seed, distinct from 1192, 20261221, "
                                                     "4471923, 7, 31192 and 41192"}}
K1_TOL = 0.005
K2_RATIO = 0.5


def judge(out: dict) -> dict:
    fails = []
    for key, r in out["table"].items():
        if not key.startswith("TYPICAL/"):
            continue
        best = min(r["W63"]["OVER"], r["W250"]["OVER"])
        if r["W20"]["OVER"] > best + K1_TOL:
            fails.append(f"K1 {key}: OVER(W20) {r['W20']['OVER']} > {best} + {K1_TOL}")
    d = out["table"]["TYPICAL/D"]
    if d["W20"]["OVER"] > K2_RATIO * d["W63"]["OVER"]:
        fails.append(f"K2: OVER(W20) {d['W20']['OVER']} > {K2_RATIO} x {d['W63']['OVER']}")
    ok = not fails and all(out["plants_red"].values()) and out["twin_green"]
    return {"seed": out["seed"], "k_failures": fails, "plants_red": out["plants_red"],
            "twin_green": out["twin_green"], "verdict": "GREEN" if ok else "RED",
            "reported": {"original_bar_failures": out["bar_failures"], "table": out["table"]}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--timelines", type=int, default=300)
    a = ap.parse_args(argv)
    res = judge(base.run(a.seed, a.timelines))
    print(json.dumps(res, indent=1))
    return 0 if res["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
