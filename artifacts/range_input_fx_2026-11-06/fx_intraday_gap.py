"""Intraday: EODHD 15m closes against the broker's 15m midpoint bars, on one
15-minute grid (a vendor bar counts at stamp+15 min, last known value at or
before the grid time; a value older than 15 min is no observation).
Reports the level gap, the return gap, the lead/lag correlation, and for
generic rules the mean (test minus broker) per trade at entry on the signal bar
and one bar later, held 1 and 4 bars.  Differences only; no return level."""
import json, sys, csv, bisect, collections, statistics, math, datetime as dt
sys.path.insert(0, ".")
from adaptive_apex.runtime.durable_replace import read_shared_text
RAW = sys.argv[1]; U = dt.timezone.utc; G = 900; VENDOR_OFFSET = int(sys.argv[3])
def corr(a, b):
    ma, mb = statistics.mean(a), statistics.mean(b)
    n = sum((x - ma) * (y - mb) for x, y in zip(a, b)); d = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return n / d if d else 0.0
out = {}; pool = collections.defaultdict(list)
for pair in ("EURUSD", "USDCHF", "USDMXN", "USDSGD", "USDZAR", "CHFZAR"):
    ib = {b["t"] // 1000 + G: b["c"] for b in json.load(open(f"{RAW}/ibkr_{pair}_15min_paged.json"))["data"]}
    ts, px = [], []
    for r in csv.reader(read_shared_text(f"data/cache/{pair}_FOREX_15m.csv").splitlines()[1:]):
        t = int(dt.datetime.strptime(r[0][:16], "%Y-%m-%d %H:%M").replace(tzinfo=U).timestamp()) + VENDOR_OFFSET
        ts.append(t); px.append(float(r[1]))
    grid = sorted(ib); V = {}
    for g in grid:
        i = bisect.bisect_right(ts, g) - 1
        if i >= 0 and g - ts[i] < G: V[g] = px[i]
    both = [g for g in grid if g in V]
    if len(both) < 500: out[pair] = {"both": len(both)}; print(pair, out[pair]); continue
    lv = [abs(V[g] - ib[g]) / ib[g] * 1e4 for g in both]
    seq = [(g, g2) for g, g2 in zip(both, both[1:]) if g2 - g == G]
    rv = [math.log(V[b] / V[a]) * 1e4 for a, b in seq]; rb = [math.log(ib[b] / ib[a]) * 1e4 for a, b in seq]
    gap = [abs(x - y) for x, y in zip(rv, rb)]
    lag = {k: round(corr(rv[max(0, -k):len(rv) - max(0, k)], rb[max(0, k):len(rb) - max(0, -k)]), 3) for k in (-2, -1, 0, 1, 2)}
    C = [V[g] for g in both]; B = [ib[g] for g in both]
    for i in range(24, len(both) - 6):
        if both[i + 5] - both[i] != 5 * G: continue
        S = {}
        S["3 falls"] = C[i] < C[i - 1] < C[i - 2] < C[i - 3]
        S["3 rises"] = C[i] > C[i - 1] > C[i - 2] > C[i - 3]
        S["20-bar high"] = C[i] >= max(C[i - 19:i + 1])
        S["20-bar low"] = C[i] <= min(C[i - 19:i + 1])
        for r, on in S.items():
            if not on: continue
            for lagb, nm in ((0, "signal bar"), (1, "next bar")):
                for h in (1, 4):
                    a, b = i + lagb, i + lagb + h
                    pool[(r, nm, h)].append((math.log(C[b] / C[a]) - math.log(B[b] / B[a])) * 1e4)
    out[pair] = {"both": len(both), "first": dt.datetime.fromtimestamp(both[0], U).isoformat(), "level_gap_bps_median": round(statistics.median(lv), 2),
                 "level_gap_p95": round(sorted(lv)[int(.95 * len(lv))], 2), "return_sd_broker_bps": round(statistics.pstdev(rb), 2),
                 "return_gap_mean_abs_bps": round(statistics.mean(gap), 2), "corr_by_vendor_lag": lag}
    print(pair, json.dumps(out[pair]))
rules = {}
for k, v in sorted(pool.items()):
    m = statistics.mean(v); t = m / (statistics.stdev(v) / math.sqrt(len(v)))
    rules[" | ".join(map(str, k))] = {"n": len(v), "mean_bps": round(m, 2), "t": round(t, 1), "mean_abs": round(statistics.mean(abs(x) for x in v), 2)}
    print(k, rules[" | ".join(map(str, k))])
out["rules"] = rules; json.dump(out, open(sys.argv[2], "w"), indent=1)
