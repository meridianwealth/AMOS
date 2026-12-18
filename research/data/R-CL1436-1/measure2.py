"""F341 step-1 measurement: break each option on the live stores (read-only)."""
import json, sys, collections, datetime as dt
import numpy as np
sys.path.insert(0, r"C:/dev/AdaptiveApex/wt-A1")
from adaptive_apex.prospecting.universe_graph import InstrumentNode
from adaptive_apex.prospecting.emission import cache_only_series_provider
from adaptive_apex.prospecting.crowding import (rolling_residuals, comomentum, quintile_score,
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
    wk = {}
    for d, v in s:
        if v > 0: wk[wk_of(d)] = v
    ks = sorted(wk)
    weekly[n.instrument] = {ks[i]: float(np.log(wk[ks[i]] / wk[ks[i-1]])) for i in range(1, len(ks))}
cls = {n.instrument: n.asset_class for n in nodes}
members = collections.defaultdict(set)
for n in nodes: members[n.patch_id].add(n.instrument)
sel = collections.defaultdict(set)
for r in P:
    if r.get("tier") == "recut" and r.get("present"):
        n = r2i.get(r["instrument"])
        if n: sel[(n.patch_id, r["family"])].add(n.instrument)
allweeks = sorted({w for s in weekly.values() for w in s})
def boundary_weeks():
    out = []
    y, q = 2026, 4
    for _ in range(16):
        m = 3 * (q - 1) + 1
        b = dt.date(y, m, 1); out.append((f"{y}Q{q}", wk_of(b.isoformat())))
        q -= 1
        if q == 0: q, y = 4, y - 1
    return out
B = boundary_weeks()
NEED = BETA_WINDOW + COMOMENTUM_WINDOW + 3
def value_at(patch, chosen, bench, endwk):
    weeks = [w for w in allweeks if w < endwk][-NEED:]
    if len(weeks) < NEED: return None, "short"
    def full(i): s = weekly.get(i, {}); return all(w in s for w in weeks)
    sl = [i for i in sorted(chosen) if full(i)]; bl = [i for i in sorted(bench) if full(i)]
    if len(sl) < MIN_MEMBERS or len(bl) < MIN_MEMBERS: return None, "members"
    mk = [i for i in members_class[cls[sl[0]]] if full(i)]
    R = np.array([[weekly[i][w] for i in sl + bl] for w in weeks])
    mkt = np.array([[np.mean([weekly[i][w] for i in mk])] for w in weeks])
    seg = R.mean(axis=1, keepdims=True)
    res = rolling_residuals(R, np.hstack([mkt, seg]))
    v, _ = comomentum(res[:, :len(sl)], res[:, len(sl):])
    return v, "ok"
members_class = collections.defaultdict(list)
for n in nodes: members_class[n.asset_class].append(n.instrument)
out = []
for (patch, fam), s in sorted(sel.items()):
    bench = members[patch] - s
    if len(s) < MIN_MEMBERS or len(bench) < MIN_MEMBERS: continue
    row = {"patch": patch, "family": fam, "n_sel": len(s), "n_bench": len(bench), "values": {}}
    for label, w in B:
        v, why = value_at(patch, s, bench, w)
        row["values"][label] = v
    out.append(row)
sys.stdout.write(json.dumps(out, indent=0))  # redirected to m2.json by the caller
print("cells", len(out), file=sys.stderr)
