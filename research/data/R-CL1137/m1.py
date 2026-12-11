"""F283 / CL-1137 round 2, measurement 1, read-only on the live tree's stores (session A13,
2026-12-11): the P-R40 cells the contribution half would be read in.
- hand_off rows: how many, how many strategies, stamp class at hand-down, class spread
- the targeting table's stamp classes
- the forward registry: which live strategies were handed down, which were not, and of those not,
  which sat in the shadow slice on their spawn date (the shadow arm)
- the slice report's arms and stamp_weights as they stand
"""
import json, sys
from pathlib import Path
from collections import Counter
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A13")
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.prospecting.fabric_ledger import FabricLedger, FabricEvent
from adaptive_apex.prospecting import vindication_arms as va
from adaptive_apex.prospecting.handoff import spawned_strategies
from adaptive_apex.testing.forward_registry import read as read_reg

P = LIVE / "data" / "prospecting"
entries = FabricLedger.read_all(P / "fabric_ledger.jsonl")
ho = [e for e in entries if e.event is FabricEvent.LOOK and e.stage == "hand_off" and e.strategy_id]
sids = {}
for e in ho:
    c = va.class_at_handdown(e.findings)
    if c is not None or e.strategy_id not in sids:
        sids[e.strategy_id] = c
print("hand_off rows", len(ho), "strategies", len(sids),
      "with class at hand-down", sum(1 for c in sids.values() if c))
print("hand-down classes", Counter(c for c in sids.values() if c).most_common(20))
tab = json.loads((P / "targeting_table.json").read_text(encoding="utf-8"))
rows = tab.get("rows", tab if isinstance(tab, list) else [])
print("table rows", len(rows), "classes", Counter(va.stamp_class(r.get("stamps")) for r in rows).most_common(20))
shadow_on = {}
for e in entries:
    if e.event is FabricEvent.SHADOW_CHALLENGE and e.patch_id:
        shadow_on.setdefault(str(e.occurred_at), set()).add(e.patch_id)
print("shadow challenge days", len(shadow_on), "patch-days", sum(len(v) for v in shadow_on.values()))
spawned = {s["strategy_id"]: s for s in spawned_strategies(LIVE / "data/trials/kc4_pool.jsonl")}
view = read_reg(LIVE)
live = [str(r.get("strategy_id")) for r in view.live]
pat = va._Patches(P)
cnt = Counter()
for sid in live:
    if sid in sids:
        cnt["handed down"] += 1
        continue
    s = spawned.get(sid)
    if s is None:
        cnt["not handed, no spawn row"] += 1
        continue
    p = pat.of(s["instrument"], s["date"])
    cnt["not handed, shadow arm" if p in shadow_on.get(s["date"], ()) else "not handed, off both arms"] += 1
print("live strategies", len(live), dict(cnt))
sl = json.loads((P / "exploration_slice.json").read_text(encoding="utf-8"))
a = sl.get("arms") or {}
print("slice arms phase", a.get("phase"), "table", a.get("table"), "shadow", a.get("shadow"),
      "classes", len(a.get("by_class") or {}), "measured_on", sl.get("arms_measured_on"))
sw = json.loads((P / "stamp_weights.json").read_text(encoding="utf-8"))
print("stamp_weights stepped_on", sw.get("stepped_on"), "classes", len(sw.get("weights", {})),
      "report", json.dumps(sw.get("report"))[:300])
