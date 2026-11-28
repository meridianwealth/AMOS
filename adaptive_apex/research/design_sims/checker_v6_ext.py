import numpy as np, itertools
CHK=['CORRECT','ALIVE','GROUNDED','PRODUCTIVE','ARCHITECTURE','DOUBLE_LOOP','HARMONY']
FAULT={'correctness':('CORRECT',0.010,0.43,0.60,0.92),'stuck':('ALIVE',0.012,0.15,0.90,0.95),'hallucination':('GROUNDED',0.006,0.60,0.80,0.90),
 'prod_drift':('PRODUCTIVE',0.008,0.20,0.40,0.70),'arch_drift':('ARCHITECTURE',0.004,0.30,0.50,0.85),'goal_ambiguity':('DOUBLE_LOOP',0.002,0.35,0.30,0.60),
 'joint_desync':('HARMONY',0.005,0.25,0.70,0.90),'governance_stall':('ARCHITECTURE',0.006,0.20,0.65,0.90)}
def sim(cfg,seed):
    r=np.random.default_rng(seed); N=cfg['N']; DAYS=cfg['days']
    dep={c:list(r.choice(N,r.poisson(3),replace=False)) for c in range(N)}
    active={}; reported=[]; ttd=[]; damage=0.0; fa=0; ff=0; fixed=0; reopened=0; agent=0; stalls=0; surf=0; evasive_missed=0; storms=0
    trust={c:cfg['initial_trust'] for c in CHK}; fa_count={c:0 for c in CHK}; quarantined={c:False for c in CHK}
    matrix_age=0
    for d in range(DAYS):
        burst = cfg['burst'] and (d%60==0)
        mult = 6 if burst else 1
        for c in range(N):
            for f,(chk,p,dmg,ld,hd) in FAULT.items():
                if (c,f) not in active and r.random()<p*mult/7:
                    active[(c,f)]=[d, r.random()<cfg['evasive']]   # evasive faults hide from light probes
                    if f=='governance_stall': stalls+=1
                    if cfg['cascade'] and r.random()<0.3:
                        for dd in dep[c]:
                            if (dd,f) not in active: active[(dd,f)]=[d,False]
        matrix_age = 0 if (d%cfg['matrix_refresh']==0) else matrix_age+1
        for chk in CHK:
            if r.random()<cfg['checker_bug']: continue
            heavy=(d%7==0)
            for key,(start,ev) in list(active.items()):
                c,f=key; fchk,p,dmg,ld,hd=FAULT[f]
                if fchk!=chk: continue
                det = hd if heavy else (0.0 if ev else ld)*cfg['det_scale']
                if heavy and ev: det=hd*0.8
                if r.random()<det:
                    ttd.append(d-start); damage+=dmg*(d-start)
                    if f=='governance_stall': surf+=1
                    reported.append(dict(c=c,f=f,day=d)); del active[key]
                elif ev: evasive_missed+=0
            if r.random()<cfg['fa_rate']:
                fa+=1; fa_count[chk]+=1
                if cfg['quarantine'] and fa_count[chk]>=2 and not quarantined[chk]: quarantined[chk]=True
                if trust[chk]>=cfg['trust_floor'] and not quarantined[chk]: ff+= (1 if cfg['scoped'] else 3)
            trust[chk]=min(1.0,trust[chk]+0.01)
        if sum(fa_count.values())>0 and d%7==6:
            if sum(1 for c in CHK if fa_count[c]>=1)>=4: storms+=1
            fa_count={c:0 for c in CHK}; quarantined={c:False for c in CHK}
        # agent
        seen=set(); q=[]
        for wo in reported:
            if cfg['dedup']:
                if wo['c'] in seen: continue
                seen.add(wo['c'])
            q.append(wo)
        for wo in q[:cfg['wip']]:
            agent+=1
            locator_ok = cfg['locator'] and (matrix_age<=cfg['stale_tol'])
            right = r.random()<(0.85 if locator_ok else 0.55)
            if right:
                fixed+=1; reported=[w for w in reported if not (cfg['dedup'] and w['c']==wo['c']) and w is not wo]
                if r.random()<cfg['collateral']*len(dep[wo['c']])/3:
                    if cfg['verify_full']: reopened+=1
                    else: active[(dep[wo['c']][0],'correctness')]=[d,False] if dep[wo['c']] else None
            else: reopened+=1
        damage+=sum(FAULT[f][2] for (c,f) in active)/7
    return dict(ttd=np.mean(ttd) if ttd else np.nan,missed=len(active),damage=damage,fa=fa,ff=ff,fixed=fixed,reopened=reopened,agent=agent,surf=100*surf/max(stalls,1),storms=storms)
base=dict(N=50,days=168,initial_trust=0.0,trust_floor=0.5,scoped=1,dedup=1,wip=8,locator=1,checker_bug=0.01,fa_rate=0.02,det_scale=1.0,evasive=0.0,cascade=0,burst=0,quarantine=1,matrix_refresh=1,stale_tol=1,collateral=0.02,verify_full=1)
def run(cfg,seeds=40):
    R=[sim(cfg,s) for s in range(seeds)]; return {k:np.nanmean([x[k] for x in R]) for k in R[0]}
def row(n,m): print(f"{n:58s} {m['ttd']:7.1f} {m['missed']:6.1f} {m['damage']:7.0f} {m['ff']:8.0f} {m['reopened']:7.0f} {m['agent']:7.0f} {m['surf']:6.0f}%")
hdr=f"{'variant':58s} {'detect':>7s} {'missed':>6s} {'damage':>7s} {'freeze d':>8s} {'reopen':>7s} {'agent-d':>7s} {'stalls':>7s}"
print("=== 1. RULE ABLATION (each H-rule removed alone) ==="); print(hdr)
row('v6 FULL',run(base))
for n,c in {'−H12 earned authority':{**base,'initial_trust':1.0},'−scoped freeze':{**base,'scoped':0},'−H10 quarantine':{**base,'quarantine':0},'−H28 dedup':{**base,'dedup':0},'−H27 locators':{**base,'locator':0},'−H28 locator freshness (matrix weekly)':{**base,'matrix_refresh':7},'−full verification':{**base,'verify_full':0},'−WIP cap':{**base,'wip':10**6}}.items(): row(n,run(c))
print("\n=== 2. ADVERSARIAL & STRESS WORLDS (v6 full under each) ==="); print(hdr)
for n,c in {'evasive faults 50% (hide from light probes)':{**base,'evasive':0.5},'cascading faults across dependents':{**base,'cascade':1},'burst faults every 60 days (x6)':{**base,'burst':1},'checker bug rate 10% (flaky checkers)':{**base,'checker_bug':0.10},'false-alarm rate 10% (alarm storms)':{**base,'fa_rate':0.10},'detection quality halved':{**base,'det_scale':0.5},'ALL stresses at once':{**base,'evasive':0.5,'cascade':1,'burst':1,'checker_bug':0.10,'fa_rate':0.10,'det_scale':0.5}}.items(): row(n,run(c))
print("\n=== 3. SCALE & HORIZON ==="); print(hdr)
for n,c in {'50 components, 24 weeks':base,'100 components':{**base,'N':100},'200 components':{**base,'N':200},'200 components, WIP 8 (agent capacity)':{**base,'N':200,'wip':8},'200 components, WIP 24':{**base,'N':200,'wip':24},'2-year horizon':{**base,'days':730}}.items(): row(n,run(c,20))
