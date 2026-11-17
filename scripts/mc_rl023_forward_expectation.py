"""MC gate for R-L02-3: what should T1's forward judge EXPECT of a creation pass, and what must a pass clear?

THE QUESTION (Hussain, ledger 4635c462): *"I would stick to a mean figure based on all backtests but i can be
wrong. do an extensive research and then propose a strategy"*. Research: research/R-L023-forward-expectation.md.

THE WORLDS. Each world holds CELLS. A cell's true forward edge under the live engine is s (annual Sharpe): 0 with
probability 1-PI, else N(MU_REAL, SD_REAL). A share of cells are REVERSION cells whose backtest convention also
earns a bounce b ~ U(0, B_MAX) that the live engine (taker, one bar later) does not. That is the measured
PSO / CHFSGD gap (R-L02 section 2). Each cell tries K variants. A variant's true backtest Sharpe is s + b + eta_j,
with eta_j ~ N(0, ETA_SD). Its engine Sharpe is s + eta_j. Sharpe ESTIMATES are drawn from their sampling
distributions (variance 252/n annualised). The variants' estimation noise shares a common part (correlation RHO),
because variants of one rule trade the same bars.

THE FIGURES A PASS CARRIES, built the way the estate builds them:
  dev       the selected variant's development Sharpe (n_dev bars; the variant chosen as argmax of dev)
  holdout   the same variant on the held-out window (n_ho bars), the judge's one look
  replay    the live engine over the SAME held-out bars: the holdout's noise u, minus the bounce b, plus a small
            independent delay noise
  wf        the walk-forward fold mean: folds INSIDE dev with parameters chosen on all of dev, so its mean is
            the dev figure (recorded as such)
  full      the full-history replay: dev and holdout pooled, (n_dev*dev + n_ho*holdout)/(n_dev+n_ho)
THE JUDGE (the estate's stylised rule, addendum 620's break-test): dev Sharpe > 1.0 and held-out t > 1.65.

THE TARGET: the pass's TRUE forward engine Sharpe, s + eta_j*. The DECAY world halves the real part going forward.
Realised forward Sharpes over T = 250 and T = 50 bars are also scored, to show what a T1 record of that length
can and cannot tell apart.

THE CANDIDATES (each a function of figures the estate has, or would have once R-L02-1 is wired):
  H_MEAN      Hussain's: the equal-weight mean of dev, holdout, replay, wf, full
  OOS_MEAN    H restricted to the out-of-sample figures: mean of holdout and replay
  REPLAY      the replay alone (the R-L02 proposal)
  HOLDOUT     the judge's holdout alone
  MIN         the minimum of the five
  IVW         Bates-Granger variance-only weights (1/sampling variance), correlation and selection ignored
  DEFLATED    dev minus the expected maximum of K trials' noise (Bailey and Lopez de Prado style)
  HAIRCUT50   half the holdout (the practitioners' rule)
  EB_REPLAY   the replay shrunk to the posterior mean under a normal prior fitted to EVERY judged cell's replay,
              passes and failures alike: Z = tau2 / (tau2 + v). Efron (2011): the posterior mean corrects
              selection bias when the prior is fitted before selection
  EB_H        H_MEAN shrunk the same way, its prior and noise fitted on every cell's H_MEAN

THE REFINED CANDIDATE (a SECOND, counted trial, pre-registered after run 1 and before run 2, on FRESH seeds
101, 103 and the fresh ordinal + 1; run with --refined):
  EB_HC       Hussain's mean of ALL the tests, each first converted to the live engine's convention by the gap
              the replay MEASURES on the same bars (gap = holdout - replay; the dev, wf and full figures minus the
              gap), then shrunk like EB_H. It keeps his all-tests average and removes its two faults found in run 1
              (selection bias; the backtest convention's bounce).
  Its criterion: EB_HC WINS the refinement iff on every fresh seed in MAIN its RMSE is at most EB_REPLAY's AND its
  Spearman is at least H_MEAN's less 0.02. Otherwise EB_REPLAY stands.

CRITERION, fixed before running (pre-registration):
  PRIMARY  RMSE of the candidate against the pass's TRUE forward engine Sharpe, over the passes, in the MAIN
           world, on every seed. The lowest is the winner. A candidate within 5% of the winner on every seed
           ties, and a tie goes to the simpler one.
  H_MEAN is named WIN or LOSE by its PRIMARY rank against the winner, whatever the result.
  SECONDARY (reported, not ranked): bias; Spearman against the truth; RMSE in the stress worlds (PI 0.05,
           no bounce, the decay world); the admit-if-estimate>0 gate's precision and recall on true > 0.

DETERMINISM: seeds fixed and stated; the fresh seed is the ordinal of --run-on.

    py -3.14 scripts/mc_rl023_forward_expectation.py --run-on 2026-11-16 [--cells 20000]
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
from pathlib import Path

import numpy as np
from scipy import stats

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": ["H_MEAN is scored like every other candidate; the gate names it WIN or LOSE, and nothing is planted for it"],
    "green": ["every candidate scored on the SAME passes of the SAME worlds against the same true forward engine Sharpe"],
    "same_path": "one world generator, one judge, one target; candidates differ only in the function of the figures",
    "seeds": {"fixed": [7, 11], "fresh": "the ordinal of --run-on"},
}
OUT = REPO / "artifacts" / "mc_rl023_forward_expectation"
N_DEV, N_HO, K, RHO = 750, 250, 10, 0.6
DEV_BAR, HO_T = 1.0, 1.65
WORLDS = {
    "MAIN":     dict(PI=0.15, MU_REAL=0.6, SD_REAL=0.3, REV_SHARE=0.5, B_MAX=0.6, ETA_SD=0.2, DECAY=1.0),
    "SPARSE":   dict(PI=0.05, MU_REAL=0.6, SD_REAL=0.3, REV_SHARE=0.5, B_MAX=0.6, ETA_SD=0.2, DECAY=1.0),
    "NOBOUNCE": dict(PI=0.15, MU_REAL=0.6, SD_REAL=0.3, REV_SHARE=0.0, B_MAX=0.0, ETA_SD=0.2, DECAY=1.0),
    "DECAY":    dict(PI=0.15, MU_REAL=0.6, SD_REAL=0.3, REV_SHARE=0.5, B_MAX=0.6, ETA_SD=0.2, DECAY=0.5),
}
CANDIDATES = ("H_MEAN", "OOS_MEAN", "REPLAY", "HOLDOUT", "MIN", "IVW", "DEFLATED", "HAIRCUT50", "EB_REPLAY", "EB_H")
REFINED = CANDIDATES + ("EB_HC",)
SIMPLICITY = {c: i for i, c in enumerate(("HOLDOUT", "REPLAY", "HAIRCUT50", "MIN", "H_MEAN", "OOS_MEAN", "IVW",
                                          "DEFLATED", "EB_REPLAY", "EB_H"))}


def _eb(all_x: np.ndarray, v: float, x: np.ndarray) -> np.ndarray:
    """Normal-normal posterior mean, prior fitted by moments on ALL cells (before selection)."""
    m = float(all_x.mean())
    tau2 = max(float(all_x.var()) - v, 1e-9)
    return m + tau2 / (tau2 + v) * (x - m)


def world(rng, cells: int, P: dict):
    real = rng.random(cells) < P["PI"]
    s = np.where(real, rng.normal(P["MU_REAL"], P["SD_REAL"], cells), 0.0)
    rev = rng.random(cells) < P["REV_SHARE"]
    b = np.where(rev, rng.uniform(0, P["B_MAX"], cells) if P["B_MAX"] > 0 else 0.0, 0.0)
    eta = rng.normal(0, P["ETA_SD"], (cells, K))
    sd_dev, sd_ho = np.sqrt(252 / N_DEV), np.sqrt(252 / N_HO)
    common = rng.normal(0, sd_dev, (cells, 1))
    noise_dev = np.sqrt(RHO) * common + np.sqrt(1 - RHO) * rng.normal(0, sd_dev, (cells, K))
    dev_all = (s + b)[:, None] + eta + noise_dev
    j = dev_all.argmax(axis=1)
    idx = np.arange(cells)
    eta_j = eta[idx, j]
    dev = dev_all[idx, j]
    u = rng.normal(0, sd_ho, cells)
    holdout = s + b + eta_j + u
    replay = s + eta_j + u + rng.normal(0, 0.1, cells)
    wf = dev.copy()
    full = (N_DEV * dev + N_HO * holdout) / (N_DEV + N_HO)
    true_fwd = np.where(real, P["DECAY"] * s, s) + eta_j
    passed = (dev > DEV_BAR) & (holdout * np.sqrt(N_HO / 252) > HO_T)
    figs = dict(dev=dev, holdout=holdout, replay=replay, wf=wf, full=full)
    return figs, true_fwd, passed


def candidates(figs: dict) -> dict:
    stack = np.vstack([figs[k] for k in ("dev", "holdout", "replay", "wf", "full")])
    var = np.array([252 / N_DEV, 252 / N_HO, 252 / N_HO, 252 / N_DEV, 252 / (N_DEV + N_HO)])
    w = (1 / var) / (1 / var).sum()
    emax = stats.norm.ppf(1 - 1 / K) * (1 - np.euler_gamma) + np.euler_gamma * stats.norm.ppf(1 - 1 / (K * np.e))
    h = stack.mean(axis=0)
    out = {
        "H_MEAN": h,
        "OOS_MEAN": (figs["holdout"] + figs["replay"]) / 2,
        "REPLAY": figs["replay"],
        "HOLDOUT": figs["holdout"],
        "MIN": stack.min(axis=0),
        "IVW": (w[:, None] * stack).sum(axis=0),
        "DEFLATED": figs["dev"] - np.sqrt((1 - RHO) * 252 / N_DEV) * emax,
        "HAIRCUT50": 0.5 * figs["holdout"],
        "EB_REPLAY": _eb(figs["replay"], 252 / N_HO + 0.01, figs["replay"]),
    }
    # H's own sampling noise is not its parts' average variance; fit it by moments as for the replay,
    # using the variance of H over cells WITHOUT edge is not observable, so take the parts' noise covariance:
    # dev, wf and full share dev noise; holdout, replay and full share u.
    v_dev, v_ho = 252 / N_DEV, 252 / N_HO
    c_dev = (1 + 1 + N_DEV / (N_DEV + N_HO)) / 5      # dev noise weight inside H
    c_ho = (1 + 1 + N_HO / (N_DEV + N_HO)) / 5        # holdout noise weight inside H
    out["EB_H"] = _eb(h, c_dev ** 2 * v_dev + c_ho ** 2 * v_ho, h)
    gap = figs["holdout"] - figs["replay"]
    hc = np.vstack([figs["dev"] - gap, figs["holdout"] - gap, figs["replay"], figs["wf"] - gap,
                    figs["full"] - gap]).mean(axis=0)
    out["EB_HC"] = _eb(hc, c_dev ** 2 * v_dev + c_ho ** 2 * v_ho + 0.01, hc)
    return out


def score(est: np.ndarray, truth: np.ndarray) -> dict:
    err = est - truth
    pos_est, pos_true = est > 0, truth > 0
    prec = float((pos_est & pos_true).sum() / max(pos_est.sum(), 1))
    rec = float((pos_est & pos_true).sum() / max(pos_true.sum(), 1))
    return {"rmse": float(np.sqrt((err ** 2).mean())), "bias": float(err.mean()),
            "spearman": float(stats.spearmanr(est, truth).statistic) if len(est) > 2 else None,
            "gate_precision": prec, "gate_recall": rec}


def run_seed(seed: int, cells: int, cands=CANDIDATES) -> dict:
    out = {}
    for wname, P in WORLDS.items():
        # F74 / CL-752: the seed every run used; a dead `if False` arm that called the
        # salted builtin hash() was deleted (the census refused it, rightly)
        rng = np.random.default_rng(seed * 1000 + list(WORLDS).index(wname))
        figs, truth, passed = world(rng, cells, P)
        cand = candidates(figs)
        n = int(passed.sum())
        res = {"passes": n, "pass_rate": n / cells, "true_mean_of_passes": float(truth[passed].mean())}
        for c in cands:
            res[c] = score(cand[c][passed], truth[passed])
        # realised forward over T bars: how well can a T1 record of that length rank them?
        for T in (250, 50):
            realised = truth[passed] + rng.normal(0, np.sqrt(252 / T), n)
            res[f"realised_T{T}"] = {c: float(stats.spearmanr(cand[c][passed], realised).statistic) for c in cands}
        out[wname] = res
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--cells", type=int, default=20000)
    ap.add_argument("--refined", action="store_true")
    a = ap.parse_args(argv)
    fresh = _dt.date.fromisoformat(a.run_on).toordinal()
    if a.refined:
        return refined_run(a, [101, 103, fresh + 1])
    seeds = [*R24["seeds"]["fixed"], fresh]
    per = {str(sd): run_seed(sd, a.cells) for sd in seeds}
    winners, h_rank = [], []
    for sd in per:
        m = per[sd]["MAIN"]
        ranked = sorted(CANDIDATES, key=lambda c: m[c]["rmse"])
        best = m[ranked[0]]["rmse"]
        tied = [c for c in ranked if m[c]["rmse"] <= 1.05 * best]
        winners.append(min(tied, key=lambda c: SIMPLICITY[c]))
        h_rank.append(ranked.index("H_MEAN") + 1)
    winner = winners[0] if len(set(winners)) == 1 else "UNSTABLE: " + ",".join(winners)
    verdict = {"winner": winner, "H_MEAN": "WIN" if all(w == "H_MEAN" for w in winners) else "LOSE",
               "H_MEAN_rank_by_seed": h_rank}
    res = {"R24": R24, "run_on": a.run_on, "seeds": seeds, "cells": a.cells, "worlds": WORLDS,
           "verdict": verdict, "per_seed": per}
    from adaptive_apex.governance import gate_report
    OUT.mkdir(parents=True, exist_ok=True)
    path = gate_report.write_record(json.dumps(res, indent=1, sort_keys=True) + "\n",
                                    str(OUT / f"mc_rl023_{a.run_on}.json"))
    print(json.dumps(verdict))
    for sd, r in per.items():
        print(f"seed {sd}")
        for wname in WORLDS:
            m = r[wname]
            row = "  ".join(f"{c}={m[c]['rmse']:.3f}" for c in CANDIDATES)
            print(f"  {wname:8s} passes={m['passes']:4d} truth_mean={m['true_mean_of_passes']:.2f}  RMSE {row}")
    print(f"wrote {Path(path).relative_to(REPO).as_posix()}")
    return 0


def refined_run(a, seeds) -> int:
    per = {str(sd): run_seed(sd, a.cells, REFINED) for sd in seeds}
    wins = []
    for sd, r in per.items():
        m = r["MAIN"]
        wins.append(m["EB_HC"]["rmse"] <= m["EB_REPLAY"]["rmse"]
                    and m["EB_HC"]["spearman"] >= m["H_MEAN"]["spearman"] - 0.02)
    verdict = {"refinement": "EB_HC" if all(wins) else "EB_REPLAY stands", "per_seed_win": wins}
    res = {"R24": R24, "run_on": a.run_on, "seeds": seeds, "cells": a.cells, "worlds": WORLDS, "refined": True,
           "verdict": verdict, "per_seed": per}
    from adaptive_apex.governance import gate_report
    OUT.mkdir(parents=True, exist_ok=True)
    path = gate_report.write_record(json.dumps(res, indent=1, sort_keys=True) + "\n",
                                    str(OUT / f"mc_rl023_refined_{a.run_on}.json"))
    print(json.dumps(verdict))
    for sd, r in per.items():
        for wname in WORLDS:
            m = r[wname]
            print(f"seed {sd} {wname:8s} " + "  ".join(
                f"{c}={m[c]['rmse']:.3f}/{m[c]['spearman']:.2f}" for c in ("H_MEAN", "EB_H", "EB_REPLAY", "EB_HC")))
    print(f"wrote {Path(path).relative_to(REPO).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
