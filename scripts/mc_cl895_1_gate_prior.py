"""MC gate for F254 / R-CL895-1: does option C (the data gate's prior as the
flips table halved, in COMPLETED round trips) remove the unit error without
adding false testability, does the long-or-flat guard catch a reversing family,
and is C's figure conservative at 1h bars on our own stores?

Pre-registered in research/R-CL895-1-gate-turnover-prior.md, section
"4. Step 4a: pre-registration", commit b18f2e6e, before this file was written.
Every number below is that section's.

  W1  BASE: median(C estimate / true completed) in [0.8, 1.25] and
      median(SQ estimate / true completed) >= 1.8, every seed
  W2  BASE: false-testable share C <= SQ and SQ - C >= 0.02, every seed
  P1  P-REV: the long-or-flat guard flags the family and median(C / true) <= 0.6
  P2  P-ZERO: A0 calls 0 cells testable while >= 10% truly hold >= 30 trips
  E1  own stores, 1h: least NONZERO completed/bar over families >= 0.0012 on
      >= 8 of the 10 F198 instruments
  E2  recorded: per family, median over instruments of 1h / daily completed/bar

Run: py -3.14 scripts/mc_cl895_1_gate_prior.py --live <live tree> [--seed N ...] [--out PATH]
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "prereg": "research/R-CL895-1-gate-turnover-prior.md section 4 (b18f2e6e)",
    "seeds": {"fixed": [8951, 89512], "fresh": [202611209]},
    "cells_per_seed": 400,
    "cell_bars_loguniform": [200, 30000],
    "enter_p_loguniform": [0.0005, 0.02],
    "exit_p_uniform": [0.01, 0.2],
    "calibration_bars": 20000,
    "min_trades": 30,
    "W1_C_band": [0.8, 1.25], "W1_SQ_floor": 1.8,
    "W2_margin": 0.02,
    "P1_guard_band": [1.9, 2.1], "P1_C_ceiling": 0.6,
    "P2_true_testable_floor": 0.10,
    "E1_C_figure": 0.0012, "E1_instruments_needed": 8,
    "E_instruments": ["AMD.US", "SPY.US", "AAPL.US", "MSFT.US", "XOM.US", "EURUSD.FOREX",
                      "BTC-USD.CC", "ETH-USD.CC", "XRP-USD.CC", "ISUS.LSE"],
}


def _flips(pos):
    prev, n = 0, 0
    for p in pos:
        if p != prev:
            n += 1
        prev = p
    return n


def chain(rng, n, enter, exit_, reverse=False):
    """Positions of a two-state chain. Long-or-flat: flat->in at `enter`,
    in->flat at `exit_`. Reversing: +1 <-> -1 at `enter` (never flat)."""
    u = rng.random(n)
    out = np.empty(n, dtype=np.int8)
    if reverse:
        cur = 1
        for i in range(n):
            if u[i] < enter:
                cur = -cur
            out[i] = cur
        return out.tolist()
    cur = 0
    for i in range(n):
        if cur == 0 and u[i] < enter:
            cur = 1
        elif cur == 1 and u[i] < exit_:
            cur = 0
        out[i] = cur
    return out.tolist()


def guard_flags(calib_pos):
    """The long-or-flat guard section 3.2 part 2 owes: flips per COMPLETED
    trip outside [1.9, 2.1] flags the family."""
    from adaptive_apex.research.pilot_test import round_trips
    _o, c = round_trips(calib_pos)
    if not c:
        return True
    r = _flips(calib_pos) / c
    lo, hi = R24["P1_guard_band"]
    return not (lo <= r <= hi)


def world(seed, kind):
    from adaptive_apex.research.pilot_test import round_trips
    rng = np.random.default_rng(seed)
    mt = R24["min_trades"]
    rows, flagged = [], 0
    for _ in range(R24["cells_per_seed"]):
        lo, hi = R24["cell_bars_loguniform"]
        n = int(round(np.exp(rng.uniform(np.log(lo), np.log(hi)))))
        a, b = R24["enter_p_loguniform"]
        enter = float(np.exp(rng.uniform(np.log(a), np.log(b))))
        exit_ = float(rng.uniform(*R24["exit_p_uniform"]))
        rev = kind == "P-REV"
        calib = chain(rng, R24["calibration_bars"], enter, exit_, reverse=rev)
        _o, cc = round_trips(calib)
        sq = _flips(calib) / len(calib)
        priors = {"SQ": sq, "C": sq / 2.0, "A": cc / len(calib)}
        if kind == "P-ZERO":
            priors["A0"] = 0.0          # min over a table carrying a zero-trip family
        cell = chain(rng, n, enter, exit_, reverse=rev)
        _o, true = round_trips(cell)
        flagged += guard_flags(calib)
        rows.append({"bars": n, "true": true, "priors": priors})
    out = {"kind": kind, "seed": seed, "cells": len(rows), "guard_flagged": flagged,
           "true_testable_share": sum(r["true"] >= mt for r in rows) / len(rows)}
    for o in rows[0]["priors"]:
        est = [r["bars"] * r["priors"][o] for r in rows]
        ratios = [e / r["true"] for e, r in zip(est, rows) if r["true"] > 0]
        called = [e >= mt for e in est]
        out[o] = {
            "median_est_over_true": statistics.median(ratios) if ratios else None,
            "called_testable": sum(called),
            "false_testable_share": sum(c and r["true"] < mt for c, r in zip(called, rows)) / len(rows),
        }
    return out


def judge_s(runs):
    base = [r for r in runs if r["kind"] == "BASE"]
    rev = [r for r in runs if r["kind"] == "P-REV"]
    zero = [r for r in runs if r["kind"] == "P-ZERO"]
    lo, hi = R24["W1_C_band"]
    w1 = all(lo <= r["C"]["median_est_over_true"] <= hi
             and r["SQ"]["median_est_over_true"] >= R24["W1_SQ_floor"] for r in base)
    w2 = all(r["C"]["false_testable_share"] <= r["SQ"]["false_testable_share"]
             and r["SQ"]["false_testable_share"] - r["C"]["false_testable_share"] >= R24["W2_margin"]
             for r in base)
    p1 = all(r["guard_flagged"] == r["cells"]
             and r["C"]["median_est_over_true"] <= R24["P1_C_ceiling"] for r in rev)
    p2 = all(r["A0"]["called_testable"] == 0
             and r["true_testable_share"] >= R24["P2_true_testable_floor"] for r in zero)
    base_guard_quiet = sum(r["guard_flagged"] for r in base)
    return {"W1": w1, "W2": w2, "P1": p1, "P2": p2,
            "base_cells_the_guard_flagged (recorded, not judged)": base_guard_quiet}


def read_hourly(live, sym):
    stem = sym.replace(".", "_")
    p = Path(live) / "data" / "cache" / f"{stem}_1h.csv"
    if not p.exists():
        return None, str(p)
    rows = []
    with p.open(newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                rows.append((r["date"], float(r["value"])))
            except (KeyError, ValueError):
                continue
    return rows, str(p)


def leg_e(live):
    import scripts.run_specifications as rs
    sys.path.insert(0, str(REPO / "scripts"))
    import scripts.loop_background as lb
    from adaptive_apex.research.pilot_test import trade_unit
    from adaptive_apex.research.stepping_view import StepView
    fams = sorted(f for f in lb.TURNOVER if f in rs.GRIDS and f in rs.SINGLE)
    f198 = json.loads((REPO / "artifacts/f198_wiring/run1.json").read_text(encoding="utf-8"))
    daily = {(c["instrument"], c["family"]): c["wired"]["whole_completed"] / c["bars"]
             for c in f198["cells"]}
    per_inst, ratios, unread = {}, {f: [] for f in fams}, []
    for sym in R24["E_instruments"]:
        series, path = read_hourly(live, sym)
        if not series or len(series) <= rs.WARMUP + 10:
            unread.append([sym, path])
            continue
        rates = {}
        for f in fams:
            fn, cand = rs.SINGLE[f], rs.GRIDS[f][1]
            pos, seq = 0, []
            try:
                for i in range(rs.WARMUP, len(series)):
                    pos = fn(StepView(series, i), i, cand, pos)
                    seq.append(pos)
            except Exception as exc:                                   # noqa: BLE001
                rates[f] = f"{type(exc).__name__}: {str(exc)[:60]}"
                continue
            u = trade_unit(seq)
            rates[f] = u.completed / len(seq) if seq else 0.0
            d = daily.get((sym, f))
            if d and isinstance(rates[f], float):
                ratios[f].append(rates[f] / d)
        nz = {f: r for f, r in rates.items() if isinstance(r, float) and r > 0}
        fmin = min(nz, key=nz.get) if nz else None
        per_inst[sym] = {"bars": len(series), "least_nonzero": nz.get(fmin), "least_family": fmin,
                         "zero_families": sorted(f for f, r in rates.items() if r == 0.0),
                         "rates": rates}
    held = [s for s, v in per_inst.items()
            if v["least_nonzero"] is not None and v["least_nonzero"] >= R24["E1_C_figure"]]
    e2 = {f: (statistics.median(v) if v else None) for f, v in ratios.items()}
    return {"families": fams, "unread": unread, "per_instrument": per_inst,
            "E1_instruments_holding": held,
            "E1": len(held) >= R24["E1_instruments_needed"],
            "E2_median_1h_over_daily_completed_per_bar": e2}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    seeds = a.seed or (R24["seeds"]["fixed"] + R24["seeds"]["fresh"])
    runs = [world(s, k) for s in seeds for k in ("BASE", "P-REV", "P-ZERO")]
    s_verdict = judge_s(runs)
    e = leg_e(a.live)
    doc = {"r24": R24, "seeds": seeds, "leg_s": {"runs": runs, "verdict": s_verdict},
           "leg_e": e,
           "verdict": {**{k: v for k, v in s_verdict.items() if k in ("W1", "W2", "P1", "P2")},
                       "E1": e["E1"]}}
    text = json.dumps(doc, indent=1, sort_keys=True)
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, a.out)
    print(json.dumps({"verdict": doc["verdict"], "leg_s": s_verdict,
                      "E1_held": e["E1_instruments_holding"], "unread": e["unread"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
