r"""R-CL1520-1 gate 2, a WRAPPER: runs scripts/mc_cl1520_s9_replant.py at its pinned blob, over the F70 gate
at its pinned blob, against pre-registration 2 in research/R-CL1520-s9-plant-two-defences.md section 8. It
refuses to run unless both gates under test are at their pinned blobs. It adds the starvation check
(`none` must see young rows), and the record carries both blobs.

    py -3.14 scripts/mc_cl1520_s9_replant_2.py --seed 20270303 --out artifacts/mc_cl1520_s9/prereg2_run1.json
    py -3.14 scripts/mc_cl1520_s9_replant_2.py --seed 20270304 --out artifacts/mc_cl1520_s9/prereg2_run2.json
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

R24 = {
    "red": ["both: both defences off; S9 must read RED by the fault (C2, C4), scored by the gate under test"],
    "green": ["none: the shipped modules with LOCATED_STEP on; S9 must read GREEN (C1), with young rows seen"],
    "same_path": "the gate under test at its pinned blob; this wrapper adds the blob check and starvation only",
    "seeds": {"fixed": [], "fresh": "pre-registered: 20270303, 20270304"},
}

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
PINS = {"scripts/mc_cl1520_s9_replant.py": "b239255dfbc3798d2d6be625c2e89fd38e19df96",
        "scripts/mc_f70_data_acts.py": "e519b48d3641437e1926a034ce700c529d68f70d"}


def _blob(rel: str) -> str:
    return subprocess.run(["git", "hash-object", rel], capture_output=True, text=True,
                          cwd=HERE).stdout.strip()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    seen = {rel: _blob(rel) for rel in PINS}
    if seen != PINS:
        print(f"REFUSED: a gate under test is not at its pinned blob: {seen}")
        return 2
    tmp = Path(tempfile.mkdtemp(prefix="cl1520_")) / "inner.json"
    p = subprocess.run([sys.executable, str(HERE / "scripts" / "mc_cl1520_s9_replant.py"),
                        "--seed", str(a.seed), "--out", str(tmp)],
                       capture_output=True, text=True, cwd=HERE)
    print(p.stdout)
    if p.returncode not in (0, 1) or not tmp.exists():
        print(p.stderr[-2000:])
        return 2
    rec = json.loads(tmp.read_text(encoding="utf-8"))
    starved = rec["arms"]["none"]["counts"]["s9a_young_rows"] == 0
    rec["blobs"] = seen
    rec["starved"] = starved
    rec["outcome"] = "GREEN" if (rec["C1"] and rec["C2"] and rec["C4"] and not starved) else "RED"
    rec["prereg"] = "research/R-CL1520-s9-plant-two-defences.md section 8"
    from adaptive_apex.governance.gate_report import write_record
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    write_record(json.dumps(rec, indent=1, default=str), a.out)
    print(f"OUTCOME {rec['outcome']} (seed {a.seed}; starved {starved}; blobs pinned)")
    return 0 if rec["outcome"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
