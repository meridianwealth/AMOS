"""F276 / CL-1076 -- the gate for R-CL1076 (v2: the 8b1508b2 gate with its R24 declaration keys added; no logic or figure changed)'s pre-registration
(research/R-CL1076-swing-heldout-lessons.md section 4, committed at 553ecab1
before this file).

WORLDS (W0-W4) and CRITERIA (C1-C5) are the pre-registration's, carried in R24
below. Every figure is the note's, chosen a priori there with its reason.

* K1 (buy/hold band): a minimum dwell of H bars after any position change, and
  for fractional positions a no-trade band DELTA. Paired one-sided Wilcoxon on
  d = net(K1) - net(twin) at ALPHA. W0 size, W1 power (turnover saving at
  equity cost), W2 harm (a fast signal the band destroys: must not reject).
* K2 (ranking): one-sided paired bootstrap of Spearman(DSR, held-out) -
  Spearman(raw, held-out) at ALPHA, DSR from the shipped
  `research/deflated_sharpe.deflate`. W3 size (equal trials), W4 power (trials
  1-200 with expected-max inflation).
* N: the smallest of N_GRID at which C4 and C5 hold on both fixed seeds.

Synthetic only: reads no store, writes only the record named by --out (a
scratch path), never the wall clock. Run after this file's own commit.

Usage:
    py -3.14 scripts/mc_r_cl1076_heldout.py --out OUT.json [--worlds 1000] [--seed S]
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from scipy.stats import wilcoxon  # noqa: E402

from adaptive_apex.research.deflated_sharpe import deflate, probabilistic_sharpe  # noqa: E402

R24 = {
    "red": ["W2 harm: a next-bar oracle signal the band destroys; K1's test must NOT reject (C2)",
            "W0 / W3 size: no planted effect; each test rejects at most SIZE_BOUND (C1, C3)"],
    "green": ["W1 power: a no-skill high-turnover rule at 14 bps; the band's turnover saving is detected (C4)",
              "W4 power: trials 1-200 with expected-max inflation; deflation's rank advantage is detected (C5)"],
    "same_path": "every world runs k1_world / k2_world into the same wilcoxon_p / k2_test and the same criteria(); only the planted dwell, skill, cost and trials differ",
    "seeds": {"fixed": [1076, 20261204], "fresh": "20261205, passed with --seed, reported and not judged"},
    "SUPERSEDES_DECLARATION_OF": "scripts/mc_r_cl1076_heldout.py at 8b1508b2: identical logic and figures; this file adds only the R24 declaration keys r24_conformance reads, found missing at the results landing",
    "PREREG": "553ecab1", "SEEDS": (1076, 20261204), "N_WORLDS": 1000, "B_SIM": 999,
    "B_REAL": 9999, "DF": 4, "VOL": 0.02, "BARS": 1100, "H": 5, "DELTA": 0.25,
    "L_W0": 3, "L_W1": 3, "L_W2": 2, "COST_RT_W1_BPS": 14.0, "Q_W2": 0.6,
    "N_DEV": 1500, "TRIALS_W3": 20, "TRIALS_W4": (1, 200), "ALPHA": 0.025,
    "SIZE_BOUND": 0.07, "POWER": 0.80, "N_GRID": (30, 45, 60, 90),
    "MATERIAL_K1_PTS": 1.0, "MATERIAL_K2_RHO": 0.10, "CONFIRM_FROM": "2026-12-05", "LAG": 2,
}


# ---------------------------------------------------------------- K1
def returns(rng, n_win, bars):
    x = rng.standard_t(R24["DF"], size=(n_win, bars))
    return x / math.sqrt(R24["DF"] / (R24["DF"] - 2)) * R24["VOL"]


def markov(rng, n_win, bars, dwell):
    flips = rng.random((n_win, bars)) < 1.0 / dwell
    start = (rng.random(n_win) < 0.5).astype(float)
    s = np.empty((n_win, bars))
    cur = start
    for t in range(bars):
        cur = np.where(flips[:, t], 1.0 - cur, cur)
        s[:, t] = cur
    return s


def band(p, h, delta):
    """Causal minimum dwell + no-trade band, vectorised over windows."""
    n_win, bars = p.shape
    out = np.empty_like(p)
    held = p[:, 0].copy()
    last = np.full(n_win, -h, dtype=int)
    for t in range(bars):
        move = ((t - last) >= h) & (np.abs(p[:, t] - held) >= delta)
        held = np.where(move, p[:, t], held)
        last = np.where(move, t, last)
        out[:, t] = held
    return out


def window_net(p, r, side):
    dp = np.abs(np.diff(np.concatenate([np.zeros((p.shape[0], 1)), p], axis=1), axis=1))
    return np.prod(1.0 + p * r - side * dp, axis=1) - 1.0


def k1_world(rng, kind, n_max):
    bars = R24["BARS"]
    r = returns(rng, n_max, bars)
    if kind == "W0":
        p, side = markov(rng, n_max, bars, R24["L_W0"]), 0.0
    elif kind == "W1":
        p, side = markov(rng, n_max, bars, R24["L_W1"]), R24["COST_RT_W1_BPS"] / 1e4 / 2.0
    else:  # W2: skill at the next bar only, the band destroys it
        w = 2.0 * (R24["Q_W2"] - 0.5)
        base = markov(rng, n_max, bars, R24["L_W2"])
        oracle = (r > 0).astype(float)
        p, side = np.where(rng.random((n_max, bars)) < w, oracle, base), 0.0
    k1 = band(p, R24["H"], R24["DELTA"])
    return window_net(k1, r, side) - window_net(p, r, side)


def wilcoxon_p(d):
    if np.all(d == 0):
        return 1.0
    try:
        return float(wilcoxon(d, alternative="greater", zero_method="wilcox").pvalue)
    except ValueError:
        return 1.0


# ---------------------------------------------------------------- K2
def spearman_rows(x, y):
    """Spearman per row of index-resampled pairs (x, y shape (B, n))."""
    rx = np.argsort(np.argsort(x, axis=1), axis=1).astype(float)
    ry = np.argsort(np.argsort(y, axis=1), axis=1).astype(float)
    rx -= rx.mean(axis=1, keepdims=True)
    ry -= ry.mean(axis=1, keepdims=True)
    den = np.sqrt((rx ** 2).sum(axis=1) * (ry ** 2).sum(axis=1))
    return np.where(den > 0, (rx * ry).sum(axis=1) / np.where(den > 0, den, 1.0), 0.0)


def k2_test(dsr, raw, held, rng, b):
    n = len(held)
    idx = rng.integers(0, n, size=(b, n))
    diff = spearman_rows(dsr[idx], held[idx]) - spearman_rows(raw[idx], held[idx])
    point = (spearman_rows(dsr[None], held[None]) - spearman_rows(raw[None], held[None]))[0]
    return float((1 + np.sum(diff <= 0)) / (1 + b)), float(point)


def k2_world(rng, kind, n_max):
    se = 1.0 / math.sqrt(R24["N_DEV"])
    mu = rng.normal(0.0, se, size=n_max)
    if kind == "W3":
        trials = np.full(n_max, R24["TRIALS_W3"])
    else:
        lo, hi = R24["TRIALS_W4"]
        trials = rng.integers(lo, hi + 1, size=n_max)
    raw = np.array([mu[i] + rng.normal(0.0, se, size=int(trials[i])).max() for i in range(n_max)])
    held = mu + rng.normal(0.0, 1.0 / math.sqrt(R24["BARS"]), size=n_max)
    dsr = np.array([dsr_score(float(raw[i]), R24["N_DEV"], 0.0, 3.0, int(trials[i]), se ** 2)
                    for i in range(n_max)])
    return dsr, raw, held


def dsr_score(sharpe, n, skew, kurt, trials, var):
    """The deflated Sharpe; with ONE trial the module refuses (no selection to
    deflate) and DSR reduces to the PSR against zero, which is what it scores."""
    if trials <= 1:
        return probabilistic_sharpe(sharpe=sharpe, threshold=0.0, observations=n,
                                    skewness=skew, kurtosis=kurt)
    return deflate(sharpe=sharpe, observations=n, skewness=skew, kurtosis=kurt, trials=trials,
                   trial_sr_variance=var, kurtosis_is_excess=False).deflated_sharpe


# ---------------------------------------------------------------- the gate
def run_seed(seed, n_worlds):
    rng = np.random.default_rng(seed)
    n_max = max(R24["N_GRID"])
    rej = {k: {n: 0 for n in R24["N_GRID"]} for k in ("W0", "W1", "W2", "W3", "W4")}
    med_d = {k: [] for k in ("W0", "W1", "W2")}
    for _ in range(n_worlds):
        for kind in ("W0", "W1", "W2"):
            d = k1_world(rng, kind, n_max)
            med_d[kind].append(float(np.median(d)))
            for n in R24["N_GRID"]:
                rej[kind][n] += wilcoxon_p(d[:n]) < R24["ALPHA"]
        for kind in ("W3", "W4"):
            dsr, raw, held = k2_world(rng, kind, n_max)
            for n in R24["N_GRID"]:
                p, _ = k2_test(dsr[:n], raw[:n], held[:n], rng, R24["B_SIM"])
                rej[kind][n] += p < R24["ALPHA"]
    rate = {k: {str(n): v / n_worlds for n, v in d.items()} for k, d in rej.items()}
    return {"seed": seed, "worlds": n_worlds, "rate": rate,
            "median_d": {k: float(np.median(v)) for k, v in med_d.items()}}


def criteria(res):
    r = res["rate"]
    out = {"C1": all(v <= R24["SIZE_BOUND"] for v in r["W0"].values()),
           "C2": all(v <= R24["SIZE_BOUND"] for v in r["W2"].values()),
           "C3": all(v <= R24["SIZE_BOUND"] for v in r["W3"].values())}
    out["power_ok_at"] = [n for n in R24["N_GRID"]
                          if r["W1"][str(n)] >= R24["POWER"] and r["W4"][str(n)] >= R24["POWER"]]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--worlds", type=int, default=R24["N_WORLDS"])
    ap.add_argument("--seed", type=int, action="append",
                    help="a fresh seed, reported and not judged; the fixed seeds always run")
    a = ap.parse_args(argv)
    fixed = [run_seed(s, a.worlds) for s in R24["SEEDS"]]
    fresh = [run_seed(s, a.worlds) for s in (a.seed or [])]
    crit = [criteria(f) for f in fixed]
    common = sorted(set(crit[0]["power_ok_at"]).intersection(*[c["power_ok_at"] for c in crit[1:]]))
    verdict = {
        "C1": all(c["C1"] for c in crit), "C2": all(c["C2"] for c in crit),
        "C3": all(c["C3"] for c in crit),
        "N": common[0] if common else None,
    }
    verdict["PASS"] = verdict["C1"] and verdict["C2"] and verdict["C3"] and verdict["N"] is not None
    rec = {"r24": R24, "fixed": fixed, "fresh": fresh, "criteria": crit, "verdict": verdict}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rec, indent=1, sort_keys=True, default=str), a.out)
    print(json.dumps(verdict, sort_keys=True))


if __name__ == "__main__":
    main()
