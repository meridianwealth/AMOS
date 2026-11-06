"""FX: does our own 17:00 New York candle's [low, high] hold the vendor's 15m
closes of the same window?  A second series against the candle store, read-only,
no return read.  A 15m close outside the day's range by more than 1 bp is a
range the store does not hold."""
import csv, json, sys, bisect, datetime as dt, statistics
sys.path.insert(0, ".")
from adaptive_apex.runtime.durable_replace import read_shared_text
out = {}
for pair in ("CHFSGD","CHFZAR","EURUSD","MXNZAR","USDCHF","USDMXN","USDSGD","USDZAR"):
    try: txt = read_shared_text(f"data/cache/{pair}_FOREX_15m.csv")
    except Exception as e: out[pair] = {"absent": str(e)[:60]}; continue
    ts, px = [], []
    for r in csv.reader(txt.splitlines()[1:]):
        ts.append(r[0].replace(" ", "T")[:16]); px.append(float(r[1]))
    rows = list(csv.DictReader(read_shared_text(f"data/cache/fx_candles/{pair}_FOREX_daily.csv").splitlines()))
    days = bad = pts = badpts = 0; ratio = []; worst = 0.0
    for r in rows:
        if r["state"] != "COMPLETE" or r["date"] < "2021-01-01": continue
        a, b = r["first"][:16], r["last"][:16]
        i, j = bisect.bisect_left(ts, a), bisect.bisect_right(ts, b)
        if j - i < 40: continue
        lo, hi = float(r["low"]), float(r["high"]); seg = px[i:j]
        o = [max((lo - p) / p, (p - hi) / p) * 1e4 for p in seg]
        n = sum(x > 1.0 for x in o)
        days += 1; pts += len(seg); badpts += n; bad += n > 0; worst = max(worst, max(o))
        if max(seg) > min(seg): ratio.append((hi - lo) / (max(seg) - min(seg)))
    out[pair] = {"first_15m": ts[0], "last_15m": ts[-1], "days": days, "days_with_a_close_outside": bad,
                 "share": round(bad / max(days, 1), 4), "closes": pts, "closes_outside": badpts,
                 "worst_bps": round(worst, 1), "median_range_over_15m_close_range": round(statistics.median(ratio), 3) if ratio else None}
    print(pair, out[pair])
json.dump(out, open(sys.argv[1], "w"), indent=1)
