"""CL-30 martingale_dca shape review: what the CODED rule does on real cached series.

RESEARCH ONLY; reads the cache, writes artifacts/cl30_martingale_shape_2026-10-12/result.json.
Seeded sample of 30 series per interval, last 3,000 bars, the default config
(step 0.05, take 0.10, look 63). Measures time in market, correlation of the
rule's bar returns with holding the instrument, and entries per 1,000 bars.
"""
import sys, os, csv, glob, random, statistics, math, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts")); sys.path.insert(0, ROOT)
from run_specifications import r_martingale_dca, SINGLE
def load(p):
    out=[]
    with open(p,encoding="utf-8") as f:
        r=csv.reader(f); next(r,None)
        for row in r:
            try: out.append((row[0], float(row[1])))
            except Exception: pass
    return out
def run(rule, s, p):
    pos=0; posl=[]
    for i in range(len(s)):
        pos = rule(s,i,p,pos); posl.append(pos)
    return posl
def corr(a,b):
    ma,mb=statistics.fmean(a),statistics.fmean(b)
    va=sum((x-ma)**2 for x in a); vb=sum((y-mb)**2 for y in b)
    return sum((x-ma)*(y-mb) for x,y in zip(a,b))/math.sqrt(va*vb) if va>0 and vb>0 else float('nan')
rng=random.Random(20261012)
res={}
sr = SINGLE.get("stretch_reversion")
for iv in ("daily","1h","15m"):
    files=sorted(glob.glob(os.path.join(ROOT,"data","cache",f"*_{iv}.csv")))
    pick=rng.sample(files, min(30,len(files)))
    rows=[]
    for f in pick:
        s=load(f)
        if len(s)<600: continue
        s=s[-3000:]
        for name, rule, p in (("mdca", r_martingale_dca, {"step":0.05,"take":0.10,"look":63}),):
            pos=run(rule,s,p)
            rets=[math.log(s[i][1]/s[i-1][1]) if s[i-1][1]>0 and s[i][1]>0 else 0.0 for i in range(1,len(s))]
            strat=[pos[i-1]*rets[i-1] for i in range(1,len(s))]
            trades=sum(1 for i in range(1,len(pos)) if pos[i]==1 and pos[i-1]==0)
            rows.append({"in_mkt":sum(pos)/len(pos),"corr_bh":corr(strat,rets),"entries":trades,"n":len(s)})
    res[iv]={"files":len(rows),
             "median_in_market":statistics.median(r["in_mkt"] for r in rows),
             "min_in_market":min(r["in_mkt"] for r in rows),
             "median_corr_with_buy_and_hold":statistics.median(r["corr_bh"] for r in rows),
             "median_entries_per_1000_bars":statistics.median(1000*r["entries"]/r["n"] for r in rows)}
OUT=os.path.join(ROOT,"artifacts","cl30_martingale_shape_2026-10-12"); os.makedirs(OUT,exist_ok=True)
open(os.path.join(OUT,"result.json"),"w",encoding="utf-8").write(json.dumps(res,indent=1,sort_keys=True))
print(json.dumps(res,indent=1))
