"""R-CL77-1 step 3, store measurement (grade D): O2's EDGE-side cost on the sweep's REAL rules, and
whether O2b's resumed stream equals an uninterrupted one.  (F08 / CL-77, session A8, 2026-12-04)

  E1  On the judged daily cells' real closes, every sweep family whose shape has a declared statistic,
      positions from `scripts.run_specifications.SINGLE` at each family's FIRST grid candidate (chosen
      a priori: the sweep dev-fits a candidate, so this UNDER-states selection), dev rows only
      (`screen_core.dev_frame`). Each look runs Besag & Clifford with h = 10 to a DIAGNOSTIC cap of
      20,000 draws. A look still unstopped there has p below about 5e-4; it is counted as running to
      the full cap, an UPPER bound on its cost.
  E2  O2b: a stream stopped at N1, its `bit_generator.state` saved, and resumed to N2 gives the same
      exceedance count as one run straight to N2.

Usage: py -3.14 research/measure_cl77_edge_side.py LIVE_ROOT WT_ROOT OUT_JSON [CELLS]
"""
import csv
import json
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

live, wt, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
MAX_CELLS = int(sys.argv[4]) if len(sys.argv) > 4 else 60
sys.path.insert(0, str(wt))
import scripts.run_specifications as rs  # noqa: E402
from adaptive_apex.governance import gate_report as GR  # noqa: E402
from adaptive_apex.research import screen_core as SC  # noqa: E402
from adaptive_apex.research.shape_family_map import FAMILY_SHAPE  # noqa: E402
from adaptive_apex.research.stepping_view import StepView  # noqa: E402

H, DIAG_CAP, SEED = 10, 20_000, 77
fams = sorted(f for f, s in FAMILY_SHAPE.items()
              if s in SC.SHAPE_STATISTIC and SC.SHAPE_STATISTIC[s] in ("direction", "on_off_calibrated")
              and f in rs.SINGLE and rs.GRIDS.get(f))

rows, seen = [], set()
for ln in open(live / "data/loop_state/bg_failures.jsonl", encoding="utf-8"):
    try:
        r = json.loads(ln)
    except Exception:
        continue
    s = r.get("instrument")
    if r.get("interval") == "1d" and isinstance(r.get("sample_reading"), dict) and s and s not in seen:
        seen.add(s)
        rows.append(s)
rows.sort()


def closes(sym):
    p = live / "data/cache" / (sym.replace(".", "_") + "_daily.csv")
    if not p.exists():
        return None
    o = []
    with open(p, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            try:
                v = float(row["value"])
            except Exception:
                continue
            if v > 0:
                o.append((row["date"], v))
    return o


def first_candidate(fam):
    g = rs.GRIDS[fam]
    while isinstance(g, (list, tuple)):
        g = g[0]
    return g


def pos_of(fam, params):
    fn = rs.SINGLE[fam]

    def f(dev):
        pos, outp = 0, []
        for i in range(len(dev)):
            if i >= rs.WARMUP:
                pos = fn(StepView(dev, i), i, params, pos)
            outp.append(1 if pos and pos > 0 else (-1 if pos and pos < 0 else 0))
        return outp
    return f


def stat_fn(statistic, p):
    if statistic == "direction":
        return lambda rr: SC.direction_statistic(rr, p)

    def f(rr):
        o = SC.on_off(rr, p)
        if not o.sufficient:
            raise SC.ScreenRefused("a side has no sample")
        return o.difference
    return f


def bc(stat_of, r, seed, cap):
    obs = float(stat_of(r))
    rng = np.random.default_rng(seed)
    ex = 0
    for i in range(1, cap + 1):
        try:
            hit = float(stat_of(r[SC.resample_indices(rng, len(r), model=SC.NULL_BLOCK)])) >= obs
        except SC.ScreenRefused:
            hit = True
        ex += hit
        if ex >= H:
            return i, True
    return cap, False


res, refused, by_shape = [], Counter(), {}
t0 = time.perf_counter()
cells = 0
for ci, sym in enumerate(rows):
    if cells >= MAX_CELLS:
        break
    s = closes(sym)
    if not s or len(s) < 600:
        continue
    cells += 1
    for fam in fams:
        shape = FAMILY_SHAPE[fam]
        statistic = SC.SHAPE_STATISTIC[shape]
        try:
            fr = SC.dev_frame(s, pos_of(fam, first_candidate(fam)), warmup=rs.WARMUP)
            SC.persistence_guard(fr.returns, fr.positions)
            f = stat_fn(statistic, fr.positions)
            n, stopped = bc(f, fr.returns, SEED * 1009 + ci * 97 + fams.index(fam), DIAG_CAP)
        except Exception as e:   # noqa: BLE001 - a refusal is counted, never a look's p
            refused[f"{type(e).__name__}"] += 1
            continue
        res.append((n, stopped))
        b = by_shape.setdefault(shape, [0, 0, 0])
        b[0] += 1
        b[1] += n
        b[2] += (not stopped)

n_arr = np.array([a for a, _ in res], dtype=float)
unstopped = sum(1 for _, s_ in res if not s_)
# E2: resumable stream
r = np.random.default_rng(5).standard_normal(1500)
p = np.where(np.random.default_rng(6).random(1500) < 0.5, 1.0, -1.0)
f = stat_fn("direction", p)
obs = f(r)


def run(rng, k):
    return sum(1 for _ in range(k) if f(r[SC.resample_indices(rng, len(r), model=SC.NULL_BLOCK)]) >= obs)


g1 = np.random.default_rng(9)
straight = run(g1, 3000)
g2 = np.random.default_rng(9)
part = run(g2, 1000)
state = json.loads(json.dumps(g2.bit_generator.state))
g3 = np.random.default_rng()
g3.bit_generator.state = state
resumed = part + run(g3, 2000)
rec = {"as_of": "2026-12-04", "h": H, "diagnostic_cap": DIAG_CAP, "families": fams, "cells": cells,
       "E1": {"looks": len(res), "refused": dict(refused),
              "mean_draws": round(float(n_arr.mean()), 1) if len(res) else None,
              "median_draws": float(np.median(n_arr)) if len(res) else None,
              "unstopped_at_diagnostic_cap": unstopped,
              "unstopped_fraction": round(unstopped / len(res), 4) if res else None,
              "by_shape_looks_meandraws_unstopped": {k: [v[0], round(v[1] / v[0], 1), v[2]]
                                                     for k, v in sorted(by_shape.items())}},
       "E2": {"straight_3000": straight, "resumed_1000_plus_2000": resumed,
              "identical": straight == resumed, "state_json_bytes": len(json.dumps(state))},
       "seconds": round(time.perf_counter() - t0, 1)}
GR.write_record(json.dumps(rec, indent=1), out)
print(json.dumps(rec, indent=1))
