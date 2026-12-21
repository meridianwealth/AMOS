"""R-CL859-1 step 1: the cost and the interval width of n = 15 against n = 31 pairs, on this host.

Session A10, F158 / CL-859, 2026-12-21. Times the built `scripts/mc_cl655_vrp_path_key._paired_overhead` for the
cheap design (shipped against itself, true overhead 0) and for D2, at the shipped 15 pairs and at I+'s 31, and
records each interval (the built `median_interval`) and the wall time. Writes one record through
`gate_report.write_record`.

    py -3.14 research/cl859_1/measure_step1.py --reps 5 --on 2026-12-21
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

import mc_cl655_vrp_path_key as G  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--on", required=True)
    a = ap.parse_args()
    out = {"cpus": os.cpu_count(), "reps": a.reps, "rows": []}
    for design, other in (("cheap", None), ("D2", G.d2_content)):
        for n in (15, 31):
            for r in range(a.reps):
                t0 = time.perf_counter()
                ratios = G._paired_overhead(655 + r, repeats=n, other=other)
                wall = time.perf_counter() - t0
                lo, hi = G.median_interval(ratios)
                out["rows"].append({"design": design, "n": n, "seed": 655 + r, "wall_s": round(wall, 2),
                                    "lo": round(lo, 3), "hi": round(hi, 3), "width": round(hi - lo, 3),
                                    "picks_D2": hi < 0.10})
    dest = os.path.join(REPO, "artifacts", "cl859_1_timing_rule", f"step1_{a.on}.json")
    dest = str(gate_report.write_record(json.dumps(out, indent=1) + "\n", dest))
    for row in out["rows"]:
        print(row)
    print("record:", dest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
