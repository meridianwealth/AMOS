"""CL-1315 step 10: parameter_count / axis_count / grid size per family, from
the registered grids (scripts/run_specifications.GRIDS), read-only."""
import sys, json, collections
sys.path.insert(0, '.')
import scripts.run_specifications as rs
from adaptive_apex.research.parameter_plateau import discover_axes
rows = []
for fam, entry in sorted(rs.GRIDS.items()):
    grid = list(entry[0]) if isinstance(entry, tuple) else list(entry)
    if not grid or not all(isinstance(p, dict) for p in grid):
        rows.append({"family": fam, "note": "no dict grid"}); continue
    names = sorted({k for p in grid for k in p})
    axes = discover_axes(grid)
    rows.append({"family": fam, "parameter_count": len(names),
                 "varying": sum(len(a) for a in axes), "axis_count": len(axes),
                 "grid_points": len(grid), "single": fam in rs.SINGLE})
print(json.dumps(rows, indent=0))
c = collections.Counter((r.get("parameter_count"), r.get("axis_count")) for r in rows if r.get("single"))
print("SINGLE families by (parameter_count, axis_count):", sorted(c.items(), key=lambda x: (x[0][0] or 0, x[0][1] or 0)))
print("n families", len(rows), "single", sum(1 for r in rows if r.get("single")))
