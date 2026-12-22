"""CL-1500 route, step 5 (read-only): is HOLD-BTC-USD.CC-1d's equity the chain of the
CONSUMED returns (value/prev_value, each taken from the publish in hand at the step), or
does the leg price some other series?  Session A10, F43, 2026-12-22.

Reads the live stores named on the command line; writes nothing but stdout.
Usage: py -3.14 -I research/cl1500/measure_chain.py <live root>
"""
import csv, json, math, sys
from pathlib import Path

root = Path(sys.argv[1])
SER = "BTC-USD.CC|1d"
SID = "HOLD-BTC-USD.CC-1d"
cons = [json.loads(l) for l in (root / "data/tester/consumed_bars.jsonl").open(encoding="utf-8")
        if SER in l]
cons = [c for c in cons if c.get("series") == SER]
by_date = {}
for c in cons:
    by_date.setdefault(c["date"], c)          # first consumption of each date
state = [json.loads(l) for l in (root / "data/tester/t1_state.jsonl").open(encoding="utf-8")
         if SID in l]
state = [s for s in state if s.get("strategy_id") == SID]
held = [s for s in state if s.get("held")]
cache = {}
with (root / "data/cache/BTC-USD_CC_daily.csv").open(encoding="utf-8") as f:
    for r in csv.DictReader(f):
        d = r.get("date") or r.get("Date")
        v = r.get("value") or r.get("adjusted_close") or r.get("close")
        if d and v:
            cache[d[:10]] = float(v)
print("consumed rows", len(cons), "distinct dates", len(by_date), "state rows", len(state),
      "held rows", len(held))
# entry: first held state
first = held[0]
print("first held:", {k: first.get(k) for k in ("last_date", "hold_px", "equity")})
# Reconstruct: equity_t = equity_entry * prod over consumed dates in (entry, t] of value/prev_value
entry_d, eq0 = first["last_date"], float(first["equity"])
seen = {}
for s in held:
    seen[s["last_date"]] = float(s["equity"])
dates = sorted(d for d in by_date if d > entry_d)
chain, n_match, n_cmp, worst = eq0, 0, 0, 0.0
rows = []
for d in dates:
    c = by_date[d]
    chain *= c["value"] / c["prev_value"]
    if d in seen:
        rec = seen[d]
        dev = abs(rec / chain - 1)
        n_cmp += 1
        n_match += dev < 1e-9
        worst = max(worst, dev)
        cache_eq = eq0 * cache.get(d, float("nan")) / cache.get(entry_d, float("nan"))
        rows.append((d, rec, chain, cache_eq, rec * first["hold_px"], c["value"]))
print(f"chain-of-consumed vs recorded equity: {n_match}/{n_cmp} match to 1e-9, worst rel dev {worst:.3e}")
for r in rows[-8:]:
    print("%s rec %.6f chain %.6f cache-ratio %.6f implied_px %.2f consumed_close %.2f" % r)
# chain breaks: prev_value of date d != value consumed for the previous date
brk = []
dl = sorted(by_date)
for a, b in zip(dl, dl[1:]):
    pv, v = by_date[b]["prev_value"], by_date[a]["value"]
    if by_date[b]["prev_date"] == a and abs(pv / v - 1) > 1e-4:
        brk.append((b, a, v, pv, math.log(pv / v)))
print("chain breaks > 1bp:", len(brk), "sum log gap", round(sum(x[4] for x in brk), 4))
for x in brk[-6:]:
    print("  %s: consumed %s close %.2f, next step's prev %.2f (log gap %+.4f)" % x)
# Where does recorded equity part from the consumed chain? step-by-step ratio of recorded
# equity moves to consumed returns.
print("-- per-step: recorded equity move vs consumed return (first 12 divergent)")
prev_d, prev_eq, k = entry_d, eq0, 0
for d in dates:
    if d not in seen:
        continue
    rec_move = seen[d] / prev_eq
    span = [x for x in dates if prev_d < x <= d]
    cons_move = 1.0
    for x in span:
        cons_move *= by_date[x]["value"] / by_date[x]["prev_value"]
    if abs(rec_move / cons_move - 1) > 1e-6 and k < 12:
        k += 1
        c = by_date[d]
        print("  %s span %d rec %.6f cons %.6f  consumed_on %s prev %.2f val %.2f cache prev %.2f val %.2f" % (
            d, len(span), rec_move, cons_move, c["consumed_on"], c["prev_value"], c["value"],
            cache.get(c["prev_date"], float("nan")), cache.get(d, float("nan"))))
    prev_d, prev_eq = d, seen[d]
# the release that wrote each state row
rel = {}
for s in held:
    rel.setdefault(s.get("release"), []).append(s["last_date"])
print("releases:", {r: (v[0], v[-1], len(v)) for r, v in rel.items()})
# Restrict to the CL-482 era (consumed_bars exists from consumed_on 2026-11-11): from the last
# state row written by the pre-CL-482 release, chain the consumed returns and compare.
post = [s for s in held if s.get("release") != "r20261028-c10a975"]
base = [s for s in held if s.get("release") == "r20261028-c10a975"][-1]
b_d, b_eq = base["last_date"], float(base["equity"])
ch, n, m, w = b_eq, 0, 0, 0.0
last_seen = {s["last_date"]: float(s["equity"]) for s in post}
for d in [x for x in dates if x > b_d]:
    ch *= by_date[d]["value"] / by_date[d]["prev_value"]
    if d in last_seen:
        n += 1; dv = abs(last_seen[d] / ch - 1); m += dv < 1e-9; w = max(w, dv)
cache_post = b_eq * cache[dates[-1]] / cache[b_d]
print(f"CL-482 era from {b_d} (eq {b_eq:.6f}): chain matches recorded {m}/{n}, worst {w:.3e};"
      f" at {dates[-1]} recorded {last_seen.get(dates[-1])}, chain {ch:.6f}, today's cache ratio {cache_post:.6f}")
gap = sum(x[4] for x in brk if x[0] > b_d)
print(f"log gap from chain breaks in this era {gap:+.4f}; log(recorded/cache-ratio) "
      f"{math.log(last_seen.get(dates[-1], ch) / cache_post):+.4f}")
