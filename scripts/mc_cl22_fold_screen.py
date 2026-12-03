"""MC gate — F08 / CL-22, CL-76, R-CL22-1: which screen does a fold's refit re-ask?
Session A8, 2026-12-03. Pre-registration: research/R-CL22-1-fold-refit-screen-four-steps.md
section 4 (commit a9eb9043), committed before this file.

    py -3.14 scripts/mc_cl22_fold_screen.py                    # fixed seed 20261203
    py -3.14 scripts/mc_cl22_fold_screen.py --seed 20261204    # fresh seed
    py -3.14 scripts/mc_cl22_fold_screen.py --plant-peek-fold  # must go RED (exit 1)
    py -3.14 scripts/mc_cl22_fold_screen.py --quick            # smoke, never a verdict of record

WORLDS, RULE, GRID, COST, DOOR: CL-697's gate's own, imported from `scripts/mc_cl697_fold_refit.py`
unchanged. ARMS on the same world: O0 coin outer + coin folds (CL-697 as ruled); O1 calibrated outer
(trial id CL22G-<w>) + calibrated folds (CL22G-<w>#fold<k>, the seed only, no new trial); O2
calibrated outer + coin folds; O3 calibrated outer + no fold screen. The calibrated screen is
`fold_refit.calibrated_screen` (-> `screen_core.run_screen`), shape `trend`.
CRITERIA. C1 (deciding): O1's null door false pass <= the upper end of the binomial 99% band of 0.05 at
O1's null judge-reaching count (one-sided). C2 (deciding the reported power finding): on edge cells
reaching the calibrated outer screen, exact two-sided McNemar O1 vs O2 p > 0.01, or O1 >= O2.
C3 reported. GREEN = C1 and C2 (exit 0); C2 alone failing exits 2; C1 failing exits 1.
FEASIBILITY (o4e): null_reach_O1 and edge_reach_cal are counted in pass 1 from the outer selection
alone, no door scored, and handed to `prereg_feasibility.require_inputs` before pass 2 scores.
Deterministic: one SeedSequence child per world; the calibrated seed derives from the trial id. No clock.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys

import numpy as np
from scipy.stats import binom, binomtest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import fold_refit as fr  # noqa: E402
from adaptive_apex.research import station_doors as sd  # noqa: E402
from adaptive_apex.governance import prereg_feasibility as pf  # noqa: E402
from adaptive_apex.governance.gate_report import write_record  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "mc_cl697_fold_refit", os.path.join(REPO, "scripts", "mc_cl697_fold_refit.py"))
G = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(G)

R24 = {
    "red": ["--plant-peek-fold: O1's fold selector also reads its own test span; O1's null door false pass leaves the one-sided 99% band -> RED (exit 1)"],
    "green": ["unplanted: O1's null door false pass within the one-sided 99% band of 0.05 (C1) and O1 not significantly below O2 on edge cells (C2); exit 0"],
    "same_path": "fold_refit.screen, fold_refit.calibrated_screen (screen_core.run_screen), fold_refit.refit_reading, station_doors.build, deflated_sharpe.minimum_track_record_length",
    "seeds": {"fixed": [20261203], "fresh": [20261204]},
}
SHAPE = "trend"
OUT = os.path.join("artifacts", "mc_cl22_fold_screen.json")
ARMS = ("O0", "O1", "O2", "O3")


def cell(seed_seq, phi, w):
    """The world and its outer readings, no door scored."""
    rng = np.random.default_rng(seed_seq)
    series = G.world(rng, phi)
    pos, posmap, flips = 0, {}, 0
    for i in range(G.WARMUP, len(series)):
        nxt = G.rule(series, i, G.CAND, pos)
        flips += nxt != pos
        pos = nxt
        posmap[i] = pos
    trips_bar = flips / len(posmap) or 0.02
    iidx = {d: i for i, (d, _) in enumerate(series)}
    sb = sd.build(series, G.rule, G.GRID, cost=G.COST, labels=G.LABELS, warmup=G.WARMUP)
    dates = [d for d, _ in sb.dated]
    return dict(series=series, posmap=posmap, iidx=iidx, trips_bar=trips_bar, sb=sb,
                dates=dates, dev_dates=dates[:sb.dev_n], w=w)


def gates(c, dates):
    """Window and toll, shared by every arm (CL-697's selector order)."""
    if G.NEED > len(dates):
        return False
    cap = fr.capture_per_trip(c["series"], c["posmap"], c["iidx"], dates,
                              warmup=G.WARMUP, trips_per_bar=c["trips_bar"])
    return cap >= G.TOLL * G.COST


def coin(c, dates):
    return fr.screen(c["series"], c["posmap"], c["iidx"], dates, warmup=G.WARMUP).present


def cal(c, dates, tid):
    rd, _ = fr.calibrated_screen(c["series"], c["posmap"], c["iidx"], dates, warmup=G.WARMUP,
                                 shape=SHAPE, instrument="SIM", trial_id=tid,
                                 total_bars=len(c["dates"]))
    return rd.present


def outer(c):
    if not gates(c, c["dev_dates"]):
        return False, False
    return coin(c, c["dev_dates"]), cal(c, c["dev_dates"], f"CL22G-{c['w']}")


def selector(c, arm, plant_peek):
    k = [0]

    def sel(train_dates):
        k[0] += 1
        if not gates(c, train_dates):
            return False, "window or toll"
        if arm in ("O0", "O2"):
            return (True, "") if coin(c, train_dates) else (False, "screen")
        if arm == "O1":
            ok = cal(c, train_dates, f"CL22G-{c['w']}#fold{k[0]}")
            return (True, "") if ok else (False, "screen")
        return True, ""                                   # O3: no fold screen

    if not (plant_peek and arm == "O1"):
        return sel
    sb, dates = c["sb"], c["dates"]
    hold = fr.max_hold_bars(sb.positions, sum(1 for d in sb.station.dates if d <= c["dev_dates"][-1]))
    window = sb.dev_n // (fr.STEPS + 1)

    def peek(train_dates):                                # the PLANT
        j = len(train_dates) + 2 * hold
        return sel(list(train_dates) + dates[j:j + window])
    return peek


def door_arm(c, arm, plant_peek):
    sb = c["sb"]
    dev_raw = sum(1 for d in sb.station.dates if d <= c["dev_dates"][-1])
    hold = fr.max_hold_bars(sb.positions, dev_raw)
    rr = fr.refit_reading(sb, selector(c, arm, plant_peek), purge=hold, embargo=hold)
    return bool(G.door(list(rr.returns)))


def run(seed, n_null, n_edge, plant_peek):
    root = np.random.SeedSequence(seed)
    kids = root.spawn(n_null + n_edge)
    plan = [("null", 0.0, i) for i in range(n_null)] + [("edge", G.PHI_EDGE, n_null + i) for i in range(n_edge)]
    # PASS 1: outer selections only, no door scored
    reach = {}
    for kind, phi, w in plan:
        c = cell(kids[w], phi, w)
        reach[w] = outer(c)
    nr = {kind: {"coin": sum(reach[w][0] for k2, _, w in plan if k2 == kind),
                 "cal": sum(reach[w][1] for k2, _, w in plan if k2 == kind)} for kind in ("null", "edge")}
    feas = pf.require_inputs({"null_reach_O1": pf.times_entry(nr["null"]["cal"]),
                              "edge_reach_cal": pf.times_entry(nr["edge"]["cal"])})
    feas["read_before_scoring"] = True
    # PASS 2: the doors
    res = {"feasibility": feas, "reached_judge": nr}
    pairs = {"O1_only": 0, "O2_only": 0}
    for kind, phi, n in (("null", 0.0, n_null), ("edge", G.PHI_EDGE, n_edge)):
        passes = {a: 0 for a in ARMS}
        for k2, ph, w in plan:
            if k2 != kind or not (reach[w][0] or reach[w][1]):
                continue
            c = cell(kids[w], ph, w)
            got = {}
            for a in ARMS:
                if (a == "O0" and reach[w][0]) or (a != "O0" and reach[w][1]):
                    got[a] = door_arm(c, a, plant_peek)
                    passes[a] += got[a]
            if kind == "edge" and reach[w][1]:
                pairs["O1_only"] += got["O1"] and not got["O2"]
                pairs["O2_only"] += got["O2"] and not got["O1"]
        res[kind] = {"cells": n, "pass_count": passes,
                     "pass_rate_among_reached": {a: passes[a] / max(nr[kind]["coin" if a == "O0" else "cal"], 1)
                                                 for a in ARMS}}
    n1 = nr["null"]["cal"]
    hi = float(binom.ppf(0.995, n1, 0.05) / n1) if n1 else None
    fp = res["null"]["pass_rate_among_reached"]["O1"]
    res["C1"] = {"O1_null_false_pass": fp, "band99_upper": hi, "n": n1, "holds": bool(hi is not None and fp <= hi)}
    b, cc = pairs["O1_only"], pairs["O2_only"]
    p = float(binomtest(b, b + cc, 0.5).pvalue) if b + cc else 1.0
    res["C2"] = {"discordant_O1_only": b, "discordant_O2_only": cc, "mcnemar_exact_p": p,
                 "O1_pass": res["edge"]["pass_count"]["O1"], "O2_pass": res["edge"]["pass_count"]["O2"],
                 "holds": bool(p > 0.01 or res["edge"]["pass_count"]["O1"] >= res["edge"]["pass_count"]["O2"])}
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261203)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--plant-peek-fold", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    n_null, n_edge = (300, 100) if a.quick else (6000, 1500)
    try:
        res = run(a.seed, n_null, n_edge, a.plant_peek_fold)
    except pf.Infeasible as exc:
        print(json.dumps({"verdict": "INFEASIBLE", "feasibility": exc.args[0] if exc.args else None},
                         indent=2, default=str))
        return 3
    res.update({"seed": a.seed, "plant_peek_fold": a.plant_peek_fold, "quick": a.quick, "R24": R24,
                "prereg": "research/R-CL22-1-fold-refit-screen-four-steps.md section 4, a9eb9043"})
    code = 1 if not res["C1"]["holds"] else (2 if not res["C2"]["holds"] else 0)
    res["verdict"] = {0: "GREEN", 1: "RED", 2: "C2 POWER FINDING"}[code]
    text = json.dumps(res, indent=2, sort_keys=True, default=str)
    print(text)
    out = a.out or (OUT if (a.seed == 20261203 and not a.plant_peek_fold and not a.quick) else None)
    if out:
        write_record(text + "\n", os.path.join(REPO, out) if not os.path.isabs(out) else out)
    return code


if __name__ == "__main__":
    sys.exit(main())
