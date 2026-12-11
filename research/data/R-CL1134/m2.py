import json, sys
from pathlib import Path
from collections import Counter
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A13")
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.testing.forward_registry import read as rr
regs = {str(x["strategy_id"]): x for x in rr(LIVE).live}
found = {}
n=0; withperf=0; withtuw=0
for line in (LIVE/"data/loop_state/bg_progress.jsonl").open(encoding="utf-8", errors="replace"):
    if '"time_under_water_limit_bars"' not in line and '"strategy_id"' not in line: continue
    try: r = json.loads(line)
    except: continue
    n+=1
    perf = r.get("performance")
    if isinstance(perf, dict): withperf+=1
    dd = (perf or {}).get("drawdown_limit") if isinstance(perf, dict) else None
    t = dd.get("time_under_water_limit_bars") if isinstance(dd, dict) else None
    if isinstance(t,(int,float)): withtuw+=1
    sid = str(r.get("strategy_id"))
    if sid in regs and r.get("final_pass") and sid not in found:
        found[sid] = (t, (dd or {}).get("bars_to_loss") if isinstance(dd,dict) else None, r.get("run_on"), r.get("interval") or r.get("bar"))
print("rows read", n, "with performance", withperf, "with tuw", withtuw)
print("registry", len(regs), "found pass rows in progress", len(found))
print(Counter("tuw" if v[0] is not None else "none" for v in found.values()))
for k,v in list(found.items())[:8]: print(k, v)
