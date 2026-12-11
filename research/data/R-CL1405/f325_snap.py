import json, collections, yaml
root = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\prospecting"
b = json.load(open(root + r"\screen_buckets.json", encoding="utf-8"))
s = json.load(open(root + r"\universe_u-2026-12-11.json", encoding="utf-8"))
print(list(s.keys())[:10])
nodes = s.get("nodes") or s.get("all_nodes") or []
print(len(nodes), nodes[0] if nodes else None)
keys = {(n.get("instrument"), n.get("venue")) for n in nodes}
c = collections.Counter()
for v in b["verdicts"]:
    if v["bucket"] != "approved": continue
    ins = (v["instrument"], v["venue"]) in keys
    c[(v.get("valid_until"), v["venue"], "in_snapshot" if ins else "OUT")] += 1
for k, n in sorted(c.items()): print(k, n)
syn = yaml.safe_load(open(root + r"\instrument_universe_synced.yaml", encoding="utf-8"))
print({k: len(v) for k, v in syn.items()})
fx_in_eq = [e["symbol"] for e in syn.get("equities_singles", []) if e["symbol"].endswith(".FOREX")]
print("FOREX under equities_singles:", len(fx_in_eq))
