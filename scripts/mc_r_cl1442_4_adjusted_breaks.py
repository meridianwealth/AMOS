r"""R-CL1442-1 gate 4, a WRAPPER: runs gate 3 (scripts/mc_r_cl1442_3_adjusted_breaks.py, loaded by
its git blob 5f39b17c9d941cd0a326462e771190ca710f0bd6, unchanged) against pre-registration 4 in
research/R-CL1442-1-adjusted-split-break.md section 16, and adds the one thing gate 3 lacks: the
o4e `feasibility` block (adaptive_apex/governance/prereg_feasibility.require_inputs), computed from
the world design BEFORE anything is scored, so a deciding input with no decisions stops the run
before an outcome is seen.

    py -3.14 scripts/mc_r_cl1442_4_adjusted_breaks.py --seed 20261220 --out artifacts/mc_r_cl1442_4/run1.json
    py -3.14 scripts/mc_r_cl1442_4_adjusted_breaks.py --seed 20261221 --out artifacts/mc_r_cl1442_4/run2.json

The candidate gate 3 imports is research/cl1442/candidate_adjusted_breaks_2.py, read from the working
tree; pre-registration 4 pins it by blob, and the record carries the blob read.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import types
from pathlib import Path

R24 = ("R-CL1442-1 four-step gate 4: gate 3 (O2''(a), C1-C4 and C6) on fresh seeds, with the o4e "
       "feasibility block read before scoring")

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
GATE3_BLOB = "5f39b17c9d941cd0a326462e771190ca710f0bd6"
CANDIDATE = "research/cl1442/candidate_adjusted_breaks_2.py"


def load_gate3():
    src = subprocess.run(["git", "-C", str(HERE), "cat-file", "blob", GATE3_BLOB], capture_output=True,
                         text=True, check=True, encoding="utf-8").stdout
    mod = types.ModuleType("mc_r_cl1442_3_at_blob")
    mod.__file__ = str(HERE / "scripts" / "mc_r_cl1442_3_adjusted_breaks.py")
    sys.modules[mod.__name__] = mod
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


def decisions(g, worlds: int) -> dict:
    """How many readings each deciding criterion scores, from the world design alone (no outcome)."""
    n = {k: len(p) * worlds for k, p in g.KINDS}
    return {"C1": n["A-REF"] + n["N-REF"],
            "C2": sum(v for k, v in n.items() if k[0] in "RXTF"),
            "C3": sum(v for k, v in n.items() if k != "M"),
            "C4": n["A-NOREF"] + n["N-NOREF"] + n["A-ADJ"],
            "C6": sum(n.values())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    from adaptive_apex.governance import prereg_feasibility as PF
    g = load_gate3()
    counts = decisions(g, a.worlds)
    feas = PF.require_inputs({k: PF.times_entry(v) for k, v in counts.items()})  # o4e: before scoring
    cand_blob = subprocess.run(["git", "-C", str(HERE), "hash-object", CANDIDATE], capture_output=True,
                               text=True, check=True).stdout.strip()
    res = g.run(a.seed, a.worlds, None)
    res = {"feasibility": feas, "gate3_blob": GATE3_BLOB, "candidate_blob": cand_blob, **res}
    if res["counts"] != counts:
        res["overall"] = "RED"
        res["count_mismatch"] = {"declared": counts, "scored": res["counts"]}
    text = json.dumps(res, indent=1)
    print(text)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    return 0 if res["overall"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
