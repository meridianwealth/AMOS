"""CL-1235 own-measurement leg: how many t1_state rows carry equity <= 0, and
whether any strategy's observed_drawdown moves between the shipped reader and
the fixed one. Read-only. Usage: py -3.14 measure_nonpositive.py LIVE_REPO > OUT.json (stdout only)"""
import json, sys
from collections import defaultdict
from pathlib import Path

repo = Path(sys.argv[1])
rows = [json.loads(l) for l in (repo / "data/tester/t1_state.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

def shipped(eq):
    pts = [float(e) for e in eq if isinstance(e, (int, float)) and not isinstance(e, bool) and e > 0]
    if len(pts) < 2:
        return None
    peak, worst = pts[0], 0.0
    for e in pts:
        peak = max(peak, e); worst = max(worst, (peak - e) / peak)
    return worst

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.testing.forward_intake import max_drawdown as fixed

by = defaultdict(list)
nonpos = 0; nonnum = 0
for r in rows:
    e = r.get("equity")
    if not isinstance(e, (int, float)) or isinstance(e, bool):
        nonnum += 1
    elif e <= 0:
        nonpos += 1
    by[str(r.get("strategy_id", ""))].append(e)
moved = []
for sid, eq in by.items():
    a, b = shipped(eq), fixed(eq)
    if a != b:
        moved.append({"strategy_id": sid, "shipped": a, "fixed": b})
out = {"rows": len(rows), "equity_le_zero": nonpos, "equity_non_numeric": nonnum,
       "strategy_keys": len(by), "readings_moved": len(moved), "moved": moved[:50]}
print(json.dumps(out, indent=1))
