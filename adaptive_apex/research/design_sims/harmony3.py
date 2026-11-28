import numpy as np
# EXTENSIVE end-to-end MC: fabric -> creation -> testing -> learning, with per-loop AND collective checks.
P,F=30,11
def sim(cfg,seed,PH=24):
    r=np.random.default_rng(seed)
    true=np.zeros((F,P)); halflife=r.choice([3,6,12],F)        # family rotation half-lives (phases)
    for f in range(F):
        hot=r.choice(P,4,replace=False); true[f,hot]=r.uniform(0.25,0.6,4)
    crowded=set(r.choice(P,10,replace=False)); seeded=set(range(4))
    known=np.full((F,P),np.nan)
    for f in seeded: known[f]=np.clip(true[f]+r.normal(0,0.15,P)+np.array([0.25 if p in crowded else 0 for p in range(P)]),0,1)
    cred=np.zeros((F,P)); tried=np.zeros((F,P),bool); att=np.zeros((F,P)); pending=[]
    # testing state
    paper=set(); pilot=set(); live={}   # live: (f,p)->phases alive
    K=dict(spawn=0,gen_pass=0,fp_pass=0,gen_live=0,fp_live=0,retired_genuine=0,retired_fp=0,wasted=0,
           cov=[],acc=[],credit_used=0,credit_skipped=0,multi_ok=0,multi_bad=0,pilots_max=0,time_to_first_live=None)
    budget=cfg['budget']
    for ph in range(PH):
        # rotation per family by its half-life
        for f in range(F):
            if ph>0 and ph%halflife[f]==0:
                h=np.argmax(true[f]); c=np.argmin(true[f]); true[f,h],true[f,c]=0.0,r.uniform(0.25,0.6)
        # matured learning arrives; P-R41: only if maturation < halflife
        for m in list(pending):
            if m[0]<=ph:
                f,p=m[1],m[2]
                if cfg['learn'] and (not cfg['p41'] or cfg['maturation']<halflife[f]):
                    cred[f,p]=0.7*cred[f,p]+(1 if m[3] else -1); K['credit_used']+=1
                else: K['credit_skipped']+=1
                pending.remove(m)
        prior=np.where(np.isnan(known),0.12,known)
        idx=prior+0.25*np.tanh(cred/2)
        cells=[(f,p) for f in range(F) for p in range(P)]
        chosen=sorted(cells,key=lambda c:-idx[c])[:budget]
        if cfg['coverage']:
            for f in [f for f in range(F) if not tried[f].any()]:
                p=int(np.nanargmax(prior[f])); 
                if (f,p) not in chosen: chosen[-1]=(f,p)
        K['acc'].append(np.corrcoef(idx.ravel(),true.ravel())[0,1])
        # creation
        for (f,p) in chosen:
            K['spawn']+=1; tried[f,p]=True
            known[f,p]=np.clip(true[f,p]+r.normal(0,0.15)+(0.25 if p in crowded else 0),0,1); att[f,p]=0.7*att[f,p]+0.3
            genuine=r.random()<true[f,p]
            fp_rate=0.05*(1+cfg['kappa']*att[f,p]*(1 if cfg['chase'] else 0))
            passed=genuine or (r.random()<fp_rate)
            if not passed: K['wasted']+=1; continue
            K['gen_pass' if genuine else 'fp_pass']+=1
            paper.add((f,p,ph,genuine))
            if cfg['chase']: cred[f,p]+=1
            else: pending.append((ph+cfg['maturation'],f,p,genuine))
        # testing: paper -> pilot (T-R3 ~1 phase) -> live; FP contained by size; genuine decays with rotation
        for s in list(paper):
            f,p,ph0,g=s
            if ph-ph0>=1 and len(pilot)<cfg['pilots']:
                pilot.add(s); paper.remove(s)
        K['pilots_max']=max(K['pilots_max'],len(pilot))
        for s in list(pilot):
            f,p,ph0,g=s
            if ph-ph0>=2:
                pilot.remove(s); live[s]=0
                K['gen_live' if g else 'fp_live']+=1
                if K['time_to_first_live'] is None: K['time_to_first_live']=ph
        for s in list(live):
            f,p,ph0,g=s; live[s]+=1
            dead = (true[f,p]==0) if g else True   # genuine dies when its cell rotates; FP dies via stop-outs (contained)
            if dead and (not g or r.random()<0.5):
                K['retired_genuine' if g else 'retired_fp']+=1; del live[s]
        K['cov'].append(tried.any(axis=1).mean())
    K['live_end_genuine']=sum(1 for s in live if s[3]); K['live_end_fp']=sum(1 for s in live if not s[3])
    return K
base=dict(learn=True,coverage=True,maturation=2,chase=False,kappa=4,p41=True,budget=30,pilots=40)
variants={
 'FULL DESIGN v5/v24/v4 + P-R41':base,
 'no P-R41 (credits applied regardless of timing)':{**base,'p41':False},
 'no learning at all':{**base,'learn':False},
 'chasing (no maturation)':{**base,'chase':True},
 'no coverage quota':{**base,'coverage':False},
 'pilot slots halved (20)':{**base,'pilots':20},
 'budget doubled (60 spawns/phase)':{**base,'budget':60},
}
hdr=f"{'variant':46s} {'spawns':>6s} {'gen pass':>8s} {'fp pass':>7s} {'gen live':>8s} {'fp live':>7s} {'live@end g/fp':>13s} {'fam cov@6':>9s} {'idx acc':>7s} {'1st live':>8s} {'credits used/skip':>17s}"
print(hdr)
for n,c in variants.items():
    R=[sim(c,s) for s in range(50)]; g=lambda k:np.mean([x[k] for x in R])
    print(f"{n:46s} {g('spawn'):6.0f} {g('gen_pass'):8.1f} {g('fp_pass'):7.1f} {g('gen_live'):8.1f} {g('fp_live'):7.1f} {g('live_end_genuine'):6.1f}/{g('live_end_fp'):5.1f} {np.mean([x['cov'][5] for x in R]):9.2f} {np.mean([x['acc'][-1] for x in R]):7.2f} {np.mean([x['time_to_first_live'] or 0 for x in R]):8.1f} {g('credit_used'):8.0f}/{g('credit_skipped'):6.0f}")
