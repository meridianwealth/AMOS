# DISCIPLINE helper: sentinel quality/anomaly tallies; extractability in INDEX_VALUE bases; first-phase rows (read-only)
import json,sys,collections,re
c=collections.Counter(); ex=collections.Counter(); first=collections.defaultdict(collections.Counter)
for l in open(sys.argv[1],encoding='utf-8'):
    r=json.loads(l)
    if r['event']=='LOOK' and r.get('stage')=='sentinel':
        f=r.get('findings') or ''
        q=re.search(r'quality=(\w+)',f); a=re.search(r'anomaly=(\w+)',f)
        c[(q.group(1) if q else None, a.group(1) if a else None)]+=1
    if r['event']=='INDEX_VALUE':
        m=re.search(r'extractability ([0-9.]+)',r.get('ev_basis') or ''); ex[m.group(1) if m else None]+=1
    if r['recorded_on'] in ('2026-09-01','2026-09-02'):
        first[r['recorded_on']][(r['event'],r.get('patch_id'))]+=1
print('sentinel (quality,anomaly):',dict(c)); print('INDEX extractability values:',dict(ex))
for d in first: print(d, sorted(first[d].items())[:60])
