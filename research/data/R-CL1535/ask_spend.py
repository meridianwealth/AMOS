# R-CL1535 step 1 (session A13, 2026-12-23): real ask-tier spend per run and per day, read-only over the live
# data/alerts/asks.jsonl. Run with the live tree as cwd.
import json, collections
runs, days, overs, nonzero = 0, collections.defaultdict(float), [], []
for l in open("data/alerts/asks.jsonl", encoding="utf-8", errors="replace"):
    try:
        r = json.loads(l)
    except ValueError:
        continue
    c = r.get("total_cost_usd", r.get("cost_usd"))
    if not isinstance(c, (int, float)):
        continue
    runs += 1
    t = r.get("at") or r.get("ts") or r.get("asked_at") or ""
    try:
        import datetime as _dt
        d = _dt.datetime.fromtimestamp(float(t), _dt.timezone.utc).date().isoformat()
    except (TypeError, ValueError):
        d = str(t)[:10]
    days[d] += c
    if c > 1.00:
        overs.append((d, round(c, 4), r.get("id") or r.get("ask_id")))
    if c > 0:
        nonzero.append((d, c))
print("runs with a cost", runs, "total USD", round(sum(days.values()), 2))
print("runs over USD 1.00:", len(overs), overs[:12])
print("days:", len(days), "max day USD", round(max(days.values()), 2) if days else None,
      "days over USD 10:", sum(v > 10 for v in days.values()))
print("last day seen", max(days) if days else None, "| runs with cost > 0:", len(nonzero), "| days with spend:", sorted({d for d, _ in nonzero}))
