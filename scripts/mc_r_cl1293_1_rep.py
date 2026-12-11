r"""R-CL1293-1 replication gate (F47 / CL-1293, session A15, 2026-12-11): re-runs
the section-9 gate `scripts/mc_r_cl1293_1_j8_drops.py` UNCHANGED (pinned at
blob 580ec960), as pre-registered in research/R-CL1293-1-j8-recorded-drops.md
section 11 (commit 03428eaa).

    py -3.14 -I scripts/mc_r_cl1293_1_rep.py --live C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod [--fresh YYYYMMDD] [--out FILE]

PREDICTION (fixed before the first run): section 10 reproduces on seeds 1293
and 7 (1293: 276 worlds with a sibling, 1,415 bars dropped; 7: 275, 1,377);
K1-K3 hold on every seed; O2 catches 0. Exit 0 only when the pin holds, the
prediction reproduces and K1-K3 hold.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

R24 = {
    "red": ["--plant-rule: the drop rule also drops a traded bar; J8 fails every world with a sibling",
            "--plant-gap: one served bar removed unrecorded; J8 fails every world",
            "--plant-value: one served value x1.001; J8 fails every world",
            "--plant-version: the record names rule_version 2; J8 fails every world with a sibling"],
    "green": ["healthy: the shipped adjusted_source.resolve; j8_drop_failures returns no reason in every world"],
    "same_path": "the pinned section-9 gate's run_seed: one synthetic stem folder per world read by the frozen "
                 "old loader and adjusted_source.resolve; a plant alters only the resolver's output or its rule",
    "seeds": {"fixed": [1293, 7], "fresh": "the run day as YYYYMMDD"},
    "PREREG": "03428eaa",
    "GATE_UNDER_TEST": "scripts/mc_r_cl1293_1_j8_drops.py",
    "GATE_BLOB": "580ec960bc05dafade7e12dac16794fdf018dafd",
    "PREDICT": {"1293": {"with_sibling": 276, "bars_dropped": 1415},
                "7": {"with_sibling": 275, "bars_dropped": 1377}},
}


def _blob(path: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), "hash-object", str(ROOT / path)],
                          capture_output=True, text=True).stdout.strip()


def _load_gate():
    spec = importlib.util.spec_from_file_location("mc_r_cl1293_1_pinned", ROOT / R24["GATE_UNDER_TEST"])
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--fresh", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    blob = _blob(R24["GATE_UNDER_TEST"])
    if blob != R24["GATE_BLOB"]:
        print(json.dumps({"blob": blob, "pin": R24["GATE_BLOB"]}), "PIN BROKEN")
        return 2
    gate = _load_gate()
    fresh = int(a.fresh or _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%d"))
    runs = {str(s): gate.run_seed(s, 300) for s in (*R24["seeds"]["fixed"], fresh)}
    real = gate.real_leg(a.live)
    reproduced = {s: all(runs[s][k] == v for k, v in p.items()) for s, p in R24["PREDICT"].items()}
    k12 = all(r["K1"] and r["K2"] for r in runs.values())
    ok = k12 and real["K3"] and all(reproduced.values())
    report = {"gate": "mc_r_cl1293_1_rep", "prereg": R24["PREREG"], "pinned_blob": blob,
              "seeds": [*R24["seeds"]["fixed"], fresh], "runs": runs, "real": real,
              "reproduced": reproduced, "verdict": "GREEN" if ok else "RED"}
    text = json.dumps(report, indent=1, sort_keys=True) + "\n"
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, a.out)
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
