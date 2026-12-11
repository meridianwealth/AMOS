"""Exploration only (not a gate): on gate 2's world, how much patch quality can ANY per-patch
reader of matured ITT outcomes carry at year 7, and at what horizon would one reach 0.3?"""
import sys, math, random, statistics as st
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A13")
sys.argv=["x"]
import importlib.util
spec = importlib.util.spec_from_file_location("g", r"C:\dev\AdaptiveApex\wt-A13\scripts\mc_r_cl1134_1b_maturation.py")
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
from statistics import NormalDist
N = NormalDist()
def stats(cr, qs, horizon):
    out = {}
    per = {p: [] for p in range(g.PATCHES)}
    for c in cr["O5"]:
        if c[0] <= horizon: per[c[1]].append(c[2])
    n = [len(per[p]) for p in range(g.PATCHES)]
    sign = [g.multiplier(len(v), sum(1 for x in v if x > 0)) for v in per.values()]
    mean = [ (sum(v)/len(v)) if v else 0.0 for v in per.values()]
    shr = [ sum(v)/(len(v)+4) for v in per.values()]   # router's n/(n+K) shrunk raw mean
    # pooled within-outcome sd across all outcomes (derived from data)
    allx = [x for v in per.values() for x in v]
    sd = st.pstdev(allx) if len(allx) > 1 else 1.0
    post = [ N.cdf((sum(v)/math.sqrt(len(v)))/sd) if v else 0.5 for v in per.values()]
    out = {k: g._spearman(v, qs) for k, v in
           {"sign_Rd3": sign, "raw_mean": mean, "shrunk": shr, "post_P": post}.items()}
    out["n_mean"] = sum(n)/len(n)
    return out
def oracle_ceiling(seed, horizon):
    pass
res = {}
for seed in (1134, 1401, 7):
    rng = random.Random(seed)
    for w in range(8):
        qs, cr, truth, _, _ = g.world(rng, "mixed")
        for yrs in (7,):
            s = stats(cr, qs, yrs*252)
            for k, v in s.items():
                res.setdefault(k, []).append(v)
for k, v in res.items():
    v = [x for x in v if x is not None]
    print(k, round(sum(v)/len(v), 3), "n", len(v))
