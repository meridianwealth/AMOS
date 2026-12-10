import json, re, sys, collections
D = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\prospecting"
PERF = re.compile(r"sharpe|pnl|p&l|profit|net_return|cagr|drawdown|sortino|equity_curve|return_pct|\bret(urn)?s?\b|t_stat|alpha", re.I)
pr = json.load(open(D + r"\presence_records.json", encoding="utf-8"))
recs = pr.get("records", [])
keys = collections.Counter(k for r in recs for k in r)
print("presence records", len(recs), "keys", dict(keys))
hits = collections.Counter()
for r in recs:
    for k, v in r.items():
        if isinstance(v, str) and PERF.search(v): hits[(k, PERF.search(v).group(0).lower())] += 1
print("presence perf-word hits", dict(hits))
print("top-level keys", [k for k in pr if k != "records"])
tt = json.load(open(D + r"\targeting_table.json", encoding="utf-8"))
rows = tt["rows"]; print("table", tt.get("generated_on"), len(rows), "row keys", sorted(rows[0]))
print("stamps sample", json.dumps(rows[0].get("stamps"))[:600])
print("rank_basis sample", rows[0]["rank_basis"]); print("index_value sample", rows[0].get("index_value"))
h2 = collections.Counter()
for r in rows:
    for k, v in r.items():
        s = json.dumps(v)
        m = PERF.search(s)
        if m: h2[(k, m.group(0).lower())] += 1
print("table perf-word hits", dict(h2))
