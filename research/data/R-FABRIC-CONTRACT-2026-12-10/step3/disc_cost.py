# DISCIPLINE helper: cost_vector totals and non-zero counts by (event, stage) (read-only)
import json,sys,collections
tot=collections.defaultdict(collections.Counter); nz=collections.Counter(); n=collections.Counter()
for l in open(sys.argv[1],encoding='utf-8'):
    r=json.loads(l); k=(r['event'],r.get('stage')); n[k]+=1
    cv=r.get('cost_vector') or {}
    if any(v for v in cv.values() if isinstance(v,(int,float))): nz[k]+=1
    for a,v in cv.items():
        if isinstance(v,(int,float)): tot[k][a]+=v
for k in n: print(k,'rows',n[k],'nonzero cost rows',nz[k],{a:round(v,2) for a,v in tot[k].items() if v})
