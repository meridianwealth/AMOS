import json, collections, sys
p = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\health\harness_ledger.jsonl"
bad = collections.defaultdict(list); days=set()
for line in open(p, encoding="utf-8", errors="replace"):
    try: r = json.loads(line)
    except ValueError: continue
    q = r.get("question_id","")
    if q.startswith("ARCH.append_only") or q.startswith("ARCH.evidence_snapshot"):
        days.add(r.get("run_on"))
        if r.get("outcome") not in ("GREEN","SKIPPED"):
            bad[q].append((r.get("run_on"), r.get("outcome"), (r.get("detail") or "")[:160]))
print("run days with append_only receipts:", len(days), min(days) if days else None, max(days) if days else None)
for q, v in sorted(bad.items()):
    ds = sorted({d for d,_,_ in v})
    print(q, len(ds), "days:", ds[0], "->", ds[-1], v[0][1], "|", v[-1][2])
