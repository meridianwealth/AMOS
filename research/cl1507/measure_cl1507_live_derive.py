"""F117 / CL-1507: loop_stages.derive on the LIVE root, with the code of the tree this runs from.

Read-only: derive walks the live data/ for store names and parses the live tree's code. Prints, per
loop, the ambiguous names and the number of stores named, so HEAD and the fix can be compared by
running this from each tree. Usage: PYTHONPATH=<tree> py -3.14 research/cl1507/measure_cl1507_live_derive.py
"""
import json
import sys

from adaptive_apex.health import loop_stages as ls

LIVE = "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"
d = ls.derive(LIVE)
def _n(m):
    return sum(len(x) for x in m.values()) if m and isinstance(next(iter(m.values())), dict) else len(m or {})


out = {loop: {"ambiguous": v["ambiguous"], "own": len(v["own"]), "reads_learning": _n(v["reads_learning"]),
              "reads_observer": _n(v["reads_observer"]), "shared": len(v["shared"]),
              "index_or_telemetry": sorted(r for m in (v["own"], v["shared"]) for r in m
                                           if r.endswith(("index.jsonl", "telemetry.jsonl")))
              + sorted(r for m in (v["reads_learning"], v["reads_observer"]) for o in m.values() for r in o
                       if r.endswith(("index.jsonl", "telemetry.jsonl")))}
       for loop, v in sorted(d.items())}
json.dump(out, sys.stdout, indent=1)
print()
