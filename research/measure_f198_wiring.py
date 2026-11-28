r"""F198 / CL-37, CL-38 — the pilot trade unit's WIRING, measured on our own stores.

    py -3.14 research/measure_f198_wiring.py --cache <live data/cache> --json <artifact>

Reads only. For every (instrument, family) cell the loop can spawn, it runs
the loop's own position pass and net-return stream and compares the cell
pipeline's arithmetic TODAY (`scripts/loop_background.py` run_cell_pipeline at
58937951) with the WIRED arithmetic F198 builds:

  TODAY   trips_bar = flips / len(posmap)    (position changes per bar, the
          WHOLE series, holdout included; TURNOVER when zero)
          need = ceil(30 / trips_bar); infeasible if need > dev_n
          capture = dev gross / (trips_bar * dev_n / 2)
          pilot counts `_count_round_trips` (net-return runs) in the window
  WIRED   unit = pilot_test.round_trips over the DEVELOPMENT span's positions
          (prior = the position before it); trips_bar = completed / dev bars
          zero completed -> refused ex ante (no pilot can count one)
          need = ceil(30 / trips_bar); capture = dev gross / completed
          pilot counts `round_trips` on the window's positions

The loop drops bars without a regime label before it sizes; this script keeps
every bar (the same declared limit as `scripts/measure_pilot_trade_unit.py`),
so it reproduces the ARITHMETIC, not one night's run. The boundary is the
loop's own `holdout.boundary_for_dated`. Cost per class is that script's
class figure (R1: read from the loop 2026-10-05, stated there), and the toll
multiple is `config/hunt_config.yaml` `min_capture_toll_multiple` (1.0).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import scripts.run_specifications as rs                              # noqa: E402
from adaptive_apex.research.held_book import load_adjusted_series    # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated        # noqa: E402
from adaptive_apex.research.pilot_test import (                      # noqa: E402
    _count_round_trips, round_trips, window_bars_for)
from adaptive_apex.research.stepping_view import StepView           # noqa: E402

MIN_TRADES = 30
TOLL_MULTIPLE = 1.0
CLASS_COST = {"crypto": 2 * 80.0 / 1e4, "forex": 2 * 2.0 / 1e4}
DEFAULT_COST = 2 * 5.51 / 1e4
INSTRUMENTS = (
    ("AMD.US", "equity"), ("SPY.US", "equity"), ("AAPL.US", "equity"),
    ("MSFT.US", "equity"), ("XOM.US", "equity"), ("EURUSD.FOREX", "forex"),
    ("BTC-USD.CC", "crypto"), ("ETH-USD.CC", "crypto"), ("XRP-USD.CC", "crypto"),
    ("ISUS.LSE", "equity"),
)


def _posmap(series, family, candidate):
    fn = rs.SINGLE[family]
    pos, posmap, flips = 0, {}, 0
    for i in range(rs.WARMUP, len(series)):
        nxt = fn(StepView(series, i), i, candidate, pos)
        if nxt != pos:
            flips += 1
        pos = nxt
        posmap[i] = pos
    return posmap, flips


def _gross(series, posmap, idx):
    g = 0.0
    for i in idx:
        if i > rs.WARMUP and posmap.get(i - 1):
            g += math.log(series[i][1] / series[i - 1][1])
    return g


def measure_cell(sym, cls, family, series, turnover):
    candidate = rs.GRIDS[family][1]
    posmap, flips = _posmap(series, family, candidate)
    if not posmap:
        return None
    cost = CLASS_COST.get(cls, DEFAULT_COST)
    net = rs.single_returns({sym: series}, family, candidate, cost)
    idx = list(range(rs.WARMUP, len(series)))          # bar of net[k]
    dev_n = boundary_for_dated([(series[i][0], 0.0) for i in idx]).index
    dev_idx = idx[:dev_n]
    gross_dev = _gross(series, posmap, dev_idx)
    out = {"instrument": sym, "class": cls, "family": family, "bars": len(idx),
           "dev_n": dev_n, "flips_whole": flips}
    # ---- TODAY
    tb_old = (flips / len(posmap)) or turnover.get(family, 0.02)
    need_old = window_bars_for(minimum_trades=MIN_TRADES, trips_per_bar=tb_old)
    cap_old = gross_dev / max(tb_old * dev_n / 2, 1e-9)
    old = {"trips_bar": tb_old, "fallback": flips == 0, "need": need_old,
           "infeasible": need_old > dev_n, "capture": cap_old,
           "toll_pass": cap_old >= TOLL_MULTIPLE * cost}
    if not old["infeasible"]:
        w = net[dev_n - need_old:dev_n]
        old["pilot_count"] = _count_round_trips(w)
        _o, d = round_trips([posmap[i] for i in idx[dev_n - need_old:dev_n]],
                            prior=posmap.get(idx[dev_n - need_old] - 1, 0))
        old["window_true_completed"] = d
        old["pilot_continue_on_count"] = old["pilot_count"] >= MIN_TRADES
    out["today"] = old
    # ---- WIRED
    dev_pos = [posmap[i] for i in dev_idx]
    opened, completed = round_trips(dev_pos, prior=posmap.get(dev_idx[0] - 1, 0))
    dev_flips = sum(1 for k, p in enumerate(dev_pos)
                    if p != (dev_pos[k - 1] if k else posmap.get(dev_idx[0] - 1, 0)))
    new = {"dev_flips": dev_flips, "dev_opened": opened, "dev_completed": completed,
           "refused_zero": completed == 0}
    # the whole-series unit in round trips, to separate UNIT from SPAN
    _ow, cw = round_trips([posmap[i] for i in idx], prior=0)
    new["whole_completed"] = cw
    if completed:
        tb = completed / dev_n
        need = window_bars_for(minimum_trades=MIN_TRADES, trips_per_bar=tb)
        cap = gross_dev / completed
        new.update({"trips_bar": tb, "need": need, "infeasible": need > dev_n,
                    "capture": cap, "toll_pass": cap >= TOLL_MULTIPLE * cost})
        if need <= dev_n:
            _o2, d2 = round_trips([posmap[i] for i in idx[dev_n - need:dev_n]],
                                  prior=posmap.get(idx[dev_n - need] - 1, 0))
            new["pilot_count"] = d2
            new["pilot_continue_on_count"] = d2 >= MIN_TRADES
    out["wired"] = new
    return out


def _stage(c, key):
    """Where the cell stops on the count path (regimes not modelled)."""
    s = c[key]
    if key == "wired" and s.get("refused_zero"):
        return "zero-refused"
    if s["infeasible"]:
        return "infeasible"
    if not s["toll_pass"]:
        return "toll"
    return "pilot-continue" if s["pilot_continue_on_count"] else "pilot-kill"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--json", required=True)
    a = ap.parse_args(argv)
    sys.path.insert(0, str(_ROOT / "scripts"))
    import scripts.loop_background as lb                             # noqa: E402
    fams = sorted(f for f in rs.SINGLE if f in rs.GRIDS)
    cells, skipped = [], []
    for sym, cls in INSTRUMENTS:
        series = load_adjusted_series(sym, a.cache)
        if len(series) <= rs.WARMUP + 10:
            skipped.append([sym, "no cached series"])
            continue
        for f in fams:
            try:
                c = measure_cell(sym, cls, f, series, lb.TURNOVER)
            except Exception as exc:                                   # noqa: BLE001
                skipped.append([f"{sym}/{f}", f"{type(exc).__name__}: {str(exc)[:80]}"])
                continue
            if c:
                cells.append(c)
    trans = {}
    for c in cells:
        k = f"{_stage(c, 'today')} -> {_stage(c, 'wired')}"
        trans[k] = trans.get(k, 0) + 1
    # unit vs span, on cells with completed trips both ways
    span = [c["wired"]["dev_completed"] / c["dev_n"]
            / (c["wired"]["whole_completed"] / c["bars"])
            for c in cells if c["wired"]["dev_completed"] and c["wired"]["whole_completed"]]
    unit = [c["today"]["trips_bar"] / (c["wired"]["whole_completed"] / c["bars"])
            for c in cells if c["wired"]["whole_completed"] and not c["today"]["fallback"]]
    caps = [c["wired"]["capture"] / c["today"]["capture"] for c in cells
            if "capture" in c["wired"] and c["today"]["capture"]]
    toll_moved = sum(1 for c in cells if "toll_pass" in c["wired"]
                     and c["wired"]["toll_pass"] != c["today"]["toll_pass"])
    q = lambda xs, p: sorted(xs)[int(p * (len(xs) - 1))] if xs else None   # noqa: E731
    summary = {
        "cells": len(cells), "skipped": len(skipped),
        "transitions_today_to_wired": dict(sorted(trans.items())),
        "unit_ratio_flips_per_bar_over_completed_per_bar_whole": {
            "n": len(unit), "p05": q(unit, .05), "median": q(unit, .5), "p95": q(unit, .95)},
        "span_ratio_dev_over_whole_completed_rate": {
            "n": len(span), "p05": q(span, .05), "median": q(span, .5), "p95": q(span, .95)},
        "capture_ratio_wired_over_today": {
            "n": len(caps), "p05": q(caps, .05), "median": q(caps, .5), "p95": q(caps, .95)},
        "toll_verdicts_moved": toll_moved,
        "today_fallback_cells": sum(1 for c in cells if c["today"]["fallback"]),
        "wired_zero_refused": sum(1 for c in cells if c["wired"]["refused_zero"]),
        "today_pilot_runs_vs_true_in_window": [
            [c["instrument"], c["family"], c["today"]["pilot_count"],
             c["today"]["window_true_completed"]]
            for c in cells if "pilot_count" in c["today"]][:400],
    }
    print(json.dumps({k: v for k, v in summary.items()
                      if k != "today_pilot_runs_vs_true_in_window"}, indent=1))
    from adaptive_apex.governance.gate_report import write_record
    Path(a.json).parent.mkdir(parents=True, exist_ok=True)
    held = write_record(json.dumps(
        {"measured_on": _dt.date.today().isoformat(), "method": "research/measure_f198_wiring.py",
         "summary": summary, "cells": cells, "skipped": skipped}, indent=1, default=str),
        a.json)
    print("artifact:", held)
    return 0


if __name__ == "__main__":
    sys.exit(main())
