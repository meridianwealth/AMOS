"""MC gate wrapper — F62 / CL-1269, R-CL96-1, pre-registration 4 (research/R-CL96-1-revisit-boundary-four-steps.md
section 10, commit a11f3155), committed alone after it. Session A7, 2026-12-10.

    py -3.14 scripts/mc_r_cl96_1_rep_wrapper.py --run-on 2026-12-10

Runs the gate under test, `scripts/mc_r_cl96_1_revisit_boundary.py` (pinned at blob 3b163285), on section
9's seeds 9611, 9612 and 9613 and its plants on 9611. Writes each record under OUT and prints one summary
line. Exit 0 only when every seed reads GREEN and every plant reads RED; otherwise 1. The gate's own
criteria decide each verdict: this file adds none.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location(
    "mc_r_cl96_1_revisit_boundary", os.path.join(REPO, "scripts", "mc_r_cl96_1_revisit_boundary.py"))
G = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(G)

R24 = {
    "red": ["a seed whose gate run fails C1, C2 or C3 (section 9: seed 9612, C2) -> exit 1"],
    "green": ["every seed GREEN and every plant RED -> exit 0"],
    "same_path": "scripts/mc_r_cl96_1_revisit_boundary.py run(), unchanged",
    "seeds": {"fixed": [9611, 9612, 9613], "fresh": []},
}
SEEDS = (9611, 9612, 9613)
PLANT_SEED = 9611
OUT = os.path.join("artifacts", "mc_r_cl96_1_revisit_boundary_rep3_2026-12-10")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    a = ap.parse_args(argv)
    out = os.path.join(REPO, OUT)
    os.makedirs(out, exist_ok=True)
    verdicts = {}
    runs = [(f"gate_seed{s}", s, None) for s in SEEDS] + \
           [(f"plant_{p}", PLANT_SEED, p) for p in ("P1", "P2", "P3")]
    for name, seed, plant in runs:
        rec = G.run(seed, plant)
        rec["run_on"] = a.run_on
        G.write_record(json.dumps(rec, sort_keys=True, indent=1, default=float) + "\n",
                       os.path.join(out, name + ".json"))
        verdicts[name] = rec["verdict"]
    ok = all(verdicts[f"gate_seed{s}"] == "GREEN" for s in SEEDS) and \
        all(verdicts[f"plant_{p}"] == "RED" for p in ("P1", "P2", "P3"))
    print(json.dumps({"verdicts": verdicts, "all_green_plants_red": ok}, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
