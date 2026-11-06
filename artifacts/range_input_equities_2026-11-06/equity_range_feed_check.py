"""Second-feed check of the vendor's daily range on US equities (read-only).
The day's 15-minute closes (the vendor's intraday feed, raw prices) must lie
inside the daily [low, high] (the daily file's raw columns).  A daily range on
another day, another clock or another price scale would break containment; a
range carrying prints outside the session would be far wider than the closes."""
import csv, glob, json, os, sys, statistics, collections
sys.path.insert(0, ".")
from adaptive_apex.runtime.durable_replace import read_shared_text
res = {}; tot = collections.Counter(); ratios = []
for p15 in sorted(glob.glob("data/cache/*_US_15m.csv")):
    name = os.path.basename(p15).replace("_US_15m.csv", "")
    pd = f"data/cache/{name}_US_ohlcv.csv"
    if not os.path.exists(pd): continue
    day = {}
    for r in csv.DictReader(read_shared_text(pd).splitlines()):
        day[r["date"][:10]] = (float(r["high"]), float(r["low"]), float(r["close"]))
    intr = collections.defaultdict(list)
    rows = list(csv.reader(read_shared_text(p15).splitlines()))[1:]
    for r in rows:
        try: intr[r[0][:10]].append(float(r[1]))
        except (ValueError, IndexError): pass
    n = out = zero = 0; rr = []
    for d, cl in intr.items():
        if d not in day or len(cl) < 20: continue
        H, L, C = day[d]
        if H <= L: zero += 1; continue
        n += 1; tol = 0.0005 * C                      # 5 bps: rounding and the bar's stamp
        if max(cl) > H + tol or min(cl) < L - tol: out += 1
        w = max(cl) - min(cl)
        if w > 0: rr.append((H - L) / w)
    if n < 200: continue
    res[name] = {"days": n, "days_outside": out, "share": round(out / n, 4), "zero_range_days": zero,
                 "median_range_over_close_range": round(statistics.median(rr), 3)}
    tot["days"] += n; tot["out"] += out; ratios += rr
summary = {"names": len(res), "days": tot["days"], "days_outside": tot["out"], "share": round(tot["out"] / max(tot["days"], 1), 4),
           "median_range_over_close_range": round(statistics.median(ratios), 3),
           "p95_range_over_close_range": round(sorted(ratios)[int(.95 * len(ratios))], 3),
           "worst": sorted(((v["share"], k) for k, v in res.items()), reverse=True)[:5]}
json.dump({"summary": summary, "per_name": res}, open(sys.argv[1], "w"), indent=1); print(json.dumps(summary, indent=1))
