"""READ-ONLY against the repo. Writes ONLY inside this scratch directory.
 1. regime-lag statistic under a one-bar label shift (real measure_lag, real labels)
 2. the pilot's trade counter and window sizing on PLANT series vs a REAL cached series
 3. the judge's sensitivity to g2 (real judge())
 4. a torn cache file read by the real get_daily (CACHE redirected to scratch)
"""
import json, math, os, sys, pathlib
REPO = pathlib.Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
import numpy as np
import scripts.run_specifications as rs
from adaptive_apex.research.pilot_test import _count_round_trips, window_bars_for
from adaptive_apex.research.regime_lag import measure_lag
from adaptive_apex.runtime.regime_estimator import filtered_labels, smoothed_labels

COST = 2 * 5.51 / 1e4


def load(path):
    rows = path.read_text(encoding="utf-8").splitlines()[1:]
    return [(l.split(",")[0], float(l.split(",")[1])) for l in rows if l.strip()]


truth = json.loads((REPO / "data" / "plants" / "truth_20260930.json").read_text(encoding="utf-8"))
plants = {}
for code, t in truth.items():
    p = REPO / "data" / "plants" / "series" / f"{code}.csv"
    if p.exists():
        plants[code] = (t["class"], load(p))
real = {n: load(REPO / "data" / "cache" / f"{n}_daily.csv") for n in ("AMD_US", "SPY_US", "EURUSD_FOREX", "BTC-USD_CC")}

print("=== 1. regime lag statistic, one plant series, labels shifted")
code, (cls, series) = next(iter(plants.items()))
window = [{"ts": d, "close": p} for d, p in series]
f = filtered_labels(window); s = smoothed_labels(window)
m = measure_lag(f, s)
print(f"  {code} ({cls}): median_lag {m.median_lag} mean {m.mean_lag} worst {m.worst_lag} unresolved {m.unresolved} of {m.transitions}; LagMeasurement.door_passes(hold=10) = {m.door_passes(median_holding_period_bars=10)}")
keys = sorted(f)
for k in (1, 5):
    shifted = {keys[i]: f[keys[i - k]] for i in range(k, len(keys))}
    m2 = measure_lag(shifted, s)
    print(f"  filtered labels delayed {k} bar(s): median_lag {m2.median_lag} mean {round(m2.mean_lag, 2) if m2.mean_lag is not None else None} unresolved {m2.unresolved} of {m2.transitions}")

print()
print("=== 2. pilot counter and window, PLANT vs REAL series (default candidates, loop cost constant)")
print("  exact-zero log returns (unchanged closes):")
for name, ser in list(real.items()):
    z = sum(1 for i in range(1, len(ser)) if ser[i][1] == ser[i - 1][1])
    print(f"    REAL  {name:14s} bars {len(ser):5d} unchanged closes {z}")
zs = [sum(1 for i in range(1, len(ser)) if ser[i][1] == ser[i - 1][1]) for _, ser in plants.values()]
print(f"    PLANT {len(plants)} series: unchanged closes min {min(zs)} max {max(zs)} total {sum(zs)}")


def cell(sym, series, fam):
    grid, cand = rs.GRIDS[fam]
    fn = rs.SINGLE[fam]
    pos, posmap, flips, entries_at = 0, {}, 0, []
    for i in range(rs.WARMUP, len(series)):
        nxt = fn(series, i, cand, pos)
        if nxt != pos:
            flips += 1
            if nxt and not pos:
                entries_at.append(i)
        pos = nxt; posmap[i] = pos
    net = rs.single_returns({sym: series}, fam, cand, COST)
    n = len(net)
    dev_n = int(n * 0.75)       # labels not applied here (stated)
    trips_bar = flips / len(posmap) if posmap else 0.0
    if trips_bar <= 0:
        return None
    need = window_bars_for(minimum_trades=30, trips_per_bar=trips_bar)
    full_counted = _count_round_trips(net)
    full_true = len(entries_at)
    if need > dev_n:
        return dict(fam=fam, need=need, dev_n=dev_n, infeasible=True, full_counted=full_counted, full_true=full_true)
    start = dev_n - need
    win = net[start:dev_n]
    counted = _count_round_trips(win)
    true_in = sum(1 for i in entries_at if start <= i - rs.WARMUP < dev_n)
    return dict(fam=fam, need=need, dev_n=dev_n, infeasible=False, counted=counted, true=true_in,
                full_counted=full_counted, full_true=full_true)


