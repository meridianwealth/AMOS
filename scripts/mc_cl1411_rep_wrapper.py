"""The replication wrapper of R-CL1411-1 (F330 / CL-1411; session A14, 2026-12-11).

Runs the gate under test, `scripts/mc_cl1411_shadow_slice.py` at blob 49b7289b (3ad5efa6), with step 1's reader at
blob 83ec374c (c52a71a5), both read from git by blob id and loaded in memory, against the live tree's stores, once
per seed. One JSON record per seed whose `feasibility` block (the gate's own, `prereg_feasibility.require_inputs`,
read before any world is scored) is at the TOP LEVEL, and a summary scoring section 9's predictions. It adds
nothing to the scoring: P1-P6 are the gate's own; Q1 compares with section 5's record; Q2 reads the fresh seed.

Usage: py -3.14 scripts/mc_cl1411_rep_wrapper.py --repo LIVE_TREE [--out-dir artifacts/cl1411_shadow_slice_rep]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.governance.gate_report import write_record_set  # noqa: E402

R24 = "research/R-CL1411-1435-shadow-slice.md section 9"
GATE_BLOB = "49b7289b"
STEP1_BLOB = "83ec374c"
SEEDS = (1411, 20261211, 14351211, 17411211)
FRESH = 17411211
WORLDS = 2000
FIRST = ROOT / "artifacts" / "cl1411_shadow_slice" / "gate_run1.json"


def _blob(bid: str) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), "cat-file", "-p", bid],
                          check=True, capture_output=True).stdout


def _module(name: str, bid: str, file_path: Path):
    """A module from a git blob, held in memory (nothing written to disk)."""
    import types
    mod = types.ModuleType(name)
    mod.__file__ = str(file_path)
    sys.modules[name] = mod
    exec(compile(_blob(bid), str(file_path), "exec"), mod.__dict__)
    return mod


def run_seed(repo: str, seed: int) -> dict:
    import contextlib
    import io
    step1 = _module("cl1411_step1_pinned", STEP1_BLOB, ROOT / "research" / "measure_cl1411_shadow_slice.py")
    gate = _module("cl1411_gate_pinned", GATE_BLOB, ROOT / "scripts" / "mc_cl1411_shadow_slice.py")
    gate._step1 = lambda: step1
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = gate.main(["--repo", repo, "--seeds", str(seed), "--worlds", str(WORLDS)])
    rec = json.loads(buf.getvalue())
    rec["R24"], rec["gate_blob"], rec["step1_blob"], rec["gate_rc"] = R24, GATE_BLOB, STEP1_BLOB, rc
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out-dir", default="artifacts/cl1411_shadow_slice_rep")
    a = ap.parse_args(argv)
    first = json.loads(FIRST.read_text(encoding="utf-8"))
    files, preds = {}, {}
    for s in SEEDS:
        rec = run_seed(a.repo, s)
        files[f"seed{s}.json"] = json.dumps(rec, indent=1, default=str) + "\n"
        ps = rec["per_seed"][str(s)]
        preds[s] = {"P": rec["predictions"], "N": ps["N"], "C": {k: ps["C"][k] for k in
                    ("o2_within_35_share", "o1_never_share", "P3", "P4")}}
    q1 = {}
    for s in (1411, 20261211, 14351211):
        old = first["per_seed"][str(s)]
        q1[s] = (preds[s]["N"] == old["N"]
                 and preds[s]["C"]["o2_within_35_share"] == old["C"]["o2_within_35_share"])
    fresh = preds[FRESH]["N"]
    summary = {"R24": R24, "gate_blob": GATE_BLOB, "step1_blob": STEP1_BLOB, "seeds": list(SEEDS),
               "worlds": WORLDS, "per_seed": {str(k): v for k, v in preds.items()},
               "P_all_seeds": all(all(v["P"].values()) for v in preds.values()),
               "Q1_identical_to_section_5": q1, "Q1": all(q1.values()),
               "Q2": fresh["s1_null_promotion_rate"] <= 0.05 and fresh["s2_null_promotion_rate"] >= 0.15}
    summary["verdict"] = "GREEN" if summary["P_all_seeds"] and summary["Q1"] and summary["Q2"] else "NOT GREEN"
    files["summary.json"] = json.dumps(summary, indent=1, default=str) + "\n"
    print(json.dumps(summary, indent=1, default=str))
    print(write_record_set(files, a.out_dir))
    return 0 if summary["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
