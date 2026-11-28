import numpy as np
rng=np.random.default_rng(11)
W=520  # 10y horizon per strategy
def capture(policy, n=4000):
    caps=[]
    for _ in range(n):
        hl=rng.lognormal(np.log(78),0.6)          # edge half-life, median 1.5y
        lam=np.log(2)/hl
        t_judge=rng.uniform(0,13)+1               # wait for batch + judged
        t1=max(30/8,4)+rng.uniform(0,4)           # paper precision (8 tr/wk) + slack
        t2=12                                     # pilot measurement
        t0=t_judge+t1+t2                          # live sizing starts
        alpha=lambda t: np.exp(-lam*t)            # decays from spawn
        total=np.trapezoid([alpha(t) for t in range(W)],dx=1)
        size=np.zeros(W); s=0.01                  # pilot = 1% of target during T2
        for w in range(W):
            t=w
            if t<t_judge+t1: size[w]=0.0
            elif t<t0: size[w]=0.01
            else:
                k=int((t-t0)//policy['R'])
                if policy['kind']=='mult': s_now=min(1.0,0.01*(policy['step']**(k+1)))
                elif policy['kind']=='kelly': s_now=[0.25,0.5,1.0][min(k,2)]
                elif policy['kind']=='instant': s_now=1.0
                size[w]=s_now
        got=np.trapezoid(size*np.array([alpha(t) for t in range(W)]),dx=1)
        caps.append(got/total)
    return np.median(caps)*100, np.percentile(caps,10)*100

pols={'BASE ×2 / quarterly reviews (T-R6 as ruled)':dict(kind='mult',step=2,R=13),
'×2 / monthly sizing reviews':dict(kind='mult',step=2,R=4),
'×4 / quarterly':dict(kind='mult',step=4,R=13),
'Evidence ramp 25/50/100% / quarterly':dict(kind='kelly',R=13),
'Evidence ramp 25/50/100% / monthly':dict(kind='kelly',R=4),
'Instant full size after pilot (upper bound)':dict(kind='instant',R=13)}
print(f"{'policy':48s} {'median % alpha captured':>24s} {'p10 %':>7s}")
for k,v in pols.items():
    m,p=capture(v); print(f"{k:48s} {m:24.1f} {p:7.1f}")
