import numpy as np
# EXTENSIVE MC of Health Checker v6 as a whole: 50 components, 7 checkers (light nightly / heavy weekly),
# 8 fault classes incl. governance stalls and goal ambiguity, root-cause grouping, work orders, agent fixing,
# freeze authority earned, false alarms, checker's own bugs. Measures detection, reporting, fixing, and whether
# the "get the answer without asking" property holds (governance stalls surfaced without a query).
N=50; DAYS=24*7
FAULT={ # class: (checker, base weekly prob, damage/day undetected, light_det, heavy_det)
 'correctness':('CORRECT',0.010,0.43,0.60,0.92),'stuck':('ALIVE',0.012,0.15,0.90,0.95),'hallucination':('GROUNDED',0.006,0.60,0.80,0.90),
 'prod_drift':('PRODUCTIVE',0.008,0.20,0.40,0.70),'arch_drift':('ARCHITECTURE',0.004,0.30,0.50,0.85),'goal_ambiguity':('DOUBLE_LOOP',0.002,0.35,0.30,0.60),
 'joint_desync':('HARMONY',0.005,0.25,0.70,0.90),'governance_stall':('ARCHITECTURE',0.006,0.20,0.65,0.90)}
CHK=['CORRECT','ALIVE','GROUNDED','PRODUCTIVE','ARCHITECTURE','DOUBLE_LOOP','HARMONY']
def sim(cfg,seed):
    r=np.random.default_rng(seed)
    active={}; reported=[]; ttd=[]; damage=0.0; false_alarms=0; false_freezes=0; missed=0; fixed=0; reopened=0; agent_days=0
    trust={c:cfg['initial_trust'] for c in CHK}   # earned authority: recall track record
    surfaced_without_ask=0; stalls=0
    for d in range(DAYS):
        for c in range(N):
            for f,(chk,p,dmg,ld,hd) in FAULT.items():
                if (c,f) not in active and r.random()<p/7: active[(c,f)]=d; 
                if f=='governance_stall' and (c,f) in active and active[(c,f)]==d: stalls+=1
        for chk in CHK:
            bug = r.random()<0.01
            if bug: continue   # only this checker skips today (segmented)
            heavy = (d%7==0)
            for key,start in list(active.items()):
                c,f=key; fchk,p,dmg,ld,hd=FAULT[f]
                if fchk!=chk: continue
                det = hd if heavy else ld
                if r.random()<det:
                    ttd.append(d-start); damage+=dmg*(d-start)
                    if f=='governance_stall': surfaced_without_ask+=1
                    # root-cause grouping: one order per (component) if cfg['dedup']
                    reported.append(dict(c=c,f=f,day=d,chk=chk)); del active[key]
            # false alarms; freeze only if checker has earned trust
            if r.random()<0.02:
                false_alarms+=1
                if trust[chk]>=cfg['trust_floor']: false_freezes+= (1 if cfg['scoped'] else 3)
            trust[chk]=min(1.0,trust[chk]+0.01)
        # agent processes work orders (dedup by component)
        if cfg['dedup']:
            seen=set(); q=[]
            for wo in reported:
                if wo['c'] not in seen: seen.add(wo['c']); q.append(wo)
        else: q=reported
        q=q[:cfg['wip']]
        for wo in q:
            agent_days+=1
            right = r.random()<(0.85 if cfg['locator'] else 0.55)
            if right: fixed+=1; reported=[w for w in reported if not (cfg['dedup'] and w['c']==wo['c']) and w is not wo]
            else: reopened+=1
        # damage from undetected faults keeps accruing
        damage+=sum(FAULT[f][2] for (c,f) in active)/7
    missed=len(active)
    return dict(ttd=np.mean(ttd),missed=missed,damage=damage,fa=false_alarms,ff=false_freezes,fixed=fixed,reopened=reopened,agent=agent_days,stalls=stalls,surf=surfaced_without_ask)
base=dict(initial_trust=0.0,trust_floor=0.5,scoped=1,dedup=1,wip=8,locator=1)
variants={'v6 FULL (7 checkers, light/heavy, earned authority, dedup, locators, WIP 8)':base,
 'no earned authority (every checker may freeze from day 1)':{**base,'initial_trust':1.0},
 'unscoped freezes':{**base,'scoped':0},
 'no root-cause grouping':{**base,'dedup':0},
 'no locators':{**base,'locator':0},
 'WIP unlimited':{**base,'wip':10**6}}
print(f"{'variant':72s} {'detect d':>8s} {'missed':>6s} {'damage':>7s} {'false alarms':>12s} {'freeze d':>8s} {'fixed':>6s} {'reopen':>6s} {'agent-d':>7s} {'stalls surfaced':>15s}")
for n,c in variants.items():
    R=[sim(c,s) for s in range(40)]; g=lambda k:np.mean([x[k] for x in R])
    print(f"{n:72s} {g('ttd'):8.1f} {g('missed'):6.1f} {g('damage'):7.0f} {g('fa'):12.0f} {g('ff'):8.0f} {g('fixed'):6.0f} {g('reopened'):6.0f} {g('agent'):7.0f} {100*g('surf')/max(g('stalls'),1):14.0f}%")
