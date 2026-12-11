"""F283 step 1 measurement 2, read-only, live tree stores."""
import json, math, sys
from pathlib import Path
from collections import Counter
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A13")
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
def jl(p):
    out=[]
    for l in open(p,encoding="utf-8",errors="replace"):
        if l.strip():
            try: out.append(json.loads(l))
            except ValueError: pass
    return out
tel = jl(LIVE/"data/tester/telemetry.jsonl")
fills=Counter(); per={}
for r in tel:
    sid=str(r.get("strategy_id"))
    if r.get("shape")=="trade" and r.get("fills"): fills[sid]+=sum(float(f.get("qty",1.0)) for f in r["fills"])
    elif r.get("shape")=="period": per.setdefault(sid,set()).add(str(r.get("period_end")))
print("telemetry strategies with periods", len(per), "max periods", max(len(v) for v in per.values()), "max fills", max(fills.values()) if fills else 0, "at>=30 fills", sum(1 for v in fills.values() if v>=30))
ev = jl(LIVE/"data/tester/stage_events.jsonl")
c=Counter((e.get("event") or e.get("kind") or e.get("to_stage") or "?") for e in ev)
print("stage events", len(ev), c.most_common(12))
ret=[e for e in ev if "RETIR" in json.dumps(e).upper()]
print("retire-like events", len(ret), Counter((e.get("reason") or "")[:60] for e in ret).most_common(6))
# creation tuw vs dev Sharpe on judged rows
pts=[]
for l in open(LIVE/"data/loop_state/bg_failures.jsonl",encoding="utf-8",errors="replace"):
    if "time_under_water_limit_bars" not in l: continue
    r=json.loads(l); dd=(r.get("performance") or {}).get("drawdown_limit") or {}
    if r.get("interval")!="1d": continue
    m,s,t=dd.get("mean"),dd.get("innovation_sd"),dd.get("time_under_water_limit_bars")
    if all(isinstance(x,(int,float)) for x in (m,s,t)) and s>0: pts.append((m/s*math.sqrt(252),t))
for lo,hi in ((0,0.5),(0.5,1),(1,1.5),(1.5,2),(2,9)):
    xs=sorted(t for sr,t in pts if lo<=sr<hi)
    if xs: print(f"dev ann SR [{lo},{hi}) n={len(xs)} tuw median {xs[len(xs)//2]:.0f} q25 {xs[len(xs)//4]:.0f}")
