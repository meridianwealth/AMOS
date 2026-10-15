import json, collections, statistics as st
R = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\loop_state"
rows = []
for fn in ("bg_passes.jsonl", "bg_failures.jsonl"):
    with open(R + "\\" + fn, encoding="utf-8") as fh:
        for line in fh:
            try: r = json.loads(line)
            except Exception: continue
            if r.get("kc4_spa_p") is None: continue
            r["_src"] = fn; rows.append(r)
print("rows with kc4_spa_p", len(rows))
cell = collections.defaultdict(set)
for r in rows:
    cell[(r.get("instrument"), r.get("interval", "1d"))].add(r.get("family"))
k = collections.Counter(len(v) for v in cell.values())
print("cells", len(cell)); print("families per cell dist", sorted(k.items()))
kc4 = [r for r in rows if r.get("kc4_pass")]
print("kc4 pass rate", len(kc4) / len(rows))
g1p = [r for r in rows if r.get("g1_state") == "PASSED"]
print("g1 pass rate", len(g1p) / len(rows))
both = [r for r in rows if r.get("g1_state") == "PASSED" and r.get("kc4_pass")]
print("g1|kc4", len(both) / max(1, len(kc4)), "kc4|g1", len(both) / max(1, len(g1p)))
fin = [r for r in rows if r.get("final_pass")]
print("final", len(fin))
ps = [r["kc4_spa_p"] for r in rows]
print("kc4 p deciles", [round(x, 3) for x in st.quantiles(ps, n=10)])
print("p<=0.05 share", sum(p <= 0.05 for p in ps) / len(ps))
# p-value uniformity check under null: if pure null, share p<=.05 ~ .05 per row
xr = [r for r in rows if r.get("kc4_cross_rule")]
print("rows with cross_rule record", len(xr))
for r in xr[:5]: print(r["kc4_cross_rule"].get("state"), r["kc4_cross_rule"].get("p_candidate"), r["kc4_cross_rule"].get("pool_size"))
json.dump({"fam_per_cell": sorted(k.items())}, open(r"C:\Users\info\AppData\Local\Temp\claude\C--dev-AdaptiveApex-Adaptive-Apex-OneClick-Prod\02858aaf-f90c-4b55-8bcc-e6cb87620c3d\scratchpad\breaktest\f08\fam_per_cell.json", "w"))
