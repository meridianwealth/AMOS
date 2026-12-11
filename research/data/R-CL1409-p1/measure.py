"""CL-1409 part 1: cut the return taxonomy on today's universe from the cache, as the tick would
(read-only). Usage: py -3.14 research/data/R-CL1409-p1/measure.py <live root> <universe json>"""
import collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adaptive_apex.prospecting.universe_graph import load
from adaptive_apex.prospecting.emission import cache_only_series_provider
from adaptive_apex.prospecting.diversification import basket_returns
from adaptive_apex.prospecting.taxonomy import cut_return_taxonomy, effective_patch_count
live = Path(sys.argv[1]); snap = load(sys.argv[2])
prov = cache_only_series_provider(live / "data" / "cache")
ps = {}
for n in snap.all_nodes:
    s = prov(n)
    if s and len(s) > 1:
        ps.setdefault(n.patch_id, {})[n.instrument] = s
pat = sorted({n.patch_id for n in snap.all_nodes})
print("patches in snapshot", len(pat), "with any series", len(ps))
baskets = {p: basket_returns(m) for p, m in ps.items()}
lens = sorted(len(b) for b in baskets.values()); print("basket days: min", lens[0], "median", lens[len(lens)//2], "max", lens[-1])
for lk in (0.70, 0.85, 0.95):
    t = cut_return_taxonomy(baskets, version="m", taken_on="2026-12-11", linkage=lk)
    blocs = collections.defaultdict(list)
    for p, b in t.cluster_of.items(): blocs[b].append(p)
    big = sorted(blocs.values(), key=len, reverse=True)[:3]
    print(f"linkage {lk}: patches {len(t.cluster_of)} blocs {effective_patch_count(t)}; largest {[len(b) for b in big]}; e.g. {big[0][:6]}")
# drift: cut on the first half of history vs the full
half = {p: dict(list(b.items())[: len(b)//2]) for p, b in baskets.items() if len(b) > 60}
t1 = cut_return_taxonomy(half, version="h", taken_on="x"); t2 = cut_return_taxonomy({p: baskets[p] for p in half}, version="f", taken_on="y")
moved = sum(1 for p in half if (t1.cluster_of[p] in {t1.cluster_of[q] for q in half if q != p and t1.cluster_of[q]==t1.cluster_of[p]}) != (t2.cluster_of[p] in {t2.cluster_of[q] for q in half if q != p and t2.cluster_of[q]==t2.cluster_of[p]}))
print("first-half vs full history at 0.85: blocs", effective_patch_count(t1), "->", effective_patch_count(t2), "; patches whose singleton/grouped status changed", moved)
# distribution of pairwise tail and full-sample correlation between patch baskets
from adaptive_apex.research.tail_correlation import tail_correlations
tc = [p.correlation for p in tail_correlations(baskets) if p.correlation is not None]
tc.sort(); q = lambda a, f: a[int(f * (len(a) - 1))]
print("tail corr pairs", len(tc), "measured; p50", round(q(tc, .5), 3), "p90", round(q(tc, .9), 3), "p99", round(q(tc, .99), 3), "max", round(tc[-1], 3))
import math
def full(a, b):
    d = sorted(set(a) & set(b))
    if len(d) < 60: return None
    x = [a[k] for k in d]; y = [b[k] for k in d]; mx = sum(x)/len(x); my = sum(y)/len(y)
    sx = math.sqrt(sum((v-mx)**2 for v in x)); sy = math.sqrt(sum((v-my)**2 for v in y))
    return sum((u-mx)*(v-my) for u, v in zip(x, y)) / (sx*sy) if sx and sy else None
ks = sorted(baskets); fc = sorted(c for i, a in enumerate(ks) for b in ks[i+1:] if (c := full(baskets[a], baskets[b])) is not None)
print("full-sample corr pairs", len(fc), "p50", round(q(fc, .5), 3), "p90", round(q(fc, .9), 3), "p99", round(q(fc, .99), 3), "max", round(fc[-1], 3))
