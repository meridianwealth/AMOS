import numpy as np
# MC of the HEALTH CHECKER itself: faults of six classes hit 50 components; checker designs differ in
# segmentation (monolith vs per-lens vs per-lens-per-loop), cadence tiers, freeze authority, and whether
# the checker's own bugs stall everything. Metrics: time-to-detect, missed, false freezes, cost.
N=50; PH=24*7  # days
FAULT={'correctness':{'lens':'CORRECT','p':0.010,'cost':3.0},'stuck':{'lens':'ALIVE','p':0.012,'cost':1.0},
       'hallucination':{'lens':'GROUNDED','p':0.006,'cost':4.0},'prod_drift':{'lens':'PRODUCTIVE','p':0.008,'cost':1.5},
       'arch_drift':{'lens':'ARCHITECTURE','p':0.004,'cost':2.0},'goal_drift':{'lens':'DOUBLE_LOOP','p':0.002,'cost':2.5}}
LENS=['CORRECT','ALIVE','GROUNDED','PRODUCTIVE','ARCHITECTURE','DOUBLE_LOOP']
def sim(design,seed):
    r=np.random.default_rng(seed)
    cad=design['cadence']            # days between runs per lens
    det=design['detect']             # detection prob per run per lens
    fa=design['false_alarm']         # false alarm prob per run per lens
    authority=design['authority']    # lens may freeze? (after earning)
    coupled=design['coupled']        # checker bug stalls all lenses
    active={}  # (comp,fault)->start
    ttd=[];missed=0;cost=0.0;false_freeze_days=0;checker_days=0;checker_bug=0
    stall_until={l:-1 for l in LENS}
    for d in range(PH):
        # new faults
        for c in range(N):
            for f,spec in FAULT.items():
                if (c,f) not in active and r.random()<spec['p']/7: active[(c,f)]=d
        # checker bug (its own flakiness): 1% per run; monolith stalls all lenses for 2 days
        for l in LENS:
            if d%cad[l]!=0 or d<stall_until[l]: continue
            checker_days+=1
            if r.random()<0.01:
                checker_bug+=1
                if coupled:
                    for l2 in LENS: stall_until[l2]=d+2
                else: stall_until[l]=d+2
                continue
            # detection
            for key,start in list(active.items()):
                c,f=key
                if FAULT[f]['lens']==l and r.random()<det[l]:
                    ttd.append(d-start); cost+=FAULT[f]['cost']*(d-start)/7; del active[key]
            # false alarm -> freeze days only if lens has authority
            if r.random()<fa[l] and authority[l]: false_freeze_days+= 1 if design['scoped'] else 3
        # ongoing cost of undetected faults accrues
    missed=len(active)
    return dict(ttd=np.mean(ttd) if ttd else np.nan,missed=missed,cost=cost+sum(FAULT[f]['cost']*(PH-s)/7 for (c,f),s in active.items()),ff=false_freeze_days,runs=checker_days,bugs=checker_bug)
base_det={'CORRECT':0.9,'ALIVE':0.95,'GROUNDED':0.85,'PRODUCTIVE':0.6,'ARCHITECTURE':0.8,'DOUBLE_LOOP':0.5}
base_fa={l:0.02 for l in LENS}
designs={
 'MONOLITH: one nightly run, all lenses coupled, all may freeze':dict(cadence={l:1 for l in LENS},detect=base_det,false_alarm=base_fa,authority={l:1 for l in LENS},coupled=1,scoped=0),
 'SEGMENTED by lens: independent, tiered cadence (v4)':dict(cadence={'CORRECT':7,'ALIVE':1,'GROUNDED':1,'PRODUCTIVE':7,'ARCHITECTURE':1,'DOUBLE_LOOP':28},detect=base_det,false_alarm=base_fa,authority={l:1 for l in LENS},coupled=0,scoped=1),
 'SEGMENTED + earned freeze authority (H12: PRODUCTIVE, DOUBLE_LOOP amber-only)':dict(cadence={'CORRECT':7,'ALIVE':1,'GROUNDED':1,'PRODUCTIVE':7,'ARCHITECTURE':1,'DOUBLE_LOOP':28},detect=base_det,false_alarm=base_fa,authority={'CORRECT':1,'ALIVE':1,'GROUNDED':1,'PRODUCTIVE':0,'ARCHITECTURE':1,'DOUBLE_LOOP':0},coupled=0,scoped=1),
 'SEGMENTED but CORRECT weekly->nightly (cost check)':dict(cadence={'CORRECT':1,'ALIVE':1,'GROUNDED':1,'PRODUCTIVE':7,'ARCHITECTURE':1,'DOUBLE_LOOP':28},detect=base_det,false_alarm=base_fa,authority={'CORRECT':1,'ALIVE':1,'GROUNDED':1,'PRODUCTIVE':0,'ARCHITECTURE':1,'DOUBLE_LOOP':0},coupled=0,scoped=1),
 'SEGMENTED, DOUBLE_LOOP weekly instead of monthly':dict(cadence={'CORRECT':7,'ALIVE':1,'GROUNDED':1,'PRODUCTIVE':7,'ARCHITECTURE':1,'DOUBLE_LOOP':7},detect=base_det,false_alarm=base_fa,authority={'CORRECT':1,'ALIVE':1,'GROUNDED':1,'PRODUCTIVE':0,'ARCHITECTURE':1,'DOUBLE_LOOP':0},coupled=0,scoped=1),
}
print(f"{'checker design':78s} {'detect days':>11s} {'missed':>6s} {'fault cost':>10s} {'false-freeze d':>14s} {'runs':>5s}")
for n,d in designs.items():
    R=[sim(d,s) for s in range(60)]; g=lambda k:np.nanmean([x[k] for x in R])
    print(f"{n:78s} {g('ttd'):11.1f} {g('missed'):6.1f} {g('cost'):10.0f} {g('ff'):14.1f} {g('runs'):5.0f}")
