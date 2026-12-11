"""F319 break test F319-REPEATED-BAR-STAMPS#1, two items with artefacts. Read-only.
(1) The obvious fix, collapsing repeats at the READ, is wrong: the real
    `bar_completeness.completeness` declares its trusted count over the FILE's rows, and
    a reader that collapses before slicing keeps a bar the declaration withholds.
(2) AST walk of market_data.py: every function that calls `_publish`, and whether it
    calls `collapse` (the rule) - which write sites carry the rule and which do not.
Usage: py -3.14 research/R-CL1393-gate/break_test.py
"""
import ast, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from adaptive_apex.data_vendors import bar_completeness as bc  # noqa: E402
from adaptive_apex.series import repeated_stamps as rs  # noqa: E402

# (1) five hourly rows, one identical repeat, the last bar still open at the observation
rows = [("2026-09-17 10:00", 1.0), ("2026-09-17 11:00", 2.0), ("2026-09-17 11:00", 2.0),
        ("2026-09-17 12:00", 3.0), ("2026-09-17 13:00", 4.0)]
obs = "2026-09-17T13:30:00Z"                      # the 13:00 bar closes at 14:00: open
raw = bc.completeness(rows, observed_at=obs, symbol="EURGBP.FOREX", interval="1h")
read_side = list(rs.collapse(rows).bars)[:raw.trusted_bars]
write_side_rows = list(rs.collapse(rows).bars)
write = bc.completeness(write_side_rows, observed_at=obs, symbol="EURGBP.FOREX", interval="1h")
print("(1) declared over the file:", raw.trusted_bars, "of", len(rows))
print("    collapse at the READ then slice:", [s for s, _ in read_side],
      "-> keeps the open 13:00 bar:", any(s == "2026-09-17 13:00" for s, _ in read_side))
print("    collapse at the WRITE then declare:", write.trusted_bars, "of", len(write_side_rows),
      "-> kept", [s for s, _ in write_side_rows[:write.trusted_bars]])

# (2) AST walk
tree = ast.parse((ROOT / "adaptive_apex/data_vendors/market_data.py").read_text(encoding="utf-8"))
for fn in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
    calls = {c.func.attr if isinstance(c.func, ast.Attribute) else getattr(c.func, "id", None)
             for c in ast.walk(fn) if isinstance(c, ast.Call)}
    if "_publish" in calls:
        print(f"(2) {fn.name}: publishes; calls collapse: {'collapse' in calls}")
