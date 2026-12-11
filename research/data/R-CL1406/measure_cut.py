"""CL-1406 own measurement: on one tick, which proposals' patches sit inside the daily cut.
Inside = the patch is PINNED, or the cut is not full, or its allocator rank is no worse than the
worst rank on the table (tie = could place inside by its own vol). Ranks are the tick's INDEX_VALUE
order (focus first is approximated by index order). Run: py -3.14 measure_cut.py LEDGER TABLE DAY"""
import json, sys, collections
led, tab, day = sys.argv[1:4]
iv = {}; props = []
for line in open(led, encoding="utf-8"):
    r = json.loads(line)
    if str(r.get("occurred_at"))[:10] != day: continue
    if r["event"] == "INDEX_VALUE" and r.get("patch_id"): iv[r["patch_id"]] = r.get("expected_value")
    if r["event"] == "FOCUS_DECISION": iv.setdefault(r["patch_id"], r.get("expected_value"))
    if r["event"] == "ACQUISITION_PROPOSAL": props.append(r.get("patch_id"))
order = sorted((p for p in iv if iv[p] is not None), key=lambda p: -iv[p])
rank = {p: i for i, p in enumerate(order)}
t = json.load(open(tab, encoding="utf-8"))
rows = t["rows"]; k = len(rows)
worst = max(rank.get(r["patch_id"], 10**6) for r in rows)
res = collections.Counter()
for p in props:
    r = rank.get(p, 10**6)
    res["inside" if r <= worst else "below"] += 1
    if p not in rank: res["patch_unindexed"] += 1
print(json.dumps({"day": day, "table_generated_on": t.get("generated_on"), "table_rows": k,
  "indexed_patches": len(order), "worst_rank_on_table": worst, "proposals": len(props),
  "proposal_patches": len(set(props)), "by_cut": dict(res)}, indent=1))
