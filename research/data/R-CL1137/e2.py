"""Exploration: Stouffer reader needs each outcome's window; patch gate world() to keep it."""
import sys, math, random
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A13")
import importlib.util
spec = importlib.util.spec_from_file_location("g", r"C:\dev\AdaptiveApex\wt-A13\scripts\mc_r_cl1134_1b_maturation.py")
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
from statistics import NormalDist, pstdev
N = NormalDist()
def readers(cr, qs, H):
    per = {p: [] for p in range(g.PATCHES)}
    for c in cr["O5"]:
        if c[0] <= H:
            mo = c[4]
            W = (g._dt.date.fromisoformat(mo.matured_on) - g._dt.date.fromisoformat(mo.triple_penance_horizon_end)).days  # unused
            per[c[1]].append(c[2])
    allx = [x for v in per.values() for x in v]
    sd = pstdev(allx)
    post = [N.cdf(sum(v)/math.sqrt(len(v))/sd) if v else 0.5 for v in per.values()]
    # EB normal-normal: prior N(0, tau2), tau2 from data = max(0, var(patch means) - sd^2/n)
    means = [sum(v)/len(v) for v in per.values() if v]
    nbar = sum(len(v) for v in per.values() if v)/max(1,len(means))
    m0 = sum(means)/len(means)
    tau2 = max(1e-12, sum((m-m0)**2 for m in means)/len(means) - sd*sd/nbar)
    eb = []
    for v in per.values():
        if not v: eb.append(0.5); continue
        prec = len(v)/sd**2 + 1/tau2
        mu = (sum(v)/sd**2)/prec
        eb.append(N.cdf(mu*math.sqrt(prec)))
    return g._spearman(post, qs), g._spearman(eb, qs)
for seed in (1134, 1401, 20261211, 5, 6):
    rng = random.Random(seed); a=[]; b=[]
    for w in range(8):
        qs, cr, *_ = g.world(rng, "mixed", withhold_every=3)
        x, y = readers(cr, qs, g.T); a.append(x); b.append(y)
    print(seed, "post_P", round(sum(a)/8,3), "EB", round(sum(b)/8,3))
