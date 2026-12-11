import json, sys
from pathlib import Path
from collections import Counter
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A13")
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.testing.reentry import creation_rows_at
from adaptive_apex.testing.forward_registry import read as rr
rows = creation_rows_at(LIVE)
print("pass rows", len(rows))
first = {}
for r in rows:
    sid = r.get("strategy_id")
    if sid and sid not in first: first[sid] = r
c = Counter(); ex = None
for sid, r in first.items():
    dd = (r.get("performance") or {}).get("drawdown_limit")
    if isinstance(dd, dict) and isinstance(dd.get("time_under_water_limit_bars"), (int, float)):
        c["has_tuw"] += 1; ex = ex or (sid, dd.get("time_under_water_limit_bars"), dd.get("bars_to_loss"), r.get("bar") or r.get("timeframe"))
    else: c["no_tuw"] += 1
print("distinct sids", len(first), dict(c), "example", ex)
reg = rr(LIVE).live
print("registry live", len(reg))
regs = {str(x["strategy_id"]) for x in reg}
cr = Counter()
vals = []
for sid in regs:
    r = first.get(sid)
    dd = ((r or {}).get("performance") or {}).get("drawdown_limit") or {}
    t = dd.get("time_under_water_limit_bars")
    if r is None: cr["no_pass_row"] += 1
    elif isinstance(t,(int,float)): cr["tuw"] += 1; vals.append(t)
    else: cr["pass_row_no_tuw"] += 1
print("registry legs:", dict(cr))
vals.sort(); print("tuw bars quantiles", [round(vals[int(q*(len(vals)-1))],1) for q in (0,.25,.5,.75,1)] if vals else None)
print("keys sample", sorted((first[next(iter(first))]).keys())[:60])
