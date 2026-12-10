# DISCIPLINE helper: per-tick focus sets, focus churn, shadow challenges/promotions (read-only)
import json,sys,collections,statistics,re
p=sys.argv[1]
order=[]; focus=collections.OrderedDict(); chal=collections.defaultdict(list); promo=collections.defaultdict(list); reasons=collections.Counter()
def tick(eid,m):
    i=eid.find(m); return eid[:i] if i>0 else None
for l in open(p,encoding='utf-8'):
    r=json.loads(l); e=r['event']
    if e=='FOCUS_DECISION':
        t=tick(r['entry_id'],'-focus-'); focus.setdefault(t,[]).append(r['patch_id'])
        rs=r.get('reason') or ''
        reasons['applied' if 'applied at the next cadence tick' in rs else 'already focused' if 'already focused' in rs else 'lapsed' if 'lapsed' in rs else 'banked' if 'banked' in rs else rs[:40]]+=1
    elif e=='SHADOW_CHALLENGE':
        chal[tick(r['entry_id'],'-shadow-')].append(r)
    elif e=='SHADOW_PROMOTION':
        promo[tick(r['entry_id'],'-promote-')].append(r)
print('ticks with FOCUS_DECISION:',len(focus)); print('reasons',dict(reasons))
perday=collections.Counter(t[:10] for t in focus); print('days with >1 allocating tick:',{d:n for d,n in perday.items() if n>1})
prev=None; churn=[]; rows=[]
for t,f in focus.items():
    s=set(f)
    if prev is not None:
        ent,left=s-prev,prev-s; churn.append(len(ent)); rows.append((t,len(s),len(ent),len(left),sorted(ent),sorted(left)))
    prev=s
for t,n,a,b,ent,left in rows:
    if a or b: print(t,'k',n,'in',a,'out',b,ent,left)
print('focus churn per tick (entered): n',len(churn),'median',statistics.median(churn),'max',max(churn),'zero-churn ticks',sum(1 for c in churn if c==0))
# promotions per tick
pc=[len(promo.get(t,[])) for t in focus]
print('promotions total',sum(len(v) for v in promo.values()),'ticks with promotion',sum(1 for v in promo.values() if v),'max per tick',max(len(v) for v in promo.values()))
print('promotions with displaced named', sum(1 for v in promo.values() for r in v if r.get('displaced_patch_id')))
print('promotion ticks not in focus ticks', [t for t in promo if t not in focus])
print('promotions per allocating tick: median',statistics.median(pc),'zero',sum(1 for c in pc if c==0))
# challenges per tick, verdict text
cc=collections.Counter(len(chal.get(t,[])) for t in focus); print('challenges per allocating tick distribution',dict(cc))
v=collections.Counter()
for t,rs in chal.items():
    for r in rs:
        f=r['findings']
        m=re.search(r'comparator d: ([^;]+)',f)
        v[('d:'+(m.group(1)[:45] if m else 'none(pre-d)'))[:60]]+=1
for k,n in v.most_common(): print(n,k)
# d-era verdicts by date
dera=[(t,r['findings']) for t,rs in chal.items() for r in rs if 'comparator d' in r['findings']]
print('d-era challenges',len(dera),'first',dera[0][0] if dera else None)
print('d-era UNMEASURED',sum(1 for t,f in dera if 'UNMEASURED' in f),'BEATS',sum(1 for t,f in dera if ': BEATS' in f.split('(a)')[0]))
for t,rs in promo.items(): 
    for r in rs: print('PROMO',t,r['patch_id'],'over',r.get('displaced_patch_id'),'|',(r.get('findings') or '')[:90])
