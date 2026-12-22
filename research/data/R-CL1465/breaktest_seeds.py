"""F348 break test: vary the world (seeds) and walk run_prospecting's AST for the caller's apply kwarg."""
import ast, sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "tests"))
from adaptive_apex.prospecting import crowding as CR
from test_cl1436_crowding_wired import _world
for seed in (1436, 7, 20261222, 1, 99):
    r = CR.boundary_record(phase="2025Q2", **_world(seed))
    print(seed, r["applied"], r["patches"])
tree = ast.parse((REPO / "scripts" / "run_prospecting.py").read_text(encoding="utf-8"))
calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", None) == "boundary_record"]
print("boundary_record calls:", len(calls), "with apply kwarg:", sum(any(k.arg == "apply" for k in c.keywords) for c in calls),
      "lines:", [c.lineno for c in calls])
