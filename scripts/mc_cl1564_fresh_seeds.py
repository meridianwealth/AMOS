"""R-CL1564-1 step 4 gate: the v2 clauses of scripts/mc_cl1564_edit_floor.py, run
once on seeds neither version has run (F119 / CL-1564; pre-registration in
research/R-CL1564-edit-floor.md, "Pre-registration — R-CL1564-1, step 4").

Runs the gate under test, unchanged, once per seed, and checks its blob is the
one the pre-registration pinned. Writes artifacts/mc_cl1564_fresh_seeds.json
(each seed's VERDICT lines and exit code, and the decision). Exit 0 iff GREEN.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GATE = "scripts/mc_cl1564_edit_floor.py"
PINNED_BLOB = "73d2a63d889a39b5a9964d219004b078809eee1f"
SEEDS = (271828, 314159)       # chosen a priori in the pre-registration: never run before
OUT = os.path.join("artifacts", "mc_cl1564_fresh_seeds.json")

#: R-24 (Hussain, 2026-10-03; ledger addendum 549).
R24 = {
    "red": ["the gate under test's VERDICT v2 reads RED on either unseen seed"],
    "green": "VERDICT v2 GREEN (exit 0) on both unseen seeds, the gate at the pinned blob",
    "decision": "GREEN keeps the build and presents R-CL1564-1 READY; RED sends the build back, "
                "the clauses not rescored",
}


def main() -> int:
    blob = subprocess.run(["git", "-C", ROOT, "hash-object", GATE], capture_output=True,
                          text=True, check=True).stdout.strip()
    if blob != PINNED_BLOB:
        print(f"REFUSED: {GATE} is blob {blob}, the pre-registration pinned {PINNED_BLOB}")
        return 2
    runs = []
    for seed in SEEDS:
        r = subprocess.run([sys.executable, os.path.join(ROOT, GATE), "--seed", str(seed)],
                           capture_output=True, text=True, cwd=ROOT)
        verdicts = [ln for ln in r.stdout.splitlines() if ln.startswith("VERDICT")]
        runs.append({"seed": seed, "exit": r.returncode, "verdicts": verdicts,
                     "stderr_tail": r.stderr[-400:]})
        print(f"seed {seed}: exit {r.returncode}")
        for ln in verdicts:
            print("  " + ln)
    green = all(x["exit"] == 0 and any(v.startswith("VERDICT v2") and "GREEN" in v
                                       for v in x["verdicts"]) for x in runs)
    rec = {"gate": GATE, "blob": blob, "seeds": list(SEEDS), "R24": R24, "runs": runs,
           "verdict": "GREEN" if green else "RED"}
    from adaptive_apex.governance import gate_report
    gate_report.write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n", OUT)
    print(f"VERDICT: {rec['verdict']} -> {OUT}")
    return 0 if green else 1


if __name__ == "__main__":
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    sys.exit(main())
