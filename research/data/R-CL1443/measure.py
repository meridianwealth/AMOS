"""CL-1443 step 1: measure P-R40's stamp weights and their would-be consumers on the live stores.
Read-only; prints only (record_writers refuses research scripts that write). Run from a tree root:
py -3.14 research/data/R-CL1443/measure.py C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"""
import collections, json, sys
from pathlib import Path
from adaptive_apex.prospecting.return_router import passing_vindication_step
from adaptive_apex.prospecting.vindication_arms import stamp_class

live = Path(sys.argv[1])
w = json.loads((live / "data/prospecting/stamp_weights.json").read_text(encoding="utf-8"))
print("stamp_weights.json stepped_on", w["stepped_on"], "report", w["report"])
for c, v in sorted(w["weights"].items()):
    print("  class", c, "weight", v["weight"], "below", v["phases_below_shadow"])
t = json.loads((live / "data/prospecting/targeting_table.json").read_text(encoding="utf-8"))
rows = t.get("rows") if isinstance(t, dict) else t
cnt = collections.Counter(stamp_class(r.get("stamps")) for r in rows)
print("targeting rows", len(rows), "by stamp_class:")
for k, n in cnt.most_common():
    print("  ", n, k, "(weight on record:", (w["weights"].get(k) or {}).get("weight"), ")")
# The shipped step's reachable range: repeated steps one way from 1.0.
for d, (ry, sy) in (("down", (0.0, 1.0)), ("up", (1.0, 0.0))):
    x, path = 1.0, []
    for _ in range(40):
        x = passing_vindication_step(current_weight=x, initial_weight=1.0, row_class_yield=ry,
                                     shadow_yield=sy, phases_below_shadow=0)["weight"]
        path.append(round(x, 4))
    print(f"  shipped step {d}: after 1, 2, 5, 40 phases -> {path[0]}, {path[1]}, {path[4]}, {path[-1]}")
