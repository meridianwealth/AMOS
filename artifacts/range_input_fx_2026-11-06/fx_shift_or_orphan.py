"""Of the entry days where our own candle and the broker disagree (2025-02-01
on, six pairs): is the same signal there ONE TRADING DAY away on the other
side (a shift: we would be early or late), or nowhere near (an orphan)?
Return-free."""
import json, sys, csv, collections, datetime as dt
sys.path.insert(0, ".")
from adaptive_apex.runtime.durable_replace import read_shared_text
RAW = sys.argv[1]; U = dt.timezone.utc; CUT = "2025-02-01"
def sigs(bars, dates):
    H = [bars[d][1] for d in dates]; L = [bars[d][2] for d in dates]; C = [bars[d][3] for d in dates]
    s = collections.defaultdict(set)
    for i in range(20, len(dates)):
        if dates[i] < CUT: continue
        rng = H[i] - L[i]; ibs = (C[i] - L[i]) / rng if rng > 0 else 0.5
        if ibs < 0.2: s["bottom fifth"].add(i)
        if all(rng < H[j] - L[j] for j in range(i - 6, i)) and C[i] > C[i - 1]: s["narrowest of 7"].add(i)
        tr = [max(H[j] - L[j], abs(H[j] - C[j - 1]), abs(L[j] - C[j - 1])) for j in range(i - 13, i + 1)]
        if C[i] > sum(C[i - 19:i + 1]) / 20.0 + 1.5 * sum(tr) / 14.0: s["mean + 1.5 ATR"].add(i)
        if C[i] < C[i - 1] < C[i - 2] < C[i - 3]: s["three down closes"].add(i)
    return s
tot = collections.defaultdict(lambda: collections.Counter())
for pair in ("EURUSD", "USDCHF", "USDMXN", "USDSGD", "USDZAR", "CHFZAR"):
    ib = {}
    for b in json.load(open(f"{RAW}/ibkr_{pair}_1d.json"))["data"]:
        d = (dt.datetime.fromtimestamp(b["t"] / 1000, U) + dt.timedelta(hours=23, minutes=45)).strftime("%Y-%m-%d"); ib[d] = (b["o"], b["h"], b["l"], b["c"])
    own = {r["date"]: (float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]))
           for r in csv.DictReader(read_shared_text(f"data/cache/fx_candles/{pair}_FOREX_daily.csv").splitlines()) if r["state"] == "COMPLETE"}
    dates = sorted(d for d in ib if d in own and d >= "2024-11-01")
    so, sb = sigs(own, dates), sigs(ib, dates)
    for r in sb:
        for i in so[r] - sb[r]:      # we signal, the broker's market does not
            tot[r]["ours_only"] += 1
            if i + 1 in sb[r]: tot[r]["ours_only_broker_next_day (we are EARLY)"] += 1
            elif i - 1 in sb[r]: tot[r]["ours_only_broker_prev_day (we are LATE)"] += 1
            else: tot[r]["ours_only_orphan (no broker signal near)"] += 1
        for i in sb[r] - so[r]:      # the broker's market signals, we do not
            tot[r]["broker_only"] += 1
            if i + 1 in so[r]: tot[r]["broker_only_ours_next_day (we are LATE)"] += 1
            elif i - 1 in so[r]: tot[r]["broker_only_ours_prev_day (we are EARLY)"] += 1
            else: tot[r]["broker_only_orphan (we MISS it)"] += 1
        tot[r]["both"] += len(so[r] & sb[r])
for r, c in tot.items(): print(r, dict(c))
json.dump({r: dict(c) for r, c in tot.items()}, open(sys.argv[2], "w"), indent=1)
