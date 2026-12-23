"""R-CL1602 measurement (F249 / CL-1602, CL-1079, session A11): every research note's ask_readiness
verdict at a given rev, and every G1 'also carries' finding with the gate commit and its other paths.
Read-only. Usage: py -3.14 research/data/R-CL1602/census_g1_other.py REV > OUT.jsonl (one JSON line per note on stdout)"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.governance import ask_readiness as AR

root = Path(__file__).resolve().parents[3]
rev = sys.argv[1]
notes = sorted(AR._git(root, "ls-tree", "-r", "--name-only", rev, "research/").split())
notes = [n for n in notes if n.startswith("research/R-") and n.endswith(".md")]
for n in notes:
    try:
        v = AR.check(root, n, rev)
        row = {"note": n, "ready": v.ready, "findings": v.findings, "admitted": v.facts.get("admitted")}
    except Exception as exc:  # noqa: BLE001
        row = {"note": n, "error": f"{type(exc).__name__}: {exc}"[:300]}
    print(json.dumps(row), flush=True)
