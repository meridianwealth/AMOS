"""The signal is OURS in both test and live (same vendor feed).  What differs
is the PRICE: the test scores close-to-close on our feed, the order fills at
the broker.  For every entry OUR candle signals (2025-02-01 on, six pairs,
one-day hold) report ONLY the difference, test return minus broker return, in
basis points.  No level of either return is printed: this measures the gap
between test and live, never whether a rule makes money."""
import json, sys, csv, collections, statistics, math, datetime as dt
sys.path.insert(0, ".")
from adaptive_apex.runtime.durable_replace import read_shared_text
RAW = sys.argv[1]; U = dt.timezone.utc; CUT = "2025-02-01"
def sigs(bars, dates):
    H = [bars[d][1] for d in dates]; L = [bars[d][2] for d in dates]; C = [bars[d][3] for d in dates]
    s = collections.defaultdict(set)
    for i in range(20, len(dates) - 1):
        if dates[i] < CUT: continue
        rng = H[i] - L[i]; ibs = (C[i] - L[i]) / rng if rng > 0 else 0.5
        if ibs < 0.2: s["range: close in bottom fifth (buy the dip)"].add(i)
        if ibs > 0.8: s["range: close in top fifth (buy strength)"].add(i)
        if all(rng < H[j] - L[j] for j in range(i - 6, i)) and C[i] > C[i - 1]: s["range: narrowest of 7, up close"].add(i)
        tr = [max(H[j] - L[j], abs(H[j] - C[j - 1]), abs(L[j] - C[j - 1])) for j in range(i - 13, i + 1)]
        if C[i] > sum(C[i - 19:i + 1]) / 20.0 + 1.5 * sum(tr) / 14.0: s["range: close above mean + 1.5 ATR"].add(i)
        if C[i] < C[i - 1] < C[i - 2] < C[i - 3]: s["close: three down closes (buy the dip)"].add(i)
        if C[i] >= max(C[i - 19:i + 1]): s["close: 20-day closing high"].add(i)
    return s
pool = collections.defaultdict(list)
for pair in ("EURUSD", "USDCHF", "USDMXN", "USDSGD", "USDZAR", "CHFZAR"):
    ib = {}
    for b in json.load(open(f"{RAW}/ibkr_{pair}_1d.json"))["data"]:
        d = (dt.datetime.fromtimestamp(b["t"] / 1000, U) + dt.timedelta(hours=23, minutes=45)).strftime("%Y-%m-%d"); ib[d] = (b["o"], b["h"], b["l"], b["c"])
    own = {r["date"]: (float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]))
           for r in csv.DictReader(read_shared_text(f"data/cache/fx_candles/{pair}_FOREX_daily.csv").splitlines()) if r["state"] == "COMPLETE"}
    dates = sorted(d for d in ib if d in own and d >= "2024-11-01")
    for r, idx in sigs(own, dates).items():
        for i in idx:
            a, b = dates[i], dates[i + 1]
            test = math.log(own[b][3] / own[a][3]); live = math.log(ib[b][3] / ib[a][3])
            pool[r].append((test - live) * 1e4)
out = {}
for r, v in sorted(pool.items()):
    m = statistics.mean(v); sd = statistics.stdev(v); t = m / (sd / math.sqrt(len(v)))
    out[r] = {"entries": len(v), "mean_test_minus_broker_bps": round(m, 2), "t": round(t, 2), "mean_abs_bps": round(statistics.mean(abs(x) for x in v), 2)}
    print(r, out[r])
json.dump(out, open(sys.argv[2], "w"), indent=1)
