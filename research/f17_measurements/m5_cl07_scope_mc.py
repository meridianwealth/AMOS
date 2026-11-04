"""M5 (F17 / CL-07): pre-registered Monte Carlo of the trial-count scope for g2.

PRE-REGISTERED 2026-11-04, before the first run:
  WORLD: CELLS cells of 6 grid members in 1..3 true clusters; dev T=1500 bars;
    holdout T drawn from {250,500,1000} per cell; returns Student-t df 5 scaled to
    unit variance; a common factor loading on half the cells gives cross-cell
    correlation RHO. A share PI of cells carries a true per-bar Sharpe EDGE on
    every member; the rest carry zero. Parameters are chosen a priori to sit near
    the estate's measured dev dispersion (per-bar sd about 0.016-0.03 at T=1500).
  SELECTION: the book member's holdout t >= 2.0 (a stand-in for the door).
  ARMS (all through the shipped creation_score.compute):
    CELL   N=max(K_measured,2), V=variance of the cell's own grid dev Sharpes (today)
    POOL   N=sum over cells of K_measured, V=variance across every member's dev Sharpe
    POOLR  same N, V=variance across per-cluster mean dev Sharpes (LdP's representative)
    PSR    N=1 equivalent: V=0 baseline
  K_measured is the true cluster count (a best case for every arm alike).
  METRICS over selected cells: Brier of score against "true edge"; AUC of score
    for true edge; mean score among selected null cells (the false comfort).
  DECISION: POOL beats CELL iff, paired across worlds, Brier falls by more than 2
    standard errors AND AUC does not fall by more than max(0.02, 2 SE). Ties keep
    the default arm, which is CELL. POOLR replaces POOL only if its Brier is lower
    by more than 2 SE.
  RESULT OF THE FIRST RUN (seed base 20261104, first grid point): POOL's Brier fell
    0.29 (SE 0.018) but its AUC fell 0.133 (SE 0.038), so by the rule above POOL does
    NOT beat CELL. Cause, read from the arithmetic: V is measured on the dev length, so
    a short holdout's noise is understated and lucky short holdouts outrank real edges.
  AMENDMENT 2026-11-04, written after that result, on FRESH seeds (base 20271104):
    POOLT   same N, V = max(0, V_dev - mean(1/T_dev)) + 1/T_hold: the dispersion of
            true Sharpes plus the sampling noise AT THIS HOLDOUT'S LENGTH.
    POOLT beats CELL iff the same two clauses hold, AUC against CELL and PSR both.
"""
import json
import math
import sys

import numpy as np

