"""R-CL696-1 step 1: every option broken ALONE on our stores (F175 / CL-696, session A4, 2026-12-21).

Research only. Reads the live tree's cache and registry read-only; writes one JSON to the path given.

    py -3.14 research/cl696/step1_breaks.py --out <scratch>/step1.json

The options (research/R-CL696-1-reversion-exits-four-steps.md section 1):
  O1  close as studied, nothing built: the tail is carried by the per-strategy stop-out (R-CL-16) and sizing
  O2  time exit at the rule's lookback N               (scripts/measure_cl696_reversion_exits.py, unchanged)
  O3  time exit at 2N                                   (same)
  O4  2-sigma-of-an-L-bar-move stop                     (same)
  O5  Chan's half-life cap: H = the Ornstein-Uhlenbeck half-life of the rule's own deviation, FITTED ON THE OTHER
      HALF of the instrument's history (cross-fit, so the half it is read on never fitted it)

The breaks measured here, each option alone:
  * O2-O5 on the 2026-11-13 universe (every 4th US equity, every FX pair) AND on crypto daily (every *_CC_daily
    with at least 1,500 clean bars), which the 2026-11-13 note did not read (its limit (iii)).
  * O5 on the same cells, cross-fitted.
  * O1 on the six live reversion passes: R-CL-16's stop-out limit computed on the pass's FIRST-half replay
    equity (as the forward judge would compute it on a forward record), then the second half walked: does the
    leg breach, how much of the breach is one held trade, and how many bars after that trade's entry.
No clock, no randomness (the stop-out's resampler carries its own fixed SEED).
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import statistics as st
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

import scripts.measure_cl696_reversion_exits as X              # noqa: E402
import scripts.measure_strategy_metrics as M                    # noqa: E402
import scripts.run_specifications as rs                         # noqa: E402
from adaptive_apex.governance.live_root import live_root        # noqa: E402

MIN_TRADES = 5


def capped_path(base, H):
    """`base` with an exit after H bars held, then flat until `base` goes flat (X.variant_path's stand-aside)."""
    out, ent, aside = [0] * len(base), None, False
    for i in range(len(base)):
        if base[i] == 0:
            ent, aside = None, False
            continue
        if aside:
            continue
        if ent is None:
            ent = i
        if i - ent >= H:
            aside = True
            continue
        out[i] = 1
    return out


def half_life(series, N, lo, hi):
    """OU half-life of y = ln p - mean(ln p over the N bars before), fitted by OLS of dy on y(-1) on [lo, hi).
    None where the fit does not revert (slope >= 0) or has too few points."""
    lp = [math.log(p) for _, p in series]
    ys = {}
    for i in range(max(lo, N), hi):
        ys[i] = lp[i] - sum(lp[i - N:i]) / N
    xs, dy = [], []
    for i in range(max(lo, N) + 1, hi):
        if i in ys and i - 1 in ys:
            xs.append(ys[i - 1])
            dy.append(ys[i] - ys[i - 1])
    if len(xs) < 50:
        return None
    mx, my = st.mean(xs), st.mean(dy)
    sxx = sum((x - mx) ** 2 for x in xs)
    if not sxx:
        return None
    lam = sum((x - mx) * (d - my) for x, d in zip(xs, dy)) / sxx
    if lam >= 0:
        return None
    return -math.log(2) / lam


def population():
    cache = M.CACHE
    eq = sorted(cache.glob("*_US_daily.csv"))[::4]
    fx = sorted(cache.glob("*_FOREX_daily.csv"))
    cc = sorted(cache.glob("*_CC_daily.csv"))
    out = []
    for path in eq + fx + cc:
        sym, venue = path.name[:-len("_daily.csv")].rsplit("_", 1)
        cls = {"FOREX": "fx", "CC": "crypto"}.get(venue, "equity")
        cost = M.SIDE_COST_BY_CLASS[cls]
        try:
            series, _ = M._clean_series(M._series(f"{sym}.{venue}"))
        except (OSError, ValueError):
            continue
        if len(series) < X.MIN_BARS:
            continue
        half = len(series) // 2
        spans = ((0, half), (half, len(series)))
        for fam in X.FAMILIES:
            params = rs.GRIDS[fam][1]
            L = params[X.LOOK[fam]]
            base = X.base_path(series, fam, params)
            row = {"instrument": f"{sym}.{venue}", "class": cls, "family": fam, "bars": len(series),
                   "base": [X.evaluate(series, base, cost, a, b) for a, b in spans]}
            for v in X.VARIANTS:
                p = X.variant_path(series, base, L, v)
                row[v] = [X.evaluate(series, p, cost, a, b) for a, b in spans]
            # O5, cross-fitted: the half-life read on h0 is fitted on h1 and vice versa
            hl = [half_life(series, L, half, len(series)), half_life(series, L, 0, half)]
            row["halflife_fit"] = hl
            row["halflife"] = []
            for k, (a, b) in enumerate(spans):
                H = None if hl[k] is None else max(1, math.ceil(hl[k]))
                p = base if H is None else capped_path(base, H)
                row["halflife"].append(dict(X.evaluate(series, p, cost, a, b), H=H))
            out.append(row)
    return out


def summarise(rows):
    arms = list(X.VARIANTS) + ["halflife"]
    table = {}
    for cls in ("equity", "fx", "crypto"):
        for fam in X.FAMILIES:
            cell = [r for r in rows if r["class"] == cls and r["family"] == fam]
            for h in (0, 1):
                ok = [r for r in cell if r["base"][h]["trades"] >= MIN_TRADES]
                for arm in arms:
                    d = [r[arm][h]["sharpe"] - r["base"][h]["sharpe"] for r in ok]
                    w = [r[arm][h]["worst_trade"] - r["base"][h]["worst_trade"] for r in ok]
                    m = [r[arm][h]["mean_trade"] - r["base"][h]["mean_trade"] for r in ok]
                    table[f"{fam}|{cls}|h{h}|{arm}"] = {
                        "cells": len(ok),
                        "median_dsharpe": round(st.median(d), 4) if d else None,
                        "share_better": round(sum(x > 0 for x in d) / len(d), 3) if d else None,
                        "median_dworst_pp": round(100 * st.median(w), 3) if w else None,
                        "median_dmean_pp": round(100 * st.median(m), 4) if m else None}
    pooled = {}
    for cls in ("equity", "fx", "crypto"):
        for h in (0, 1):
            ok = [r for r in rows if r["class"] == cls and r["base"][h]["trades"] >= MIN_TRADES]
            pooled[f"{cls}|h{h}"] = {a: round(st.mean(r[a][h]["sharpe"] for r in ok), 4) if ok else None
                                     for a in ["base"] + arms}
            pooled[f"{cls}|h{h}"]["cells"] = len(ok)
    return table, pooled


def o1_stopout():
    from adaptive_apex.testing.averaged_position import forward_params, is_station
    from adaptive_apex.testing.forward_registry import read
    from adaptive_apex.testing.stopout_distance import stopout_for_leg
    out = []
    for s in read(live_root(REPO), path=str(M.REG)).live:
        if s["family"] not in X.FAMILIES:
            continue
        params = forward_params(s)
        if is_station(params):
            continue
        series, _ = M._clean_series(M._series(s["instrument"]))
        cls = M.asset_class_of(s["instrument"]) or "equity"
        cost = M.SIDE_COST_BY_CLASS.get(cls, M.SIDE_COST_BY_CLASS["equity"])
        pos = X.base_path(series, s["family"], params)
        eq, e = [1.0], 1.0
        for i in range(1, len(series)):
            r = pos[i - 1] * (series[i][1] / series[i - 1][1] - 1)
            if pos[i] != pos[i - 1]:
                r -= cost
            e *= (1 + r)
            eq.append(e)
        half = len(series) // 2
        so = stopout_for_leg(eq[:half])
        lim = so.get("limit")
        # walk h1: the first bar whose drawdown from the h1 peak (the forward record starts at h1) passes the limit
        breach, peak, worst_dd = None, eq[half], 0.0
        for i in range(half, len(eq)):
            peak = max(peak, eq[i])
            dd = (peak - eq[i]) / peak
            worst_dd = max(worst_dd, dd)
            if lim is not None and breach is None and dd > lim:
                breach = i
        # the trade open at (or last closed before) the breach, and its share of the breach drawdown
        trade = None
        if breach is not None:
            ent = breach
            while ent > half and pos[ent - 1]:
                ent -= 1
            held = pos[breach - 1] == 1
            trade = {"open_at_breach": bool(held), "entry_bar": ent, "bars_held_at_breach": breach - ent,
                     "trade_loss_to_breach": round(eq[breach] / eq[ent] - 1, 4) if held else None}
        out.append({"strategy_id": s["strategy_id"], "family": s["family"], "instrument": s["instrument"],
                    "stopout_h0": {k: so.get(k) for k in ("status", "limit", "binding_source", "n_informative")},
                    "h1_worst_dd": round(worst_dd, 4), "h1_breach_bar": breach, "breach_trade": trade})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    X._point_live(live_root(REPO))
    rows = population()
    table, pooled = summarise(rows)
    res = {"cells_rows": len(rows), "table": table, "pooled": pooled, "o1": o1_stopout(),
           "halflife_fits": {cls: sorted(h for r in rows if r["class"] == cls for h in r["halflife_fit"]
                                         if h is not None)
                             for cls in ("equity", "fx", "crypto")},
           "halflife_none": sum(1 for r in rows for h in r["halflife_fit"] if h is None)}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(res, indent=1), a.out)
    print("rows", len(rows))


if __name__ == "__main__":
    main()
