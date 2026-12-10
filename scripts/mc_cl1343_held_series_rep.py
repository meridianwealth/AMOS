"""R-CL1343-1 step 4 replication gate: runs scripts/mc_cl1343_held_series.py (blob 423aac61) UNCHANGED
and compares its record with the first run's, field by field.

Pre-registration: research/R-CL1343-held-series.md, "Step 4 — pre-registration of the replication
that repairs the gate's R24" (commit c8df46ce). Committed alone after it. This wrapper carries the
literal R24 the gate under test could not; the strings are the gate's own, written out.

    py -3.14 -I scripts/mc_cl1343_held_series_rep.py --live <repo root holding data/>
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
sys.path.insert(0, str(HERE))

import mc_cl1343_held_series as GATE  # noqa: E402

R24 = {
    "red": ["async world: 40% of day t's common shock reaches the route on t+1; "
            "route daily bias vs weekly must be < -0.08"],
    "green": ["synchronous world: route daily bias vs weekly within +/- 0.05"],
    "same_path": "the gate under test, unchanged (daily_corr / weekly_corr, the functions its verdict uses)",
    "seeds": {"fixed": [1343], "fresh": [20261210]},
}

FIRST = HERE / "artifacts" / "mc_cl1343_held_series" / "run_20261210.json"
REP = HERE / "artifacts" / "mc_cl1343_held_series" / "rep_20261210.json"
VERDICT = HERE / "artifacts" / "mc_cl1343_held_series" / "rep_20261210_verdict.json"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    args = ap.parse_args(argv)
    if any(GATE.R24[k] != R24[k] for k in ("red", "green", "seeds")):
        raise SystemExit("the literal R24 is not the gate's own: refused")
    GATE.main(["--live", args.live, "--out", str(REP)])
    a = json.loads(FIRST.read_text(encoding="utf-8"))
    b = json.loads(REP.read_text(encoding="utf-8"))
    differ = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    out = {"reproduced": not differ, "differing_fields": differ,
           "outcome": b.get("outcome") if not differ else "INCONCLUSIVE",
           "feasibility": b.get("feasibility")}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, sort_keys=True) + "\n", VERDICT)
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
