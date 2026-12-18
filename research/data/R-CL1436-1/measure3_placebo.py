"""F341 step 1, option O-F on the live stores (read-only): each cell's selected set,
mean pairwise residual correlation, ranked against 200 random same-size subsets drawn
from the same patch's eligible members (seed 1436), at the 2026Q4 boundary week.
Same loaders and residualisation as measure2.py."""
import json, sys, collections, datetime as dt
import numpy as np
sys.path.insert(0, r"C:/dev/AdaptiveApex/wt-A1")
from adaptive_apex.prospecting.universe_graph import InstrumentNode
from adaptive_apex.prospecting.emission import cache_only_series_provider
from adaptive_apex.prospecting.crowding import (rolling_residuals, mean_pairwise_correlation,
    BETA_WINDOW, COMOMENTUM_WINDOW, MIN_MEMBERS)
LIVE = r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"
U = json.load(open(LIVE + "/data/prospecting/universe_u-2026-12-18.json", encoding="utf-8"))
P = json.load(open(LIVE + "/data/prospecting/presence_records.json", encoding="utf-8"))["records"]
prov = cache_only_series_provider(LIVE + "/data/cache")
nodes = [InstrumentNode(**x) for x in U["nodes"]]
r2i = {str(n.catalogue.get("research_symbol") or n.instrument): n for n in nodes}
def wk_of(d):
    y, w, _ = dt.date.fromisoformat(d[:10]).isocalendar(); return (y, w)
weekly = {}
for n in nodes:
    s = prov(n)
    if not s or len(s) < 30: continue
    wk = {wk_of(d): v for d, v in s if v > 0}
    ks = sorted(wk)
    weekly[n.instrument] = {ks[i]: float(np.log(wk[ks[i]] / wk[ks[i-1]])) for i in range(1, len(ks))}
cls = {n.instrument: n.asset_class for n in nodes}
members = collections.defaultdict(set); members_class = collections.defaultdict(list)
for n in nodes: members[n.patch_id].add(n.instrument); members_class[n.asset_class].append(n.instrument)
sel = collections.defaultdict(set)
for r in P:
    if r.get("tier") == "recut" and r.get("present"):
        n = r2i.get(r["instrument"])
        if n: sel[(n.patch_id, r["family"])].add(n.instrument)
allweeks = sorted({w for s in weekly.values() for w in s})
NEED = BETA_WINDOW + COMOMENTUM_WINDOW + 3
END = wk_of("2026-10-01")
weeks = [w for w in allweeks if w < END][-NEED:]
def full(i): s = weekly.get(i, {}); return all(w in s for w in weeks)
cache = {}
def patch_resid(patch):
    if patch in cache: return cache[patch]
    ins = sorted(i for i in members[patch] if full(i))
    if len(ins) < 2 * MIN_MEMBERS: cache[patch] = None; return None
    mk = [i for i in members_class[cls[ins[0]]] if full(i)]
    R = np.array([[weekly[i][w] for i in ins] for w in weeks])
    mkt = np.array([[np.mean([weekly[i][w] for i in mk])] for w in weeks])
    res = rolling_residuals(R, np.hstack([mkt, R.mean(axis=1, keepdims=True)]))[-COMOMENTUM_WINDOW:]
    cache[patch] = (ins, res); return cache[patch]
rng = np.random.default_rng(1436)
pct = []
for (patch, fam), s in sorted(sel.items()):
    pr = patch_resid(patch)
    if pr is None: continue
    ins, res = pr
    idx = [k for k, i in enumerate(ins) if i in s]
    if len(idx) < MIN_MEMBERS or len(ins) - len(idx) < MIN_MEMBERS: continue
    obs = mean_pairwise_correlation(res[:, idx])
    draws = [mean_pairwise_correlation(res[:, rng.choice(len(ins), len(idx), replace=False)]) for _ in range(200)]
    pct.append((patch, fam, len(idx), sum(d < obs for d in draws) / 200))
q = collections.Counter(min(4, int(p * 5)) for *_, p in pct)
print("O-F cells", len(pct), "patches", len({p[0] for p in pct}), file=sys.stderr)
print("placebo quintile dist (1..5):", [q[k] for k in range(5)], "null 20% each =", round(len(pct) / 5, 1), file=sys.stderr)
sys.stdout.write(json.dumps(pct, indent=0))  # redirected to m3_placebo.json by the caller
