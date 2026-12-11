"""CL-1407 / R-CL1407-1 step 1 (a): index values and focus per tick from the live fabric ledger. Usage: py -3.14 measure_ledger.py LEDGER. Writes no file: replay_options.py and measure_noise.py import extract()."""
import json,sys,collections,statistics as S

def extract(L):
    idx=collections.defaultdict(dict); foc=collections.defaultdict(list); tickday={}
    for line in open(L,encoding='utf-8'):
        try:r=json.loads(line)
        except Exception: continue
        e=r.get('event')
        if e=='INDEX_VALUE':
            t=r['entry_id'].split('-idx-')[0]; idx[t][r['patch_id']]=r['expected_value']; tickday[t]=r['recorded_on']
        elif e=='FOCUS_DECISION':
            t=r['entry_id'].split('-focus-')[0]; foc[t].append(r['patch_id'])
    ticks=sorted(idx, key=lambda t:(tickday[t],t))
    return {'ticks':ticks,'idx':{t:idx[t] for t in ticks},'foc':{t:foc.get(t,[]) for t in ticks},'day':tickday}

if __name__=='__main__':
    X=extract(sys.argv[1]); ticks=X['ticks']; idx=X['idx']; foc=X['foc']
    print('ticks',len(ticks),ticks[0],ticks[-1])
    npatch=[len(idx[t]) for t in ticks]; print('patches/tick min/med/max',min(npatch),S.median(npatch),max(npatch))
    churn=[];prev=None
    for t in ticks:
        f=set(foc.get(t,[]))
        if prev is not None and f and prev: churn.append(len(f-prev))
        if f: prev=f
    print('focus entrants per tick: n',len(churn),'mean',round(S.mean(churn),2),'median',S.median(churn),'max',max(churn), 'zero-share',round(sum(1 for c in churn if c==0)/len(churn),2))
    allv=[v for t in ticks for v in idx[t].values()]
    q=S.quantiles(allv,n=10); print('index deciles',[round(x,3) for x in q], 'min',round(min(allv),3),'max',round(max(allv),3))
    # rank-8 gap: distance between 8th and 9th
    gaps=[]
    for t in ticks:
        v=sorted(idx[t].values(),reverse=True)
        if len(v)>8: gaps.append((v[7]-v[8])/v[7] if v[7] else 0)
    print('rel gap 8th-9th median',round(S.median(gaps),4),'share<0.15',round(sum(1 for g in gaps if g<0.15)/len(gaps),2))
    
