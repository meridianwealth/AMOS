"""Measure the ten databank metrics for every ADMITTED tester strategy —
the store the charter's `strategies` key was waiting on (addendum 274:
"needs the ten-metric store"; operator 2026-09-14: make it live).

A REAL replay measurement, not a reconstruction into any decision store
(addendum 146 respected: this writes a clearly-labelled MEASUREMENT file,
data/tester/strategy_metrics.json, which nothing on the decision path
reads). Signals come from the SAME registered family rules the specs were
judged with (t0_parity._rule_signals — wired, not duplicated, R-002), the
series from the same caches the stations step on, and costs from the same
declared class side-costs paper charges.

Metric definitions (R1 — derived from data, definitions declared here):
  net    total % return, long-only, side cost charged per entry and exit
  cagr   annualised net return (bars/year: 365 crypto, 252 otherwise)
  pf     profit factor = gross wins / gross losses over closed trades
  maxdd  max % drawdown of the net equity curve
  retdd  net / |maxdd| (0 when no drawdown)
  trades closed round trips
  win    % of closed trades with positive net return
  stab   correlation of the equity curve against time (StrategyQuant's
         stability convention)
  cc     correlation of strategy daily returns vs the underlying's
  fit    the creation judge's own g2_creation_score where the strategy
         was judged (bg_passes); 0.0 for the benchmark twin, which was
         never judged — stated, not hidden

Usage:  python scripts/measure_strategy_metrics.py --measured-on 2026-09-14
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs                        # noqa: E402
from adaptive_apex.testing.asset_access import (               # noqa: E402
    SIDE_COST_BY_CLASS, asset_class_of)
from adaptive_apex.testing.t0_parity import (                  # noqa: E402
    SERIES_SPEC, _rule_signals)

REG = REPO / "data" / "tester" / "registry.jsonl"
OUT = REPO / "data" / "tester" / "strategy_metrics.json"
CACHE = REPO / "data" / "cache"
PASSES = REPO / "data" / "loop_state" / "bg_passes.jsonl"


def _series(instrument: str):
    spec = SERIES_SPEC.get(instrument)
    symbol = (spec or {}).get("symbol", instrument)
    safe = symbol.replace("/", "-").replace(".", "_")
    path = CACHE / f"{safe}_daily.csv"
    rows = []
    import csv
    for r in csv.DictReader(open(path, encoding="utf-8")):
        if r.get("value"):
            rows.append((r["date"], float(r["value"])))
    return rows


def _corr(xs, ys):
    n = len(xs)
    if n < 3:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    sx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    sy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if not sx or not sy:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy)


def measure(family: str, params: dict, series, cost_side: float,
            bars_per_year: int) -> dict:
    signals = _rule_signals(family, params, series)
    equity, peak, maxdd = 1.0, 1.0, 0.0
    pos, entry_eq = 0, 1.0
    closed, wins, gross_w, gross_l = [], 0, 0.0, 0.0
    curve, strat_rets, under_rets = [], [], []
    prev_px = None
    for d, px in series:
        sig = signals.get(d)
        ret = 0.0
        if prev_px is not None:
            under = px / prev_px - 1
            under_rets.append(under)
            if pos:
                ret = under
        if sig is not None:
            if sig and not pos:
                equity *= (1 + ret)
                equity *= (1 - cost_side)
                pos, entry_eq = 1, equity
                ret = None
            elif not sig and pos:
                equity *= (1 + ret)
                equity *= (1 - cost_side)
                tr = equity / entry_eq - 1
                closed.append(tr)
                if tr > 0:
                    wins += 1
                    gross_w += tr
                else:
                    gross_l += -tr
                pos = 0
                ret = None
        if ret is not None:
            equity *= (1 + ret)
        if prev_px is not None:
            strat_rets.append(equity / curve[-1] - 1 if curve else 0.0)
        curve.append(equity)
        peak = max(peak, equity)
        maxdd = max(maxdd, (peak - equity) / peak)
        prev_px = px
    net = (equity - 1) * 100
    years = max(len(series) / bars_per_year, 1e-9)
    cagr = ((equity ** (1 / years)) - 1) * 100 if equity > 0 else -100.0
    pf = (gross_w / gross_l) if gross_l > 0 else (99.0 if gross_w else 0.0)
    win = (wins / len(closed) * 100) if closed else 0.0
    stab = _corr(list(range(len(curve))), curve)
    cc = _corr(strat_rets, under_rets[:len(strat_rets)])
    maxdd_pct = maxdd * 100
    return {"net": round(net, 2), "cagr": round(cagr, 2),
            "pf": round(min(pf, 99.0), 2),
            "retdd": round(net / maxdd_pct, 2) if maxdd_pct else 0.0,
            "maxdd": round(-maxdd_pct, 2), "trades": len(closed),
            "win": round(win, 1), "stab": round(stab, 3),
            "cc": round(cc, 3), "n_bars": len(series)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--measured-on", required=True)
    args = ap.parse_args()
    g2 = {}
    if PASSES.exists():
        for line in PASSES.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                g2[r.get("strategy_id")] = r.get("g2_creation_score")
    out = {}
    for line in REG.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        s = json.loads(line)
        sid, family, inst = s["strategy_id"], s["family"], s["instrument"]
        cls = asset_class_of(inst) or ("equity" if inst in SERIES_SPEC
                                       else "equity")
        cost = SIDE_COST_BY_CLASS.get(cls, SIDE_COST_BY_CLASS["equity"])
        params = {} if family == "buy_and_hold" else rs.GRIDS[family][1]
        try:
            series = _series(inst)
        except OSError:
            print(f"{sid:<14} no cache — skipped")
            continue
        bars_year = 365 if cls == "crypto" else 252
        m = measure(family, params, series, cost, bars_year)
        fit = g2.get(sid)
        m["fit"] = round(float(fit), 3) if isinstance(fit, (int, float)) \
            else 0.0
        m["fit_basis"] = ("judge g2_creation_score" if fit is not None
                          else "never judged by the creation judge "
                               "(benchmark twin) — 0.0 stated, not scored")
        out[sid] = m
        print(f"{sid:<14} net {m['net']:>8.2f}%  cagr {m['cagr']:>7.2f}%  "
              f"dd {m['maxdd']:>7.2f}%  trades {m['trades']:>4}  "
              f"win {m['win']:>5.1f}%  fit {m['fit']}")
    OUT.write_text(json.dumps({
        "measured_on": args.measured_on,
        "basis": "replay via registered family rules (t0_parity._rule_"
                 "signals) over the full cached daily series; long-only; "
                 "declared class side costs charged per leg; definitions "
                 "in scripts/measure_strategy_metrics.py (R1)",
        "metrics": out}, indent=1), encoding="utf-8")
    print(f"written: {OUT}")


if __name__ == "__main__":
    main()
