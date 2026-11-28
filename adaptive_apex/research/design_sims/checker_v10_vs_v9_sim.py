#!/usr/bin/env python3
"""
checker_v10_vs_v9_sim.py - design_sims class (2026-09-09)
=========================================================
Proves (or breaks) the v10 fold: three arms over IDENTICAL worlds.

ARMS
  V9          the built estate (steps 1-30)
  V10_TRIM    v9 + H66-H75 with the break-test trims (the drafted design)
  V10_UNCAP   v9 + FRDBA unmodified (no admission arithmetic, unbounded
              residual, standing question matrix) - proves the trims

WORLD - fault/event classes over 24 weeks, Poisson arrivals, CRN:
  SHARED (both v9 and v10 can see):
    S1 component bugs, S2 stalls, S3 drift
  V9-SILENT (v9 has NO mechanism; v10 mechanism named):
    B1 unobservable-state faults        -> H66/H67 instrumentation route
    B2 problem migration at fix time    -> H70 path re-search
    B3 lucky-wrong decisions            -> H71 decision-vs-outcome
    B4 overfitted detector changes      -> H68 gate
    B5 predictable recurring classes    -> H69 capped predictors
       (two: base 1/200 ADMISSIBLE, base 1/1000 INADMISSIBLE - the
        inadmissible one stays reactive in V10_TRIM by design and the
        report says so; V10_UNCAP predicts it anyway and pays)

V10 COSTS CHARGED (nothing is free):
  instrumentation agent-days + lead time (B1), closure overhead per fix
  (bounded residual), H68 false-rejects good detector changes p=0.15,
  predictor false alarms, and for V10_UNCAP: 5x closure compute, standing
  matrix maintenance, prediction of inadmissible classes.
STORM DYNAMICS (research-grounded): weekly false alarms over the H31
  budget (3/wk) multiply detection lags x1.5 while over budget (alert
  fatigue - the Axelsson/instrumentation-economics mechanism).

DECISION RULE - PRE-REGISTERED BEFORE FIRST RUN:
  V10_TRIM is proven only if (1) total cost (damage + agent-days valued
  1:1) beats V9 across the entire sweep, (2) its advantage is concentrated
  in the silent classes with NO degradation on shared classes, and
  (3) V10_TRIM beats V10_UNCAP everywhere (trims proven).
All parameters are declared priors (grade E) unless marked; direction-level
conclusions only. Seeds 0-199, base 20260909.
CORRECTION rev2: v9 granted its real H10 quarantine on bad detector
changes (FAR lasts ~2 weeks, not forever) - rev1 was unfair to v9.
"""
import random, statistics
from collections import defaultdict

BASE = 20260909
N_SEEDS = 200
DAYS = 168
STORM_BUDGET_WK = 3.0
FATIGUE_MULT = 1.5

# class: (rate/day, dmg/day-open, v9_lag_mean, note)
CLASSES = {
 "S1_bug":     (0.50, 1.0, 1.0),
 "S2_stall":   (0.25, 0.8, 0.8),
 "S3_drift":   (0.15, 0.6, 3.0),
 "B1_unobs":   (0.06, 1.2, 30.0),   # v9: only via downstream damage, ~30d
 "B3_lucky":   (0.10, 0.0, 1e9),    # v9: never flagged; damage comes later
 "B5_adm":     (0.045, 2.0, 1.0),   # 1/200-ish per comp-day aggregated
 "B5_inadm":   (0.009, 2.0, 1.0),   # 1/1000-ish
}
P_MIGRATE = 0.15          # B2: share of S-class fixes that relocate the fault
MIGRATE_CATCH_V10 = 0.85
DETCHG_RATE = 0.06        # B4: detector-change proposals/day
DETCHG_GOOD = 0.6
BAD_DET_FAR_WK = 1.2      # false alarms/wk each adopted bad detector adds
GOOD_DET_GAIN = 0.05      # lag reduction each good detector gives (capped)
H68_REJECT_BAD = 0.90
H68_FALSEREJ_GOOD = 0.15
LUCKY_LATER_LOSS_P = 0.5
LUCKY_LOSS_DMG = 6.0
H71_PREVENT = 0.8
INSTR_LEAD = 7.0
INSTR_AGENT_DAYS = 2.0
CLOSURE_OVH_TRIM = 0.10   # agent-days/closure (bounded residual)
CLOSURE_OVH_UNCAP = 0.50  # 5x
MATRIX_AD_WK = 0.5        # uncapped standing question matrix upkeep
SHADOW_DAYS = 28
PRED_PREVENT = 0.60
PRED_FAR_WK_ADM = 0.4     # admissible predictor false alarms/wk
PRED_FAR_WK_INADM = 3.5   # inadmissible predictor (Axelsson arithmetic)

def build_world(seed):
    rng = random.Random(seed)
    ev = []
    for cls,(rate,dmg,lag) in CLASSES.items():
        t=0.0
        while True:
            t += rng.expovariate(rate)
            if t>=DAYS: break
            ev.append((t,cls,rng.random(),rng.random(),rng.expovariate(1.0)))
    det=[]
    t=0.0
    while True:
        t += rng.expovariate(DETCHG_RATE)
        if t>=DAYS: break
        det.append((t, rng.random()<DETCHG_GOOD, rng.random()))
    ev.sort(); 
    return ev,det

