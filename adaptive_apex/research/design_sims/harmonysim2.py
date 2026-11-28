import numpy as np
P,F,PH=24,11,16
def sim(cfg,seed):
    r=np.random.default_rng(seed)
    true=np.zeros((F,P))
    for f in range(F):
        hot=r.choice(P,4,replace=False); true[f,hot]=r.uniform(0.25,0.6,4)
    seeded=set(range(4))                                  # only 4 families have tier-1/2 seeds
    known=np.full((F,P),np.nan); 
    for f in seeded: known[f]=np.clip(true[f]+r.normal(0,0.15,P),0,1)
    cred=np.zeros((F,P)); tried=np.zeros((F,P),bool); pending=[]
    out=dict(gen=0,fp=0,wasted=0,cov=[],acc=[],late=0)
    budget=25
    for ph in range(PH):
        if ph%5==4:                                        # rotation: one hot cell per family goes cold, a cold one heats
            for f in range(F):
                h=np.argmax(true[f]); c=np.argmin(true[f]); true[f,h],true[f,c]=0.0,r.uniform(0.25,0.6)
        for m in list(pending):
            if m[0]<=ph:
                cred[m[1],m[2]]=0.7*cred[m[1],m[2]]+(1 if m[3] else -1); pending.remove(m)
        prior=np.where(np.isnan(known),0.12,known)         # unseen cells carry a weak prior
        idx=prior+(0.25*np.tanh(cred/2) if cfg['learn'] else 0)
        cells=[(f,p) for f in range(F) for p in range(P)]
        chosen=sorted(cells,key=lambda c:-idx[c])[:budget]
        if cfg['coverage']:
            for f in [f for f in range(F) if not tried[f].any()]:
                p=int(np.argmax(prior[f])) if not np.isnan(known[f]).all() else int(r.integers(P))
                if (f,p) not in chosen: chosen[-1]=(f,p)
        out['acc'].append(np.corrcoef(idx.ravel(),true.ravel())[0,1])
        for (f,p) in chosen:
            tried[f,p]=True
            known[f,p]=np.clip(true[f,p]+r.normal(0,0.15),0,1)   # a look measures presence
            genuine=r.random()<true[f,p]; passed=genuine or (r.random()<0.05)
            if not passed: out['wasted']+=1; continue
            out['gen'+('' if genuine else '')]=out['gen']+(1 if genuine else 0); out['fp']+=(0 if genuine else 1)
            if cfg['chase']: cred[f,p]+=1                        # immediate credit incl. false passes
            else: pending.append((ph+cfg['maturation'],f,p,genuine))
        out['cov'].append(tried.any(axis=1).mean())
    return out
base=dict(learn=True,coverage=True,maturation=2,chase=False)
variants={'FULL DESIGN':base,'no learning loops':{**base,'learn':False},'learning without maturation (chasing)':{**base,'chase':True},'no coverage quota':{**base,'coverage':False},'maturation too slow (4 phases)':{**base,'maturation':4}}
print(f"{'variant':40s} {'genuine':>8s} {'FP':>5s} {'wasted':>7s} {'fam cov @ph4':>13s} {'fam cov @ph8':>13s} {'index acc @end':>15s}")
for n,c in variants.items():
    R=[sim(c,s) for s in range(40)]
    g=lambda k:np.mean([x[k] for x in R])
    print(f"{n:40s} {g('gen'):8.1f} {g('fp'):5.1f} {g('wasted'):7.1f} {np.mean([x['cov'][3] for x in R]):13.2f} {np.mean([x['cov'][7] for x in R]):13.2f} {np.mean([x['acc'][-1] for x in R]):15.2f}")
