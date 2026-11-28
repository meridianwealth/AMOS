"""The 50-coin multi-timeframe probe — v2, reframed per the operator's
correction (2026-09-01): **bar size was never the wall; the toll per
trade is.** The viability condition is CAPTURE PER ROUND TRIP > the
registry's 1.6% round-trip cost, so this probe reports gross capture
per trip for every (coin, family, interval) cell — how far each is
from the toll, not just pass/fail.

Intervals: 15m, 1h, 4h, 8h across the whole ratified Group A universe.
1m/5m are deliberately deferred: at small-capture families they cannot
clear the toll by construction, and their real role — the observation
layer for the event-shaped family (observe fast, trade rarely, capture
big) — is a separate design with its own proposal.

Method: real Binance public 1h klines resampled locally to 4h/8h and
15m fetched directly (research data only; execution venue remains
Kraken; cost is the registry's Kraken v2 schedule, 80bps/side taker).
Each close-only family's GRID candidate; gross log-return while held;
flips counted. Three years where the coin has them.

R1: gross/turnover derived from data (bars counted per coin); cost
from execution/cost_registry.py. An arithmetic feasibility screen,
NOT a judged backtest — any positive cell then faces the full loop.
"""

from __future__ import annotations

import datetime
import json
import math
import pathlib
import sys
import time
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import yaml                                            # noqa: E402
import scripts.run_specifications as rs                # noqa: E402
from adaptive_apex.research.stepping_view import StepView as _StepView  # F199 / CL-851 (a)  # noqa: E402

RT = 0.0160          # kraken v2, 80bps/side, cost registry
FAMILIES = ("ma_cross", "ts_momentum", "breakout", "rsi_reversion",
            "stretch_reversion", "bollinger_squeeze", "macd",
            "hull_ma", "stoch_rsi", "divergence", "dead_cat",
            "log_corridor", "vcp", "ma_crossover")
START = int(time.mktime((2023, 9, 1, 0, 0, 0, 0, 0, 0))) * 1000
BARS_PER_YEAR = {"15m": 4 * 24 * 365, "1h": 24 * 365,
                 "4h": 6 * 365, "8h": 3 * 365}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "apex-research"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def fetch(symbol, interval):
    rows, start = [], START
    while True:
        b = get("https://api.binance.com/api/v3/klines?symbol="
                f"{symbol}&interval={interval}&startTime={start}&limit=1000")
        if not isinstance(b, list) or not b:
            break
        rows += b
        if len(b) < 1000:
            break
        start = b[-1][0] + 1
        time.sleep(0.12)
    return [(datetime.datetime.fromtimestamp(
        r[0] / 1000, datetime.UTC).strftime("%Y-%m-%d %H:%M"),
        float(r[4])) for r in rows]


def resample(series_1h, k):
    """Every k-th close — a k-hour bar's close IS the last 1h close."""
    return series_1h[k - 1::k]


def cell(series, fam, bars_per_year):
    fn, cand = rs.SINGLE[fam], rs.GRIDS[fam][1]
    n_yrs = (len(series) - rs.WARMUP) / bars_per_year
    if n_yrs <= 0.5:
        return None
    pos, flips, gross = 0, 0, 0.0
    for i in range(rs.WARMUP, len(series)):
        if pos:
            gross += math.log(series[i][1] / series[i - 1][1])
        nxt = fn(_StepView(series, i), i, cand, pos)
        if nxt != pos:
            flips += 1
        pos = nxt
    trips = flips / 2
    g = gross / n_yrs * 100
    c = (trips * RT) / n_yrs * 100
    per_trip = (gross / trips * 100) if trips else None
    return {"net_pct_yr": round(g - c, 1), "gross_pct_yr": round(g, 1),
            "cost_pct_yr": round(c, 1),
            "capture_per_trip_pct": (round(per_trip, 3)
                                     if per_trip is not None else None),
            "trips_yr": round(trips / n_yrs, 1)}


def main() -> None:
    uni = yaml.safe_load((REPO / "config" / "instrument_universe.yaml"
                          ).read_text(encoding="utf-8"))
    coins = [c["symbol"].replace("-USD.CC", "") for c in uni["crypto"]]
    toll = RT * 100
    results, positives = {}, []
    for coin in coins:
        sym = f"{coin}USDT"
        try:
            h1 = fetch(sym, "1h")
        except Exception as exc:
            results[coin] = {"error": str(exc)[:80]}
            print(f"{coin:<8} FETCH-FAIL {str(exc)[:60]}", flush=True)
            continue
        if len(h1) < rs.WARMUP + 2000:
            results[coin] = {"skipped": f"{len(h1)} 1h bars"}
            print(f"{coin:<8} skipped: {len(h1)} bars", flush=True)
            continue
        frames = {"1h": h1, "4h": resample(h1, 4), "8h": resample(h1, 8)}
        try:
            frames["15m"] = fetch(sym, "15m")
        except Exception:
            pass
        best = None
        coin_cells = {}
        for iv, series in frames.items():
            for fam in FAMILIES:
                r = cell(series, fam, BARS_PER_YEAR[iv])
                if r is None:
                    continue
                coin_cells[f"{fam}@{iv}"] = r
                key = (r["net_pct_yr"], r["capture_per_trip_pct"] or -99)
                if best is None or key > best[1]:
                    best = (f"{fam}@{iv}", key, r)
        results[coin] = {"bars_1h": len(h1), "best_cell": best[0],
                         **best[2], "cells": coin_cells}
        r = best[2]
        mark = "  <-- POSITIVE" if r["net_pct_yr"] > 0 else ""
        if r["net_pct_yr"] > 0:
            positives.append(f"{coin}:{best[0]}")
        print(f"{coin:<8} best {best[0]:<24} net {r['net_pct_yr']:>7.1f}%/yr"
              f"  capture/trip {r['capture_per_trip_pct']}% vs toll "
              f"{toll:.1f}%{mark}", flush=True)

    print(f"\npositives: {positives or 'NONE across universe x intervals'}")
    out = {"round_trip_cost_pct": toll, "intervals": list(BARS_PER_YEAR),
           "families": list(FAMILIES),
           "note": "arithmetic feasibility screen (capture-per-trip vs "
                   "toll), not a judged backtest; 1m/5m deferred to the "
                   "event-family design",
           "results": results}
    (REPO / "data" / "loop_state" / "probe_intraday_50.json"
     ).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("written: data/loop_state/probe_intraday_50.json")


if __name__ == "__main__":
    main()
