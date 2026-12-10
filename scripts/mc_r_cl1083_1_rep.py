r"""R-CL1083-1 replication gate (F272 / CL-1083, session A15, 2026-12-10): re-runs the section-9 gate
`scripts/mc_r_cl1083_1_kept_kind_clear.py` UNCHANGED (pinned at blob 66f9c850) on the frozen
research/data/R-CL1083-1/row_flags.json, as pre-registered in research/R-CL1083-1-kept-kind-reading.md
section 10 (commit 65f42a51).

    py -3.14 scripts/mc_r_cl1083_1_rep.py [--out FILE] [--fresh N]

PREDICTION (fixed before the first run): section 9 reproduces; K1-K4 hold on every seed; O8 at e=0 keeps 7
false clusters against TODAY's 29 (25 freed, F35 among them); every plant RED with 0 guarded misses.
Exit 0 only when the pin holds and K1-K4 hold on every seed.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

R24 = {
    "red": ["P-STRUCT: structure clearable, clearer error 0.10: misses a cluster structure keeps",
            "P-SELF: the claimant's own clears count: misses a must-keep cluster",
            "P-EDIT: the cells hash ignored after 10% of cleared rows are edited to a kept subject: misses"],
    "green": ["O8 at clearer error 0: 0 cluster misses and 0 row misses; every guarded plant 0 misses"],
    "same_path": "one run_seed call of the pinned gate per seed on the same frozen row_flags.json (08590809); "
                 "each plant is O8 with one guard removed, the twin is O8 with every guard",
    "seeds": {"fixed": [1083, 20261210], "fresh": "a 32-bit integer drawn from the OS at run time"},
    "PREREG": "65f42a51",
    "GATE_UNDER_TEST": "scripts/mc_r_cl1083_1_kept_kind_clear.py",
    "GATE_BLOB": "66f9c850db7184311dc53734b50239e0d3ec59d0",
    "PREDICT": {"today_false": 29, "o8_false": 7, "freed": 25, "freed_cluster": "F35-SITTING-RULING-ROUTE"},
}


def _blob(path: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), "hash-object", str(ROOT / path)],
                          capture_output=True, text=True).stdout.strip()


def _load_gate():
    spec = importlib.util.spec_from_file_location("mc_r_cl1083_1_pinned", ROOT / R24["GATE_UNDER_TEST"])
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--fresh", type=int)
    a = ap.parse_args(argv)
    blob = _blob(R24["GATE_UNDER_TEST"])
    if blob != R24["GATE_BLOB"]:
        print(json.dumps({"blob": blob, "pin": R24["GATE_BLOB"]}), "PIN BROKEN")
        return 1
    G = _load_gate()
    fresh = a.fresh if a.fresh is not None else int.from_bytes(os.urandom(4), "big")
    clusters, rows = G.load()
    runs = [G.run_seed(s, clusters, rows) for s in R24["seeds"]["fixed"] + [fresh]]
    p = R24["PREDICT"]
    checks = []
    for r in runs:
        checks.append({
            "seed": r["seed"],
            "K": r["K"],
            "reproduced": (r["today_false"] == p["today_false"] and r["o8_e0_false"] == p["o8_false"]
                           and len(r["freed"]) == p["freed"] and r["freed_cluster"]),
            "plants_red": all(r["plants"][k] == "RED" for k in ("P-STRUCT", "P-SELF", "P-EDIT")),
            "guarded_zero": r["plants"]["P-SELF guarded misses"] == 0 and r["plants"]["P-EDIT guarded misses"] == 0,
            "twin_green": not r["o8_e0_miss"] and not r["o8_e0_row_miss"],
        })
    ok = all(all(c["K"].values()) and c["reproduced"] and c["plants_red"] and c["guarded_zero"] and c["twin_green"]
             for c in checks)
    res = {"R24": R24, "gate_blob": blob, "fresh_seed": fresh, "checks": checks, "runs": runs,
           "verdict": "GREEN" if ok else "RED"}
    text = json.dumps(res, indent=1, sort_keys=True)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
