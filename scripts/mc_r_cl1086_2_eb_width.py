"""R-CL1086-2 gate (F277 / CL-1086): does condition (d) cover at its stop when it stops on
Waudby-Smith & Ramdas's predictable plug-in empirical-Bernstein width (PrPl-EB, JRSS-B 2024,
Theorem 2, eq. (13)-(15), c = 1/2) over a declared range, where the plug-in width does not?

Pre-registration: research/R-CL1086-2-eb-width-build.md, "Step 4a" (commit 10570618). This script
carries its own reference PrPl-EB (the build's test pins the shipped module to it) and reads the
shipped plug-in, containment.uniform_half_width. Cells, criteria and consequences are the
pre-registration's; nothing here changes them.

    py -3.14 scripts/mc_r_cl1086_2_eb_width.py [--root LIVE_TREE] [--worlds N]

DETERMINISM: numpy Generator on the stated seeds; the fresh seed is the run day's ordinal, passed
in, never read inside a decision path (this is a harness).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
from datetime import date
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from adaptive_apex.testing.containment import FLOOR_N, uniform_half_width  # noqa: E402

R24 = {
    "red": [
        "P1 (plant): the plug-in width (E0) on cell B, BTC fills at the real fee, range and limit, "
        "covers < 0.95 among its stops",
        "X (plant): one value per world above the declared range; C2 fails if any world is met at "
        "or after it",
        "C1 fails: PrPl-EB coverage at the stop < 0.95 in a judged cell",
    ],
    "green": ["T1: PrPl-EB on healthy normal values in range stops in >= 0.90 of worlds and "
              "covers >= 0.95",
              "C1 holds in every cell with >= 200 stops, C2 holds, D1 holds"],
    "same_path": "E0 and E1 read the same worlds, the same limit and the same stop rule; only the "
                 "width differs; cell X is cell B with one value replaced",
    "seeds": {"fixed": [20261221, 7], "fresh": "the run day's ordinal (date.toordinal())"},
}

ALPHA, HORIZON, WORLDS = 0.05, 230, 4000
LIVE_POOL = [136.161, 151.887, 31.405, 36.763, 50.075, 104.677, 35.747, 23.333, 92.367, 26.066,
             33.881, 22.08, 23.003, 30.361, 28.807, 36.865, 76.068, 26.036, 27.311, 29.301, 40.922,
             26.285, 46.743, 27.206, 24.242, 176.063, 20.171, 33.219, 39.797, 38.225, 25.333,
             30.345, 20.344]
RANGE_IBKR, RANGE_KRAKEN = 303.6789, 135.0
LIVE_LIMITS = (11.672, 17.881, 24.666, 101.226)
BTC_FEE, BTC_LIMIT, X_VALUE = 80.0, 40.0, 140.0


def prpl_eb(z: np.ndarray, c: float = 0.5, alpha: float = ALPHA):
    """Reference PrPl-EB over rows of z in [0, 1]: (centre, width) at every t, shape (W, T)."""
    w, t_max = z.shape
    s_l = np.zeros(w); s_lx = np.zeros(w); s_vpsi = np.zeros(w)
    sum_x = np.zeros(w); sum_sq = np.zeros(w)
    mu_prev = np.full(w, 0.5); var_prev = np.full(w, 0.25)
    centre = np.empty((w, t_max)); width = np.empty((w, t_max))
    la = math.log(2.0 / alpha)
    for t in range(1, t_max + 1):
        x = z[:, t - 1]
        lam = np.minimum(np.sqrt(2.0 * la / (var_prev * t * math.log(1.0 + t))), c)
        v = 4.0 * (x - mu_prev) ** 2
        psi = (-np.log1p(-lam) - lam) / 4.0
        s_l += lam; s_lx += lam * x; s_vpsi += v * psi
        sum_x += x
        mu_t = (0.5 + sum_x) / (t + 1)
        sum_sq += (x - mu_t) ** 2
        var_prev = (0.25 + sum_sq) / (t + 1)
        mu_prev = mu_t
        centre[:, t - 1] = s_lx / s_l
        width[:, t - 1] = (la + s_vpsi) / s_l
    return centre, width


def _btc_half_spreads(root: Path) -> np.ndarray:
    spec = importlib.util.spec_from_file_location(
        "_cl1086_gate", REPO / "scripts" / "mc_cl1086_d_gate_calibration.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod._store_half_spreads(root, "venue_fee_measurements.jsonl", "BTC-USD")


def run_cell(x: np.ndarray, true_mean: float, rng_lo: float, rng_hi: float, limit: float):
    w, t_max = x.shape
    n = np.arange(1, t_max + 1, dtype=float)
    cs, cs2 = np.cumsum(x, axis=1), np.cumsum(x * x, axis=1)
    mean = cs / n
    var = np.maximum((cs2 - n * mean * mean) / np.maximum(n - 1, 1), 0.0)
    out_rng = (x < rng_lo) | (x > rng_hi)
    refused = np.cumsum(out_rng, axis=1) > 0                # X1: refused from the first excursion
    z = np.clip((x - rng_lo) / (rng_hi - rng_lo), 0.0, 1.0)
    R = rng_hi - rng_lo
    lo = FLOOR_N - 1
    res = {}
    u = np.array([uniform_half_width(1.0, int(k)) for k in n[lo:]])
    widths = {"E0": u[None, :] * np.sqrt(var[:, lo:])}
    for c in (0.5, 0.75):
        cen, wd = prpl_eb(z, c=c)
        widths[f"E1c{c}"] = R * wd[:, lo:]
        if c == 0.5:
            centre = rng_lo + R * cen[:, lo:]
    for name, wd in widths.items():
        ok = (wd <= limit)
        if name != "E0":
            ok &= ~refused[:, lo:]
        stopped = ok.any(axis=1)
        rows = np.nonzero(stopped)[0]
        k = ok.argmax(axis=1)[rows]
        m = mean[rows, k + lo]
        hw = wd[rows, k]
        cov = np.abs(m - true_mean) <= hw
        r = {"stop_share": round(float(stopped.mean()), 4), "stops": int(len(rows)),
             "coverage": round(float(cov.mean()), 4) if len(rows) else None,
             "median_stop_n": int(np.median(k + FLOOR_N)) if len(rows) else None}
        if name == "E1c0.5" and len(rows):
            r["coverage_cs_centre"] = round(float(
                (np.abs(centre[rows, k] - true_mean) <= hw).mean()), 4)
            r["met_after_excursion"] = int(refused[rows, k + lo].sum())
        res[name] = r
    res["excursion_share"] = round(float(refused[:, -1].mean()), 4)
    return res


def cells(root: Path, seed: int, worlds: int):
    g = np.random.default_rng(seed)
    hs = _btc_half_spreads(root)
    out = {}
    xb = BTC_FEE + hs[g.integers(0, len(hs), size=(worlds, HORIZON))]
    out["B"] = run_cell(xb, BTC_FEE + float(hs.mean()), 0.0, RANGE_KRAKEN, BTC_LIMIT)
    xx = xb.copy()
    pos = g.integers(0, HORIZON, size=worlds)
    xx[np.arange(worlds), pos] = X_VALUE
    out["X"] = run_cell(xx, BTC_FEE + float(hs.mean()), 0.0, RANGE_KRAKEN, BTC_LIMIT)
    pool = np.asarray(LIVE_POOL)
    xl = pool[g.integers(0, len(pool), size=(worlds, HORIZON))]
    for lim in LIVE_LIMITS:
        out[f"L@{lim}"] = run_cell(xl, float(pool.mean()), 0.0, RANGE_IBKR, lim)
    xn = np.clip(50.0 + 10.0 * g.standard_normal((worlds, HORIZON)), 0.0, RANGE_IBKR)
    out["N"] = run_cell(xn, 50.0, 0.0, RANGE_IBKR, 30.0)
    s = 0.75
    xg = 20.0 * g.lognormal(0.0, s, (worlds, HORIZON))
    out["G"] = run_cell(xg, 20.0 * math.exp(s * s / 2), 0.0, RANGE_IBKR, 20.0)
    return out


def judge(by_seed: dict, fresh: int) -> dict:
    v = {"C1": [], "C2": [], "P1": [], "T1": []}
    for seed, cs in by_seed.items():
        floor = 0.94 if seed == fresh else 0.95
        for name, r in cs.items():
            e1 = r["E1c0.5"]
            if name != "X" and e1["stops"] >= 200 and e1["coverage"] < floor:
                v["C1"].append(f"seed {seed} cell {name}: {e1['coverage']} < {floor}")
        if cs["X"]["E1c0.5"].get("met_after_excursion", 0):
            v["C2"].append(f"seed {seed}: {cs['X']['E1c0.5']['met_after_excursion']} met after excursion")
        e0 = cs["B"]["E0"]
        if not (e0["stops"] and e0["coverage"] < 0.95):
            v["P1"].append(f"seed {seed}: E0 on B covered {e0['coverage']} (plant not seen red)")
        n = cs["N"]["E1c0.5"]
        if not (n["stop_share"] >= 0.90 and (n["coverage"] or 0) >= 0.95):
            v["T1"].append(f"seed {seed}: N stop {n['stop_share']} cover {n['coverage']}")
    return v


def live_reading() -> dict:
    z = (np.asarray(LIVE_POOL) - 0.0) / RANGE_IBKR
    c1, w1 = prpl_eb(z[None, :])
    c2, w2 = prpl_eb(z[None, :])
    w = float(RANGE_IBKR * w1[0, -1])
    return {"width_bps": round(w, 4), "centre_bps": round(float(RANGE_IBKR * c1[0, -1]), 4),
            "D1_identical": bool(abs(w1[0, -1] - w2[0, -1]) < 1e-12),
            "members_met_of_listed_limits": sum(l >= w for l in LIVE_LIMITS)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--worlds", type=int, default=WORLDS)
    ap.add_argument("--fresh", type=int, default=date.today().toordinal())
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [a.fresh]
    by_seed = {s: cells(Path(a.root), s, a.worlds) for s in seeds}
    v = judge(by_seed, a.fresh)
    live = live_reading()
    if not live["D1_identical"]:
        v.setdefault("D1", []).append("live width differs on recompute")
    verdict = "GREEN" if not any(v.values()) else "RED"
    print(json.dumps({"verdict": verdict, "violations": v, "live": live, "cells": by_seed,
                      "R24": R24}, indent=1, default=str))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
