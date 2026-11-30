"""MC gate for R-CL978-1 ROUND 2 (F184 / CL-978): with a real refit walk-forward in A7's world, does EB_HC with
the real walk-forward and the SHIPPED v (A) forecast at least as well as EB_HC as shipped (D) in MAIN; and does a
correlation-aware v (AC) beat A by A7's 5% band?

Pre-registered in research/R-CL978-walk-forward-basis.md, section "7. Step 4a (round 2) — pre-registration",
commit 55bc7f84, before this file was written. Round 1's world and estimators are imported UNCHANGED from
scripts/mc_rcl978_1_walk_forward_basis.py (committed 2b30e4fa). Nothing here is shipped.

DECISION (MAIN, every seed): (a) stands iff RMSE(A) <= RMSE(D); AC carried iff also RMSE(AC) <= RMSE(A)/1.05;
else overturned to (d) alone. PLANTS: P-SAME (D equals A7's EB_HC, 1e-12), P-UNSHRUNK (D's unshrunk mean loses to
D in MAIN every seed), P-FOLDS (real wf differs from dev on > 99% of passes, correlation below 1).

    py -3.14 scripts/mc_rcl978_1_round2.py --seed YYYYMMDD+1 [--cells 20000]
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

_spec = importlib.util.spec_from_file_location("r1", REPO / "scripts" / "mc_rcl978_1_walk_forward_basis.py")
R1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R1)
A7 = R1.A7

R24 = {
    "red": ["P-UNSHRUNK: D's five-test mean left unshrunk must lose to D in MAIN on every seed",
            "P-FOLDS: the real walk-forward differs from dev on > 99% of passes, correlation below 1"],
    "green": "P-SAME: D equals A7's candidates()['EB_HC'] on A7's own figures (1e-12)",
    "same_path": "round 1's world and estimators, imported unchanged; AC differs from A only in v",
    "decision": "MAIN, every seed: (a) stands iff RMSE(A) <= RMSE(D); AC carried iff also RMSE(AC) <= "
                "RMSE(A)/1.05; else (d) alone",
    "seeds": {"fixed": [9782, 9783], "fresh": "the run day as YYYYMMDD plus 1, passed with --seed; refused if equal "
                                              "to a fixed seed or a round-1 seed (978, 9781, 20261130)"},
}
FIXED = (9782, 9783)
SPENT = (978, 9781, 20261130)
TIE = 1.05


def ac_v(rho_w: float) -> float:
    n = A7.N_DEV + A7.N_HO
    c_dev, c_wf, c_ho = (1 + A7.N_DEV / n) / 5, 1 / 5, (2 + A7.N_HO / n) / 5
    v_dev, v_wf, v_ho = 252 / A7.N_DEV, 252 / (4 * R1.FOLD), 252 / A7.N_HO
    return (c_dev ** 2 * v_dev + c_wf ** 2 * v_wf + 2 * c_dev * c_wf * rho_w * np.sqrt(v_dev * v_wf)
            + c_ho ** 2 * v_ho + 0.01)


def run_seed(seed: int, cells: int) -> dict:
    out = {}
    for wname, P in A7.WORLDS.items():
        rng = np.random.default_rng(seed * 1000 + list(A7.WORLDS).index(wname))
        figs, truth, passed = R1.world(rng, cells, P)
        est = R1.estimators(figs)
        g = figs["holdout"] - figs["replay"]
        aa = np.vstack([figs["dev"] - g, figs["holdout"] - g, figs["replay"], figs["wf"] - g,
                        figs["full"] - g]).mean(axis=0)
        dd = np.vstack([figs["dev"] - g, figs["holdout"] - g, figs["replay"], figs["dev"] - g,
                        figs["full"] - g]).mean(axis=0)
        rho_w = float(np.corrcoef(figs["wf"], figs["dev"])[0, 1])      # before selection, all cells
        cand = {"D": est["D"], "A": est["A"], "AC": A7._eb(aa, ac_v(rho_w), aa), "UNSHRUNK": dd}
        res = {"passes": int(passed.sum()), "rho_w": rho_w, "v_shipped": R1._v(2.0, 2.0, 5), "v_ac": ac_v(rho_w)}
        for c, x in cand.items():
            res[c] = A7.score(x[passed], truth[passed])
        wf, dv = figs["wf"][passed], figs["dev"][passed]
        res["folds"] = {"differ_share": float((np.abs(wf - dv) > 1e-9).mean()),
                        "corr_wf_dev": float(np.corrcoef(wf, dv)[0, 1])}
        out[wname] = res
    return out


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--cells", type=int, default=20000)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.seed in FIXED or a.seed in SPENT:
        print(f"REFUSED: the fresh seed {a.seed} equals a fixed or a round-1 seed (CL-1004)")
        return 2
    seeds = list(FIXED) + [a.seed]
    per = {str(sd): run_seed(sd, a.cells) for sd in seeds}
    same = max(R1.p_same(sd) for sd in seeds)
    plants = {
        "P-SAME": same <= 1e-12,
        "P-UNSHRUNK": all(per[sd]["MAIN"]["UNSHRUNK"]["rmse"] > per[sd]["MAIN"]["D"]["rmse"] for sd in per),
        "P-FOLDS": all(r["folds"]["differ_share"] > 0.99 and r["folds"]["corr_wf_dev"] < 1
                       for sd in per for r in per[sd].values()),
    }
    a_ok = [per[sd]["MAIN"]["A"]["rmse"] <= per[sd]["MAIN"]["D"]["rmse"] for sd in per]
    ac_ok = [per[sd]["MAIN"]["AC"]["rmse"] <= per[sd]["MAIN"]["A"]["rmse"] / TIE for sd in per]
    for sd, r in per.items():
        for w, m in r.items():
            print(f"seed {sd} {w:8s} passes {m['passes']:4d} rho_w {m['rho_w']:.3f} v {m['v_shipped']:.4f}/{m['v_ac']:.4f}  "
                  + "  ".join(f"{c}={m[c]['rmse']:.4f}/{m[c]['bias']:+.3f}/{m[c]['spearman']:.3f}"
                              for c in ("D", "A", "AC", "UNSHRUNK")))
    print(f"plants {plants} (P-SAME max diff {same:.2e})")
    record = {"gate": "mc_rcl978_1_round2", "R24": R24, "seeds": seeds, "cells": a.cells, "plants": plants,
              "a_stands_by_seed": a_ok, "ac_carried_by_seed": ac_ok, "per_seed": per}
    text = json.dumps(record, indent=1, sort_keys=True)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text, a.out)
    print(f"record sha1 {hashlib.sha1(text.encode()).hexdigest()[:12]}")
    if not all(plants.values()):
        print("GATE UNSOUND: a plant failed; no verdict is read")
        return 1
    if not all(a_ok):
        verdict = "overturned to (d) alone"
    else:
        verdict = "(a) stands, re-admission carries AC's v" if all(ac_ok) else "(a) stands, shipped v"
    print(f"VERDICT: {verdict} (A<=D by seed {a_ok}; AC beats A by 5% by seed {ac_ok})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
