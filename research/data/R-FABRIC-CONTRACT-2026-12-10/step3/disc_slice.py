# DISCIPLINE helper: shadow slice as share of the day's L0 looks; rotation coverage; frontier size (read-only)
import json,sys,collections,statistics
looks=collections.defaultdict(collections.Counter); shadow={}; idx=collections.defaultdict(set); focus=collections.defaultdict(set)
for l in open(sys.argv[1],encoding='utf-8'):
    r=json.loads(l); d=r['recorded_on']; e=r['event']
    if e=='LOOK' and r.get('stage')=='sentinel': looks[d][r['patch_id']]+=1
    elif e=='SHADOW_CHALLENGE': shadow.setdefault(d,[]).append(r['patch_id'])
    elif e=='INDEX_VALUE': idx[d].add(r['patch_id'])
    elif e=='FOCUS_DECISION': focus[d].add(r['patch_id'])
share=[]
for d,ps in shadow.items():
    tot=sum(looks[d].values())
    if tot: share.append(sum(looks[d][p] for p in set(ps))/tot)
print('days with shadow',len(shadow),'shadow share of L0 looks: median %.4f min %.4f max %.4f'%(statistics.median(share),min(share),max(share)))
print('days share>=0.10:',sum(1 for s in share if s>=0.10))
allsh=[p for ps in shadow.values() for p in ps]; c=collections.Counter(allsh)
print('distinct shadow patches',len(c),'top',c.most_common(6))
nonfocus=set().union(*[idx[d]-focus[d] for d in idx if d>='2026-09-18'])
print('patches ever non-focus since 09-18',len(nonfocus),'never challenged since 09-18',len(nonfocus-set(p for d,ps in shadow.items() if d>='2026-09-18' for p in ps)))
print('patches indexed per day (last)',len(idx['2026-12-10']),'focus',len(focus['2026-12-10']))
days=[d for d in sorted(idx) if d>='2026-09-18']
always=set.intersection(*[idx[d]-focus[d] for d in days])
ch=set(p for d,ps in shadow.items() if d>='2026-09-18' for p in ps)
print('patches passive (indexed, not focused) on all',len(days),'days since 09-18:',len(always),'of which challenged at least once:',len(always&ch))
print('never-challenged always-passive:',sorted(always-ch))
