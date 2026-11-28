"""Break test for reopening the range as a rule input on crypto (read-only).

Question: is a range-reading entry decided on OUR data source the same entry
the traded venue (Kraken) would show?  Same form as R-CL473's cutoff test:
entry days that differ / entry days.  No return is read anywhere.
"""
import csv, json, sys, time, urllib.request, datetime as dt, collections
sys.path.insert(0, ".")
from adaptive_apex.runtime.durable_replace import read_shared_text

PAIRS = {"BTC-USD": "XBTUSD", "ETH-USD": "ETHUSD", "XRP-USD": "XRPUSD", "SOL-USD": "SOLUSD"}

def kraken_daily(pair):
    url = f"https://api.kraken.com/0/public/OHLC?pair={pair}&interval=1440"
    req = urllib.request.Request(url, headers={"User-Agent": "apex-research-readonly"})
    with urllib.request.urlopen(req, timeout=60) as r:
        doc = json.loads(r.read())
    if doc.get("error"):
        raise RuntimeError(str(doc["error"]))
    rows = [v for k, v in doc["result"].items() if k != "last"][0]
    out = {}
    for t, o, h, l, c, *_ in rows[:-1]:          # last candle is still forming
        d = dt.datetime.fromtimestamp(int(t), dt.timezone.utc).strftime("%Y-%m-%d")
        out[d] = (float(o), float(h), float(l), float(c))
    return out

def vendor_daily(sym):
    txt = read_shared_text(f"data/cache/{sym}_CC_ohlcv.csv")
    out = {}
    for r in csv.DictReader(txt.splitlines()):
        out[r["date"][:10]] = (float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]))
    return out

def binance_daily(sym):
    txt = read_shared_text(f"data/cache/binance_ohlcv/{sym}_CC_1h.csv")
    agg = collections.OrderedDict(); n = collections.Counter()
    for r in csv.DictReader(txt.splitlines()):
        d = r["date"][:10]; o, h, l, c = (float(r[k]) for k in ("open", "high", "low", "close"))
        if d not in agg: agg[d] = [o, h, l, c]
        else:
            a = agg[d]; a[1] = max(a[1], h); a[2] = min(a[2], l); a[3] = c
        n[d] += 1
    return {d: tuple(v) for d, v in agg.items() if n[d] == 24}   # whole UTC days only

def wilder_rsi2(closes):
    out = [None] * len(closes); ag = al = None
    for i in range(1, len(closes)):
        ch = closes[i] - closes[i - 1]; g, l = max(ch, 0.0), max(-ch, 0.0)
        if ag is None: ag, al = g, l
        else: ag, al = (ag + g) / 2.0, (al + l) / 2.0
        out[i] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    return out

def signals(bars, dates):
    O = [bars[d][0] for d in dates]; H = [bars[d][1] for d in dates]
    L = [bars[d][2] for d in dates]; C = [bars[d][3] for d in dates]
    rsi = wilder_rsi2(C); s = collections.defaultdict(set)
    for i in range(20, len(dates)):
        rng = H[i] - L[i]
        ibs = (C[i] - L[i]) / rng if rng > 0 else 0.5
        if ibs < 0.2: s["RANGE  close in bottom fifth of the day's range (IBS<0.2)"].add(dates[i])
        if all(rng < H[j] - L[j] for j in range(i - 6, i)) and C[i] > C[i - 1]:
            s["RANGE  narrowest range of 7 days, up close (NR7)"].add(dates[i])
        tr = [max(H[j] - L[j], abs(H[j] - C[j - 1]), abs(L[j] - C[j - 1])) for j in range(i - 13, i + 1)]
        atr = sum(tr) / 14.0; ma = sum(C[i - 19:i + 1]) / 20.0
        if C[i] > ma + 1.5 * atr: s["RANGE  close above 20-day mean + 1.5 ATR (Keltner break)"].add(dates[i])
        if C[i] < ma - 1.5 * atr: s["RANGE  close below 20-day mean - 1.5 ATR (Keltner stretch)"].add(dates[i])
        if rsi[i] is not None and rsi[i] < 10: s["CLOSE  RSI(2) below 10 (the admitted swing rule's entry)"].add(dates[i])
        if C[i] < C[i - 1] < C[i - 2] < C[i - 3]: s["CLOSE  three down closes"].add(dates[i])
        if C[i] >= max(C[i - 19:i + 1]): s["CLOSE  20-day closing high (breakout)"].add(dates[i])
    return s

res = {}
tot = {"vendor": collections.defaultdict(lambda: [0, 0]), "binance": collections.defaultdict(lambda: [0, 0])}
for sym, kp in PAIRS.items():
    k = kraken_daily(kp); time.sleep(1.5)
    srcs = {"vendor": vendor_daily(sym), "binance": binance_daily(sym)}
    res[sym] = {}
    for name, src in srcs.items():
        dates = sorted(set(k) & set(src))
        sk, ss = signals(k, dates), signals(src, dates)
        res[sym][name] = {"days": len(dates), "first": dates[0], "last": dates[-1], "rules": {}}
        for rule in sorted(set(sk) | set(ss)):
            a, b = sk[rule], ss[rule]
            flipped = len(a ^ b); ent = len(a)
            res[sym][name]["rules"][rule] = {"entry_days_venue": ent, "entry_days_source": len(b), "differ": flipped}
            tot[name][rule][0] += flipped; tot[name][rule][1] += ent
        # how far apart are the raw prints, in bps of the close
        import statistics
        dh = [abs(src[d][1] - k[d][1]) / k[d][3] * 1e4 for d in dates]
        dl = [abs(src[d][2] - k[d][2]) / k[d][3] * 1e4 for d in dates]
        dc = [abs(src[d][3] - k[d][3]) / k[d][3] * 1e4 for d in dates]
        res[sym][name]["median_gap_bps"] = {"high": round(statistics.median(dh), 2), "low": round(statistics.median(dl), 2), "close": round(statistics.median(dc), 2)}
        res[sym][name]["p95_gap_bps"] = {"high": round(sorted(dh)[int(.95 * len(dh))], 1), "low": round(sorted(dl)[int(.95 * len(dl))], 1), "close": round(sorted(dc)[int(.95 * len(dc))], 1)}

out = {"measured_on": "2026-11-06", "venue": "Kraken public daily OHLC, last 720 days", "per_pair": res,
       "pooled": {n: {r: {"differ": v[0], "entry_days_venue": v[1], "share": round(v[0] / v[1], 4) if v[1] else None}
                      for r, v in sorted(t.items())} for n, t in tot.items()}}
json.dump(out, open(sys.argv[1], "w"), indent=1)
for n, t in out["pooled"].items():
    print("== our source:", n)
    for r, v in t.items(): print(f"   {v['differ']:4d} / {v['entry_days_venue']:4d}  {str(v['share']):7s} {r}")
for sym in res:
    for n in res[sym]:
        x = res[sym][n]; print(sym, n, x["days"], x["first"], x["last"], "median gap bps", x["median_gap_bps"], "p95", x["p95_gap_bps"])
