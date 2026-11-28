r"""CL-917, third round: the planted worlds' PARAMETERS, measured from our own
stores before the third pre-registration is written. READ ONLY; writes --out.

    py -3.14 research/measure_cl917_world_parameters.py --out artifacts/cl917_reused_tickers/world_parameters_run1.json

The first two rounds chose the worlds' drifts and the reuse gap a priori, and
their plant failed. This measures, from the frozen cache and the frozen
delisted-code input, what those numbers are on the estate:

  REUSED    for each of the 36 reused symbols: the gap in trading days from the
            removal day to the reusing listing's first cached bar, and that
            listing's mean and standard deviation of daily returns;
  DEPARTED  for each of the 29 departed companies served under the delisted
            code: mean and standard deviation of daily returns over the bars up
            to its removal day;
  MEMBER    the same two moments for every cached name that is a member today.

It also times F199's own rule stepping and engine on one series, so the third
round's world count can be sized before it is fixed. No world is drawn here.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import date
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "research"))
sys.path.insert(0, str(HERE))

import measure_cl917_options as O  # noqa: E402
import measure_f199_cl58_survivorship as F  # noqa: E402


def moments(ser):
    px = np.array([v for _, v in ser], dtype=float)
    if len(px) < 30:
        return None
    r = px[1:] / px[:-1] - 1.0
    return {"mean": float(r.mean()), "sd": float(r.std(ddof=1)), "bars": int(len(px))}


def quart(xs):
    xs = sorted(xs)
    return {"n": len(xs), "min": xs[0], "q25": float(np.percentile(xs, 25)),
            "median": float(np.median(xs)), "q75": float(np.percentile(xs, 75)), "max": xs[-1]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    series_by, m = F.load()
    every = O.all_series()
    gone = O.removal_table(m)
    reused = sorted(t for t, last in gone.items() if t in every and every[t][0][0] > last)
    old = json.loads((HERE / "artifacts" / "cl917_reused_tickers" / "old_series_2026-11-20.json")
                     .read_text(encoding="utf-8"))["series"]
    rows_reused, rows_departed = {}, {}
    for t in reused:
        gap_cal = (date.fromisoformat(every[t][0][0]) - date.fromisoformat(gone[t])).days
        mo = moments(every[t])
        if mo:
            rows_reused[t] = dict(mo, gap_calendar_days=gap_cal, gap_trading_days=int(gap_cal * 5 / 7))
        bars = old.get(t) or {}
        ser = sorted((d, float(v)) for d, v in bars.items() if d <= gone[t] and v and float(v) > 0)
        mo = moments(ser)
        if mo:
            rows_departed[t] = mo
    members = {s: moments(v) for s, v in every.items() if s in m._current}
    members = {s: v for s, v in members.items() if v}
    ser = series_by[sorted(series_by)[0]]
    t0 = time.perf_counter()
    pos = {f: F.positions(f, ser) for f in ("ts_momentum", "ma_cross")}
    for f in pos:
        sb, eb = F.bounds(ser, F.TS[0], F.plus_years(F.TS[0], F.YEARS))
        F.engine(ser, pos[f], sb, eb, F.DECISION_DELTA, False)
    secs = time.perf_counter() - t0
    out = {"reused": rows_reused, "departed": rows_departed,
           "summary": {
               "reused_gap_trading_days": quart([r["gap_trading_days"] for r in rows_reused.values()]),
               "reused_mean": quart([r["mean"] for r in rows_reused.values()]),
               "reused_sd": quart([r["sd"] for r in rows_reused.values()]),
               "departed_mean": quart([r["mean"] for r in rows_departed.values()]),
               "departed_sd": quart([r["sd"] for r in rows_departed.values()]),
               "member_mean": quart([r["mean"] for r in members.values()]),
               "member_sd": quart([r["sd"] for r in members.values()])},
           "timing": {"bars": len(ser), "families": 2, "seconds": secs, "warm": F.WARM}}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, sort_keys=True, default=float), a.out)
    print(json.dumps(out["summary"], indent=1, default=float))
    print(out["timing"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
