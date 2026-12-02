"""R-CL782 measurements (session A5, 2026-11-30). Read-only over the live stores. Run: py -3.14 research/R-CL782-measure.py"""
import sys; sys.stdout.reconfigure(encoding="utf-8")
import json, collections, sys
L = r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data"
def rows(p):
    out = []
    try:
        with open(p, encoding="utf-8") as fh:
            for ln in fh:
                ln = ln.strip()
                if ln:
                    try: out.append(json.loads(ln))
                    except Exception: pass
    except FileNotFoundError: print("absent", p)
    return out
allr = []
for n in ("bg_failures", "bg_passes", "bg_pending"):
    r = rows(f"{L}/loop_state/{n}.jsonl"); print(n, len(r)); allr += r
wf = collections.Counter(r.get("w_form") for r in allr); print("w_form", wf)
sid = collections.Counter(r.get("strategy_id") or r.get("sid") for r in allr)
print("distinct sids", len(sid), "sids judged >1:", sum(1 for v in sid.values() if v > 1), "max", max(sid.values()) if sid else 0)
keys = collections.Counter(k for r in allr[-200:] for k in r); print("row keys sample", sorted(keys)[:80])
jo = collections.Counter((r.get("judged_on") or "")[:7] for r in allr); print("judged_on by month", sorted(jo.items())[-6:])
pool = rows(f"{L}/trials/kc4_pool.jsonl"); print("pool rows", len(pool))
print("NESTED trials", sum(1 for t in pool if str(t.get("trial_id","")).endswith("-NESTED")))

# ---- lag door, dev length, judge time
import re
rows2 = allr
n=[];fail=0;none=0;tot=0;dur=[]
for r in rows2:
    s=r.get('regime_lag_shadow')
    if not isinstance(s,dict) or 'transitions' not in s: continue
    tot+=1
    m=re.search(r'(\d+) bars',s.get('basis',''))
    if m:n.append(int(m.group(1)))
    t,u,ml=s.get('transitions'),s.get('unresolved'),s.get('median_lag')
    if ml is None: none+=1
    elif u is not None and t is not None and u>(t-u): fail+=1
for r in rows2:
    if r.get('judged_on'):
        d=(r.get('record') or {}).get('duration_s')
        if d: dur.append(d)
n.sort();dur.sort()
print('rows with lag shadow',tot,'median_lag None',none,'unresolved>caught',fail)
print('dev bars p50/p90/max',n[len(n)//2],n[int(len(n)*.9)],n[-1])
print('judge duration s p50/p90/max',dur[len(dur)//2],dur[int(len(dur)*.9)],dur[-1],'n',len(dur))
# ---- SPA timing at R-KILL-4's parameters
import time, random
sys.path.insert(0, ".")
from adaptive_apex.research.hansen_spa import spa_test
rng = random.Random(1)
for nn, mm in ((800, 8), (2500, 8), (6000, 12)):
    c = [rng.gauss(0, .01) for _ in range(nn)]
    pool = {f"p{i}": [rng.gauss(0, .01) for _ in range(nn)] for i in range(mm)}
    b = [rng.gauss(0, .01) for _ in range(nn)]
    t0 = time.perf_counter(); spa_test(candidate="c", candidate_returns=c, pool_returns=pool, benchmark_returns=b, block_length=5.0, resamples=10000, seed=7)
    print(nn, mm, "secs", round(time.perf_counter()-t0, 2))
