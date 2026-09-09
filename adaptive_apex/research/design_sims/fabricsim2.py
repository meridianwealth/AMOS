import numpy as np
P=16; T=400; BUDGET=1000.0; C0,C1,C2=1.0,10.0,100.0
def truth(seed):
    r=np.random.default_rng(seed); g=np.zeros((T,P)); base=r.uniform(0.0,0.01,P)
    hot=r.choice(P,3,replace=False); base[hot]=r.uniform(0.08,0.15,3)
    for t in range(T):
        if t%100==0 and t>0: c=np.argmin(base); h=np.argmax(base); base[h],base[c]=base[c]+0.005,base[h]
        g[t]=base
    return g
def run(cfg,seed):
    g=truth(seed); r=np.random.default_rng(seed+7)
    # evidence store: recency-weighted (MVT) or cumulative (sticky) estimate per patch
    est=np.full(P,0.03); n_eff=np.ones(P)*2.0
    l1_last=np.zeros(P,bool); finds=0; waste=0; total_L2=0; shadow_finds=0
    shifts=[t for t in range(1,T) if t%100==0]; pending={s:None for s in shifts}
    lam=0.9 if cfg['mvt'] else 1.0   # forgetting factor: MVT forgets, sticky never
    for t in range(T):
        spend=0.0
        if cfg['sentinel']:
            s0=g[t]+r.normal(0,0.05,P); spend+=P*C0
            est=(lam*n_eff*est+0.5*np.clip(s0,0,None))/(lam*n_eff+0.5); n_eff=lam*n_eff+0.5
        idx=est.copy()
        if cfg['uniform']: idx=r.permutation(P).astype(float)   # round-robin-ish
        order=np.argsort(-idx)
        # L1 on the next tier of candidates (cost 10 each): top 6 by index
        l1=order[:6]
        if cfg['sentinel']:
            s1=g[t,l1]+r.normal(0,0.02,len(l1)); spend+=len(l1)*C1
            est[l1]=(lam*n_eff[l1]*est[l1]+2.0*np.clip(s1,0,None))/(lam*n_eff[l1]+2.0); n_eff[l1]=lam*n_eff[l1]+2.0
        # L2 looks: eligible = had L1 last tick (one level per tick) or burst
        looks=int((BUDGET-spend)//C2)
        shadow_k=int(round(cfg['shadow']*looks)); main_k=looks-shadow_k
        avg=est.mean()
        elig=[p for p in np.argsort(-est) if l1_last[p] or (cfg['burst'] and est[p]>3*avg)]
        if cfg['uniform']: elig=list(r.permutation(P))
        chosen=elig[:main_k]
        for p in chosen:
            f=r.binomial(1,min(g[t,p],1)); finds+=f; total_L2+=1
            if g[t,p]<0.02: waste+=1
            est[p]=(lam*n_eff[p]*est[p]+5.0*f)/(lam*n_eff[p]+5.0); n_eff[p]=lam*n_eff[p]+5.0
        outside=[p for p in range(P) if p not in chosen]
        for p in r.choice(outside,min(shadow_k,len(outside)),replace=False):
            f=r.binomial(1,min(g[t,p],1)); finds+=f; shadow_finds+=f; total_L2+=1
            if g[t,p]<0.02: waste+=1
            est[p]=(lam*n_eff[p]*est[p]+5.0*f)/(lam*n_eff[p]+5.0); n_eff[p]=lam*n_eff[p]+5.0
        l1_last=np.zeros(P,bool); l1_last[l1]=True
        for s in shifts:
            if t>=s and pending[s] is None:
                top=set(np.argsort(g[t])[-3:]); 
                if len(top & set(chosen))>=2: pending[s]=t-s
    dd=[v for v in pending.values() if v is not None]
    return finds, waste/max(total_L2,1), (np.mean(dd) if dd else np.nan), shadow_finds/max(finds,1)
locked=dict(uniform=False,sentinel=True,shadow=0.10,mvt=True,burst=True)
variants={'LOCKED DESIGN v2':locked,'no shadow slice':{**locked,'shadow':0.0},'no MVT (sticky, never forgets)':{**locked,'mvt':False},
'no sentinel (finds only)':{**locked,'sentinel':False},'no burst lane':{**locked,'burst':False},'uniform round-robin (no index)':{**locked,'uniform':True,'shadow':0.0}}
print(f"{'variant':34s} {'finds/1.6y':>10s} {'wasted L2 %':>11s} {'rotation detect (ticks)':>24s} {'shadow share %':>14s}")
for n,c in variants.items():
    res=[run(c,s) for s in range(40)]
    print(f"{n:34s} {np.mean([x[0] for x in res]):10.1f} {100*np.mean([x[1] for x in res]):11.1f} {np.nanmean([x[2] for x in res]):24.1f} {100*np.mean([x[3] for x in res]):14.1f}")
