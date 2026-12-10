# DISCIPLINE helper: P-R37 family-coverage quota rows vs quota spent per phase (bg_hunt_allocation.jsonl, read-only)
import json,sys,collections
se=collections.Counter(); se_empty=collections.Counter(); pl=collections.Counter(); pl_q=collections.Counter(); spentmax=collections.Counter(); firstq={}
for l in open(sys.argv[1],encoding='utf-8'):
    l=l.replace('\x00','').strip()
    if not l: continue
    r=json.loads(l); ph=r.get('phase')
    if r.get('kind')=='sweep_end':
        se[ph]+=1; se_empty[ph]+= (not r.get('quota_spent'))
    elif r.get('kind')=='plan':
        pl[ph]+=1; q=r.get('quota') or {}
        if q.get('rows'): pl_q[ph]+=1; firstq.setdefault(ph,r.get('run_on'))
        spentmax[ph]=max(spentmax[ph], q.get('already_spent_this_phase') or 0)
for ph in sorted(pl): print(ph,'plans',pl[ph],'plans with pending quota rows',pl_q[ph],'first such',firstq.get(ph),'max already_spent_this_phase',spentmax[ph],'| sweep_end',se[ph],'with empty quota_spent',se_empty[ph])
