import numpy as np
rng=np.random.default_rng(21)
W=52*3  # weekly obs, 3 years; measure on last 52 with rolling betas re-estimated each year
def world(n=40, sector_load=0.6, crowd=0.0, seed=0):
    r=np.random.default_rng(seed)
    mkt=r.normal(0,0.02,W); sec=r.normal(0,0.015,W); crowdf=r.normal(0,0.012,W)
    beta=r.uniform(0.6,1.4,n); sload=sector_load*r.uniform(0.5,1.5,n)
    picks=np.arange(n//2)              # the family's selected set = first half
    R=np.zeros((W,n))
    for i in range(n):
        eps=r.normal(0,0.02,W)
        c=crowd*crowdf if i in picks else 0.0   # crowding: picks share an extra common factor
        # betas drift over time (time-varying loadings)
        drift=np.linspace(0,r.uniform(-0.3,0.3),W)
        R[:,i]=(beta[i]+drift)*mkt+sload[i]*sec+c+eps
    return R,mkt,sec,picks
def resid(R,mkt,sec,rolling=True):
    W,n=R.shape; E=np.zeros_like(R)
    X=np.column_stack([np.ones(W),mkt,sec])
    for i in range(n):
        if rolling:
            for y in range(3):
                sl=slice(52*y,52*(y+1)); b=np.linalg.lstsq(X[sl],R[sl,i],rcond=None)[0]; E[sl,i]=R[sl,i]-X[sl]@b
        else:
            b=np.linalg.lstsq(X,R[:,i],rcond=None)[0]; E[:,i]=R[:,i]-X@b
    return E
def pairmean(M,idx):
    C=np.corrcoef(M[-52:,idx].T); iu=np.triu_indices(len(idx),1); return C[iu].mean()
def measure(R,mkt,sec,picks,method):
    n=R.shape[1]; others=np.array([i for i in range(n) if i not in picks])
    if method=='raw':      return pairmean(R,picks)
    if method=='resid_static':   E=resid(R,mkt,sec,False); return pairmean(E,picks)
    if method=='resid_rolling':  E=resid(R,mkt,sec,True);  return pairmean(E,picks)
    if method=='resid_rolling_vs_neutral': E=resid(R,mkt,sec,True); return pairmean(E,picks)-pairmean(E,others)
cases={'A: sector co-movement, NO crowding':dict(sector_load=0.8,crowd=0.0),
       'B: sector + planted crowding':dict(sector_load=0.8,crowd=1.0),
       'C: pure noise':dict(sector_load=0.0,crowd=0.0),
       'D: no sector, crowding only':dict(sector_load=0.0,crowd=1.0)}
methods=['raw','resid_static','resid_rolling','resid_rolling_vs_neutral']
print(f"{'case':38s}"+''.join(f"{m:>26s}" for m in methods))
for name,cfg in cases.items():
    vals={m:[] for m in methods}
    for s in range(60):
        R,mkt,sec,picks=world(seed=s,**cfg)
        for m in methods: vals[m].append(measure(R,mkt,sec,picks,m))
    print(f"{name:38s}"+''.join(f"{np.mean(vals[m]):13.3f} ±{np.std(vals[m]):5.3f}    " for m in methods))
