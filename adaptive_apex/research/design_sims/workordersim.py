import numpy as np
# MC of the report -> work order -> agent fix protocol (H27). Findings arrive; the agent fixes under a protocol;
# fixes can be wrong, can break dependents, can be caught by verification. Locators can be stale. Findings can be
# duplicates of one root cause raised by several checkers.
def sim(proto,seed,weeks=24):
    r=np.random.default_rng(seed)
    dep=np.clip(r.poisson(3,50),0,12)          # dependents per component
    fixed=0;collateral=0;escaped=0;reopened=0;wasted=0;days=0;open_wo=[]
    stale=proto['stale_locator']
    for w in range(weeks):
        # ~6 root causes/week; each raised by 1-3 checkers
        for _ in range(r.poisson(6)):
            c=r.integers(50); n=r.integers(1,4)
            if proto['dedup']: open_wo.append(dict(c=c,root=True))
            else: open_wo.extend([dict(c=c,root=(k==0)) for k in range(n)])
        # agent works through open orders (WIP cap)
        todo=open_wo[:proto['wip']] if proto['wip'] else open_wo
        for wo in list(todo):
            c=wo['c']; days+=1
            loc_ok = proto['locator'] and (r.random()>stale)
            p_right = 0.85 if loc_ok else 0.55
            right = r.random()<p_right
            # collateral: edits outside envelope hit dependents; envelope + dependents list reduce it
            p_coll = 0.02 if (proto['envelope'] and proto['dependents']) else (0.08 if proto['envelope'] else 0.18)
            coll = r.random() < p_coll*dep[c]/3
            # verification: what does it run?
            if proto['verify']=='full': caught = right and not coll; catch_coll = coll and True
            elif proto['verify']=='failing_only': catch_coll=False
            else: catch_coll=False
            if not right:
                if proto['verify']!='none': reopened+=1; open_wo.remove(wo); open_wo.append(dict(c=c,root=wo['root'])); continue
                else: wasted+=1; open_wo.remove(wo); continue
            if coll:
                if proto['verify']=='full': collateral+=1; reopened+=1; open_wo.remove(wo); open_wo.append(dict(c=c,root=wo['root'])); continue
                else: escaped+=1
            fixed+=1; open_wo.remove(wo)
            if not wo['root']: wasted+=1   # a duplicate fixed = effort on a cause already fixed
        if proto['dedup']: pass
    return dict(fixed=fixed,collateral_caught=collateral,escaped=escaped,reopened=reopened,wasted=wasted,backlog=len(open_wo),days=days)
protos={
 'A · no locator, no envelope, verify failing test only':dict(locator=0,envelope=0,dependents=0,verify='failing_only',dedup=0,wip=0,stale_locator=0),
 'B · H27: locator+envelope+dependents, full verification':dict(locator=1,envelope=1,dependents=1,verify='full',dedup=0,wip=0,stale_locator=0.0),
 'C · H27 but verification = failing test only':dict(locator=1,envelope=1,dependents=1,verify='failing_only',dedup=0,wip=0,stale_locator=0.0),
 'D · H27 with STALE locators (30%)':dict(locator=1,envelope=1,dependents=1,verify='full',dedup=0,wip=0,stale_locator=0.30),
 'E · H27 + root-cause dedup (one order per cause)':dict(locator=1,envelope=1,dependents=1,verify='full',dedup=1,wip=0,stale_locator=0.0),
 'F · E + WIP cap 8 open orders':dict(locator=1,envelope=1,dependents=1,verify='full',dedup=1,wip=8,stale_locator=0.0),
}
print(f"{'protocol':58s} {'fixed':>6s} {'escaped breaks':>14s} {'caught breaks':>13s} {'reopened':>8s} {'wasted':>7s} {'backlog':>7s} {'agent-days':>10s}")
for n,p in protos.items():
    R=[sim(p,s) for s in range(60)]; g=lambda k:np.mean([x[k] for x in R])
    print(f"{n:58s} {g('fixed'):6.0f} {g('escaped'):14.1f} {g('collateral_caught'):13.1f} {g('reopened'):8.1f} {g('wasted'):7.1f} {g('backlog'):7.1f} {g('days'):10.0f}")
