r"""R-CL1135-1 gate 3, a WRAPPER (F284 / CL-1135): runs gate 2, scripts/mc_cl1135_edge_benchmark_2.py, loaded
by its git blob a481bf4b (unchanged), against pre-registration 3 in research/R-CL1135-1-edge-against-zero.md
section 9. It adds two things only: the blob check, and the o4e `feasibility` block declared BEFORE scoring
(`prereg_feasibility.require_inputs`, R-CL951-1, addendum 1542). Each planted world is one sizer decision, so each
deciding input's count is fixed by the design before any draw.

    py -3.14 scripts/mc_cl1135_edge_benchmark_3.py --seed 20270305 --out artifacts/mc_cl1135/run5.json
    py -3.14 scripts/mc_cl1135_edge_benchmark_3.py --seed 20270306 --out artifacts/mc_cl1135/run6.json
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

R24 = {
    "red": ["gate 2's P2 plant (E0 buys drift as capital), scored unchanged"],
    "green": ["gate 2's C4, C3 and C6, scored unchanged"],
    "same_path": "gate 2 at its pinned blob; this wrapper adds the blob check and the feasibility block only",
    "seeds": {"fixed": [], "fresh": "pre-registered: 20270305, 20270306"},
}

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
GATE2 = HERE / "scripts" / "mc_cl1135_edge_benchmark_2.py"
GATE2_BLOB = "a481bf4b67c796fb5e46d9cefcc297327c849f36"


def git_blob(path: Path) -> str:
    data = path.read_bytes().replace(b"\r\n", b"\n")      # git stores LF; a Windows checkout carries CRLF
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def load_gate2():
    got = git_blob(GATE2)
    if got != GATE2_BLOB:
        raise SystemExit(f"gate 2 is blob {got}, not the pinned {GATE2_BLOB}: refused")
    spec = importlib.util.spec_from_file_location("mc_cl1135_gate2", GATE2)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def decisions(g2) -> dict:
    """Each deciding input's decision count, from the design alone (no draw): one sizer decision a world."""
    g1 = g2.load_gate1()
    w, nq = g1.WORLDS, len(g2.QS)
    cells_all = nq * 5 + 1                      # per Q: ZERO, BETA, SKILL at two MU, NEG; plus W-HOLD
    return {"C1": nq * 2 * w, "C4": nq * 2 * w, "P2": nq * 2 * w, "C5": nq * w, "C3": w,
            "C6": cells_all * w, "F": nq * 3 * w}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    g2 = load_gate2()
    from adaptive_apex.governance import prereg_feasibility as PF
    feas = PF.require_inputs({k: PF.times_entry(v) for k, v in decisions(g2).items()})   # before scoring
    rec = g2.run(a.seed)
    rec["feasibility"] = feas
    rec["gate2_blob"] = GATE2_BLOB
    rec["R24_wrapper"] = R24
    v = rec["verdict"]
    for k in ("C1", "C4", "P2_plant_red", "C5", "C3", "C6", "F"):
        print(k, "PASS" if v[k]["pass"] else "FAIL",
              json.dumps({kk: vv for kk, vv in v[k].items() if kk != "pass"}, default=str))
    print("GREEN" if v["GREEN"] else "RED")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(rec, indent=1, default=str), a.out)
    return 0 if v["GREEN"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
