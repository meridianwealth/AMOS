"""FX: which of our two feeds holds the broker's daily bar?  Read-only, no
return read.  TRUTH = the broker's own daily bars (17:15 to 17:00 New York).
  A  our own 17:00 New York candle (built from the vendor's 1-minute bars)
  B  a candle built from the vendor's 15-minute CLOSES over the broker's window
     (the feed the loop judges on; closes only, so its range is a range of closes)
Per pair: price gaps to the broker, the range ratio, how many 15-minute closes
sit outside the broker's range, and entry days that differ over the broker's
entry days, same rules as the crypto and equity checks.  Also the 15-minute
level gap, vendor against broker, bar for bar, over the last two weeks."""
import csv, json, sys, bisect, collections, statistics, datetime as dt
sys.path.insert(0, ".")
from adaptive_apex.runtime.durable_replace import read_shared_text
RAW = sys.argv[1]; F = "%Y-%m-%dT%H:%M"; U = dt.timezone.utc
def q(v, p): v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))] if v else None
def sigs(bars, dates):
    H = [bars[d][1] for d in dates]; L = [bars[d][2] for d in dates]; C = [bars[d][3] for d in dates]
    s = collections.defaultdict(set)
    for i in range(20, len(dates)):
        rng = H[i] - L[i]; ibs = (C[i] - L[i]) / rng if rng > 0 else 0.5
        if ibs < 0.2: s["range: close in bottom fifth of the day"].add(dates[i])
        if all(rng < H[j] - L[j] for j in range(i - 6, i)) and C[i] > C[i - 1]: s["range: narrowest of 7, up close"].add(dates[i])
        tr = [max(H[j] - L[j], abs(H[j] - C[j - 1]), abs(L[j] - C[j - 1])) for j in range(i - 13, i + 1)]
        if C[i] > sum(C[i - 19:i + 1]) / 20.0 + 1.5 * sum(tr) / 14.0: s["range: close above mean + 1.5 ATR"].add(dates[i])
        if C[i] >= max(C[i - 19:i + 1]): s["close: 20-day closing high"].add(dates[i])
        if C[i] < C[i - 1] < C[i - 2] < C[i - 3]: s["close: three down closes"].add(dates[i])
    return s
out = {}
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
    # B: candle of 15m closes over the broker's window (stamp = bar open; close at stamp + 15m)
    fifteen = {}; outside = collections.defaultdict(lambda: [0, 0]); osz = collections.Counter()
    for d, (t0, t1) in win.items():
        i = bisect.bisect_left(ts, t0.strftime(F)); j = bisect.bisect_right(ts, (t1 - dt.timedelta(minutes=15)).strftime(F))
        seg = px[i:j]
        if len(seg) < 60: continue
        fifteen[d] = (seg[0], max(seg), min(seg), seg[-1])
        lo, hi = ib[d][2], ib[d][1]; inner = seg[2:-2]
        n = 0
        for p in inner:
            o = max((lo - p) / p, (p - hi) / p) * 1e4
            if o > 1.0: n += 1; osz["1-3" if o <= 3 else "3-10" if o <= 10 else "10+"] += 1
        outside[d[:4]][1] += 1; outside[d[:4]][0] += n > 0
    res = {"broker_days": len(ib), "broker_first": min(ib), "broker_last": max(ib)}
    for name, feed in (("A_own_1m_candle", own), ("B_15m_closes_candle", fifteen)):
        dates = sorted(d for d in ib if d in feed)
        g = lambda k: [abs(feed[d][k] - ib[d][k]) / ib[d][k] * 1e4 for d in dates]
        rr = [(feed[d][1] - feed[d][2]) / (ib[d][1] - ib[d][2]) for d in dates if ib[d][1] > ib[d][2]]
        sf, sb = sigs(feed, dates), sigs(ib, dates)
        byyear = {}
        for y in ("2023", "2024", "2025", "2026"):
            dy = [d for d in dates if d[:4] == y]
            if dy: byyear[y] = {"days": len(dy), "median_high_gap_bps": round(statistics.median(abs(feed[d][1] - ib[d][1]) / ib[d][1] * 1e4 for d in dy), 2),
                                "median_low_gap_bps": round(statistics.median(abs(feed[d][2] - ib[d][2]) / ib[d][2] * 1e4 for d in dy), 2),
                                "median_close_gap_bps": round(statistics.median(abs(feed[d][3] - ib[d][3]) / ib[d][3] * 1e4 for d in dy), 2)}
        res[name] = {"days": len(dates), "first": dates[0], "last": dates[-1],
                     "close_gap_bps": {"median": round(statistics.median(g(3)), 2), "p95": round(q(g(3), .95), 2)},
                     "high_gap_bps": {"median": round(statistics.median(g(1)), 2), "p95": round(q(g(1), .95), 2)},
                     "low_gap_bps": {"median": round(statistics.median(g(2)), 2), "p95": round(q(g(2), .95), 2)},
                     "range_over_broker": {"median": round(statistics.median(rr), 3), "p05": round(q(rr, .05), 3), "p95": round(q(rr, .95), 3)},
                     "by_year": byyear,
                     "rules": {r: {"differ": len(sf[r] ^ sb[r]), "broker_entry_days": len(sb[r]), "share": round(len(sf[r] ^ sb[r]) / max(len(sb[r]), 1), 3)} for r in sorted(set(sf) | set(sb))}}
    res["15m_closes_outside_broker_range_days_by_year"] = {y: f"{a}/{b}" for y, (a, b) in sorted(outside.items())}
    res["15m_closes_outside_by_size_bps"] = dict(osz)
    # level gap, 15m bar for bar, last two weeks
    ibq = {dt.datetime.fromtimestamp(b["t"] / 1000, U).strftime(F): b["c"] for b in json.load(open(f"{RAW}/ibkr_{pair}_15min.json"))["data"]}
    vend = dict(zip(ts, px)); lv = [abs(vend[t] - c) / c * 1e4 for t, c in ibq.items() if t in vend]
    res["15m_level_gap_bps_last_two_weeks"] = {"bars": len(lv), "median": round(statistics.median(lv), 2) if lv else None, "p95": round(q(lv, .95), 2) if lv else None}
    out[pair] = res
    a, b = res["A_own_1m_candle"], res["B_15m_closes_candle"]
    print(pair)
    for nm, x in (("  A own 1m candle ", a), ("  B 15m-closes    ", b)):
        print(nm, "days", x["days"], x["first"], x["last"], "| close", x["close_gap_bps"], "high", x["high_gap_bps"], "low", x["low_gap_bps"], "range/broker", x["range_over_broker"])
        print("      by year", json.dumps(x["by_year"]))
        print("      rules  ", "; ".join(f"{k}: {v['differ']}/{v['broker_entry_days']}" for k, v in x["rules"].items()))
    print("   15m closes outside broker range, days by year", res["15m_closes_outside_broker_range_days_by_year"], res["15m_closes_outside_by_size_bps"], "| 15m level gap", res["15m_level_gap_bps_last_two_weeks"])
json.dump(out, open(sys.argv[2], "w"), indent=1)
