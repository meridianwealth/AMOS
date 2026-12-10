# DISCIPLINE helper: focus churn per CALENDAR DAY (last allocating tick of each day vs previous day's), promotions per day (read-only)
import json,sys,collections,statistics
focus=collections.OrderedDict(); promo=collections.Counter()
for l in open(sys.argv[1],encoding='utf-8'):
    r=json.loads(l)
    if r['event']=='FOCUS_DECISION':
        t=r['entry_id'].split('-focus-')[0]; focus.setdefault(t,set()).add(r['patch_id'])
    elif r['event']=='SHADOW_PROMOTION': promo[r['recorded_on']]+=1
last={}
for t,s in focus.items(): last[t[:10]]=s
days=sorted(last); ch=[]
for a,b in zip(days,days[1:]): ch.append(len(last[b]-last[a]))
print('day transitions',len(ch),'entered per day: median',statistics.median(ch),'max',max(ch),'zero-churn days',sum(1 for c in ch if c==0),'dist',dict(sorted(collections.Counter(ch).items())))
pd=[promo.get(d,0) for d in days]
print('promotions per day: total',sum(pd),'median',statistics.median(pd),'max',max(pd),'days with 0',sum(1 for x in pd if x==0),'of',len(pd))
s=[d for d in days if d>='2026-09-18']; ch2=[len(last[b]-last[a]) for a,b in zip(s,s[1:])]
print('since 09-18 (one tick/day): transitions',len(ch2),'median',statistics.median(ch2),'max',max(ch2),'zero',sum(1 for c in ch2 if c==0))