fams = ["ts_momentum", "breakout", "stretch_reversion", "rsi_reversion"]
print("  REAL series: window sized for 30 'trades' -> counted / true round trips inside it ; full-series counted/true")
for name, ser in real.items():
    for fam in fams:
        c = cell(name, ser, fam)
        if c is None:
            print(f"    {name:14s} {fam:18s} zero turnover"); continue
        if c["infeasible"]:
            print(f"    {name:14s} {fam:18s} infeasible ex ante (need {c['need']} > dev {c['dev_n']}) full {c['full_counted']}/{c['full_true']}")
        else:
            print(f"    {name:14s} {fam:18s} window {c['need']:5d} counted {c['counted']:3d} true {c['true']:3d}  full {c['full_counted']}/{c['full_true']} = {c['full_counted']/max(c['full_true'],1):.2f}x")
print("  PLANT series (all 24), same arithmetic:")
agg = {}
for code, (cls, ser) in plants.items():
    for fam in fams:
        c = cell("PLANT-" + code, ser, fam)
        a = agg.setdefault(fam, dict(cells=0, infeasible=0, kill=0, cont=0, ratio=[], true_lt30=0, zero=0))
        if c is None:
            a["zero"] += 1; continue
        a["cells"] += 1
        if c["infeasible"]:
            a["infeasible"] += 1
        else:
            a["kill" if c["counted"] < 30 else "cont"] += 1
            a["true_lt30"] += c["true"] < 30
        if c["full_true"]:
            a["ratio"].append(c["full_counted"] / c["full_true"])
for fam, a in agg.items():
    r = a["ratio"]
    print(f"    {fam:18s} cells {a['cells']:2d} infeasible {a['infeasible']:2d} pilot-kill(<30 counted) {a['kill']:2d} continue {a['cont']:2d} true<30 in window {a['true_lt30']:2d} | full-series counted/true min {min(r):.2f} median {sorted(r)[len(r)//2]:.2f} max {max(r):.2f}")

print()
print("=== 3. judge(): does the verdict move with g2?")
from adaptive_apex.research.robustness_gate import assemble
from adaptive_apex.research.judge import judge, g3_predicted_retention, g4_correlation_to_book, G5Annotation
from adaptive_apex.research.creation_score import compute
g1 = assemble(observations=1100, min_track_record=500.0, plateau_passed=True, median_lag_bars=0.0,
              median_hold_bars=10.0, resampled_p95_drawdown=0.1, drawdown_limit=0.2, cost_sr_per_year=0.1,
              family_cost_ceiling=0.3, kc1_pass=True, kc1_ratio=1.2, kc2_pass=True, kc2_ratio=0.8, kc3_pass=True)
rng = np.random.default_rng(7)
for label, mu in (("strong holdout (+)", 0.002), ("flat holdout", 0.0), ("losing holdout (-)", -0.002)):
    held = list(rng.normal(mu, 0.01, 1100))
    dates = {f"d{i:05d}": r for i, r in enumerate(held)}
    try:
        g2 = compute(held, effective_trials=2, trial_sr_variance=0.0004)
        g3 = g3_predicted_retention(in_sample_score=0.001, out_of_sample_score=sum(held) / len(held))
        g4 = g4_correlation_to_book(dates, held_book=())
        v = judge(g1=g1, g2=g2, g3=g3, g4=g4, g5=G5Annotation(edge_class="x", historical_fade_rate=None, note=""))
        print(f"  {label:20s} g2.deflated_sharpe {g2.deflated_sharpe:.4f} -> judgement {v.state.value} (decided_by {v.decided_by})")
    except Exception as exc:
        print(f"  {label:20s} raised {type(exc).__name__}: {str(exc)[:120]}")

print()
print("=== 4. torn cache file through the real get_daily (CACHE -> scratch)")
import adaptive_apex.data_vendors.market_data as md
md.CACHE = HERE / "cache_scratch"
md.CACHE.mkdir(exist_ok=True)
full = "date,value\n" + "\n".join(f"2026-09-{d:02d},{100 + d}.25" for d in range(1, 29))
for label, cut in (("whole file", len(full)), ("torn at a line boundary", full.index("\n2026-09-20")),
                   ("torn mid-number", full.index("2026-09-20,") + len("2026-09-20,12")),
                   ("torn mid-date", full.index("2026-09-20,") + 7)):
    (md.CACHE / "TORN_US_daily.csv").write_text(full[:cut], encoding="utf-8")
    try:
        out = md.get_daily({"symbol": "TORN.US"}, fetched_on="2026-10-02")
        print(f"  {label:26s} -> NO ERROR, {len(out)} bars, last {out[-1]}")
    except Exception as exc:
        print(f"  {label:26s} -> raised {type(exc).__name__}: {str(exc)[:80]}")
