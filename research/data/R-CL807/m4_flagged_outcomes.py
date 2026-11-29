"""R-CL807 M4: what the creation loop did with each series that only stale_missing_bars flags.

Read-only over <root>/data/loop_state/bg_progress.jsonl. For each symbol given, counts outcome
prefixes and prints each cell's newest outcome with its date. Usage:
py -3.14 m4_flagged_outcomes.py <root> SYM [SYM ...]
"""
import json, sys
from collections import Counter, defaultdict
root, syms = sys.argv[1], sys.argv[2:]
cnt = defaultdict(Counter); last = {}
with open(root + "/data/loop_state/bg_progress.jsonl", encoding="utf-8", errors="replace") as f:
    for line in f:
        if not any(s in line for s in syms):
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        cell = str(r.get("cell", ""))
        s = next((s for s in syms if cell.startswith(s)), None)
        if not s:
            continue
        o = str(r.get("outcome", ""))
        cnt[s][o.split(":")[0][:28]] += 1
        last[cell] = (str(r.get("t", r.get("ts", "")))[:10], o[:110])
for s in syms:
    print("==", s, dict(cnt[s].most_common(6)))
    for c in sorted(k for k in last if k.startswith(s)):
        print("    ", c, last[c])
