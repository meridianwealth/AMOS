"""CL-1432 own-measurement: old base-cut join vs new exact join on the live stores."""
import json, glob, sys, collections
LIVE = sys.argv[1]
sys.path.insert(0, sys.argv[2])
from adaptive_apex.prospecting.creation_universe_sync import row_symbols, lookup
from adaptive_apex.prospecting.handoff import spawned_strategies
from adaptive_apex.prospecting.vindication_arms import stamp_class
bare = lambda s: s.rsplit(".", 1)[0] if "." in s else s
t = json.load(open(f"{LIVE}/data/prospecting/targeting_table.json", encoding="utf-8"))
rows = t.get("rows", t) if isinstance(t, dict) else t
sp = spawned_strategies(f"{LIVE}/data/trials/kc4_pool.jsonl")
old_t = {bare(str(r["instrument"])) for r in rows}
old_c = {bare(str(r["instrument"])): stamp_class(r.get("stamps")) for r in rows}
new_t, new_c = {}, {}
for r in rows:
    for k in row_symbols(str(r["instrument"]), r.get("venue")):
        new_t[k] = True; new_c.setdefault(k, stamp_class(r.get("stamps")))
on_old = sum(bare(s["instrument"]) in old_t for s in sp)
on_new = sum(lookup(new_t, s["instrument"]) is not None for s in sp)
diff = collections.Counter()
for s in sp:
    o = bare(s["instrument"]) in old_t; n = lookup(new_t, s["instrument"]) is not None
    if o != n: diff[(s["instrument"], "old" if o else "new")] += 1
cls_diff = collections.Counter()
for s in sp:
    if bare(s["instrument"]) in old_t and lookup(new_t, s["instrument"]) is not None:
        if old_c[bare(s["instrument"])] != lookup(new_c, s["instrument"]):
            cls_diff[s["instrument"]] += 1
print("table rows", len(rows), "spawned", len(sp))
print("on table: old", on_old, "new", on_new)
print("join differs (instrument, matched only by):", dict(diff.most_common(30)))
print("class differs on both-matched:", dict(cls_diff))
# patches: latest snapshot
snap = sorted(glob.glob(f"{LIVE}/data/prospecting/universe_u-*.json"))[-1]
nodes = json.load(open(snap, encoding="utf-8"))["nodes"]
op, np_ = {}, {}
for n in nodes:
    p = f"{n['asset_class']}/{n['market']}/{n['segment']}"
    op.setdefault(str(n["instrument"]), p); op.setdefault(bare(str(n["instrument"])), p)
    for k in row_symbols(str(n["instrument"]), n.get("venue")): np_.setdefault(k, p)
pd = collections.Counter()
for s in sp:
    a = op.get(s["instrument"]) or op.get(bare(s["instrument"])); b = lookup(np_, s["instrument"])
    if a != b: pd[(s["instrument"], a, b)] += 1
print("snapshot", snap[-25:], "patch differs:", len(pd), "spawns; distinct", len(pd))
for k, v in pd.most_common(15): print("  ", k, v)
# prior_order: stamps old (last wins on base) vs new, per bar, over every creation-universe symbol
from adaptive_apex.research.spawn_priors import family_bar_prior
os_, ns = {}, {}
for r in rows:
    if isinstance(r.get("stamps"), dict):
        os_[bare(str(r["instrument"]))] = r["stamps"]
        for k in row_symbols(str(r["instrument"]), r.get("venue")): ns.setdefault(k, r["stamps"])
uni = glob.glob(f"{LIVE}/data/**/creation_universe*.json", recursive=True)
print("creation universe files", uni[:3])
syms = set()
for u in uni[:1]:
    d = json.load(open(u, encoding="utf-8"))
    for cls, es in (d.items() if isinstance(d, dict) else []):
        if isinstance(es, list):
            syms |= {e.get("symbol") for e in es if isinstance(e, dict)}
syms |= {s["instrument"] for s in sp}
wd = []
for sym in sorted(x for x in syms if x):
    for bar in ("1d", "1h", "4h", "15m"):
        a = os_.get(bare(sym)); b = lookup(ns, sym)
        wa = family_bar_prior(a, family="", bar=bar)[0] if a is not None else 0.5
        wb = family_bar_prior(b, family="", bar=bar)[0] if b is not None else 0.5
        if (a is None) != (b is None) or wa != wb: wd.append((sym, bar, wa, wb, a is None, b is None))
print("symbols", len(syms), "prior_order weight/stamp differs:", len(wd))
for x in wd[:20]: print("  ", x)
