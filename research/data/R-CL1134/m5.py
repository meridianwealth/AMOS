"""F283 step 1 measurement 5 (F3): newest EB_HC expectation per live strategy, by family. Read-only."""
import json, sys
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A13")
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.testing.forward_registry import read as rr
fam = {str(r["strategy_id"]): r.get("family") for r in rr(LIVE).live}
last = {}
for l in open(LIVE/"data/tester/telemetry.jsonl", encoding="utf-8", errors="replace"):
    if '"eb_hc"' not in l: continue
    try: r = json.loads(l)
    except ValueError: continue
    sid = str(r.get("strategy_id")); e = ((r.get("evidence") or {}).get("expectation") or {})
    if sid in fam: last[sid] = e
print("live with an expectation row", len(last), "of", len(fam))
by = defaultdict(list)
for sid, e in last.items(): by[fam[sid]].append(e.get("eb_hc"))
for f, v in sorted(by.items(), key=lambda kv: -len(kv[1])):
    nums = [x for x in v if isinstance(x, (int, float))]
    print(f, len(v), "numeric", len(nums), "min/max", (round(min(nums), 6), round(max(nums), 6)) if nums else None, "<=0:", sum(1 for x in nums if x <= 0))
print("example", next(iter(last.items())) if last else None)
