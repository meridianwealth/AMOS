"""Exploration: soft-label reader. EM 2-component normal mixture over ALL matured outcomes at the
boundary; p_i = P(high component | x_i); multiplier = (sum p_i + 1)/(n + 2) / 0.5."""
import sys, math, random
sys.path.insert(0, r"C:\dev\AdaptiveApex\wt-A13")
import importlib.util
spec = importlib.util.spec_from_file_location("g", r"C:\dev\AdaptiveApex\wt-A13\scripts\mc_r_cl1134_1b_maturation.py")
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
def npdf(x, m, s): return math.exp(-0.5*((x-m)/s)**2)/s
def em(xs, it=200):
    xs = sorted(xs); n = len(xs)
    if n < 4: return None
    m1, m2 = xs[n//4], xs[3*n//4]; s = (xs[-1]-xs[0])/4 or 1e-6; s1 = s2 = s; w = 0.5
    for _ in range(it):
        r = []
        for x in xs:
            a = w*npdf(x, m2, s2); b = (1-w)*npdf(x, m1, s1)
            r.append(a/(a+b) if a+b > 0 else 0.5)
        sw = sum(r)
        if sw < 1e-9 or n - sw < 1e-9: return None
        m2 = sum(ri*x for ri, x in zip(r, xs))/sw; m1 = sum((1-ri)*x for ri, x in zip(r, xs))/(n-sw)
        s2 = max(1e-7, math.sqrt(sum(ri*(x-m2)**2 for ri, x in zip(r, xs))/sw))
        s1 = max(1e-7, math.sqrt(sum((1-ri)*(x-m1)**2 for ri, x in zip(r, xs))/(n-sw)))
        w = sw/n
    if m2 < m1: m1, m2, s1, s2, w = m2, m1, s2, s1, 1-w
    return m1, s1, m2, s2, w
def post(x, f):
    m1, s1, m2, s2, w = f
    a = w*npdf(x, m2, s2); b = (1-w)*npdf(x, m1, s1)
    return a/(a+b) if a+b > 0 else 0.5
for kind in ("mixed", "zero"):
  for seed in (1134, 1401, 20261211, 5, 6, 8):
    rng = random.Random(seed); out = []
    if kind == "zero":   # advance rng as the gate does (mixed first)
        for w in range(8): g.world(rng, "mixed", withhold_every=3)
    for w in range(8):
        qs, cr, *_ = g.world(rng, kind, withhold_every=3 if kind == "mixed" else 0)
        xs = [c[2] for c in cr["O5"] if c[0] <= g.T]
        f = em(xs)
        per = {p: [] for p in range(g.PATCHES)}
        for c in cr["O5"]:
            if c[0] <= g.T: per[c[1]].append(post(c[2], f) if f else (1.0 if c[2] > 0 else 0.0))
        mult = [((sum(v)+1)/(len(v)+2))/0.5 for v in per.values()]
        out.append(g._spearman(mult, qs if kind == "mixed" else list(range(g.PATCHES))))
    out = [o for o in out if o is not None]
    print(kind, seed, "soft", round(sum(out)/len(out), 3))
