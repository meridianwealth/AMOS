"""Per voted gate: GREEN and RED finished runs in the probe's baseline window (2026-12-08..14) and after, with
their medians, and the fastest finished run after the first TIMEOUT split by verdict. Usage: <live tree>."""
import json, statistics, sys, os
sys.path.insert(0, os.getcwd())
from adaptive_apex.health import gate_budgets as GB
live = sys.argv[1]
rows = GB.load_rows(os.path.join(live, GB.RECORD_REL))
gates = ["scripts/mc_f12_station.py", "scripts/mc_f21_commit_route.py", "scripts/mc_f46_register_shape.py",
         "scripts/mc_f56_done_credit.py", "scripts/mc_f91_session_accountability.py",
         "scripts/mc_f102_averaged_trading.py", "scripts/mc_hunt_by_shape.py"]
for g in gates:
    rs = [r for r in rows if r.get("gate") == g and r.get("seconds") is not None]
    def pick(v, lo, hi): return [float(r["seconds"]) for r in rs if r.get("verdict") == v and lo <= GB._day(r) <= hi]
    bg, ag = pick("GREEN", "2026-12-08", "2026-12-14"), pick("GREEN", "2026-12-15", "2026-12-23")
    br, ar = pick("RED", "2026-12-08", "2026-12-14"), pick("RED", "2026-12-15", "2026-12-23")
    md = lambda x: f"{statistics.median(x):.0f}" if x else "-"
    print(f"{g}: baseline GREEN n={len(bg)} med={md(bg)} RED n={len(br)} med={md(br)} | after GREEN n={len(ag)} med={md(ag)} RED n={len(ar)} med={md(ar)}")
