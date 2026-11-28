"""Standard remedy 1, 'skip a bar': the signal reads bar D, the order fills at
the NEXT close (the estate's judge already does this for FX).  Same signals,
same six pairs, 2025-02-01 on.  Test return minus broker return, in basis
points, for entry at the SIGNAL close and at the NEXT close, one-day hold.
Differences only; no level of either return is printed."""
import json, sys, csv, collections, statistics, math, datetime as dt
sys.path.insert(0, ".")
from adaptive_apex.runtime.durable_replace import read_shared_text
RAW = sys.argv[1]; U = dt.timezone.utc; CUT = "2025-02-01"
def sigs(bars, dates):
    H = [bars[d][1] for d in dates]; L = [bars[d][2] for d in dates]; C = [bars[d][3] for d in dates]
    s = collections.defaultdict(set)
    for i in range(20, len(dates) - 2):
        if dates[i] < CUT: continue
        rng = H[i] - L[i]; ibs = (C[i] - L[i]) / rng if rng > 0 else 0.5
        if ibs < 0.2: s["range: close in bottom fifth"].add(i)
        if ibs > 0.8: s["range: close in top fifth"].add(i)
        if all(rng < H[j] - L[j] for j in range(i - 6, i)) and C[i] > C[i - 1]: s["range: narrowest of 7"].add(i)
        tr = [max(H[j] - L[j], abs(H[j] - C[j - 1]), abs(L[j] - C[j - 1])) for j in range(i - 13, i + 1)]
        if C[i] > sum(C[i - 19:i + 1]) / 20.0 + 1.5 * sum(tr) / 14.0: s["range: mean + 1.5 ATR"].add(i)
        if C[i] < C[i - 1] < C[i - 2] < C[i - 3]: s["close: three down"].add(i)
        if C[i] >= max(C[i - 19:i + 1]): s["close: 20-day high"].add(i)
    return s
pool = {0: collections.defaultdict(list), 1: collections.defaultdict(list)}
for pair in ("EURUSD", "USDCHF", "USDMXN", "USDSGD", "USDZAR", "CHFZAR"):
    ib = {}
    for b in json.load(open(f"{RAW}/ibkr_{pair}_1d.json"))["data"]:
        d = (dt.datetime.fromtimestamp(b["t"] / 1000, U) + dt.timedelta(hours=23, minutes=45)).strftime("%Y-%m-%d"); ib[d] = b["c"]
    own = {r["date"]: (float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]))
           for r in csv.DictReader(read_shared_text(f"data/cache/fx_candles/{pair}_FOREX_daily.csv").splitlines()) if r["state"] == "COMPLETE"}
    dates = sorted(d for d in ib if d in own and d >= "2024-11-01")
    for r, idx in sigs(own, dates).items():
        for i in idx:
            for lag in (0, 1):
                a, b = dates[i + lag], dates[i + lag + 1]
                pool[lag][r].append((math.log(own[b][3] / own[a][3]) - math.log(ib[b] / ib[a])) * 1e4)
out = {}
for r in sorted(pool[0]):
    row = {}
    for lag, nm in ((0, "entry_at_signal_close"), (1, "entry_at_next_close")):
        v = pool[lag][r]; m = statistics.mean(v); t = m / (statistics.stdev(v) / math.sqrt(len(v)))
        row[nm] = {"entries": len(v), "mean_bps": round(m, 2), "t": round(t, 2)}
    out[r] = row; print(r, row)
json.dump(out, open(sys.argv[2], "w"), indent=1)
