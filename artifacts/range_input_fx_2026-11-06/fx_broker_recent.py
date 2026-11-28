"""Same comparison, entry days from 2025-02-01 only (lookbacks may reach back),
where our 1-minute candle's high and low sit within about a basis point of the
broker's.  Entry days that differ over the broker's entry days."""
import json, sys, collections
sys.path.insert(0, "."); sys.argv = [sys.argv[0]] + sys.argv[1:]
import importlib.util, csv, bisect, datetime as dt
from adaptive_apex.runtime.durable_replace import read_shared_text
RAW = sys.argv[1]; F = "%Y-%m-%dT%H:%M"; U = dt.timezone.utc; CUT = "2025-02-01"
def sigs(bars, dates):
    H = [bars[d][1] for d in dates]; L = [bars[d][2] for d in dates]; C = [bars[d][3] for d in dates]
    s = collections.defaultdict(set)
    for i in range(20, len(dates)):
        if dates[i] < CUT: continue
        rng = H[i] - L[i]; ibs = (C[i] - L[i]) / rng if rng > 0 else 0.5
        if ibs < 0.2: s["R bottom fifth"].add(dates[i])
        if all(rng < H[j] - L[j] for j in range(i - 6, i)) and C[i] > C[i - 1]: s["R narrowest of 7"].add(dates[i])
        tr = [max(H[j] - L[j], abs(H[j] - C[j - 1]), abs(L[j] - C[j - 1])) for j in range(i - 13, i + 1)]
        if C[i] > sum(C[i - 19:i + 1]) / 20.0 + 1.5 * sum(tr) / 14.0: s["R mean + 1.5 ATR"].add(dates[i])
        if C[i] >= max(C[i - 19:i + 1]): s["C 20-day high"].add(dates[i])
        if C[i] < C[i - 1] < C[i - 2] < C[i - 3]: s["C three down"].add(dates[i])
    return s
tot = {n: collections.defaultdict(lambda: [0, 0]) for n in ("A", "B", "M")}; out = {}
for pair in ("EURUSD", "USDCHF", "USDMXN", "USDSGD", "USDZAR", "CHFZAR"):
    ib = {}; win = {}
    for b in json.load(open(f"{RAW}/ibkr_{pair}_1d.json"))["data"]:
        t0 = dt.datetime.fromtimestamp(b["t"] / 1000, U); t1 = t0 + dt.timedelta(hours=23, minutes=45)
        d = t1.strftime("%Y-%m-%d"); ib[d] = (b["o"], b["h"], b["l"], b["c"]); win[d] = (t0, t1)
    own = {r["date"]: (float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]))
           for r in csv.DictReader(read_shared_text(f"data/cache/fx_candles/{pair}_FOREX_daily.csv").splitlines()) if r["state"] == "COMPLETE"}
    ts, px = [], []
    for r in csv.reader(read_shared_text(f"data/cache/{pair}_FOREX_15m.csv").splitlines()[1:]):
        ts.append(r[0].replace(" ", "T")[:16]); px.append(float(r[1]))
    fif = {}
    for d, (t0, t1) in win.items():
        i = bisect.bisect_left(ts, t0.strftime(F)); j = bisect.bisect_right(ts, (t1 - dt.timedelta(minutes=15)).strftime(F))
        seg = px[i:j]
        if len(seg) >= 60: fif[d] = (seg[0], max(seg), min(seg), seg[-1])
    # M: the mix a bolt-on would make: range from our candle, close from the 15m feed
    mix = {d: (own[d][0], max(own[d][1], fif[d][3]), min(own[d][2], fif[d][3]), fif[d][3]) for d in own if d in fif}
    row = {}
    for name, feed in (("A", own), ("B", fif), ("M", mix)):
        dates = sorted(d for d in ib if d in feed and d >= "2024-11-01")
        sf, sb = sigs(feed, dates), sigs(ib, dates)
        row[name] = {r: f"{len(sf[r] ^ sb[r])}/{len(sb[r])}" for r in sorted(set(sf) | set(sb))}
        for r in set(sf) | set(sb): tot[name][r][0] += len(sf[r] ^ sb[r]); tot[name][r][1] += len(sb[r])
    out[pair] = row; print(pair, json.dumps(row))
print("POOLED six pairs")
for n, lab in (("A", "our 1m candle"), ("B", "15m-closes candle"), ("M", "candle range + 15m close")):
    print("  ", lab, "; ".join(f"{r}: {a}/{b} = {100 * a / max(b, 1):.0f}%" for r, (a, b) in sorted(tot[n].items())))
out["pooled"] = {n: {r: {"differ": a, "broker_entry_days": b} for r, (a, b) in v.items()} for n, v in tot.items()}
json.dump(out, open(sys.argv[2], "w"), indent=1)
