import numpy as np
P=12; B=40; LOOKS=100; FP0=0.05; D=4
def truth(seed):
    r=np.random.default_rng(seed); g=np.zeros((B,P))
    base=r.uniform(0.0,0.02,P); hot=r.choice(P,3,replace=False); base[hot]=r.uniform(0.10,0.20,3)
    for b in range(B):
        if b%8==0 and b>0:
            cold=np.argmin(base); hotp=np.argmax(base); base[hotp],base[cold]=base[cold]+0.01,base[hotp]
        g[b]=base.copy()
    return g
def run(design,seed,kappa,shrink):
    g=truth(seed); r=np.random.default_rng(seed+1000)
    w=np.ones(P)/P; obs_hist=[]; gen_hist=[]; tot_g=0; tot_fp=0; pressure=np.zeros(P)
    for b in range(B):
        alloc=np.floor(w*LOOKS).astype(int)
        if design=='outer':
            sig=np.clip(g[b]+r.normal(0,0.04,P),0,None); half=np.floor(0.5*LOOKS*sig/sig.sum()).astype(int)
            alloc=np.floor(0.5*alloc).astype(int)+half
        # adaptive-reuse inflation: false-pass rate rises with how much the allocator leaned on held-out results for this patch
        fp_rate=np.clip(FP0*(1+kappa*pressure),0,0.6)
        genuine=r.binomial(alloc,np.clip(g[b],0,1)); fp=r.binomial(alloc,fp_rate)
        obs=genuine+fp; obs_hist.append(obs/np.maximum(alloc,1)); gen_hist.append(genuine/np.maximum(alloc,1))
        tot_g+=genuine.sum(); tot_fp+=fp.sum()
        if design=='nested':
            rate=obs_hist[-1]+1e-3; w_new=rate/rate.sum(); w=(1-shrink)*w_new+shrink/P
            pressure=0.7*pressure+0.3*(w*P)          # pressure = attention driven by held-out feedback
        else:
            if b>=D:
                rate=np.mean(gen_hist[-D-1:-1],axis=0)+1e-3; w=(1-shrink)*rate/rate.sum()+shrink/P
            pressure=np.zeros(P)                      # outer never queries the held-out
    return tot_g, tot_fp/max(tot_g+tot_fp,1)
print(f"{'kappa (held-out reuse inflation)':34s} {'NESTED genuine':>14s} {'NESTED FP%':>10s} {'OUTER genuine':>13s} {'OUTER FP%':>9s}")
for kappa in [0,1,2,4,8]:
    n=[run('nested',s,kappa,0.3) for s in range(60)]; o=[run('outer',s,kappa,0.5) for s in range(60)]
    print(f"{kappa:34d} {np.mean([x[0] for x in n]):14.1f} {100*np.mean([x[1] for x in n]):10.1f} {np.mean([x[0] for x in o]):13.1f} {100*np.mean([x[1] for x in o]):9.1f}")
