"""F283 step 1 measurement, read-only, live tree stores."""
import json, math, sys
from pathlib import Path
from collections import defaultdict, Counter
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A13")
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.testing.forward_registry import read as rr
from adaptive_apex.testing.g3_resolution import paper_daily_returns
from adaptive_apex.research.holdout_discipline import mintrl_at_target
def jl(p):
    out=[]
    for l in open(p,encoding="utf-8",errors="replace"):
        if l.strip():
            try: out.append(json.loads(l))
            except ValueError: pass
    return out
print("router_credits rows:", [(r.get("boundary_on"), r.get("maturity",{}).get("matured"), r.get("maturity",{}).get("immature")) for r in jl(LIVE/"data/prospecting/router_credits.jsonl")])
reg = rr(LIVE).live
state = jl(LIVE/"data/tester/t1_state.jsonl")
fam = {str(r["strategy_id"]): r.get("family") for r in reg}
rets = {sid: paper_daily_returns(state, sid) for sid in fam}
ns = sorted(len(v) for v in rets.values())
print("live strategies", len(reg), "paper returns per strategy min/med/max", ns[0], ns[len(ns)//2], ns[-1])
byfam = defaultdict(list)
for sid, v in rets.items(): byfam[fam[sid]].append([x for _, x in v])
def mom(xs):
    n=len(xs); m=sum(xs)/n; v=sum((x-m)**2 for x in xs)/n
    if v<=0: return n,m,None,None,None
    s=math.sqrt(v); sk=sum(((x-m)/s)**3 for x in xs)/n; ku=sum(((x-m)/s)**4 for x in xs)/n
    return n,m,m/s,sk,ku
print("family | members | pooled n | daily SR | ann SR | skew | rawkurt | MinTRL@1.0 ann (bars) | MinTRL@own SR")
for f, lst in sorted(byfam.items(), key=lambda kv: -len(kv[1])):
    xs=[x for l in lst for x in l]
    if len(xs)<5: print(f, len(lst), len(xs), "too few"); continue
    n,m,sr,sk,ku=mom(xs)
    if sr is None: print(f,len(lst),n,"zero var"); continue
    t1=mintrl_at_target(252, sk, ku, 1.0)
    own = (1+(1-sk*sr+(ku-1)/4*sr**2)*(1.6448536269514722/sr)**2) if sr>0 else float("inf")
    print(f, len(lst), n, round(sr,4), round(sr*math.sqrt(252),2), round(sk,2), round(ku,1), round(t1) if t1 else None, round(own) if own!=float('inf') else "inf")
