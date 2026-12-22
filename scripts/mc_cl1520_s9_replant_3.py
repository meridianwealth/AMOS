r"""R-CL1520-1 gate 3, a WRAPPER: pre-registration 3 in research/R-CL1520-s9-plant-two-defences.md section 10.

It runs scripts/mc_cl1520_s9_replant.py at its pinned blob, over the F70 gate at its pinned blob, and adds
two things only:
- the blob check;
- the o4e `feasibility` block, declared BEFORE scoring (`prereg_feasibility.require_inputs`, R-CL951-1,
  addendum 1542).

Each deciding input is counted from its decision times: the young, discernible, unrescaled raw S9 worlds
the seed builds, with the step on and nothing planted. The gate's own `ref` and `n` select them. An
infeasible seed is refused before any arm is scored.

    py -3.14 scripts/mc_cl1520_s9_replant_3.py --seed 20270305 --out artifacts/mc_cl1520_s9/prereg3_run1.json
    py -3.14 scripts/mc_cl1520_s9_replant_3.py --seed 20270306 --out artifacts/mc_cl1520_s9/prereg3_run2.json
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

R24 = {
    "red": ["both: both defences off; S9 must read RED by the fault (C2, C4), scored by the gate under test"],
    "green": ["none: the shipped modules with LOCATED_STEP on; S9 must read GREEN (C1)"],
    "same_path": "the gate under test at its pinned blob; this wrapper adds the blob check and the feasibility block only",
    "seeds": {"fixed": [], "fresh": "pre-registered: 20270305, 20270306"},
}

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
PINS = {"scripts/mc_cl1520_s9_replant.py": "b239255dfbc3798d2d6be625c2e89fd38e19df96",
        "scripts/mc_f70_data_acts.py": "e519b48d3641437e1926a034ce700c529d68f70d"}
INPUTS = ("C1", "C2", "C4")


def _blob(rel: str) -> str:
    return subprocess.run(["git", "hash-object", rel], capture_output=True, text=True,
                          cwd=HERE).stdout.strip()


def young_worlds(seed: int) -> int:
    """The decision times: S9's young, discernible, unrescaled raw worlds, as the gate selects them."""
    spec = importlib.util.spec_from_file_location("mc_f70_cl1520_feas", HERE / "scripts" / "mc_f70_data_acts.py")
    g = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = g
    spec.loader.exec_module(g)
    from adaptive_apex.series import split_adjust as sa
    from adaptive_apex.data_vendors import market_data as md
    md.NON_US_ADJUSTED_DEFAULT = False
    sa.LOCATED_STEP = True
    rows = g.part_s9(seed)["rows"]
    return sum(1 for r in rows if r["state"] == "RAW" and r["ref"] == sa.APPLIED and r["unrescaled_now"]
               and r["discernible"] and r["n"] < sa.WITNESS_GAP + 3)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    seen = {rel: _blob(rel) for rel in PINS}
    if seen != PINS:
        print(f"REFUSED: a gate under test is not at its pinned blob: {seen}")
        return 2
    from adaptive_apex.governance import prereg_feasibility as PF
    n = young_worlds(a.seed)
    feas = PF.require_inputs({k: PF.times_entry(n) for k in INPUTS})   # before scoring; raises if infeasible
    tmp = Path(tempfile.mkdtemp(prefix="cl1520_3_")) / "inner.json"
    p = subprocess.run([sys.executable, str(HERE / "scripts" / "mc_cl1520_s9_replant.py"),
                        "--seed", str(a.seed), "--out", str(tmp)],
                       capture_output=True, text=True, cwd=HERE)
    print(p.stdout)
    if p.returncode not in (0, 1) or not tmp.exists():
        print(p.stderr[-2000:])
        return 2
    rec = json.loads(tmp.read_text(encoding="utf-8"))
    rec["feasibility"] = feas
    rec["blobs"] = seen
    rec["outcome"] = "GREEN" if (rec["C1"] and rec["C2"] and rec["C4"]) else "RED"
    rec["prereg"] = "research/R-CL1520-s9-plant-two-defences.md section 10"
    from adaptive_apex.governance.gate_report import write_record
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    write_record(json.dumps(rec, indent=1, default=str), a.out)
    print(f"OUTCOME {rec['outcome']} (seed {a.seed}; young worlds {n}; blobs pinned)")
    return 0 if rec["outcome"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
