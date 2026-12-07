"""MC gate — F08 / CL-22, R-CL22-1 (HELD, ledger addendum 1609): does O1's fold screen LEAK?
Session A8, 2026-12-07. Pre-registration: research/R-CL22-1-fold-refit-screen-four-steps.md
section 6 (commit 8b518da4), committed before this file; replicated under section 8 (6ee91395) on new seeds.

    py -3.14 scripts/mc_cl22_fold_leak.py                     # fixed seed 20261209 (section 8)
    py -3.14 scripts/mc_cl22_fold_leak.py --seed 20261210     # fresh seed (section 8)
    py -3.14 scripts/mc_cl22_fold_leak.py --plant-peek-fold   # must go RED through C4 (exit 1)
    py -3.14 scripts/mc_cl22_fold_leak.py --quick             # smoke, never a verdict of record

WORLDS, SELECTORS, DOOR: the first gate's (`scripts/mc_cl22_fold_screen.py` at 5fb5e240), imported unchanged:
CL-697's NULL worlds, the calibrated outer screen (trial CL22G-<w>), O1's calibrated fold screens
(CL22G-<w>#fold<k>) and O3 (no fold screen), the peek-fold plant. 60,000 NULL worlds, no EDGE.
CRITERIA. C1 (deciding): O1's null door false pass <= the upper end of the binomial 99% band of 0.05 at
O1's judge-reaching count. C4 (deciding, the leak): on judge-reaching null cells, b = O1 passes and O3
fails, c = O3 passes and O1 fails; exact one-sided McNemar P(X >= b | b + c, 0.5) > 0.01, or b + c = 0.
GREEN = C1 and C4 (exit 0); either failing is RED (exit 1); INFEASIBLE exit 3.
FEASIBILITY: null_reach_O1 counted in pass 1 from the outer selection alone, no door scored, handed to
`prereg_feasibility.require_inputs` with the declared minimum 1,000 before pass 2 scores any door.
Deterministic: one SeedSequence child per world (the first gate's construction); the calibrated seed derives
from the trial id; the worker count does not change any reading. No clock.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.stats import binom, binomtest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import prereg_feasibility as pf  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "mc_cl22_fold_screen", os.path.join(REPO, "scripts", "mc_cl22_fold_screen.py"))
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)

R24 = {
    "red": ["--plant-peek-fold: O1's fold selector also reads its own test span; O1-only null door passes "
            "exceed O3-only on the same cells, one-sided exact McNemar p <= 0.01 (C4) -> RED (exit 1); "
            "a plant that does not breach C4 makes the gate BLIND"],
    "green": ["unplanted: O1's null door false pass within the one-sided 99% band of 0.05 (C1) and O1 not "
              "significantly above O3 on the same judge-reaching null cells (C4); exit 0"],
    "same_path": "fold_refit.calibrated_screen (screen_core.run_screen), fold_refit.refit_reading, "
                 "fold_refit.max_hold_bars, fold_refit.capture_per_trip, station_doors.build, "
                 "deflated_sharpe.minimum_track_record_length",
    "seeds": {"fixed": [20261209], "fresh": [20261210]},   # section 8 (6ee91395); section 6 ran 20261207 / 20261208
}
OUT = os.path.join("artifacts", "mc_cl22_fold_leak.json")
N_NULL, N_QUICK = 60000, 600
MIN_REACH = 1000          # section 6, a priori: band upper at n = 1,000 is 0.069 < the plant's 0.072


def _outer(job):
    """PASS 1: the calibrated outer selection only, no door scored."""
    w, child = job
    c = S.cell(child, 0.0, w)
    return w, bool(S.outer(c)[1])


def _doors(job):
    """PASS 2: O1's and O3's doors on one judge-reaching null cell."""
    w, child, plant = job
    c = S.cell(child, 0.0, w)
    return w, S.door_arm(c, "O1", plant), S.door_arm(c, "O3", False)


def _map(fn, jobs, workers):
    if workers <= 1:
        return [fn(j) for j in jobs]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(fn, jobs, chunksize=max(1, len(jobs) // (workers * 8))))


def run(seed, n_null, plant, workers, min_reach):
    kids = np.random.SeedSequence(seed).spawn(n_null)
    reached = sorted(w for w, ok in _map(_outer, list(enumerate(kids)), workers) if ok)
    n1 = len(reached)
    feas = pf.require_inputs({"null_reach_O1": pf.times_entry(n1, minimum=min_reach)})
    feas["read_before_scoring"] = True
    got = _map(_doors, [(w, kids[w], plant) for w in reached], workers)
    o1 = sum(1 for _, a, _b in got if a)
    o3 = sum(1 for _, _a, b in got if b)
    b = sum(1 for _, a, x in got if a and not x)
    cc = sum(1 for _, a, x in got if x and not a)
    hi = float(binom.ppf(0.995, n1, 0.05) / n1) if n1 else None
    fp = o1 / n1 if n1 else 0.0
    p = float(binomtest(b, b + cc, 0.5, alternative="greater").pvalue) if b + cc else 1.0
    return {
        "feasibility": feas,
        "null": {"cells": n_null, "reached_judge": n1, "pass_count": {"O1": o1, "O3": o3},
                 "pass_rate_among_reached": {"O1": fp, "O3": o3 / n1 if n1 else 0.0}},
        "C1": {"O1_null_false_pass": fp, "band99_upper": hi, "n": n1, "holds": bool(hi is not None and fp <= hi)},
        "C4": {"O1_only": b, "O3_only": cc, "mcnemar_exact_one_sided_p": p, "holds": bool(p > 0.01)},
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261209)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--plant-peek-fold", action="store_true")
    # a shared machine; and Windows refuses a ProcessPoolExecutor above 61 workers (the first launch, 2026-12-07,
    # died at pool creation on 62, before any world was read)
    ap.add_argument("--workers", type=int, default=max(1, min(24, (os.cpu_count() or 2) - 2)))
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    n_null = N_QUICK if a.quick else N_NULL
    min_reach = 1 if a.quick else MIN_REACH
    try:
        res = run(a.seed, n_null, a.plant_peek_fold, a.workers, min_reach)
    except pf.Infeasible as exc:
        print(json.dumps({"verdict": "INFEASIBLE", "feasibility": exc.block},
                         indent=2, default=str))
        return 3
    res.update({"seed": a.seed, "plant_peek_fold": a.plant_peek_fold, "quick": a.quick, "R24": R24,
                "workers": a.workers,
                "prereg": ("research/R-CL22-1-fold-refit-screen-four-steps.md section 6, 8b518da4"
                           if a.seed in (20261207, 20261208) else
                           "research/R-CL22-1-fold-refit-screen-four-steps.md section 8, 6ee91395")})
    code = 0 if (res["C1"]["holds"] and res["C4"]["holds"]) else 1
    res["verdict"] = "GREEN" if code == 0 else "RED"
    if a.plant_peek_fold and res["C4"]["holds"]:
        res["plant_reading"] = "BLIND: the plant did not breach C4"
    text = json.dumps(res, indent=2, sort_keys=True, default=str)
    print(text)
    if a.out:
        out = a.out
    elif a.quick:
        out = None
    elif a.plant_peek_fold:
        out = os.path.join("artifacts", f"mc_cl22_fold_leak_plant_peek_fold_seed{a.seed}.json")
    else:
        out = os.path.join("artifacts", f"mc_cl22_fold_leak_seed{a.seed}.json")
    if out:
        write_record(text + "\n", os.path.join(REPO, out) if not os.path.isabs(out) else out)
    return code


if __name__ == "__main__":
    sys.exit(main())
