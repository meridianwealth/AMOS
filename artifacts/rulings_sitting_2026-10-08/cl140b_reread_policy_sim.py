# CL-140(b) break-test: what should happen to a passed cell after its first (verdict) read?
# Worlds (daily bars after the first read, T=750 ~ 3 years):
#   TRUE    edge Sharpe 1.0 all along           -> want: kept
#   LUCKY   null (no edge) that passed read 1    -> want: revoked
#   DECAYED edge Sharpe 1.0 that dies at bar 250 -> want: revoked soon after 250
#   WEAK    edge Sharpe 0.5                      -> want: kept (CL-65: don't lose real edges)
# Returns come from positions held H=5 bars (overlapping) -> MA(4) autocorrelation, which is what an
# embargo exists for. Policies, each revoking on its own rule:
#   A DAILY     re-judge every bar on the latest 250-bar window, revoke on fail (t<1.645)   (today)
#   B EMBARGO   re-judge only after a fresh 250-bar block + 5-bar embargo, revoke on fail
#   C NONE      never re-judge
#   D SEQUENTIAL accumulate all bars since the verdict; revoke only when an anytime-valid upper
#               confidence bound on the Sharpe falls below the SESOI (0.25 annual) - Robbins mixture
import numpy as np
rng=np.random.default_rng(20261008)
T,W,H,E,REPS=750,250,5,5,1500
SD=0.01; ann=np.sqrt(252)
def series(kind):
    z=rng.standard_normal(T+H)*SD/np.sqrt(H)
    r=np.convolve(z,np.ones(H),'valid')[:T]          # overlapping-hold returns, MA(H-1)
    mu=np.zeros(T)
    if kind=='TRUE': mu[:]=1.0*SD/ann
    if kind=='WEAK': mu[:]=0.5*SD/ann
    if kind=='DECAYED': mu[:250]=1.0*SD/ann
    return r+mu
def t(x): return x.mean()/x.std(ddof=1)*np.sqrt(len(x))
def A(x):
    for e in range(W,T,1):
        if t(x[e-W:e])<1.645: return e
    return None
def B(x):
    e=W+E
    while e<=T:
        if t(x[e-W:e])<1.645: return e
        e+=W+E
    return None
def D(x,alpha=0.05,rho=50.0,sesoi=0.25):
    # long-run variance with H overlap: inflate by H (MA(H-1) of equal weights)
    s2=x.var()*H; cs=np.cumsum(x)
    for n in range(20,T+1):
        bound=np.sqrt(s2*(n+rho)*(np.log((n+rho)/rho)+2*np.log(1/alpha)))/n
        ucb=cs[n-1]/n+bound
        if ucb < sesoi*SD/ann: return n
    return None
pol={'A daily':A,'B embargo':B,'C none':lambda x:None,'D sequential':D}
print(f'{"policy":14s}'+''.join(f'{k:>22s}' for k in ('TRUE kept','WEAK kept','LUCKY revoked','DECAYED revoked(bar)')))
for name,f in pol.items():
    res={}
    for kind in ('TRUE','WEAK','LUCKY','DECAYED'):
        out=[f(series(kind)) for _ in range(REPS//(3 if name=='A daily' else 1))]
        rev=[o for o in out if o is not None]
        if kind in('TRUE','WEAK'): res[kind]=f'{1-len(rev)/len(out):.2f}'
        elif kind=='LUCKY': res[kind]=f'{len(rev)/len(out):.2f}'
        else:
            late=[o for o in rev if o>250]
            res[kind]=f'{len(late)/len(out):.2f} (med {int(np.median(late)) if late else "-"})'
    print(f'{name:14s}'+''.join(f'{res[k]:>22s}' for k in ('TRUE','WEAK','LUCKY','DECAYED')))
# PLANT: embargo 0 with overlapping holds -> adjacent windows share positions; B with E=0 must not look better than B

# E SPRT (Wald 1945): H1 edge = s1 annual Sharpe vs H0 edge = 0, known long-run variance; revoke when the
# log-likelihood ratio crosses the H0 boundary log(beta/(1-alpha)); once it crosses the H1 boundary the
# cell is CONFIRMED and monitoring continues from zero (so a later decay can still be caught).
def make_E(s1,alpha=0.05,beta=0.10):
    lo=np.log(beta/(1-alpha)); hi=np.log((1-beta)/alpha)
    def E(x):
        s2=x.var()*H; m1=s1*SD/ann; llr=0.0
        for n in range(T):
            llr+= (m1*x[n]-m1*m1/2)/s2
            if llr<=lo: return n+1
            if llr>=hi: llr=0.0
        return None
    return E
print()
for s1 in (0.5,1.0):
    f=make_E(s1); res={}
    for kind in ('TRUE','WEAK','LUCKY','DECAYED'):
        out=[f(series(kind)) for _ in range(REPS)]
        rev=[o for o in out if o is not None]
        if kind in('TRUE','WEAK'): res[kind]=f'{1-len(rev)/len(out):.2f}'
        elif kind=='LUCKY': res[kind]=f'{len(rev)/len(out):.2f} (med {int(np.median(rev)) if rev else "-"})'
        else:
            late=[o for o in rev if o>250]
            res[kind]=f'{len(late)/len(out):.2f} (med {int(np.median(late)) if late else "-"})'
    print(f'E sprt s1={s1:<4}'+''.join(f'{res[k]:>22s}' for k in ('TRUE','WEAK','LUCKY','DECAYED')))
# PLANT: ignore the overlap (variance without the H inflation) -> must revoke TRUE edges far more often
def E_bad(x,s1=0.5,alpha=0.05,beta=0.10):
    lo=np.log(beta/(1-alpha)); hi=np.log((1-beta)/alpha); s2=x.var(); m1=s1*SD/ann; llr=0.0
    for n in range(T):
        llr+=(m1*x[n]-m1*m1/2)/s2
        if llr<=lo: return n+1
        if llr>=hi: llr=0.0
    return None
out=[E_bad(series('TRUE')) for _ in range(REPS)]
print('PLANT overlap ignored, s1=0.5: TRUE kept',f'{1-sum(o is not None for o in out)/len(out):.2f}')
