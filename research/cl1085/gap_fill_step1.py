"""R-CL1085-1 step 1 (scope, 2026-12-22, A9): how a GAP fills a resting stop, per class, on our daily stores.
For a long stop at P x (1 - d) from each daily entry (2015 on), given a pierce within 20 bars: the share of pierces
where the bar OPENED already beyond the level (a gap: a stop-market fills near the open, past the level), and the
overshoot (level - open)/P at the median and p95. d = 2% and 5% (chosen a priori, the fixed-percent crowd levels).
Equities: EODHD raw daily OHLC (split windows skipped); FX: fx_candles daily OHLC; crypto: Binance daily from 15m."""
import csv, glob, os
import numpy as np
LIVE = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache"
def daily(path, adj=True):
    o, l, c, r = [], [], [], []
    with open(path, newline="", encoding="utf-8") as fh:
        for x in csv.DictReader(fh):
            if x["date"] < "2015-01-01": continue
            try: oo, ll, cc = float(x["open"]), float(x["low"]), float(x["close"])
            except (ValueError, KeyError): continue
            if min(oo, ll, cc) <= 0: continue
            o.append(oo); l.append(ll); c.append(cc)
            r.append(float(x["adjusted_close"]) / cc if adj and x.get("adjusted_close") else 1.0)
    return np.array(o), np.array(l), np.array(c), np.array(r)
def crypto_daily(sym):
    days = {}
    with open(os.path.join(LIVE, "binance_ohlcv", f"{sym}_CC_15m.csv"), newline="", encoding="utf-8") as fh:
        for x in csv.DictReader(fh):
            k = x["date"][:10]
            if k < "2023-01-01": continue
            if k not in days: days[k] = [float(x["open"]), float(x["low"]), float(x["close"])]
            else: days[k][1] = min(days[k][1], float(x["low"])); days[k][2] = float(x["close"])
    a = np.array([days[k] for k in sorted(days)])
    return a[:, 0], a[:, 1], a[:, 2], np.ones(len(a))
def measure(series):
    out = {}
    for d in (0.02, 0.05):
        n = g = 0; ov = []
        for o, l, c, r in series:
            for i in range(len(c) - 21):
                if abs(r[i + 20] / r[i] - 1) > 0.02: continue
                L = c[i] * (1 - d)
                hit = np.nonzero(l[i + 1:i + 21] <= L)[0]
                if not len(hit): continue
                j = i + 1 + hit[0]; n += 1
                if o[j] <= L:
                    g += 1; ov.append((L - o[j]) / c[i] * 1e4)
        out[d] = (n, g / n if n else float("nan"), np.median(ov) if ov else 0.0, np.percentile(ov, 95) if ov else 0.0)
    return out
CL = {"US equities/ETFs": [daily(os.path.join(LIVE, f"{s}_US_ohlcv.csv")) for s in ("SPY", "QQQ", "IWM", "AAPL", "MSFT", "NVDA", "JPM", "XOM")],
      "FX": [daily(p, adj=False) for p in sorted(glob.glob(os.path.join(LIVE, "fx_candles", "*_FOREX_daily.csv")))],
      "crypto (UTC days)": [crypto_daily(s) for s in ("BTC-USD", "ETH-USD", "SOL-USD")]}
lines = []
for k, s in CL.items():
    for d, (n, share, med, p95) in measure(s).items():
        lines.append(f"{k:18s} stop {d:.0%}: pierces {n:6d}; opened beyond the level {share:.3f}; overshoot past the level median {med:.0f} bps, p95 {p95:.0f} bps (of gapped pierces)")
print("\n".join(lines))
open(os.path.splitext(__file__)[0] + ".out.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
