"""Wrapper gate for F62 / CL-1269 pre-registration 3: runs the gate under test
(`scripts/mc_cl1269_holdout_design.py`, pinned at blob 1446099541bce5f4b83f3d0e14a25d9e4cd43a8f) on
EXACTLY section 6's seeds and plants, and writes ONE record per seed whose `feasibility` block (the gate
under test's own `prereg_feasibility.require_inputs` result, read before any cell was scored) is at the
TOP LEVEL, where the readiness reader's F2 (R-CL951-1 o4e) reads it. It adds nothing to the scoring.

R24 = "research/R-CL1269-split-reliability-and-holdout-design.md section 7"

Usage: py -3.14 scripts/mc_cl1269_rep_wrapper.py --root <live repo> --outdir artifacts/mc_cl1269_holdout_design_rep_2026-12-11
Exit 0 when the seeds read GREEN and every plant reads RED, 1 otherwise. No clock.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_cl1269_holdout_design as G  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

SEEDS = (1269, 20261211, 739961)
PLANT_SEED = 1269
RUN_ON = "2026-12-11"
R24 = "research/R-CL1269-split-reliability-and-holdout-design.md section 7"


def _record(world, seed, plant):
    rec = G.run_seed(world, seed, plant=plant) if plant in (None, "P1", "P2") else None
    q = G.cq1(world, plant=plant)
    green = q["pass"] and (rec is None or all(v["C0"] for v in rec["by_bar_size"].values()))
    feas = rec["feasibility"] if rec is not None else G.pf.require_inputs(
        {f"{s}_cells_{iv}": G.pf.times_entry(len(world[iv]) * G.REPS) for iv in world for s in ("null", "edge")})
    return {"feasibility": feas, "seed": seed, "plant": plant, "run_on": RUN_ON, "R24": R24,
            "gate_under_test": "scripts/mc_cl1269_holdout_design.py@1446099541bce5f4b83f3d0e14a25d9e4cd43a8f",
            "gate": rec, "CQ1": q, "verdict": "GREEN" if green else "RED"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--outdir", required=True)
    a = ap.parse_args(argv)
    world = G.load_world(a.root)
    ok = True
    recs = []
    for s in SEEDS:
        r = _record(world, s, None)
        recs.append(r)
        ok = ok and r["verdict"] == "GREEN"
        write_record(json.dumps(r, indent=1, default=float) + chr(10), f"{a.outdir}/gate_seed{s}.json")
    dec = G.decide([r["gate"] for r in recs])
    write_record(json.dumps({"feasibility": recs[0]["feasibility"], "R24": R24, "seeds": list(SEEDS),
                             "decision": dec}, indent=1, default=float) + chr(10), f"{a.outdir}/decision.json")
    for p in ("P1", "P2", "P3"):
        r = _record(world, PLANT_SEED, p)
        ok = ok and r["verdict"] == "RED"
        write_record(json.dumps(r, indent=1, default=float) + chr(10), f"{a.outdir}/plant_{p}.json")
    print(json.dumps({"seeds": {r["seed"]: r["verdict"] for r in recs}, "decision": dec, "ok": ok}))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
