"""Break test for reopening the range as a rule input on exchange-listed
equities (read-only; no return is read).

1. Is the vendor's daily bar internally sound (high >= open, close; low <= open, close)?
2. The adjustment trap: the loop's .US close series is the ADJUSTED close, the
   file's open/high/low are RAW.  How often does a range entry computed by the
   naive wiring (adjusted close against raw high/low) differ from the same entry
   on one price scale (the shipped fill plan's own carry: scale by the day's
   ratio of the series close to the raw close)?
"""
import csv, glob, json, sys, collections, statistics
sys.path.insert(0, ".")
from adaptive_apex.runtime.durable_replace import read_shared_text

LAST = 3000
def load(p):
    rows = list(csv.DictReader(read_shared_text(p).splitlines()))[-LAST:]
    return [(r["date"], float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]), float(r["adjusted_close"])) for r in rows]

def sigs(H, L, C):
    s = collections.defaultdict(set)
    for i in range(20, len(C)):
        rng = H[i] - L[i]
        ibs = (C[i] - L[i]) / rng if rng > 0 else 0.5
        if ibs < 0.2: s["close in bottom fifth of the day's range"].add(i)
        if all(rng < H[j] - L[j] for j in range(i - 6, i)) and C[i] > C[i - 1]: s["narrowest range of 7, up close"].add(i)
        tr = [max(H[j] - L[j], abs(H[j] - C[j - 1]), abs(L[j] - C[j - 1])) for j in range(i - 13, i + 1)]
        atr = sum(tr) / 14.0; ma = sum(C[i - 19:i + 1]) / 20.0
        if C[i] > ma + 1.5 * atr: s["close above 20-day mean + 1.5 ATR"].add(i)
        if C[i] < ma - 1.5 * atr: s["close below 20-day mean - 1.5 ATR"].add(i)
    return s

files = sorted(glob.glob("data/cache/*_US_ohlcv.csv"))
unsound = bars = zero = adjbars = 0; names_adj = 0
tot = collections.defaultdict(lambda: [0, 0]); worst = {}
for p in files:
    b = load(p)
    if len(b) < 300: continue
    D, O, H, L, C, A = zip(*b)
    bars += len(b)
    unsound += sum(1 for i in range(len(b)) if H[i] < max(O[i], C[i]) - 1e-9 or L[i] > min(O[i], C[i]) + 1e-9)
    zero += sum(1 for i in range(len(b)) if H[i] <= L[i])
    k = [A[i] / C[i] for i in range(len(b))]
    na = sum(1 for x in k if abs(x - 1) > 1e-6); adjbars += na; names_adj += 1 if na else 0
    right = sigs([H[i] * k[i] for i in range(len(b))], [L[i] * k[i] for i in range(len(b))], list(A))   # one scale
    naive = sigs(list(H), list(L), list(A))                                                              # adjusted close, raw range
    for r in set(right) | set(naive):
        d = len(right[r] ^ naive[r]); n = len(right[r]); tot[r][0] += d; tot[r][1] += n
        if n: worst[r] = max(worst.get(r, (0, "")), (d / n, p.split("/")[-1].split("\\")[-1].replace("_US_ohlcv.csv", "")))
out = {"files": len(files), "bars": bars, "bars_unsound": unsound, "bars_zero_range": zero,
       "bars_where_adjusted_close_differs_from_raw": adjbars, "names_with_any_adjustment": names_adj,
       "naive_vs_one_scale": {r: {"differ": v[0], "entry_days": v[1], "share": round(v[0] / v[1], 4), "worst_name": worst[r][1], "worst_share": round(worst[r][0], 3)} for r, v in sorted(tot.items())}}
json.dump(out, open(sys.argv[1], "w"), indent=1); print(json.dumps(out, indent=1))
