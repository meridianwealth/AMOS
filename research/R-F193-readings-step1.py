# R-F193-1 / R-F193-2 step 1: each option broken alone on the live sealed-plant store (read-only).
# py -3.14 research/R-F193-readings-step1.py [PLANTS_DIR]
import math, sys; sys.path.insert(0, '.')
from adaptive_apex.health import plant_weekly as PW, gate_measurement as GM
P = sys.argv[1] if len(sys.argv) > 1 else 'C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/plants'
seeds = PW.complete_seeds(P, sound=True); print('sound seeds', seeds)
def obs_for(seed, owed):
    t = PW.sealed_truth(seed, P); rows = PW.verdict_rows(seed, P); out = []
    for r in rows:
        if r.get('trap','none')!='none' or str(r.get('judgement','')).startswith('RAISED'): continue
        tt = t.get(r.get('symbol'));
        if tt is None: continue
        o = owed(str(tt.get('class')), str(r.get('family')))
        if o is None: continue
        for g in GM.PLANT_GATES:
            p = GM._gate_passed(r, g)
            if p is None: continue
            out.append((g, o, p, str(tt.get('class')), r.get('family')))
    return out
optA = GM._owed
def optB(c, f): return False if c=='NULL' else (True if c=='TREND' else None)
def optC(c, f):
    if c=='NULL': return False
    if c=='TREND': return PW.owed_to(c, f)
    return None
def rates(obs, gate):
    pos=[o for o in obs if o[0]==gate and o[1]]; neg=[o for o in obs if o[0]==gate and not o[1]]
    fn = sum(1 for o in pos if not o[2]); fp = sum(1 for o in neg if o[2])
    return f'{gate}: FN {fn}/{len(pos)}' + (f'={fn/len(pos):.2f}' if pos else '') + f' FP {fp}/{len(neg)}' + (f'={fp/len(neg):.2f}' if neg else '')
for name, ow in (('A trend-only (hard list)', optA), ('B all families', optB), ('C shape-map bias', optC)):
    print('==', name)
    for s in seeds:
        o = obs_for(s, ow); print(' seed', s, rates(o,'final'), '|', rates(o,'KC4'), '|', rates(o,'G1'))
    allo = [x for s in seeds for x in obs_for(s, ow)]
    print(' ALL', rates(allo,'final'), '|', rates(allo,'G1'), '|', rates(allo,'KC4'))
# per-family TREND pass on final, newest two seeds
import collections
c = collections.Counter()
for s in seeds:
    for g,o,p,cl,f in obs_for(s, optB):
        if g=='final' and cl=='TREND': c[(s,f,p)]+=1
print(sorted(c.items()))

def wilson(k, n, z=1.96):
    if n == 0: return (None, None)
    p = k/n; d = 1+z*z/n; c = (p+z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return (round(c-h,2), round(c+h,2))
def rr(obs, g):
    pos=[o for o in obs if o[0]==g and o[1]]; neg=[o for o in obs if o[0]==g and not o[1]]
    fn=sum(1 for o in pos if not o[2]); fp=sum(1 for o in neg if o[2])
    fl = GM.MEASUREMENT_FLOOR
    a = f'FN {fn}/{len(pos)} CI{wilson(fn,len(pos))}' if len(pos)>=fl else f'FN UNMEASURED ({len(pos)}<{fl})'
    b = f'FP {fp}/{len(neg)} CI{wilson(fp,len(neg))}' if len(neg)>=fl else f'FP UNMEASURED ({len(neg)}<{fl})'
    return f'{g}: {a}; {b}'
O = {s: obs_for(s, GM._owed) for s in seeds}
wins = {'A fewest newest to floor': None, 'B all sound': seeds, 'C newest only': seeds[:1]}
s_a, _, _ = GM.plant_window(P); wins['A fewest newest to floor'] = s_a
for name, ws in wins.items():
    obs = [x for s in ws for x in O[s]]
    print('==', name, ws)
    for g in ('final','G1','KC4','regime_lag','sample_sufficiency'): print('  ', rr(obs, g))
# stability: A's window slid across history (as if each past seed were newest)
print('== A slid back over history (newest-at-the-time):')
for i in range(len(seeds)-1):
    ws = seeds[i:i+2]; obs=[x for s in ws for x in O[s]]; print('  ', ws, rr(obs,'final'), '|', rr(obs,'KC4'))
