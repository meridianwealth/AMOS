# CL-26 break-test: does a per-fold-sign door add discrimination beyond a held-out window?
import numpy as np
rng=np.random.default_rng(20261007)
DEV,HOLD,F,M,REPS=1000,250,5,10,4000
def sh(x): return x.mean()/x.std()*np.sqrt(252)
def world(kind):
    # best of M variants on dev (selection), returns (dev, hold) of the winner
    best=None
    for _ in range(M):
        s=0.0 if kind=='null' else None
        d=rng.standard_normal(DEV+HOLD)*0.01
        if kind=='stable': d+=0.01*0.8/np.sqrt(252)
        if kind=='episodic':   # edge only in one dev fold, gone after
            k=rng.integers(F); a=k*DEV//F; d[a:a+DEV//F]+=0.01*3.0/np.sqrt(252)
        if kind=='decayed':   # edge across dev, dies at the holdout
            d[:DEV]+=0.01*0.8/np.sqrt(252)
        if best is None or sh(d[:DEV])>sh(best[:DEV]): best=d
    return best[:DEV],best[DEV:]
def judge(dev,hold,door,need=3):
    ok = sh(dev)>1.0 and hold.mean()/hold.std()*np.sqrt(len(hold))>1.65
    if door:
        pos=sum(f.mean()>0 for f in np.array_split(dev,F)); ok = ok and pos>=need
    return ok
for plant in (False,True):
  print('PLANT shuffle fold order' if plant else 'REAL')
  for kind in ('null','episodic','decayed','stable'):
    a=b=0
    for _ in range(REPS//4):
        dv,hd=world(kind)
        if plant: dv=rng.permutation(dv)
        a+=judge(dv,hd,False); b+=judge(dv,hd,True)
    n=REPS//4; print(f'  {kind:9s} pass no-door {a/n:.3f}  with >=3/5 door {b/n:.3f}')
print('STRICTER DOORS (REAL)')
for need in (4,5):
  for kind in ('null','episodic','decayed','stable'):
    a=b=0;n=1000
    for _ in range(n):
        dv,hd=world(kind); a+=judge(dv,hd,False); b+=judge(dv,hd,True,need)
    print(f'  need {need}/5 {kind:9s} no-door {a/n:.3f} door {b/n:.3f}')
