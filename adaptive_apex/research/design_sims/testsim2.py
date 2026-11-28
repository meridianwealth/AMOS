import numpy as np
rng=np.random.default_rng(7)

def calib_h(k,sig,arl0=156,trials=400,weeks=600):
    # find h with in-control ARL ~ arl0 via bisection on simulated run lengths
    lo,hi=0.5*sig,30*sig
    for _ in range(18):
        h=(lo+hi)/2; tot=0
        for t in range(trials//4):
            c=0.0; w=0
            x=rng.normal(0,sig,weeks)
            for w in range(weeks):
                c=max(0.0,c+(-x[w])-k)   # in control: net = expectation + noise
                if c>=h: break
            tot+=w+1
        arl=tot/(trials//4)
        if arl<arl0: lo=h
        else: hi=h
    return (lo+hi)/2

def run(cfg, n_strat=600, weeks=312):
    res=dict(null_T3_wk=[], null_reached_T3=0,nulls=0,true_reached_T3=0,trues=0,
             t_to_T3=[],false_kill=0,decay_delay=[],decayed=0,detected=0)
    hcache={}
    for i in range(n_strat):
        is_null=rng.random()<cfg['p_null']
        ann_sr=0.0 if is_null else rng.uniform(0.35,0.9)
        tpw=cfg['tpw']; sig_t=0.01
        spw=ann_sr/np.sqrt(52)
        mu_t=spw*sig_t*np.sqrt(tpw)/tpw
        c_live=0.10*mu_t if not is_null else 0.00015
        dial=max(mu_t*0.8,1e-6) if not is_null else rng.uniform(0.5,1.5)*0.0002
        breaks=(not is_null) and rng.random()<0.30
        wk_break=rng.integers(52,208) if breaks else 10**9
        sig_w=sig_t*np.sqrt(tpw)
        net_mu=(mu_t-c_live)*tpw
        k=max(net_mu/2,1e-6)
        key=(round(k/sig_w,3))
        if key not in hcache: hcache[key]=calib_h(k,sig_w)
        h=hcache[key]
        stage=1;n=0;s1=0;s2=0;cus=0.0;pnl2=0.0;entered3=None
        for w in range(weeks):
            alive=mu_t if w<wk_break else 0.0
            tr=rng.normal(alive,sig_t,tpw)
            pess=cfg['paper_pess'] if stage==1 else 1.0
            cost=c_live*pess if stage==1 else c_live
            short=cost+rng.normal(0,0.15*max(c_live,1e-5))
            n+=tpw;s1+=short*tpw;s2+=(short**2)*tpw
            m=s1/n; sd=np.sqrt(max(s2/n-m*m,1e-12)); ci=1.96*sd/np.sqrt(n)
            netw=(tr-cost).sum()
            if stage>=2:
                cus=max(0.0,cus+(net_mu-netw)-k); pnl2+=netw
            prec= ci<=cfg['ci_frac']*dial and n>=30
            if stage==1 and prec and m<=dial: stage=2;n=0;s1=0;s2=0
            elif stage==2 and prec and m<=dial and cus<h: stage=3;entered3=w
            elif stage>=2 and cus>=h:
                if pnl2<0:      # alarm + negative forward P&L -> retire
                    if breaks and w>=wk_break: res['decay_delay'].append(w-wk_break);res['detected']+=1
                    elif not is_null: res['false_kill']+=1
                    stage=0;break
                else: cus=0     # alarm but forward P&L positive -> reset, keep watching
            elif stage>=2 and n>=30 and m>dial:
                stage=max(1,stage-1);n=0;s1=0;s2=0;cus=0
            if stage==3 and is_null: res['null_T3_wk'].append(1)
        if is_null:
            res['nulls']+=1
            if entered3 is not None: res['null_reached_T3']+=1
        else:
            res['trues']+=1
            if entered3 is not None: res['true_reached_T3']+=1;res['t_to_T3'].append(entered3)
        if breaks: res['decayed']+=1
    return {
      'null→T3 %':100*res['null_reached_T3']/max(res['nulls'],1),
      'null wks live (tot/strat)': sum(res['null_T3_wk'])/max(res['nulls'],1),
      'true→T3 %':100*res['true_reached_T3']/max(res['trues'],1),
      'med wks→T3': float(np.median(res['t_to_T3'])) if res['t_to_T3'] else None,
      'false-kill %':100*res['false_kill']/max(res['trues'],1),
      'decay detected %':100*res['detected']/max(res['decayed'],1),
      'decay delay wks': float(np.median(res['decay_delay'])) if res['decay_delay'] else None}

base=dict(p_null=0.15,tpw=8,paper_pess=1.3,ci_frac=0.25,asym=True)
configs={'BASE, calibrated CUSUM + P&L-paired retire':base,
 'Optimistic paper (touch fills)':{**base,'paper_pess':0.7},
 'Slow family (1 trade/wk)':{**base,'tpw':1}}
print(f"{'config':44s} {'null→T3%':>8s} {'nullLiveWk':>10s} {'true→T3%':>8s} {'medWks':>7s} {'fKill%':>7s} {'decDet%':>8s} {'decDelay':>8s}")
for name,cfg in configs.items():
    r=run(cfg); f=lambda v:'  --' if v is None else f'{v:6.1f}'
    print(f"{name:44s} {r['null→T3 %']:8.1f} {r['null wks live (tot/strat)']:10.1f} {r['true→T3 %']:8.1f} {f(r['med wks→T3']):>7s} {r['false-kill %']:7.1f} {r['decay detected %']:8.1f} {f(r['decay delay wks']):>8s}")
