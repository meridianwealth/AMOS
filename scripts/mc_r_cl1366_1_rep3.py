r"""R-CL1366-1 replication wrapper 3 (F313 / CL-1366, session A7, 2026-12-10): runs the section-4 gate
`scripts/mc_r_cl1366_1_companion_scope.py` UNCHANGED (pinned at blob 492e5d64) once, as
pre-registered in research/R-CL1366-1-companion-scope.md section 8 (commit be89bb24), with the o4e
feasibility block computed BEFORE the gate scores anything.

    py -3.14 scripts/mc_r_cl1366_1_rep3.py --out artifacts/mc_r_cl1366_1/rep3_run1.json

FEASIBILITY (o4e): families and intraday_cases are counted from decision times alone (a family
decides when its convention grid resolves to at least one member; an intraday case is one entry of
the gate's INTRADAY tuple), and handed to `prereg_feasibility.require_inputs` before `main` runs.
Exit 0 only when the pin holds and C1-C4 all PASS.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

R24 = {
    "PREREG": "be89bb24",
    "GATE_UNDER_TEST": "scripts/mc_r_cl1366_1_companion_scope.py",
    "GATE_BLOB": "492e5d64f5e004a1c8dda37c8a335b6d4276dfea",
    "PREDICT": "C1-C4 PASS; figures reproduce section 5 to 1e-9 while refreshes.csv is 5b38e965eafe4083",
}


def _blob(path: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), "hash-object", str(ROOT / path)],
                          capture_output=True, text=True).stdout.strip()


def _load_gate():
    spec = importlib.util.spec_from_file_location("mc_r_cl1366_1_pinned", ROOT / R24["GATE_UNDER_TEST"])
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    blob = _blob(R24["GATE_UNDER_TEST"])
    if blob != R24["GATE_BLOB"]:
        print(json.dumps({"blob": blob, "pin": R24["GATE_BLOB"]}), "PIN BROKEN")
        return 1
    G = _load_gate()
    import run_specifications as rs
    from adaptive_apex.governance import prereg_feasibility as pf
    from adaptive_apex.research import family_scope as fs
    # FEASIBILITY, before any figure is scored: decision times only
    n_fam = sum(1 for f in G.FAMILIES if list(fs.cell_convention(rs, f, "CHD.US", "1d", None).grid))
    feas = pf.require_inputs({"families": pf.times_entry(n_fam),
                              "intraday_cases": pf.times_entry(len(G.INTRADAY))})
    with tempfile.TemporaryDirectory(prefix="mc_cl1366_rep_") as td:
        tmp = Path(td) / "run.json"
        rc = G.main(["--out", str(tmp)])
        run = json.loads(tmp.read_text(encoding="utf-8"))
    v = run.get("verdict", {})
    ok = (rc == 0 and v.get("C1_parity") == "PASS"
          and all(x == "PASS" for x in v.get("C2_cost", {}).values())
          and str(v.get("C3_object_material", "")).startswith("PASS")
          and v.get("C4_intraday_divisor") == "PASS")
    res = {"R24": R24, "gate_blob": blob, "feasibility": feas, "run": run,
           "verdict": "GREEN" if ok else "RED"}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n", a.out)
    print("REPLICATION", res["verdict"], json.dumps(v))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
