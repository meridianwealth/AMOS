r"""R-F70-S4-S5 gate 2, a WRAPPER: runs the wording gate scripts/mc_f70_s4s5_wording.py, loaded by its git
blob d233e98409afe814fc12ddabe7bf8d5252040f30 (unchanged), against pre-registration 2 in
research/R-F70-S4-S5-check-wording.md section 5. Each arm runs in its own process, the arm process
also loading the gate at that blob. The record carries the blobs read.

    py -3.14 scripts/mc_f70_s4s5_wording_2.py --seed 20270201 --out artifacts/mc_f70_s4s5/run1.json
    py -3.14 scripts/mc_f70_s4s5_wording_2.py --seed 20270202 --out artifacts/mc_f70_s4s5/run2.json
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import types
from pathlib import Path

R24 = {
    "red": ["the wording gate's five plants (s4_guess, s4_inexact, s5_rescale, s5_offrecord, s5_undeclared), "
            "each scored by C2 or C4"],
    "green": ["s4_on, s4_off, s5_on, s5_off, scored by C1 and C3"],
    "same_path": "the wording gate at its pinned blob; this wrapper adds the blob check only",
    "seeds": {"fixed": [], "fresh": "pre-registered: 20270201, 20270202"},
}

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
GATE_BLOB = "d233e98409afe814fc12ddabe7bf8d5252040f30"
F70_BLOB = "347cf28c63f46ee3fdfbcef0fe79dc7640712690"
GATE_PATH = HERE / "scripts" / "mc_f70_s4s5_wording.py"


def load_gate():
    src = subprocess.run(["git", "-C", str(HERE), "cat-file", "blob", GATE_BLOB], capture_output=True,
                         text=True, check=True, encoding="utf-8").stdout
    mod = types.ModuleType("mc_f70_s4s5_wording_at_blob")
    mod.__file__ = str(GATE_PATH)
    sys.modules[mod.__name__] = mod
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--arm")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    g = load_gate()
    if a.arm:
        print(json.dumps(g.arm_result(a.arm, a.seed)))
        return 0
    f70_now = subprocess.run(["git", "-C", str(HERE), "hash-object", "scripts/mc_f70_data_acts.py"],
                             capture_output=True, text=True, check=True).stdout.strip()
    from adaptive_apex.governance import prereg_feasibility as PF
    feas = PF.require_inputs({k: PF.times_entry(v) for k, v in g.decisions().items()})  # before scoring
    arms = {}
    for arm in g.S4_ARMS + g.S5_ARMS:
        p = subprocess.run([sys.executable, __file__, "--seed", str(a.seed), "--arm", arm],
                           capture_output=True, text=True, cwd=HERE, encoding="utf-8")
        if p.returncode != 0:
            raise SystemExit(f"arm {arm} failed:\n{p.stderr[-2000:]}")
        arms[arm] = json.loads(p.stdout.strip().splitlines()[-1])
    j = g.judge(arms)
    starved = [k for k, v in j["inputs_present"].items() if v <= 0]
    pinned = f70_now == F70_BLOB
    overall = ("GREEN" if all(j[k] for k in ("C1", "C2", "C3", "C4")) and not starved and pinned
               else "RED")
    res = {"seed": a.seed, "gate_blob": GATE_BLOB, "f70_blob_pinned": F70_BLOB, "f70_blob_read": f70_now,
           "feasibility": feas, "criteria": j, "starved": starved, "arms": arms, "overall": overall}
    text = json.dumps(res, indent=1)
    print(text)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    return 0 if overall == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
