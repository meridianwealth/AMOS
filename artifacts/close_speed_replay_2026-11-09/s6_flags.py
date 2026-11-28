import re, json, sys
from pathlib import Path
REPO = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
clock = re.compile(r"date\.today\(|datetime\.now\(|datetime\.utcnow\(|\btime\.time\(\)")
live = re.compile(r"""["']data["']\s*[,)/]|["']data/(loop_state|tester|forward|health|governance|cache|prospecting|alerts|paper|runs|aux)""")
gates = sorted(p for p in (REPO / "scripts").glob("mc_*.py"))
c = [p.relative_to(REPO).as_posix() for p in gates if clock.search(p.read_text(encoding="utf-8", errors="replace"))]
l = [p.relative_to(REPO).as_posix() for p in gates if live.search(p.read_text(encoding="utf-8", errors="replace"))]
print(len(gates), "clock", len(c), "live", len(l))
for g in ["scripts/mc_f49_windowed_rho.py", "scripts/mc_cl285_presample_seam.py", "scripts/mc_tiered_cost_pass_rate.py", "scripts/mc_f12_station.py", "scripts/mc_s28f_worktree_tool.py", "scripts/mc_cl460_label_drift.py"]:
    print(g, g in c, g in l)
json.dump({"clock": c, "live": l}, open(Path(sys.argv[1]) / "gate_flags.json", "w"))
