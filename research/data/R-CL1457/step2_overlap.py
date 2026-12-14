"""CL-1457 step 2 (stores re-read): overlap of the promotion's UNOWNED reds with the
close's UNKNOWN reds, and how often an UNKNOWN red later stops reading red.
Read-only. py -3.14 research/data/R-CL1457/step2_overlap.py <live tree>"""
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from adaptive_apex.governance import red_routing as RR
from adaptive_apex.governance.id_registry import build_index

live = Path(sys.argv[1])
open_rows = RR.open_rows_from_index(build_index())
fails = []
for line in open(live / "data/governance/promotion_acts.jsonl", encoding="utf-8", errors="replace"):
    try:
        r = json.loads(line)
    except ValueError:
        continue
    ev = r.get("event") or {}
    if ev.get("new_failures"):
        fails.append((str(r.get("t") or r.get("on") or ev.get("run_on") or ""), ev))
print(f"promotion attempts with new_failures: {len(fails)}")
last = fails[-8:]
unowned = set(); allnodes = set()
for t, ev in last:
    nf = ev.get("new_failures") or []
    allnodes |= set(nf)
    for rt in RR.route(nf, ev.get("record") or {}, open_rows=open_rows, source_of=lambda p: "", failed_attempts=[]):
        if rt.key == RR.UNOWNED:
            unowned.add(RR.node_path(rt.node) if rt.node.startswith(RR.GATE_PREFIX) else rt.node)
print(f"last 8 failed promotions: {len(allnodes)} distinct failing nodes, {len(unowned)} UNOWNED (source_of empty: OWN ROW by docstring not read)")
rows = json.load(open("research/data/R-CL1457/step1_unknown_reds.json", encoding="utf-8"))
unk = {r["red"].replace("gate:", "") for r in rows}
both = {u for u in unowned if u.replace("gate:", "") in unk}
print(f"close UNKNOWN distinct {len(unk)}; promotion UNOWNED {len(unowned)}; in both {len(both)}")
promo_paths = {n.split("::")[0].replace("gate:", "") for n in allnodes}
print(f"UNKNOWN reds NOT among the last 8 promotions' failing nodes (by node): "
      f"{sum(1 for u in unk if u not in {n.replace('gate:','') for n in allnodes})} of {len(unk)}")
