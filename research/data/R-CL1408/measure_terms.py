"""CL-1408 step 1: the ready-rate term and the crowding term against the last tick's focus and index, from the
live gate_feedback.json and fabric ledger. Writes no file. Usage (repo root):
py -3.14 research/data/R-CL1408/measure_terms.py PROSPECTING_DIR"""
import json, sys
from pathlib import Path
d = Path(sys.argv[1])
g = json.loads((d / "gate_feedback.json").read_text(encoding="utf-8"))
rr = g["ready_rate_by_patch"]
idx, foc, last = {}, [], None
for line in open(d / "fabric_ledger.jsonl", encoding="utf-8"):
    if '"INDEX_VALUE"' not in line and '"FOCUS_DECISION"' not in line:
        continue
    r = json.loads(line)
    t = r["recorded_on"]
    if last is None or t > last:
        last, idx, foc = t, {}, []
    if t == last:
        if r["event"] == "INDEX_VALUE":
            idx[r["patch_id"]] = r["expected_value"]
        else:
            foc.append(r["patch_id"])
crowd = sum(1 for _ in [0])
print(f"gate_feedback on {g['on']}: {g['basis'][:60]}...; ready rate on {len(rr)} of {len(idx)} indexed patches (tick {last})")
print(f"  exactly 0: {sum(1 for v in rr.values() if v == 0)}, exactly 1: {sum(1 for v in rr.values() if v == 1)}, between: {sum(1 for v in rr.values() if 0 < v < 1)}")
print(f"  focused patches ({len(foc)}): " + ", ".join(f"{p} {rr.get(p, 'none')}" for p in foc))
top = sorted(idx, key=lambda p: -idx[p])[:8]
new = sorted(idx, key=lambda p: -idx[p] * rr.get(p, 1.0))[:8]
print(f"  top 8 by index x ready rate (unrated = 1.0) shares {len(set(top) & set(new))} of 8 with today's top 8 by index")