sys.path.insert(0, "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
from adaptive_apex.research.creation_score import compute, CreationScoreMisuse  # noqa: E402

CELLS = 300
DEV_T = 1500
HOLD = (250, 500, 1000)
WORLDS = 60
GRID = ((0.05, 0.05, 0.0), (0.05, 0.05, 0.3), (0.02, 0.10, 0.3), (0.10, 0.05, 0.3))  # (PI, EDGE, RHO)


def tdraw(rng, size):
    return rng.standard_t(5, size) / math.sqrt(5 / 3)


def auc(pos, neg):
    if not len(pos) or not len(neg):
        return None
    pos, neg = np.asarray(pos), np.asarray(neg)
    return float(((pos[:, None] > neg[None, :]).mean()) + 0.5 * ((pos[:, None] == neg[None, :]).mean()))


def world(seed, pi, edge, rho):
    rng = np.random.default_rng(seed)
    t_total = DEV_T + max(HOLD)
    common = tdraw(rng, t_total)
    all_dev, reps, cells = [], [], []
    for _ in range(CELLS):
        k = int(rng.integers(1, 4))
        has = rng.random() < pi
        load = math.sqrt(rho) if rng.random() < 0.5 else 0.0
        fac = [tdraw(rng, t_total) for _ in range(k)]
        members = []
        for m in range(6):
            r = 0.97 * fac[m % k] + math.sqrt(1 - 0.97 ** 2) * tdraw(rng, t_total)
            r = load * common + math.sqrt(1 - load ** 2) * r + (edge if has else 0.0)
            members.append(r)
        members = np.array(members)
        dev = members[:, :DEV_T]
        sh = dev.mean(1) / dev.std(1, ddof=1)
        all_dev.extend(sh.tolist())
        for j in range(k):
            reps.append(float(sh[[m for m in range(6) if m % k == j]].mean()))
        hold_t = int(rng.choice(HOLD))
        held = members[0, DEV_T:DEV_T + hold_t]
        cells.append((k, has, sh, held))
    n_pool = sum(c[0] for c in cells)
    v_all, v_rep = float(np.var(all_dev, ddof=1)), float(np.var(reps, ddof=1))
    rows = {a: [] for a in ("CELL", "POOL", "POOLR", "PSR", "POOLT")}
    v_true = max(0.0, v_all - 1.0 / DEV_T)
    truth = []
    for k, has, sh, held in cells:
        t = held.mean() / held.std(ddof=1) * math.sqrt(len(held))
        if t < 2.0:
            continue
        truth.append(has)
        try:
            rows["CELL"].append(compute(held, effective_trials=max(k, 2), trial_sr_variance=float(np.var(sh, ddof=1))).deflated_sharpe)
            rows["POOL"].append(compute(held, effective_trials=n_pool, trial_sr_variance=v_all).deflated_sharpe)
            rows["POOLR"].append(compute(held, effective_trials=n_pool, trial_sr_variance=v_rep).deflated_sharpe)
            rows["PSR"].append(compute(held, effective_trials=2, trial_sr_variance=0.0).deflated_sharpe)
            rows["POOLT"].append(compute(held, effective_trials=n_pool, trial_sr_variance=v_true + 1.0 / len(held)).deflated_sharpe)
        except CreationScoreMisuse:
            truth.pop()
            for a in rows:
                if len(rows[a]) > len(truth):
                    rows[a].pop()
    y = np.array(truth, dtype=float)
    out = {"selected": len(y), "true_share": float(y.mean()) if len(y) else None, "n_pool": n_pool}
    if not len(y):
        return None
    for a, v in rows.items():
        s = np.array(v)
        out[a] = {"brier": float(((s - y) ** 2).mean()),
                  "auc": auc(s[y == 1], s[y == 0]),
                  "null_mean": float(s[y == 0].mean()) if (y == 0).any() else None}
    return out


def se(x):
    return float(np.std(x, ddof=1) / math.sqrt(len(x)))


res = {}
for pi, edge, rho in GRID:
    w = [x for x in (world(20271104 + i, pi, edge, rho) for i in range(WORLDS)) if x]
    summary = {"selected_mean": float(np.mean([x["selected"] for x in w])),
               "true_share": float(np.mean([x["true_share"] for x in w]))}
    for a in ("CELL", "POOL", "POOLR", "PSR", "POOLT"):
        summary[a] = {"brier": round(float(np.mean([x[a]["brier"] for x in w])), 4),
                      "auc": round(float(np.mean([x[a]["auc"] for x in w if x[a]["auc"] is not None])), 4),
                      "null_mean": round(float(np.mean([x[a]["null_mean"] for x in w if x[a]["null_mean"] is not None])), 4)}
    dt = [x["POOLT"]["brier"] - x["CELL"]["brier"] for x in w]
    dc = [x["POOLT"]["auc"] - x["CELL"]["auc"] for x in w if x["POOLT"]["auc"] is not None and x["CELL"]["auc"] is not None]
    dp = [x["POOLT"]["auc"] - x["PSR"]["auc"] for x in w if x["POOLT"]["auc"] is not None and x["PSR"]["auc"] is not None]
    summary["POOLT_minus_CELL"] = {"brier": round(float(np.mean(dt)), 4), "brier_se": round(se(dt), 4),
                                   "auc": round(float(np.mean(dc)), 4), "auc_se": round(se(dc), 4)}
    summary["POOLT_minus_PSR_auc"] = (round(float(np.mean(dp)), 4), round(se(dp), 4))
    db = [x["POOL"]["brier"] - x["CELL"]["brier"] for x in w]
    da = [x["POOL"]["auc"] - x["CELL"]["auc"] for x in w if x["POOL"]["auc"] is not None and x["CELL"]["auc"] is not None]
    dr = [x["POOLR"]["brier"] - x["POOL"]["brier"] for x in w]
    summary["POOL_minus_CELL"] = {"brier": round(float(np.mean(db)), 4), "brier_se": round(se(db), 4),
                                  "auc": round(float(np.mean(da)), 4), "auc_se": round(se(da), 4)}
    summary["POOLR_minus_POOL_brier"] = (round(float(np.mean(dr)), 4), round(se(dr), 4))
    res[f"pi{pi}_edge{edge}_rho{rho}"] = summary
    print(f"pi{pi} edge{edge} rho{rho}:", json.dumps(summary))
    sys.stdout.flush()
with open("C:/t/f17/m5_result.json", "w", encoding="utf-8") as f:
    json.dump(res, f, indent=1)