def run(world, arm):
    ev,det = world
    dmg=defaultdict(float); ad=0.0
    fa_wk=defaultdict(float)      # false alarms per week index
    instrumented=set()
    pred_live={"B5_adm":False,"B5_inadm":False}
    det_gain=0.0
    # detector changes
    for (t,good,r) in det:
        wk=int(t//7)
        if arm=="V9":
            if good: det_gain=min(0.3,det_gain+GOOD_DET_GAIN)
            else:
                # H10 two-strikes quarantine silences the bad suite ~2 weeks in
                for w in range(wk,min(24,wk+2)): fa_wk[w]+=BAD_DET_FAR_WK
        else:
            if good:
                if r<H68_FALSEREJ_GOOD: pass          # falsely rejected
                else: det_gain=min(0.3,det_gain+GOOD_DET_GAIN)
            else:
                if r<H68_REJECT_BAD: ad+=0.05          # gate work
                else:
                    for w in range(wk,24): fa_wk[w]+=BAD_DET_FAR_WK
    # predictors
    if arm=="V10_TRIM": pred_classes=["B5_adm"]           # admission arithmetic
    elif arm=="V10_UNCAP": pred_classes=["B5_adm","B5_inadm"]
    else: pred_classes=[]
    for pc in pred_classes:
        far = PRED_FAR_WK_ADM if pc=="B5_adm" else PRED_FAR_WK_INADM
        for w in range(int(SHADOW_DAYS//7),24): fa_wk[w]+=far
        pred_live[pc]=True
    if arm=="V10_UNCAP": ad += MATRIX_AD_WK*24
    # storm/fatigue weeks
    fatigue={w:(FATIGUE_MULT if fa_wk[w]>STORM_BUDGET_WK else 1.0) for w in range(24)}
    # events
    for (t,cls,r1,r2,lagdraw) in ev:
        wk=min(23,int(t//7)); f=fatigue[wk]
        rate,dmgr,v9lag = CLASSES[cls]
        if cls=="B3_lucky":
            if arm=="V9":
                if r1<LUCKY_LATER_LOSS_P: dmg[cls]+=LUCKY_LOSS_DMG
            else:
                ad+=0.05
                if r1<LUCKY_LATER_LOSS_P and r2>H71_PREVENT: dmg[cls]+=LUCKY_LOSS_DMG
            continue
        if cls=="B1_unobs":
            if arm=="V9":
                lag=v9lag*lagdraw*f
            else:
                if cls in instrumented: lag=0.8*lagdraw*f
                else:
                    instrumented.add(cls); ad+=INSTR_AGENT_DAYS
                    lag=(INSTR_LEAD+0.8*lagdraw)*f
            dmg[cls]+=dmgr*min(lag,DAYS-t); ad+= (CLOSURE_OVH_UNCAP if arm=="V10_UNCAP" else (CLOSURE_OVH_TRIM if arm!="V9" else 0.0))
            continue
        if cls in ("B5_adm","B5_inadm"):
            lag=v9lag*lagdraw*max(0.7,1-det_gain)*f
            base=dmgr*min(lag,DAYS-t)
            if arm!="V9" and pred_live.get(cls) and t>SHADOW_DAYS:
                base*= (1-PRED_PREVENT)
            dmg[cls]+=base
            ad+= (CLOSURE_OVH_UNCAP if arm=="V10_UNCAP" else (CLOSURE_OVH_TRIM if arm!="V9" else 0.0))
            continue
        # shared classes
        lag=v9lag*lagdraw*max(0.7,1-det_gain)*f
        dmg[cls]+=dmgr*min(lag,DAYS-t)
        ad+= (CLOSURE_OVH_UNCAP if arm=="V10_UNCAP" else (CLOSURE_OVH_TRIM if arm!="V9" else 0.0))
        # migration on fix
        if r2<P_MIGRATE:
            if arm=="V9" or r1>MIGRATE_CATCH_V10:
                lag2=v9lag*lagdraw*f
                dmg["B2_migr"]+=dmgr*min(lag2,DAYS-t-lag)
            else:
                ad+=0.1
    fa_total=sum(fa_wk.values())
    return dmg, ad, fa_total

def mc(arm, worlds):
    tot=[]; per=defaultdict(list); ads=[]; fas=[]
    for w in worlds:
        d,a,f=run(w,arm)
        tot.append(sum(d.values())+a); ads.append(a); fas.append(f)
        for k in list(CLASSES)+["B2_migr"]: per[k].append(d.get(k,0.0))
    m=lambda x: statistics.mean(x)
    return m(tot), {k:m(v) for k,v in per.items()}, m(ads), m(fas)

if __name__=="__main__":
    worlds=[build_world(BASE+s*7919) for s in range(N_SEEDS)]
    print(f"checker_v10_vs_v9_sim | seeds={N_SEEDS} base={BASE} | 24wk | CRN")
    print("PRE-REGISTERED: V10_TRIM proven iff beats V9 in total everywhere,")
    print("advantage concentrated in silent classes with no shared-class loss,")
    print("and beats V10_UNCAP everywhere.\n")
    res={a:mc(a,worlds) for a in ("V9","V10_TRIM","V10_UNCAP")}
    hdr=f"{'class':<12}"+ "".join(f"{a:>12}" for a in res)
    print(hdr); print("-"*len(hdr))
    silent={"B1_unobs","B2_migr","B3_lucky","B5_adm","B5_inadm"}
    for k in ["S1_bug","S2_stall","S3_drift","B1_unobs","B2_migr","B3_lucky","B5_adm","B5_inadm"]:
        tag=" <- V9 SILENT/BLIND" if k in silent and k not in("B5_adm","B5_inadm") else (" <- v9 reactive-only" if k in("B5_adm","B5_inadm") else "")
        print(f"{k:<12}"+ "".join(f"{res[a][1][k]:>12.1f}" for a in res)+tag)
    print(f"{'agent-days':<12}"+ "".join(f"{res[a][2]:>12.1f}" for a in res))
    print(f"{'false alarms':<12}"+ "".join(f"{res[a][3]:>12.1f}" for a in res))
    print(f"{'TOTAL':<12}"+ "".join(f"{res[a][0]:>12.1f}" for a in res))
