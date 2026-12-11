"""F320 / CL-1397 break test #1 probes (session A11). Read-only: no store is written.

(1) AST walk: every engine entry in adaptive_apex/testing/t1_paper.py that computes a step
    calls _scale_break, found on the parsed tree, not by text search.
(2) World size / boundary: _scale_break on ratios just inside and at the bound, both ways.
(3) The check's own claim attacked: a NaN close (float('nan')) and an inf close.
"""
import ast, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.testing import t1_paper as T
from adaptive_apex.testing.budget_estimator import UNMARKED_RESCALE as B

src = Path(T.__file__).read_text(encoding="utf-8")
tree = ast.parse(src)
print("AST: functions calling _scale_break")
for fn in [n for n in tree.body if isinstance(n, ast.FunctionDef)]:
    calls = [c for c in ast.walk(fn) if isinstance(c, ast.Call)
             and isinstance(c.func, ast.Name) and c.func.id == "_scale_break"]
    if calls:
        print(f"  {fn.name}: {len(calls)} call(s), line {calls[0].lineno}")

dates = ["2026-10-01", "2026-10-02"]
print(f"BOUNDARY (bound={B})")
for r in (B * 0.999, B, 1 / B * 1.001, 1 / B, 0.5, 2.0):
    i, rec = T._scale_break(dates, {dates[0]: 1.0, dates[1]: r}, "2026-09-30")
    print(f"  ratio {r:.6g}: {'HELD' if i is not None else 'stepped'}")
print("ATTACK: non-finite closes")
for v in (float("nan"), float("inf")):
    i, rec = T._scale_break(dates, {dates[0]: 1.0, dates[1]: v}, "2026-09-30")
    print(f"  close {v}: {'HELD' if i is not None else 'stepped'}")
