"""F118 / CL-1094 + CL-1148 (copy of research/measure_cl1093_solo.py, tail kept to 6000 chars so clauses can be read): measure each named gate ALONE and serially through gate_copy.run (the close's own harness),
its cap raised in-process to --cap seconds so the run's true length is seen (addendum 984 budgets from a solo
run). Prints one JSON line per gate: verdict, the gate's own seconds, the wall including the copy.

    py -3.14 research/measure_cl1093_solo.py --cap 3600 scripts/mc_a.py scripts/mc_b.py ... > out.jsonl
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from adaptive_apex.governance import gate_copy as gc, release_gates as rg  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--cap", type=int, default=3600)
ap.add_argument("gates", nargs="+")
a = ap.parse_args()
head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
for g in a.gates:
    rg.GATE_BUDGETS_S[g] = max(a.cap, rg.GATE_BUDGETS_S.get(g, 0))
for g in a.gates:
    t0 = time.time()
    try:
        out = gc.run(head, [g])
        res = out.get("results") if isinstance(out, dict) else None
        r = (res or {}).get(g, {}) if isinstance(res, dict) else {}
        row = {"gate": g, "head": head[:8], "verdict": r.get("verdict"), "seconds": r.get("seconds"),
               "tail": str(r.get("tail") or "")[-6000:]}
    except Exception as exc:                                  # noqa: BLE001 - one gate never stops the rest
        row = {"gate": g, "head": head[:8], "error": f"{type(exc).__name__}: {exc}"[:300]}
    row["wall_s"] = round(time.time() - t0, 1)
    print(json.dumps(row), flush=True)
