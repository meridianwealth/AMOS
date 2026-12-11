"""F283 / CL-1137 round 2, measurement 2, read-only on the live tree's stores (session A13,
2026-12-11): the real rate at which a patch's handed-down strategies reach paper, against the
gate world's a-priori rate (one hand-off per patch per 120 days, every one on paper)."""
import json, sys
from pathlib import Path
from collections import Counter, defaultdict
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A13")
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.prospecting.fabric_ledger import FabricLedger, FabricEvent
P = LIVE / "data" / "prospecting"
entries = FabricLedger.read_all(P / "fabric_ledger.jsonl")
first = {}
for e in entries:
    if e.event is FabricEvent.LOOK and e.stage == "hand_off" and e.strategy_id and e.patch_id:
        d = str(e.occurred_at)[:10]
        if e.strategy_id not in first or d < first[e.strategy_id][0]:
            first[e.strategy_id] = (d, e.patch_id)
days = sorted(d for d, _ in first.values())
print("handed-down strategies", len(first), "first", days[0], "last", days[-1])
print("patches with a hand-down", len({p for _, p in first.values()}))
paper = set()
for l in open(LIVE / "data/tester/t1_state.jsonl", encoding="utf-8", errors="replace"):
    try: paper.add(str(json.loads(l).get("strategy_id")))
    except ValueError: pass
on_paper = {s: v for s, v in first.items() if s in paper}
pp = Counter(p for _, p in on_paper.values())
print("handed-down AND on paper", len(on_paper), "patches", len(pp), "per patch", dict(pp))
print("their hand-down dates", sorted(d for d, _ in on_paper.values()))
by_month = Counter(d[:7] for d, _ in on_paper.values())
print("on-paper hand-downs by month", dict(sorted(by_month.items())))
