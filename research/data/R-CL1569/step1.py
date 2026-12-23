"""CL-1569 step 1: break each linkage option alone on our stores (read-only).
Usage: py -3.14 research/data/R-CL1569/step1.py <live root> <universe json>"""
import collections, math, random, sys, datetime as dt
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.prospecting.universe_graph import load
from adaptive_apex.prospecting.emission import cache_only_series_provider
from adaptive_apex.prospecting.diversification import basket_returns
from adaptive_apex.research.tail_correlation import tail_correlations, tail_clusters
from adaptive_apex.research.trial_clustering import cluster_trials

SEED = 20261223
live = Path(sys.argv[1]); snap = load(sys.argv[2])
prov = cache_only_series_provider(live / "data" / "cache")
ps = {}
for n in snap.all_nodes:
    s = prov(n)
    if s and len(s) > 1:
        ps.setdefault(n.patch_id, {})[n.instrument] = s
B = {p: basket_returns(m) for p, m in ps.items()}
B = {p: b for p, b in B.items() if b}
print("M0 baskets", len(B))
q = lambda a, f: a[int(f * (len(a) - 1))]

# M1: full vs tail per pair, by full-sample bin
pairs = tail_correlations(B)
meas = [x for x in pairs if x.correlation is not None]
print("M1 pairs aligned", len(pairs), "measured", len(meas), "unmeasured", len(pairs) - len(meas))
bins = collections.defaultdict(list)
for x in meas:
    bins[min(8, int(x.full_sample_correlation * 10))].append((x.full_sample_correlation, x.correlation))
for k in sorted(bins):
    v = bins[k]; mf = sum(a for a, _ in v) / len(v); mt = sum(b for _, b in v) / len(v)
    print(f"M1 full in [{k/10:.1f},{(k+1)/10:.1f}) n={len(v):4d} mean full {mf:.3f} mean tail {mt:.3f} ratio {mt/mf if mf else float('nan'):.2f}")
top = sorted(meas, key=lambda x: -x.full_sample_correlation)[:8]
for x in top:
    print(f"M1 top-full {x.symbol_a} | {x.symbol_b}: full {x.full_sample_correlation:.3f} tail {x.correlation:.3f} joint {x.joint_observations} aligned {x.aligned_observations}")
jo = sorted(x.joint_observations for x in meas); print("M1 joint obs p10", q(jo, .1), "p50", q(jo, .5))

# M2: what the module's tail estimator reads on a pair whose full-sample rho is known
rng = random.Random(SEED)
days = [(dt.date(2000, 1, 3) + dt.timedelta(days=i)).isoformat() for i in range(9000)]
def pair(rho, df=None):
    xs, ys = {}, {}
    for d in days:
        z1, z2 = rng.gauss(0, 1), rng.gauss(0, 1)
        a, b = z1, rho * z1 + math.sqrt(1 - rho * rho) * z2
        if df:
            w = math.sqrt(df / sum(rng.gauss(0, 1) ** 2 for _ in range(df)))
            a, b = a * w, b * w
        xs[d], ys[d] = a * 0.01, b * 0.01
    return {"a": xs, "b": ys}
for df in (None, 4):
    for rho in (0.5, 0.6, 0.7, 0.8, 0.9):
        r = [tail_correlations(pair(rho, df))[0] for _ in range(5)]
        t = [x.tail_correlation for x in r]
        print(f"M2 {'gauss' if df is None else 't4'} rho {rho}: tail mean {sum(t)/len(t):.3f} range [{min(t):.3f},{max(t):.3f}] joint ~{r[0].joint_observations}")

# M3: null band, one basket's dates shuffled against the rest (dependence broken, marginals kept)
keys = sorted(B); nullmax = []
for rep in range(3):
    sh = {}
    for p in keys:
        ds = list(B[p]); vs = [B[p][d] for d in ds]; rng.shuffle(vs); sh[p] = dict(zip(ds, vs))
    nt = sorted(x.correlation for x in tail_correlations(sh) if x.correlation is not None)
    nullmax.append(nt[-1])
    print(f"M3 null rep {rep}: measured {len(nt)} p50 {q(nt,.5):.3f} p99 {q(nt,.99):.3f} max {nt[-1]:.3f}" if nt else f"M3 null rep {rep}: no measured pair")
    if rep == 0:
        on = cluster_trials(sh)
        print(f"M3 null ONC: {on.effective_trials} blocs of {on.nominal_trials}; sizes {sorted((len(c) for c in on.clusters), reverse=True)[:5]}")

# M4: the clock — same-region vs cross-region, daily vs weekly full-sample
def region(p): return p.split("/")[1] if p.count("/") >= 2 else "?"
def wk(b):
    o = collections.defaultdict(float)
    for d, r in b.items():
        y, w, _ = dt.date.fromisoformat(d[:10]).isocalendar(); o[f"{y}-W{w:02d}"] += r
    return o
