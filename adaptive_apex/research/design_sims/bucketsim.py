import numpy as np
# SIM 1: conditional vs static timeframe labels, planted vol regimes
# Instrument: viable at bar b when per-bar vol * edge_share > cost(b). Vol regime switches.
def sim1(policy, n=300, T=520, seed0=0):
    res=[]
    for s in range(n):
        r=np.random.default_rng(seed0+s)
        base_vol=r.uniform(0.008,0.02)            # daily vol
        cost=r.uniform(0.0004,0.0012)             # per-trade cost (pessimistic)
        edge_share=0.15                           # fraction of per-bar vol an edge can capture
        bars={'1h':1/24,'4h':1/6,'1d':1.0}        # bar length in days
        regime=1.0; lab={b:None for b in bars}; hcount=0
        spawn_ok=0; spawn_doomed=0; missed=0; flaps=0
        for t in range(T):                        # weekly ticks
            if r.random()<0.04: regime=r.choice([0.6,1.0,1.8,2.6])   # vol regime shifts
            vol=base_vol*regime
            for b,frac in bars.items():
                bar_vol=vol*np.sqrt(frac)
                viable=bar_vol*edge_share>cost
                if policy=='static':
                    if t==0: lab[b]=viable
                elif policy=='conditional':
                    cur=lab[b]
                    margin=bar_vol*edge_share/cost
                    if cur is None: lab[b]=viable
                    elif cur and margin<0.85: lab[b]=False; flaps+=1
                    elif (not cur) and margin>1.15: lab[b]=True; flaps+=1
                # spawning attempt arrives with prob .05 per bar per tick
                if r.random()<0.05:
                    if lab[b]:
                        if viable: spawn_ok+=1
                        else: spawn_doomed+=1
                    else:
                        if viable: missed+=1
        res.append((spawn_ok,spawn_doomed,missed,flaps))
    a=np.array(res,float).mean(0)
    return a
print("SIM 1 — timeframe labels under planted vol regimes (300 truths, 10y weekly)")
print(f"{'policy':14s} {'good spawns':>11s} {'doomed let through':>18s} {'viable refused':>14s} {'label changes':>13s}")
for p in ['static','conditional']:
    a=sim1(p)
    print(f"{p:14s} {a[0]:11.1f} {a[1]:18.1f} {a[2]:14.1f} {a[3]:13.1f}")

# SIM 2: grid explosion — false-discovery share vs grid size, with and without shrinkage
def sim2(grid_sizes, shrink, n=200, looks=800, seed0=99):
    out=[]
    for G in grid_sizes:
        fps=[]
        for s in range(n):
            r=np.random.default_rng(seed0+s)
            true=np.zeros(G); k=max(1,G//40); hot=r.choice(G,k,replace=False); true[hot]=r.uniform(0.06,0.12,k)
            a=np.ones(G); b=np.ones(G)*20
            found_true=0; found_false=0
            for _ in range(looks):
                post=a/(a+b)
                if shrink: post=0.6*post+0.4*post.mean()          # shrink toward grand mean
                p=int(np.argmax(post+r.normal(0,0.01,G)))
                hit=r.binomial(1,true[p]+0.02)                    # 2% false-find rate everywhere
                a[p]+=hit; b[p]+=1-hit
                if hit: 
                    if true[p]>0: found_true+=1
                    else: found_false+=1
            fps.append(found_false/max(found_true+found_false,1))
        out.append(np.mean(fps))
    return out
gs=[24,96,384,1536]
ns=sim2(gs,False); ss=sim2(gs,True)
print("\nSIM 2 — false-discovery share as the bucket grid grows (planted 1-in-40 hot)")
print(f"{'grid size':>9s} {'no shrinkage':>13s} {'with shrinkage':>14s}")
for g,x,y in zip(gs,ns,ss): print(f"{g:9d} {100*x:12.1f}% {100*y:13.1f}%")
