"""F17 break test helpers (session A9, 2026-12-11). Read only.

1. AST: every call of fade_rate_for / decayed_instruments in the standing code
   passes the keyword the build requires (not a string match).
2. The obvious fix for CL-1211 (widen decayed_instruments to the T-R14 route)
   measured on the live stores: how many instruments it would flag.
"""
import ast, json, sys
from pathlib import Path
sys.path.insert(0, ".")
LIVE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")

for path, fn, kw in (("scripts/loop_background.py", "fade_rate_for", {"registry", "resolutions"}),
                     ("adaptive_apex/prospecting/boundary_learning.py", "decayed_instruments", set())):
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == fn:
            got = {k.arg for k in node.keywords}
            print(f"AST {path}:{node.lineno} {fn} keywords={sorted(got)} positional={len(node.args)}",
                  "OK" if kw <= got and (fn != "decayed_instruments" or len(node.args) == 3) else "MISSING")

from adaptive_apex.prospecting.boundary_learning import decayed_instruments
from adaptive_apex.testing.forward_registry import live_rows
rd = lambda p: [json.loads(l) for l in open(LIVE / p, encoding="utf-8") if l.strip()]
les = rd("data/forward/lessons.jsonl"); res = rd("data/forward/lesson_resolutions.jsonl")
reg = list(live_rows(LIVE))
from adaptive_apex.research.forward_feedback import ROUTE_DECAY
from adaptive_apex.research.decay_monitor import ROUTE_T_R14
widened = [dict(l, response_route=ROUTE_DECAY) if l.get("response_route") == ROUTE_T_R14 else l for l in les]
print("T-R14 lessons:", sum(l.get("response_route") == ROUTE_T_R14 for l in les))
print("as built:", decayed_instruments(les, reg, res))
w = decayed_instruments(widened, reg, res)
print("obvious fix (T-R14 counted as decay):", {k: len(v) for k, v in w.items()})