def pear(a, b):
    k = sorted(set(a) & set(b))
    if len(k) < 60: return None
    x = [a[i] for i in k]; y = [b[i] for i in k]; mx, my = sum(x)/len(x), sum(y)/len(y)
    sx = math.sqrt(sum((v-mx)**2 for v in x)); sy = math.sqrt(sum((v-my)**2 for v in y))
    return sum((u-mx)*(v-my) for u, v in zip(x, y)) / (sx*sy) if sx and sy else None
W = {p: wk(B[p]) for p in keys}
grp = collections.defaultdict(list)
for i, a in enumerate(keys):
    for b in keys[i+1:]:
        d, w = pear(B[a], B[b]), pear(W[a], W[b])
        if d is None or w is None: continue
        grp["same" if region(a) == region(b) else "cross"].append((d, w))
for g, v in grp.items():
    print(f"M4 {g}-region pairs {len(v)}: mean daily {sum(a for a,_ in v)/len(v):.3f} mean weekly {sum(b for _,b in v)/len(v):.3f}; max daily {max(a for a,_ in v):.3f} max weekly {max(b for _,b in v):.3f}")
allw = sorted(b for v in grp.values() for _, b in v)
print("M4 weekly full-sample pairs", len(allw), "p99", round(q(allw, .99), 3), "max", round(allw[-1], 3), "n>=0.70", sum(1 for x in allw if x >= 0.70))

# M5: each option's cut, and its stability (first half vs second half of each basket's history)
# one calendar cut for every basket: the median of all basket dates (a per-basket
# half would compare different eras across baskets)
_alld = sorted(d for b in B.values() for d in b); CUT = _alld[len(_alld) // 2]
print("M5 halves cut at", CUT)
def halves(b, part):
    return {d: r for d, r in b.items() if (d < CUT) == (part == 0)}
H = [{p: h for p in keys if len(h := halves(B[p], k)) > 240} for k in (0, 1)]
def comates(cl):
    m = {}
    for c in cl:
        for p in c: m[p] = frozenset(set(c) - {p})
    return m
def agree(c1, c2):
    m1, m2 = comates(c1), comates(c2); ks = set(m1) & set(m2)
    return sum(1 for p in ks if m1[p] == m2[p]), len(ks)
opts = {
    "O0 tail 0.85": lambda s: tail_clusters(s, linkage=0.85),
    "O1 tail 0.70": lambda s: tail_clusters(s, linkage=0.70),
    "O2 tail 0.60": lambda s: tail_clusters(s, linkage=0.60),
    "O3 ONC (creation default)": lambda s: cluster_trials(s).clusters,
}
for name, f in opts.items():
    full = f(B); a, b = f(H[0]), f(H[1]); same, n = agree(a, b)
    sizes = sorted((len(c) for c in full), reverse=True)
    print(f"M5 {name}: {len(full)} blocs of {len(B)}; largest {sizes[:4]}; halves {len(a)} / {len(b)} blocs, patches with unchanged mates {same}/{n}")
    if name.startswith("O3"):
        for c in sorted(full, key=len, reverse=True)[:3]: print("M5   ONC bloc", list(c)[:10])
    if name.startswith("O1"):
        print("M5   0.70 largest", list(max(full, key=len)))
ct = cluster_trials(B); print(f"M5 Kish design effect over baskets {ct.design_effect_trials:.1f} (mean tail rho {ct.mean_tail_correlation:.3f})")

# M6: a count with NO threshold — participation ratio of the pairwise tail matrix
# (family_collinearity, the estate's one eigenspectrum; unmeasured pair = 0, R-CL-25)
from adaptive_apex.research.family_collinearity import eigenvalues, participation_ratio
def pr_of(series, use_full=False):
    ks = sorted(series); ix = {k: i for i, k in enumerate(ks)}
    m = [[1.0 if i == j else 0.0 for j in range(len(ks))] for i in range(len(ks))]
    for x in tail_correlations(series):
        v = x.full_sample_correlation if use_full else x.correlation
        if v is None: continue
        i, j = ix[x.symbol_a], ix[x.symbol_b]; m[i][j] = m[j][i] = v
    ev = eigenvalues(m)
    return participation_ratio(ev), min(ev)
for lab, s in (("tail", B), ("half1", H[0]), ("half2", H[1]), ("null", sh)):
    pr, mn = pr_of(s); print(f"M6 PR {lab} tail matrix: {pr:.2f} of {len(s)} (min eigenvalue {mn:.3f})")
pr, mn = pr_of(B, use_full=True); print(f"M6 PR full-sample matrix: {pr:.2f} of {len(B)} (min eigenvalue {mn:.3f})")
