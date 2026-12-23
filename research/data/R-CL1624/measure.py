"""R-CL1624 own measurement: which convention version each creation reading returns on the day
before and the day of ADD-1926's effective date, at HEAD (before) and on this tree (after).
Reads config/family_conventions.yaml (the ruled record). No clock, no randomness."""
import json, subprocess, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
import scripts.run_specifications as rs
from adaptive_apex.research import family_convention as fc
from adaptive_apex.research import family_scope as fs
from adaptive_apex.testing import averaged_position as ap
vs = fc.read_versions(ROOT)
out = {"record_families": sorted(vs), "readings": []}
for fam in sorted(vs):
    for day in ("2026-12-23", "2026-12-24"):
        before = fc.convention(fam, rs.GRIDS, vs).version          # HEAD: undated, entries[-1]
        after = fs.cell_convention(rs, fam, "SPY.US", "1d", fc.in_force(vs, day), on=day).version
        forward = ap.convention_as_of(fam, day, vs).version
        out["readings"].append({"family": fam, "day": day, "creation_before": before,
                                "creation_after": after, "forward_cl663": forward,
                                "agree_before": before == forward, "agree_after": after == forward})
src = lambda p: (ROOT / p).read_text(encoding="utf-8")
head = lambda p: subprocess.run(["git", "show", "HEAD:" + p], capture_output=True, text=True, cwd=ROOT).stdout
out["undated_conventions_calls_in_loop_background"] = {
    "head": head("scripts/loop_background.py").count("_conventions())"),
    "tree": src("scripts/loop_background.py").count("_conventions())")}
print(json.dumps(out, indent=1))
