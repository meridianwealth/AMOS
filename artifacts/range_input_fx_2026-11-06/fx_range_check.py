"""FX: is the vendor's daily range the range of the bar our own 17:00 New York
candle holds?  Read-only, no return read.  Same entry rules as the crypto and
equity checks; entry days that differ over our own candle's entry days, at the
same date label and one label either side (the vendor's crosses sit on another
clock)."""
import csv, json, sys, collections, statistics
sys.path.insert(0, ".")
from adaptive_apex.runtime.durable_replace import read_shared_text
def sigs(bars, dates):
    H = [bars[d][1] for d in dates]; L = [bars[d][2] for d in dates]; C = [bars[d][3] for d in dates]
    s = collections.defaultdict(set)
    for i in range(20, len(dates)):
        rng = H[i] - L[i]; ibs = (C[i] - L[i]) / rng if rng > 0 else 0.5
        if ibs < 0.2: s["RANGE close in bottom fifth of the day's range"].add(dates[i])
        if all(rng < H[j] - L[j] for j in range(i - 6, i)) and C[i] > C[i - 1]: s["RANGE narrowest range of 7, up close"].add(dates[i])
        tr = [max(H[j] - L[j], abs(H[j] - C[j - 1]), abs(L[j] - C[j - 1])) for j in range(i - 13, i + 1)]
        atr = sum(tr) / 14.0; ma = sum(C[i - 19:i + 1]) / 20.0
        if C[i] > ma + 1.5 * atr: s["RANGE close above 20-day mean + 1.5 ATR"].add(dates[i])
        if C[i] >= max(C[i - 19:i + 1]): s["CLOSE 20-day closing high"].add(dates[i])
        if C[i] < C[i - 1] < C[i - 2] < C[i - 3]: s["CLOSE three down closes"].add(dates[i])
    return s
out = {}
for pair in ("CHFSGD", "CHFZAR", "MXNZAR"):
    own_rows = list(csv.DictReader(read_shared_text(f"data/cache/fx_candles/{pair}_FOREX_daily.csv").splitlines()))
    own_all = [r["date"] for r in own_rows]
    own = {r["date"]: (float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])) for r in own_rows if r["state"] == "COMPLETE"}
    ven_rows = list(csv.DictReader(read_shared_text(f"data/cache/{pair}_FOREX_ohlcv.csv").splitlines()))
    vd = [r["date"][:10] for r in ven_rows]
    ven0 = {r["date"][:10]: (float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])) for r in ven_rows}
    res = {}
    for shift in (-1, 0, 1):                       # vendor row k read as the bar of vendor date k+shift
        ven = {vd[k + shift]: ven0[vd[k]] for k in range(len(vd)) if 0 <= k + shift < len(vd)}
        dates = sorted(d for d in own if d in ven and d >= "2021-01-01")
        so, sv = sigs(own, dates), sigs(ven, dates)
        gap = [abs(ven[d][3] - own[d][3]) / own[d][3] * 1e4 for d in dates]
        rg = [(ven[d][1] - ven[d][2]) / (own[d][1] - own[d][2]) for d in dates if own[d][1] > own[d][2]]
        res[str(shift)] = {"days": len(dates), "median_close_gap_bps": round(statistics.median(gap), 1),
                           "median_vendor_range_over_own": round(statistics.median(rg), 3),
                           "rules": {r: {"differ": len(so[r] ^ sv[r]), "entry_days_own": len(so[r]), "share": round(len(so[r] ^ sv[r]) / max(len(so[r]), 1), 3)} for r in sorted(set(so) | set(sv))}}
    out[pair] = {"own_days": len(own_all), "own_complete": len(own), "own_last": own_all[-1], "vendor_last": vd[-1], "by_label_shift": res}
json.dump(out, open(sys.argv[1], "w"), indent=1)
for p, v in out.items():
    print(p, "own complete", v["own_complete"], "of", v["own_days"], "| own last", v["own_last"], "| vendor last", v["vendor_last"])
    for sh, r in v["by_label_shift"].items():
        print("  shift", sh, "days", r["days"], "close gap bps", r["median_close_gap_bps"], "vendor/own range", r["median_vendor_range_over_own"],
              "|", "; ".join(f"{k.split(' ',1)[0]} {x['share']}" for k, x in r["rules"].items()))
