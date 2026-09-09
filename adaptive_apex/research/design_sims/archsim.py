import numpy as np, itertools
# Architecture-level MC: designs differ in structural safeguards; faults are injected; a goal function scores them.
# Goal ambiguity check: does the best design change across plausible goal weightings? (robust decision-making)
PH=24
def run(design,seed):
    r=np.random.default_rng(seed)
    alpha=0.0; fp_cost=0.0; wait=0.0; incidents=0; leak_kappa=0.0
    passes_per_phase=8.0
    for ph in range(PH):
        # faults this phase
        gate_down = r.random()<0.06 and not design['redundant_gate']
        cost_stale = r.random()<0.10
        drift = r.random()<0.08 and not design['conformance_check']      # a ruling silently unenforced
        writer_violation = r.random()<0.05 and not design['single_writer']
        # effects
        if gate_down: wait+=7; incidents+=1; continue
        if drift: leak_kappa=min(4,leak_kappa+1)                          # held-out reuse creeps in
        else: leak_kappa=max(0,leak_kappa-0.5) if design['conformance_check'] else leak_kappa
        fp_share=0.05*(1+leak_kappa)
        if cost_stale and not design['shortfall_measured']: fp_share+=0.10; incidents+=1
        if writer_violation: fp_share+=0.15; incidents+=1
        if design['refusal_tests'] and (writer_violation or drift): incidents+=0; # caught: no effect beyond a logged incident
        if design['refusal_tests']:
            if writer_violation: fp_share-=0.15
            if drift: fp_share-=0.05*leak_kappa; leak_kappa=0
        genuine=passes_per_phase*(1-min(0.9,fp_share)); fps=passes_per_phase*min(0.9,fp_share)
        alpha+=genuine*1.0; fp_cost+=fps*0.4
        wait+= (14 if design['batch_only'] else 5)
    return dict(alpha=alpha,fp=fp_cost,wait=wait,inc=incidents)
designs={
 'CURRENT (single-writer, refusal tests, conformance, measured shortfall, two-lane)':dict(single_writer=1,refusal_tests=1,conformance_check=1,shortfall_measured=1,two_lane=1,batch_only=0,redundant_gate=0),
 '+ redundant data gate':dict(single_writer=1,refusal_tests=1,conformance_check=1,shortfall_measured=1,two_lane=1,batch_only=0,redundant_gate=1),
 '− conformance check (drift undetected)':dict(single_writer=1,refusal_tests=1,conformance_check=0,shortfall_measured=1,two_lane=1,batch_only=0,redundant_gate=0),
 '− refusal tests':dict(single_writer=1,refusal_tests=0,conformance_check=1,shortfall_measured=1,two_lane=1,batch_only=0,redundant_gate=0),
 '− single writer':dict(single_writer=0,refusal_tests=0,conformance_check=1,shortfall_measured=1,two_lane=1,batch_only=0,redundant_gate=0),
 '− measured shortfall (modelled costs)':dict(single_writer=1,refusal_tests=1,conformance_check=1,shortfall_measured=0,two_lane=1,batch_only=0,redundant_gate=0),
 'batch-only cadence (no two-lane)':dict(single_writer=1,refusal_tests=1,conformance_check=1,shortfall_measured=1,two_lane=0,batch_only=1,redundant_gate=0),
}
R={n:[run(d,s) for s in range(300)] for n,d in designs.items()}
M={n:{k:np.mean([x[k] for x in v]) for k in ['alpha','fp','wait','inc']} for n,v in R.items()}
print(f"{'design':72s} {'alpha':>7s} {'FP cost':>8s} {'days waiting':>12s} {'incidents':>9s}")
for n,m in M.items(): print(f"{n:72s} {m['alpha']:7.1f} {m['fp']:8.1f} {m['wait']:12.0f} {m['inc']:9.1f}")
# goal weightings: capital-first vs integrity-first vs speed-first; normalise metrics
names=list(M); A=np.array([[M[n][k] for k in ['alpha','fp','wait','inc']] for n in names],float)
Z=(A-A.mean(0))/(A.std(0)+1e-9)
W={'capital-first':[1.0,-0.3,-0.2,-0.2],'integrity-first':[0.5,-1.0,-0.1,-0.8],'speed-first':[0.7,-0.2,-1.0,-0.1]}
print("\nGoal weighting -> best design (goal ambiguity check)")
tops=set()
for wn,w in W.items():
    sc=Z@np.array(w); best=names[int(np.argmax(sc))]; tops.add(best); print(f"  {wn:16s} -> {best}")
# robustness: sample 500 random plausible weightings and count how often each design is top
rr=np.random.default_rng(1); cnt={n:0 for n in names}
for _ in range(500):
    w=np.array([rr.uniform(0.3,1.0),-rr.uniform(0.1,1.0),-rr.uniform(0.05,1.0),-rr.uniform(0.05,1.0)]); cnt[names[int(np.argmax(Z@w))]]+=1
print("\nShare of plausible weightings under which each design is best:")
for n,c in sorted(cnt.items(),key=lambda x:-x[1]):
    if c: print(f"  {100*c/500:5.1f}%  {n}")
