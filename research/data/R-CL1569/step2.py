"""CL-1569 step 2: the sources' effective-number formulas on our matrices (read-only).
Nyholt (2004) / Cheverud (2001): Meff = 1 + (M-1)(1 - Var(lambda)/M).
Li & Ji (2005): Meff = sum over |lambda| of I(|lambda|>=1) + (|lambda| - floor(|lambda|)).
Usage: py -3.14 research/data/R-CL1569/step2.py <live root> <universe json>"""
import math, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.prospecting.universe_graph import load
from adaptive_apex.prospecting.emission import cache_only_series_provider
from adaptive_apex.prospecting.diversification import basket_returns
from adaptive_apex.research.tail_correlation import tail_correlations
from adaptive_apex.research.family_collinearity import eigenvalues, participation_ratio
SEED = 20261223
live = Path(sys.argv[1]); snap = load(sys.argv[2])
prov = cache_only_series_provider(live / "data" / "cache")
ps = {}
for n in snap.all_nodes:
    s = prov(n)
    if s and len(s) > 1: ps.setdefault(n.patch_id, {})[n.instrument] = s
B = {p: b for p, m in ps.items() if (b := basket_returns(m))}
keys = sorted(B)
_alld = sorted(d for b in B.values() for d in b); CUT = _alld[len(_alld) // 2]
H = [{p: h for p in keys if len(h := {d: r for d, r in B[p].items() if (d < CUT) == (k == 0)}) > 240} for k in (0, 1)]
rng = random.Random(SEED)
NULL = {}
for p in keys:
    ds = list(B[p]); vs = [B[p][d] for d in ds]; rng.shuffle(vs); NULL[p] = dict(zip(ds, vs))
def matrix(series, use_full):
    ks = sorted(series); ix = {k: i for i, k in enumerate(ks)}
    m = [[1.0 if i == j else 0.0 for j in range(len(ks))] for i in range(len(ks))]
    for x in tail_correlations(series):
        v = x.full_sample_correlation if use_full else x.correlation
        if v is None: continue
        i, j = ix[x.symbol_a], ix[x.symbol_b]; m[i][j] = m[j][i] = v
    return m
def nyholt(ev):
    M = len(ev); mu = sum(ev) / M; var = sum((l - mu) ** 2 for l in ev) / (M - 1)
    return 1 + (M - 1) * (1 - var / M)
def liji(ev):
    return sum((1 if abs(l) >= 1 else 0) + (abs(l) - math.floor(abs(l))) for l in ev)
for lab, s in (("all", B), ("half1", H[0]), ("half2", H[1]), ("null", NULL)):
    for kind in ("full", "tail"):
        ev = eigenvalues(matrix(s, kind == "full"))
        print(f"{lab:5s} {kind}: M {len(ev)}  PR {participation_ratio(ev):6.2f}  Nyholt {nyholt(ev):6.2f}  Li-Ji {liji(ev):6.2f}  top eig {ev[0]:.2f}  min eig {ev[-1]:.3f}  negatives {sum(1 for l in ev if l < 0)}")
