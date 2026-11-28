"""Second pass: drop 15m closes within 30 minutes of either window edge (the
label convention cannot then matter), and say WHERE the outside closes sit:
by year, by UTC hour, by size."""
import csv, json, sys, bisect, collections, datetime as dt
sys.path.insert(0, ".")
from adaptive_apex.runtime.durable_replace import read_shared_text
F = "%Y-%m-%dT%H:%M"
out = {}
for pair in ("CHFSGD","CHFZAR","EURUSD","MXNZAR","USDCHF","USDMXN","USDSGD","USDZAR"):
    ts, px = [], []
    for r in csv.reader(read_shared_text(f"data/cache/{pair}_FOREX_15m.csv").splitlines()[1:]):
        ts.append(r[0].replace(" ", "T")[:16]); px.append(float(r[1]))
    rows = list(csv.DictReader(read_shared_text(f"data/cache/fx_candles/{pair}_FOREX_daily.csv").splitlines()))
    days = bad = pts = badpts = 0; yr = collections.defaultdict(lambda: [0, 0]); hr = collections.Counter(); size = collections.Counter()
    step = collections.Counter()
    for k in range(1, min(len(ts), 20000)):
        step[int((dt.datetime.strptime(ts[-k], F) - dt.datetime.strptime(ts[-k - 1], F)).total_seconds() // 60)] += 1
    for r in rows:
        if r["state"] != "COMPLETE" or r["date"] < "2021-01-01": continue
        a = (dt.datetime.strptime(r["first"][:16], F) + dt.timedelta(minutes=30)).strftime(F)
        b = (dt.datetime.strptime(r["last"][:16], F) - dt.timedelta(minutes=30)).strftime(F)
        i, j = bisect.bisect_left(ts, a), bisect.bisect_right(ts, b)
        if j - i < 40: continue
        lo, hi = float(r["low"]), float(r["high"]); n = 0
        for q in range(i, j):
            p = px[q]; o = max((lo - p) / p, (p - hi) / p) * 1e4
            if o > 1.0:
                n += 1; hr[ts[q][11:13]] += 1
                size["1-3" if o <= 3 else "3-10" if o <= 10 else "10+"] += 1
        y = r["date"][:4]; yr[y][1] += 1; yr[y][0] += n > 0
        days += 1; pts += j - i; badpts += n; bad += n > 0
    out[pair] = {"days": days, "days_outside": bad, "share": round(bad / max(days, 1), 4), "closes": pts, "closes_outside": badpts,
                 "by_year": {y: f"{a}/{b}" for y, (a, b) in sorted(yr.items())}, "by_utc_hour": dict(hr.most_common(6)),
                 "by_size_bps": dict(size), "bar_step_minutes": dict(step.most_common(3))}
    print(pair, json.dumps(out[pair]))
json.dump(out, open(sys.argv[1], "w"), indent=1)
