import json, os, collections
D = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\prospecting"
snap = json.load(open(os.path.join(D, "universe_u-2026-12-10.json"), encoding="utf-8"))
keys = {(n["instrument"], n["venue"]) for n in snap["nodes"]}
B = json.load(open(os.path.join(D, "screen_buckets.json"), encoding="utf-8"))["verdicts"]
exp = [v for v in B if v["bucket"]=="approved" and v["valid_until"] < "2026-12-10"]
print("expired approvals in today's snapshot", sum((v["instrument"], v["venue"]) in keys for v in exp))
print("expired examples", [(v["instrument"], v["venue"], v["screened_on"], v["basis"][:60]) for v in exp[:6]])
print("verdicts not in today's snapshot", sum((v["instrument"], v["venue"]) not in keys for v in B))
# patch ids for fx / commodity today
pc = collections.defaultdict(set)
for n in snap["nodes"]:
    pc[n["asset_class"]].add(n.get("market","?") + "|" + n.get("segment","?"))
print({c: sorted(v)[:10] for c, v in pc.items() if c in ("forex","commodity")})
idx = collections.Counter(); foc = collections.Counter()
with open(os.path.join(D, "fabric_ledger.jsonl"), encoding="utf-8", errors="replace") as fh:
    for line in fh:
        if '"recorded_on": "2026-12-10"' not in line: continue
        if '"INDEX_VALUE"' in line or '"FOCUS_DECISION"' in line:
            e = json.loads(line); p = e["patch_id"]
            (idx if e["event"]=="INDEX_VALUE" else foc)[p.split("/")[0]] += 1
            if p.split("/")[0] in ("forex","fx","commodity","commodities"): print(e["event"], p, e["expected_value"])
print("12-10 INDEX_VALUE by class prefix", dict(idx), "FOCUS", dict(foc))
