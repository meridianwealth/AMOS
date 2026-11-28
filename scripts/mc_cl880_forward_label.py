"""MC gate for CL-880 (F230): which reading of a rejected cell's forward record may feed H45's live half?

PRE-REGISTERED in artifacts/cl880_forward_label/preregistration.md (commit 5120f964), before this file
existed. The arms, worlds, truth, seeds and criterion below are that file's; nothing here may differ from
it, and a threshold is never revisited after a run.

ARMS, over one simulated forward record per world:
  P   per-cell label: truth_positive = forward lower 95% bound (iid, per bar) above zero, fed to the
      SHIPPED gate_measurement.measure_gate; the claim is its false_negative_rate when not None (plant)
  P0  as P on the point Sharpe (reported only)
  D   per date, cell-weighted mean of REFUSED minus PASSED, a date entering only with >= 20 cells a side;
      mean over dates with a t; UNMEASURED below 20 dates; a claim at |t| > 1.96 (candidate)
  Du  D with no per-side floor, an unweighted mean of per-date side means (thin-side plant)
  M   matured only (>= 252 forward bars), per-cell label as P, UNMEASURED below 20 a side (reported only)

WORLDS: 60 instruments, 3,300 cells, judgement dates uniform over the last 100 bars, so depth is uniform on
about 0-100; a common factor (sd 0.010) plus idiosyncratic noise (sd 0.015), t(4) scaled; a 0/1 position
flipping with probability 0.05 a bar; 7 bps a side per change; an EDGE cell earns a constant extra return
sized to a forward net Sharpe of 1.0 a year. Prevalence 0, 0.01, 0.05; the door refuses an EDGE cell with
probability f in {0, 0.5, 0.9} and a NULL cell with probability 0.97. Depth TODAY, and (reported only)
+252 and +504 bars. Scenario T: the door passes exactly 5 NULL cells, one of which takes a single -40% bar.

CRITERION (fixed): GREEN iff, on EVERY seed at depth TODAY,
  C1 RED   P returns a measured FN rate on > 50% of null worlds
  C2       D claims "refuses better" (t > 1.96) on <= 8% of null worlds, pooled over f
  C3 RED   in T with pi = 0, Du has |t| > 1.96 or a point difference > 50 bps a bar on > 10% of worlds
  C4       in T, D reads UNMEASURED on >= 95% of worlds
  C5       reported only: D's "refuses better" rate at pi 0.05, f 0.9, every depth; M's UNMEASURED share

DETERMINISM: seeds 7, 11, 880 and the ordinal of --run-on; numpy Generator per (seed, cell); no clock read.

    py -3.14 scripts/mc_cl880_forward_label.py --run-on 2026-11-20 [--worlds 200]
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import pathlib
import sys

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.health import gate_measurement as GM  # noqa: E402

R24 = {
    "red": ["arm P, a per-cell forward lower-95% label fed to the shipped measure_gate, in the null world: "
            "a false-rejection rate manufactured where no false negative exists",
            "arm Du, the unweighted per-date mean with no per-side floor, on a 5-cell passed side carrying "
            "one -40% bar (scenario T)"],
    "green": ["arm D, the cell-weighted per-date difference with H45's floor of 20 per side and 20 dates: "
              "at most 8% false claims in the null world, and UNMEASURED on the thin side"],
    "same_path": ("every arm reads the same simulated forward record of the same cells and the same door; "
                  "P and M call the shipped gate_measurement.measure_gate, D and Du differ only by the "
                  "per-side floor and the weighting"),
    "seeds": {"fixed": [7, 11, 880], "fresh": "the ordinal of --run-on"},
}
OUT = REPO / "artifacts" / "mc_cl880_forward_label"

FLOOR = GM.MEASUREMENT_FLOOR          # 20, H45's ruled floor
Z = 1.96                              # the 95% level of section 43 G6-2
K, N_CELLS, WINDOW = 60, 3300, 100
SD_M, SD_E, P_FLIP, COST_SIDE = 0.010, 0.015, 0.05, 0.0007
R_NULL = 0.97
PIS, FS = (0.0, 0.01, 0.05), (0.0, 0.5, 0.9)
EXTRA = {"TODAY": 0, "+252": 252, "+504": 504}
MATURE = 252
SD_CELL = math.sqrt(0.5 * (SD_M ** 2 + SD_E ** 2))
MU_EDGE = SD_CELL / math.sqrt(252.0)  # forward Sharpe 1.0 a year


def _t4(rng, shape):
    return rng.standard_t(4, size=shape) / math.sqrt(2.0)


def world(rng, *, pi, f, extra, thin=False):
    """(returns [cells, bars] with NaN before each cell's start, edge, refused)."""
    T = WINDOW + extra
    inst = SD_M * _t4(rng, (1, T)) + SD_E * _t4(rng, (K, T))
    which = rng.integers(0, K, N_CELLS)
    start = rng.integers(0, WINDOW, N_CELLS)
    flips = rng.random((N_CELLS, T)) < P_FLIP
    pos = (rng.integers(0, 2, (N_CELLS, 1)) + np.cumsum(flips, axis=1)) % 2
    change = np.abs(np.diff(np.concatenate([pos[:, :1], pos], axis=1), axis=1))
    edge = rng.random(N_CELLS) < pi
    ret = pos * inst[which] - COST_SIDE * change + np.where(edge, MU_EDGE, 0.0)[:, None]
    if thin:
        refused = np.ones(N_CELLS, dtype=bool)
        nulls = np.flatnonzero(~edge)
        passed = rng.choice(nulls, 5, replace=False)
        refused[passed] = False
        g = passed[0]
        ret[g, rng.integers(start[g], T)] = -0.40
    else:
        refused = rng.random(N_CELLS) < np.where(edge, f, R_NULL)
    cols = np.arange(T)[None, :]
    ret = np.where(cols >= start[:, None], ret, np.nan)
    return ret, edge, refused


def per_cell_label(ret, *, point=False, min_bars=2):
    n = np.sum(~np.isnan(ret), axis=1)
    ok = n >= max(2, min_bars)
    mean = np.nanmean(np.where(ok[:, None], ret, np.nan), axis=1)
    sd = np.nanstd(np.where(ok[:, None], ret, np.nan), axis=1, ddof=1)
    sh = np.where(sd > 0, mean / np.where(sd > 0, sd, 1.0), np.nan)
    lab = sh > 0 if point else (sh - Z / np.sqrt(np.maximum(n, 1))) > 0
    return ok & ~np.isnan(sh), lab


def arm_label(ret, refused, *, point=False, min_bars=2):
    ok, lab = per_cell_label(ret, point=point, min_bars=min_bars)
    obs = [GM.GateObservation(gate="door", truth_positive=bool(lab[i]), gate_passed=not bool(refused[i]),
                              regime="sim", source="counterfactual:sim")
           for i in np.flatnonzero(ok)]
    return GM.measure_gate("door", obs).false_negative_rate


def arm_pooled(ret, refused, *, floor):
    """(state, mean difference per bar, t). floor=None is Du (no floor, unweighted per-date side means)."""
    have = ~np.isnan(ret)
    r0 = np.where(have, ret, 0.0)
    nR = have[refused].sum(axis=0)
    nP = have[~refused].sum(axis=0)
    sR = r0[refused].sum(axis=0)
    sP = r0[~refused].sum(axis=0)
    if floor is None:
        use = (nR >= 1) & (nP >= 1)
    else:
        use = (nR >= floor) & (nP >= floor)
    if use.sum() < (FLOOR if floor is not None else 3):
        return "UNMEASURED", None, None
    d = sR[use] / nR[use] - sP[use] / nP[use]
    m, sd = float(d.mean()), float(d.std(ddof=1))
    return "MEASURED", m, (m / (sd / math.sqrt(len(d))) if sd > 0 else None)


def run_seed(seed, worlds):
    out = {"seed": seed, "cells": {}}
    for depth, extra in EXTRA.items():
        for pi in PIS:
            for f in FS:
                if depth != "TODAY" and not (pi == 0.05 and f == 0.9) and pi != 0.0:
                    continue
                key = f"{depth}|pi={pi}|f={f}"
                c = {"P_measured": 0, "P_rates": [], "P0_measured": 0, "D_unmeasured": 0, "D_better": 0,
                     "D_worse": 0, "M_unmeasured": 0, "worlds": worlds}
                for w in range(worlds):
                    rng = np.random.default_rng([seed, int(pi * 1000), int(f * 10), extra, w])
                    ret, edge, refused = world(rng, pi=pi, f=f, extra=extra)
                    p = arm_label(ret, refused)
                    if p is not None:
                        c["P_measured"] += 1
                        c["P_rates"].append(p)
                    c["P0_measured"] += arm_label(ret, refused, point=True) is not None
                    st, m, t = arm_pooled(ret, refused, floor=FLOOR)
                    if st == "UNMEASURED":
                        c["D_unmeasured"] += 1
                    elif t is not None and t > Z:
                        c["D_better"] += 1
                    elif t is not None and t < -Z:
                        c["D_worse"] += 1
                    c["M_unmeasured"] += arm_label(ret, refused, min_bars=MATURE) is None
                rates = c.pop("P_rates")
                c["P_rate_median"] = float(np.median(rates)) if rates else None
                out["cells"][key] = c
    t = {"worlds": worlds, "Du_flag": 0, "D_unmeasured": 0}
    for w in range(worlds):
        rng = np.random.default_rng([seed, 999, w])
        ret, edge, refused = world(rng, pi=0.0, f=0.0, extra=0, thin=True)
        st, m, tt = arm_pooled(ret, refused, floor=None)
        if st == "MEASURED" and ((tt is not None and abs(tt) > Z) or abs(m) > 0.0050):
            t["Du_flag"] += 1
        t["D_unmeasured"] += arm_pooled(ret, refused, floor=FLOOR)[0] == "UNMEASURED"
    out["T"] = t
    return out


def verdict(per_seed):
    v = {"C1_P_red": [], "C2_D_null": [], "C3_Du_red": [], "C4_D_thin": []}
    for s in per_seed:
        nulls = [s["cells"][f"TODAY|pi=0.0|f={f}"] for f in FS]
        nw = sum(c["worlds"] for c in nulls)
        v["C1_P_red"].append(sum(c["P_measured"] for c in nulls) / nw > 0.50)
        v["C2_D_null"].append(sum(c["D_better"] for c in nulls) / nw <= 0.08)
        v["C3_Du_red"].append(s["T"]["Du_flag"] / s["T"]["worlds"] > 0.10)
        v["C4_D_thin"].append(s["T"]["D_unmeasured"] / s["T"]["worlds"] >= 0.95)
    ok = {k: all(x) for k, x in v.items()}
    return ("GREEN" if all(ok.values()) else "NOT GREEN"), ok


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--worlds", type=int, default=200)
    a = ap.parse_args(argv)
    seeds = [*R24["seeds"]["fixed"], _dt.date.fromisoformat(a.run_on).toordinal()]
    per_seed = [run_seed(s, a.worlds) for s in seeds]
    state, ok = verdict(per_seed)
    res = {"gate": "mc_cl880_forward_label", "R24": R24, "run_on": a.run_on, "seeds": seeds,
           "preregistration": "artifacts/cl880_forward_label/preregistration.md (5120f964)",
           "verdict": state, "criteria": ok, "per_seed": per_seed}
    print(f"mc_cl880_forward_label {state}: " + ", ".join(f"{k}={v}" for k, v in ok.items()))
    for s in per_seed:
        n = s["cells"]
        print(f" seed {s['seed']}: null P measured {[n[f'TODAY|pi=0.0|f={f}']['P_measured'] for f in FS]}"
              f" median FN {[n[f'TODAY|pi=0.0|f={f}']['P_rate_median'] for f in FS]};"
              f" D better {[n[f'TODAY|pi=0.0|f={f}']['D_better'] for f in FS]};"
              f" T Du {s['T']['Du_flag']} D-unmeasured {s['T']['D_unmeasured']};"
              f" C5 D better {[n[f'{d}|pi=0.05|f=0.9']['D_better'] for d in EXTRA]}"
              f" M unmeasured {[n[f'{d}|pi=0.05|f=0.9']['M_unmeasured'] for d in EXTRA]}")
    path = gate_report.write_record(json.dumps(res, indent=1, sort_keys=True) + "\n",
                                    OUT / f"run_{a.run_on}.json")
    print(f"record: {path}")
    return 0 if state == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
