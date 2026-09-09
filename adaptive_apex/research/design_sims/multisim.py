import numpy as np
# Simplicity gate: does "multi-asset must beat the 1/N basket of its single-asset versions" behave?
# World: bucket of N instruments, T held-out days. Each has a TS signal with edge e_ts (same rule on each).
# Cross-sectional info strength e_cs: signal ranks predict RELATIVE returns. Multi rule = long top-k by signal (long-only).
def run(e_ts, e_cs, N=10, T=750, k=3, seeds=200, cost=0.0005):
    acc=0; sr_m=[]; sr_b=[]
    for s in range(seeds):
        r=np.random.default_rng(s)
        sig=r.normal(0,1,(T,N))
        mkt=r.normal(0,0.01,(T,1))
        ret=mkt+ e_ts*0.01*np.sign(sig) + e_cs*0.01*(sig-sig.mean(1,keepdims=True)) + r.normal(0,0.012,(T,N))
        # singles: long when signal>0 (long-only), else flat
        pos_s=(sig>0).astype(float)
        pnl_s=(pos_s*ret - cost*np.abs(np.diff(np.vstack([np.zeros((1,N)),pos_s]),axis=0))).mean(1)  # 1/N basket of singles
        # multi: long top-k by signal, equal weight, long-only
        rank=np.argsort(-sig,axis=1); pos_m=np.zeros((T,N))
        for t in range(T): pos_m[t,rank[t,:k]]=1.0/k
        pnl_m=(pos_m*ret).sum(1) - cost*np.abs(np.diff(np.vstack([np.zeros((1,N)),pos_m]),axis=0)).sum(1)
        srm=pnl_m.mean()/pnl_m.std()*np.sqrt(252); srb=pnl_s.mean()/pnl_s.std()*np.sqrt(252)
        sr_m.append(srm); sr_b.append(srb)
        # gate: multi accepted only if it beats basket by a margin (0.15 SR) — declared prior
        acc+= srm>srb+0.15
    return np.mean(sr_m),np.mean(sr_b),acc/seeds
print(f"{'world':44s} {'SR multi':>9s} {'SR 1/N singles':>15s} {'multi accepted %':>17s}")
for name,ets,ecs in [('A: TS edge only, no cross-sectional info',0.3,0.0),('B: TS edge + real cross-sectional edge',0.3,0.3),('C: no edge at all (null)',0.0,0.0),('D: cross-sectional edge only',0.0,0.3)]:
    m,b,a=run(ets,ecs); print(f"{name:44s} {m:9.2f} {b:15.2f} {100*a:17.0f}")
