import json, collections
root = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
b = json.load(open(root + r"\data\prospecting\screen_buckets.json", encoding="utf-8"))
exp = {v["instrument"] for v in b["verdicts"] if v["bucket"]=="approved" and v.get("valid_until","9") < "2026-12-11"}
hits = collections.Counter(); rows=[]
for line in open(root + r"\data\tester\registry.jsonl", encoding="utf-8"):
    try: r = json.loads(line)
    except ValueError: continue
    ms = [str(m) for m in (r.get("instruments") or [])] or [str(r.get("instrument") or "")]
    for m in ms:
        if m in exp:
            hits[m]+=1; rows.append((r.get("strategy_id"), m, r.get("admitted_on") or r.get("on") or r.get("registered_on"), r.get("status") or r.get("event")))
print(len(rows), len(hits)); print(rows[:20])
