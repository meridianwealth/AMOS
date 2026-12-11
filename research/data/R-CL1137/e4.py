"""Exploration: EB magnitude reader vs horizon; hand-offs keep arriving (every 120 d) until the
horizon minus 3 years, so outcomes per patch grow with the horizon."""
import sys, math, random
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A13")
import importlib.util
spec = importlib.util.spec_from_file_location("g", r"C:\dev\AdaptiveApex\wt-A13\scripts\mc_r_cl1134_1b_maturation.py")
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
from statistics import NormalDist, pstdev
N = NormalDist()
src = open(spec.origin, encoding="utf-8").read()
def eb(cr, qs):
    per = {p: [] for p in range(g.PATCHES)}
    for c in cr["O5"]:
        if c[0] <= g.T: per[c[1]].append(c[2])
    allx = [x for v in per.values() for x in v]; sd = pstdev(allx)
    means = [sum(v)/len(v) for v in per.values() if v]
    nbar = sum(len(v) for v in per.values() if v)/len(means); m0 = sum(means)/len(means)
    tau2 = max(1e-12, sum((m-m0)**2 for m in means)/len(means) - sd*sd/nbar)
    out = []
    for v in per.values():
        if not v: out.append(1.0); continue
        prec = len(v)/sd**2 + 1/tau2
        out.append(2*N.cdf((sum(v)/sd**2)/math.sqrt(prec)))
    return g._spearman(out, qs), sum(len(v) for v in per.values())/g.PATCHES
import types
for yrs in (7, 10, 14):
    g.YEARS = yrs; g.T = yrs*252
    # hand-offs until T - 3y (world() hard-codes 4*252): rebind via a patched copy
    code = src.replace("if t > 4 * 252:", f"if t > {yrs-3} * 252:")
    m = types.ModuleType("g2"); m.__dict__["__file__"] = spec.origin; exec(compile(code, spec.origin, "exec"), m.__dict__)
    m.YEARS = yrs; m.T = yrs*252
    row = []
    for seed in (1134, 1401, 20261211, 5, 6):
        rng = random.Random(seed); s = []; n = []
        for w in range(8):
            qs, cr, *_ = m.world(rng, "mixed", withhold_every=3)
            g.T = m.T; x, k = eb(cr, qs); s.append(x); n.append(k)
        row.append((round(sum(s)/8, 3), round(sum(n)/8, 1)))
    print("years", yrs, row)
