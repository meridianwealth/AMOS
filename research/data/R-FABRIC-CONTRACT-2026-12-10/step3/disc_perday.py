# DISCIPLINE helper: per-day event counts and LOOK stage counts from fabric_ledger.jsonl (read-only)
import json,collections,sys
p=sys.argv[1]
d=collections.defaultdict(collections.Counter)
for l in open(p,encoding='utf-8'):
    r=json.loads(l); day=r.get('recorded_on')
    e=r['event']; d[day][e]+=1
    if e=='LOOK': d[day]['LOOK:'+str(r.get('stage'))]+=1
for day in sorted(d):
    print(day, dict(sorted(d[day].items())))
