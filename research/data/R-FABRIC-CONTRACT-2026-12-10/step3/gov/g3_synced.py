import json, yaml, collections
D = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\prospecting"
B = json.load(open(D + r"\screen_buckets.json", encoding="utf-8"))["verdicts"]
exp = [v for v in B if v["bucket"]=="approved" and v["valid_until"] < "2026-12-10"]
print("full basis example:", exp[0]["basis"])
print(collections.Counter(v["instrument"].split(".")[-1] for v in exp), collections.Counter(v["venue"] for v in exp))
y = yaml.safe_load(open(D + r"\instrument_universe_synced.yaml", encoding="utf-8"))
syms = {e["symbol"] for cls in y.values() if isinstance(cls, list) for e in cls}
print("synced classes", {k: len(v) for k, v in y.items() if isinstance(v, list)})
print("expired approvals present in synced yaml:", sum(v["instrument"] in syms or v["instrument"]+".CC" in syms for v in exp), "of", len(exp))
