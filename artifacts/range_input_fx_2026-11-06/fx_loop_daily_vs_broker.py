"""What the loop judges FX daily rules on TODAY (the vendor's daily close
series, closes only) against the broker's daily closes: close gap and
close-rule entry days that differ, entry days from 2025-02-01, at the label
shift that fits best (the vendor's clock differs by pair)."""
import json, sys, csv, collections, statistics, datetime as dt
sys.path.insert(0, ".")
from adaptive_apex.runtime.durable_replace import read_shared_text
RAW = sys.argv[1]; U = dt.timezone.utc; CUT = "2025-02-01"
def sigs(C, dates):
    s = collections.defaultdict(set)
    for i in range(20, len(dates)):
        if dates[i] < CUT: continue
        if C[i] >= max(C[i - 19:i + 1]): s["20-day high"].add(dates[i])
        if C[i] < C[i - 1] < C[i - 2] < C[i - 3]: s["three down"].add(dates[i])
        if C[i] > sum(C[i - 19:i + 1]) / 20.0: s["above 20-day mean"].add(dates[i])
    return s
out = {}; tot = collections.defaultdict(lambda: [0, 0])
for pair in ("EURUSD", "USDCHF", "USDMXN", "USDSGD", "USDZAR", "CHFZAR"):
    ib = {}
    for b in json.load(open(f"{RAW}/ibkr_{pair}_1d.json"))["data"]:
        d = (dt.datetime.fromtimestamp(b["t"] / 1000, U) + dt.timedelta(hours=23, minutes=45)).strftime("%Y-%m-%d"); ib[d] = b["c"]
    rows = [r for r in csv.reader(read_shared_text(f"data/cache/{pair}_FOREX_daily.csv").splitlines()[1:]) if r and r[0] >= "2024-10-01"]
    vd = [r[0][:10] for r in rows]; vc = [float(r[1]) for r in rows]
    best = None
    for shift in (-1, 0, 1):
        ven = {vd[k + shift]: vc[k] for k in range(len(vd)) if 0 <= k + shift < len(vd)}
        dates = sorted(d for d in ib if d in ven and d >= "2024-11-01")
        gap = statistics.median(abs(ven[d] - ib[d]) / ib[d] * 1e4 for d in dates)
        if best is None or gap < best[0]: best = (gap, shift, ven, dates)
    gap, shift, ven, dates = best
    sv, sb = sigs([ven[d] for d in dates], dates), sigs([ib[d] for d in dates], dates)
    row = {"best_label_shift": shift, "days": len(dates), "median_close_gap_bps": round(gap, 2),
           "rules": {r: f"{len(sv[r] ^ sb[r])}/{len(sb[r])}" for r in sorted(sb)}}
    for r in sb: tot[r][0] += len(sv[r] ^ sb[r]); tot[r][1] += len(sb[r])
    out[pair] = row; print(pair, json.dumps(row))
print("POOLED", "; ".join(f"{r}: {a}/{b} = {100 * a / b:.0f}%" for r, (a, b) in sorted(tot.items())))
out["pooled"] = {r: {"differ": a, "broker_entry_days": b} for r, (a, b) in tot.items()}
json.dump(out, open(sys.argv[2], "w"), indent=1)
