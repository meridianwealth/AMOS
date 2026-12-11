import json, collections
root = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data"
b = json.load(open(root + r"\prospecting\screen_buckets.json", encoding="utf-8"))
exp = {v["instrument"] for v in b["verdicts"] if v["bucket"]=="approved" and v["valid_until"]<"2026-12-11"}
twin = {e[3:6]+e[0:3]+".FOREX" for e in exp}
for name in (r"\trials\kc4_pool.jsonl", r"\loop_state\bg_events.jsonl"):
    c = collections.Counter(); dates = collections.Counter()
    for line in open(root + name, encoding="utf-8", errors="replace"):
        hit_e = any(e in line for e in exp); hit_t = any(t in line for t in twin)
        if hit_e or hit_t:
            c[("expired" if hit_e else "twin")] += 1
            if hit_e:
                try: r = json.loads(line); dates[str(r.get("run_on") or r.get("on") or r.get("registered_on") or r.get("date") or "?")[:7]] += 1
                except ValueError: pass
    print(name, dict(c), sorted(dates.items()))
