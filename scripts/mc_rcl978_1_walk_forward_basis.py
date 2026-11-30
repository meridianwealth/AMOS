"""MC gate for R-CL978-1 (F184 / CL-978): with a REAL refit walk-forward in the world, does EB_HC over four
tests (dev, holdout, replay, full; option (b)) forecast a pass's true forward engine Sharpe at least as well as
EB_HC as shipped (wf = dev; option (d))? EB_HC with the real walk-forward (option (a)) is reported, not decided.

Pre-registered in research/R-CL978-walk-forward-basis.md, section "4. Step 4a — pre-registration (committed
before the gate script exists)", commit a7351cbf, before this file was written. Nothing here is shipped.

THE WORLD is A7's (scripts/mc_rl023_forward_expectation.py), every constant reused, with ONE change: dev is built
from F = 5 folds of 150 bars, fold noise e[f, j] ~ N(0, 252/150) correlated RHO across variants, so a variant's dev
noise is mean_f e[f, j] (sd sqrt(252/750), A7's). The walk-forward is purged and refit with an expanding window:
for test fold f = 2..5 the variant is argmax_j of s + b + eta_j + mean_{g<f} e[g, j], read on fold f; wf is the
mean of the 4 test folds.

DECISION: (b) stands iff on every seed RMSE(B) <= RMSE(D) in MAIN and RMSE(B) <= 1.05 x RMSE(D) in every world
(A7's tie band); else overturned to (d). PLANTS: P-SAME (D equals A7's EB_HC on A7's figures, 1e-12), P-DEV3 (a
dev-thrice candidate must lose to B in MAIN, every seed), P-FOLDS (the real wf differs from dev on > 99% of passes
and correlates below 1). A failed plant voids the run (GATE UNSOUND, exit 1).

    py -3.14 scripts/mc_rcl978_1_walk_forward_basis.py [--seed YYYYMMDD] [--cells 20000]
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

_spec = importlib.util.spec_from_file_location("mc_rl023", REPO / "scripts" / "mc_rl023_forward_expectation.py")
A7 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A7)

R24 = {
    "red": ["P-DEV3: a candidate counting dev three times must lose to four-test EB_HC in MAIN on every seed",
            "P-FOLDS: the world's walk-forward must differ from dev on > 99% of passes, correlation below 1"],
    "green": "P-SAME: this gate's shipped EB_HC equals A7's candidates()['EB_HC'] on A7's own figures (1e-12)",
    "same_path": "one world generator (A7's, dev built from folds), one judge, one target; candidates differ only "
                 "in the function of the figures",
    "decision": "(b) stands iff on every seed RMSE(B) <= RMSE(D) in MAIN and RMSE(B) <= 1.05 x RMSE(D) in every "
                "world; else (d)",
    "seeds": {"fixed": [978, 9781], "fresh": "the run day as YYYYMMDD, passed with --seed; refused if equal to a "
                                              "fixed seed (CL-1004)"},
}
FIXED = (978, 9781)
F, FOLD = 5, A7.N_DEV // 5
TIE = 1.05                      # A7's own tie band, reused (pre-registration 4a)


def world(rng, cells: int, P: dict):
    real = rng.random(cells) < P["PI"]
    s = np.where(real, rng.normal(P["MU_REAL"], P["SD_REAL"], cells), 0.0)
    rev = rng.random(cells) < P["REV_SHARE"]
    b = np.where(rev, rng.uniform(0, P["B_MAX"], cells) if P["B_MAX"] > 0 else 0.0, 0.0)
    eta = rng.normal(0, P["ETA_SD"], (cells, A7.K))
    sd_f = np.sqrt(252 / FOLD)
    common = rng.normal(0, sd_f, (F, cells, 1))
    e = np.sqrt(A7.RHO) * common + np.sqrt(1 - A7.RHO) * rng.normal(0, sd_f, (F, cells, A7.K))
    base = (s + b)[:, None] + eta
    dev_all = base + e.mean(axis=0)
    j = dev_all.argmax(axis=1)
    idx = np.arange(cells)
    eta_j = eta[idx, j]
    dev = dev_all[idx, j]
    folds = []
    for f in range(1, F):
        train = base + e[:f].mean(axis=0)
        jf = train.argmax(axis=1)
        folds.append(base[idx, jf] + e[f, idx, jf])
    wf_real = np.mean(folds, axis=0)
    u = rng.normal(0, np.sqrt(252 / A7.N_HO), cells)
    holdout = s + b + eta_j + u
    replay = s + eta_j + u + rng.normal(0, 0.1, cells)
    full = (A7.N_DEV * dev + A7.N_HO * holdout) / (A7.N_DEV + A7.N_HO)
    true_fwd = np.where(real, P["DECAY"] * s, s) + eta_j
    passed = (dev > A7.DEV_BAR) & (holdout * np.sqrt(A7.N_HO / 252) > A7.HO_T)
    return dict(dev=dev, holdout=holdout, replay=replay, wf=wf_real, full=full), true_fwd, passed


def _v(dev_w: float, ho_w: float, k: int) -> float:
    n = A7.N_DEV + A7.N_HO
    c_dev, c_ho = (dev_w + A7.N_DEV / n) / k, (ho_w + A7.N_HO / n) / k
    return c_dev ** 2 * (252 / A7.N_DEV) + c_ho ** 2 * (252 / A7.N_HO) + 0.01


def estimators(fig: dict) -> dict:
    g = fig["holdout"] - fig["replay"]
    dev, ho, rp, full, wf = fig["dev"] - g, fig["holdout"] - g, fig["replay"], fig["full"] - g, fig["wf"] - g
    d = np.vstack([dev, ho, rp, dev, full]).mean(axis=0)
    bb = np.vstack([dev, ho, rp, full]).mean(axis=0)
    aa = np.vstack([dev, ho, rp, wf, full]).mean(axis=0)
    dev3 = np.vstack([dev, ho, rp, dev, dev]).mean(axis=0)
    v5, v4 = _v(2.0, 2.0, 5), _v(1.0, 1.0, 4)
    return {"D": A7._eb(d, v5, d), "B": A7._eb(bb, v4, bb), "A": A7._eb(aa, v5, aa),
            "DEV3": A7._eb(dev3, (3 / 5) ** 2 * (252 / A7.N_DEV) + (1 / 5) ** 2 * (252 / A7.N_HO) + 0.01, dev3)}


def p_same(seed: int) -> float:
    """The twin: D on A7's own figures (wf = dev) against A7's shipped EB_HC."""
    rng = np.random.default_rng(seed)
    figs, _t, _p = A7.world(rng, 5000, A7.WORLDS["MAIN"])
    return float(np.abs(estimators(figs)["D"] - A7.candidates(figs)["EB_HC"]).max())


def run_seed(seed: int, cells: int) -> dict:
    out = {}
    for wname, P in A7.WORLDS.items():
        rng = np.random.default_rng(seed * 1000 + list(A7.WORLDS).index(wname))
        figs, truth, passed = world(rng, cells, P)
        est = estimators(figs)
        res = {"passes": int(passed.sum())}
        for c, x in est.items():
            res[c] = A7.score(x[passed], truth[passed])
        wf, dv = figs["wf"][passed], figs["dev"][passed]
        res["folds"] = {"differ_share": float((np.abs(wf - dv) > 1e-9).mean()),
                        "corr_wf_dev": float(np.corrcoef(wf, dv)[0, 1]),
                        "mean_dev": float(dv.mean()), "mean_wf": float(wf.mean())}
        out[wname] = res
    return out


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--cells", type=int, default=20000)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.seed is not None and a.seed in FIXED:
        print(f"REFUSED: the fresh seed {a.seed} equals a fixed seed {list(FIXED)} (CL-1004)")
        return 2
    seeds = list(FIXED) + ([a.seed] if a.seed is not None else [])
    per = {str(sd): run_seed(sd, a.cells) for sd in seeds}
    same = max(p_same(sd) for sd in seeds)
    plants = {
        "P-SAME": same <= 1e-12,
        "P-DEV3": all(per[sd]["MAIN"]["DEV3"]["rmse"] > per[sd]["MAIN"]["B"]["rmse"] for sd in per),
        "P-FOLDS": all(r["folds"]["differ_share"] > 0.99 and r["folds"]["corr_wf_dev"] < 1
                       for sd in per for r in per[sd].values()),
    }
    b_ok = []
    for sd, r in per.items():
        main_ok = r["MAIN"]["B"]["rmse"] <= r["MAIN"]["D"]["rmse"]
        band_ok = all(r[w]["B"]["rmse"] <= TIE * r[w]["D"]["rmse"] for w in r)
        b_ok.append(main_ok and band_ok)
    for sd, r in per.items():
        for w, m in r.items():
            print(f"seed {sd} {w:8s} passes {m['passes']:4d}  RMSE/bias/Spearman  " + "  ".join(
                f"{c}={m[c]['rmse']:.4f}/{m[c]['bias']:+.3f}/{m[c]['spearman']:.3f}" for c in ("D", "B", "A", "DEV3"))
                + f"  folds differ {m['folds']['differ_share']:.4f} corr {m['folds']['corr_wf_dev']:.3f}"
                  f" mean dev {m['folds']['mean_dev']:.3f} wf {m['folds']['mean_wf']:.3f}")
    print(f"plants {plants} (P-SAME max diff {same:.2e})")
    record = {"gate": "mc_rcl978_1_walk_forward_basis", "R24": R24, "seeds": seeds, "cells": a.cells,
              "plants": plants, "p_same_max_diff": same, "b_stands_by_seed": b_ok, "per_seed": per}
    text = json.dumps(record, indent=1, sort_keys=True)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    print(f"record sha1 {hashlib.sha1(text.encode()).hexdigest()[:12]}")
    if not all(plants.values()):
        print("GATE UNSOUND: a plant failed; no verdict is read")
        return 1
    print(f"VERDICT: {'(b) stands' if all(b_ok) else 'overturned to (d)'} (per seed {b_ok})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
