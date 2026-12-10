"""CL-1370 / CL-04: the SECOND F2-repair replication of the regime-predictor sizing run.

    py -3.14 scripts/mc_cl1370_replication2.py --record

PRE-REGISTERED in research/R-CL04-regime-sizing-multipliers.md section 22, committed in b5197761 before
this file existed (session A1, 2026-12-10). It runs the gate under test,
`scripts/mc_cl1370_predictor_sizing.py` (pinned at blob 42d14341), UNCHANGED, with its record redirected
to this test's own folder, then compares the record with section 19's
(`artifacts/mc_cl1370_predictor_sizing/run_20261210.json`) and prints every difference.

Read-only on the live root; never reads data/tester/t1_state.jsonl (HELD). Writes only its record
under artifacts/, through the gate's own `gate_report.write_record` call.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.mc_cl1370_predictor_sizing as GATE  # noqa: E402

OUT = REPO / "artifacts" / "mc_cl1370_replication2"
FIRST = REPO / "artifacts" / "mc_cl1370_predictor_sizing" / "run_20261210.json"

R24 = {"red": GATE.R24["red"], "green": GATE.R24["green"],
       "same_path": "the gate under test, unchanged", "seeds": GATE.R24["seeds"]}


def _diff(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            out += _diff(a.get(k), b.get(k), f"{path}/{k}")
        return out
    return [] if a == b else [path]


def main(argv=None):
    GATE.OUT = OUT
    GATE.main(argv if argv is not None else sys.argv[1:])
    rec = OUT / "run_20261210.json"
    if rec.exists() and FIRST.exists():
        a = json.load(open(FIRST, encoding="utf-8"))
        b = json.load(open(rec, encoding="utf-8"))
        a.pop("R24", None), b.pop("R24", None)
        d = _diff(a, b)
        print(f"replication against section 19's record: {len(d)} differing field(s)")
        for p in d[:20]:
            print("  differs:", p)


if __name__ == "__main__":
    main()
