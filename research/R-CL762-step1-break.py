"""CL-762 four-step redo, STEP 1: break every option alone on our stores.

Stores (live tree, read-only): data/tester/t0_frozen.jsonl (the frozen T1
timing strategies), data/cache/<sym>_daily.csv, data/forward/telemetry.jsonl.
Code: this worktree's shipped delay_sweep / fold_refit / cell_cost.
Prints one JSON line per strategy and a summary."""
import json, math, sys, pathlib, statistics, collections
WT = pathlib.Path(r"C:/dev/AdaptiveApex/wt-A5")
LIVE = pathlib.Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(WT))
import scripts.run_specifications as rs
from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.research import delay_sweep as ds
from adaptive_apex.research import cell_cost as cc
from adaptive_apex.research.holdout import boundary_for_dated

AS_OF = "2026-11-19"


def rows(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip().strip("\x00")]


def sustained(pts, cost):
    caps = [p["capture"] for p in pts]
    for k in range(len(caps) - 1):
        if caps[k] <= cost and caps[k + 1] <= cost:
            return float(k)
    return None


def upper(pts, cost):
    vals = [p["capture"] + (p["se"] or 0) for p in pts]
    return ds._crossing(vals, cost)


def hac_ratio(series, pm, iidx, dates, lag):
    """Newey-West variance of the on-position return SUM / iid variance."""
    on = []
    for d in dates:
        i = iidx[d]
        on.append(math.log(series[i][1] / series[i - 1][1]) if pm.get(i - 1) else 0.0)
    x = [v for v in on]
    m = sum(x) / len(x)
    x = [v - m for v in x]
    n = len(x)
    g0 = sum(v * v for v in x) / n
    s = g0
    for L in range(1, lag + 1):
        gl = sum(x[t] * x[t - L] for t in range(L, n)) / n
        s += 2 * (1 - L / (lag + 1)) * gl
    return s / g0 if g0 > 0 else None


frozen = {}
for r in rows(LIVE / "data/tester/t0_frozen.jsonl"):
    frozen[r["strategy_id"]] = r
tele = collections.Counter()
for r in rows(LIVE / "data/forward/telemetry.jsonl"):
    if r.get("kind") == "REAL":
        tele[r.get("observed_delay_bars")] += 1
out = []
for sid, r in frozen.items():
    if r["family"] == "buy_and_hold":
        continue
    sym = r["instrument"]
    p = LIVE / "data" / "cache" / f"{sym.replace('/', '-').replace('.', '_')}_daily.csv"
    ser = md._split_adjusted(sym, md._read_cached(
        p, lambda rr: [(x["date"], float(x["value"])) for x in rr]))
    pm = ds.walk(rs.SINGLE[r["family"]], ser, r["params"], rs.WARMUP, view=rs._StepView)
    flips = sum(1 for i in range(rs.WARMUP + 1, len(ser)) if pm[i] != pm[i - 1])
    tpb = flips / len(pm)
    dated = [(ser[i][0], 0.0) for i in range(rs.WARMUP, len(ser))]
    dev_n = boundary_for_dated(dated).index
    dev = [d for d, _ in dated[:dev_n]]
    reg = cc.registry_cost(sym, as_of=AS_OF, share_price_usd=ser[-1][1])
    if not reg.priced:
        out.append({"sid": sid, "sym": sym, "skip": "registry cannot price"}); continue
    cost = reg.round_trip
    rec = {"sid": sid, "fam": r["family"], "sym": sym, "cost_bps": round(cost * 1e4, 1),
           "trips_dev": round(tpb * len(dev) / 2, 1)}
    for K in (5, 10, 20):
        pts = ds.curve(ser, pm, dev, warmup=rs.WARMUP, trips_per_bar=tpb, max_delay=K)
        if K == 10:
            rec["curve_bps"] = [round(x["capture"] * 1e4, 1) for x in pts]
            rec["se_bps"] = [round((x["se"] or 0) * 1e4, 1) for x in pts]
            for rule in ds.RULES:
                d = ds.dial(pts, cost, rule=rule)
                rec[rule] = None if d["censored"] else d["bars"]
            rec["sustained"] = sustained(pts, cost)
            rec["upper_band"] = upper(pts, cost)
        rec[f"point_K{K}"] = ds.dial(pts, cost, rule=ds.POINT)["bars"]
        rec[f"censored_K{K}"] = ds.dial(pts, cost, rule=ds.POINT)["censored"]
    half = len(dev) // 2
    for nm, part in (("h1", dev[:half]), ("h2", dev[half:])):
        try:
            pts = ds.curve(ser, pm, part, warmup=rs.WARMUP, trips_per_bar=tpb, max_delay=10)
            for rule in ds.RULES:
                d = ds.dial(pts, cost, rule=rule)
                rec[f"{rule}_{nm}"] = None if d["censored"] else d["bars"]
        except ds.DelaySweepUnmeasurable as e:
            rec[f"{nm}_err"] = str(e)
    holds, run = [], 0
    for i in range(rs.WARMUP, len(ser)):
        if pm[i]:
            run += 1
        elif run:
            holds.append(run); run = 0
    lag = sorted(holds)[len(holds) // 2] if holds else 1
    iidx = {d: i for i, (d, _) in enumerate(ser)}
    rec["median_hold"] = lag
    rec["hac_var_ratio"] = round(hac_ratio(ser, pm, iidx, [d for d in dev if iidx[d] > rs.WARMUP + 10], lag), 2)
    out.append(rec)
for o in out:
    print(json.dumps(o))
print("TELEMETRY REAL observed_delay_bars:", dict(tele))
