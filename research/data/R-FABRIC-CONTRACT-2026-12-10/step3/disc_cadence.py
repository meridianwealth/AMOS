# DISCIPLINE helper: full ticks per calendar day from loop_progress.jsonl (read-only)
import json,sys,collections,datetime
p=sys.argv[1]
full=collections.Counter(); fullok=collections.Counter(); rows=collections.Counter(); rc=collections.Counter(); errs=collections.Counter(); keys=collections.Counter()
for l in open(p,encoding='utf-8'):
    l=l.strip().replace('\x00','')
    if not l: continue
    try: r=json.loads(l)
    except ValueError: keys['UNPARSEABLE']+=1; continue
    d=r.get('cycle_on'); rows[d]+=1
    for k in r: keys[k]+=1
    if r.get('full_tick'):
        full[d]+=1
        rc[(r.get('tick_rc'))]+=1
        if r.get('tick_rc')==0: fullok[d]+=1
    if r.get('presence_refresh_error'): errs[d]+=1
print('keys',dict(keys)); print('tick_rc of full ticks',dict(rc))
d=datetime.date(2026,9,1); end=datetime.date(2026,12,10); missing=[]; nofullok=[]; dist=collections.Counter()
while d<=end:
    s=d.isoformat(); dist[full[s]]+=1
    if full[s]==0: missing.append(s)
    if fullok[s]==0: nofullok.append(s)
    d+=datetime.timedelta(days=1)
print('days',(end-datetime.date(2026,9,1)).days+1,'full ticks per day distribution',dict(sorted(dist.items())))
print('days with no full_tick row:',len(missing),missing)
print('days with no full_tick rc=0:',len(nofullok),nofullok)
print('days >1 full tick:',{k:v for k,v in full.items() if v>1})
print('days with presence_refresh_error rows:',dict(sorted(errs.items())))
