"""F184 / CL-722 P1, step 4: WHERE the operative EB_HC figure takes its prior from, pre-registered.

The pre-registration is `research/R-CL722-p1-placement.md`, section "Step 4 — pre-registration", committed with this
script BEFORE its first run. The results section cites that commit's hash.

THE QUESTION. EB_HC (`adaptive_apex/research/forward_expectation.py`, A7's gated estimator) shrinks each pass's
engine-converted mean `hc` toward a prior (m, tau2) fitted by moments on judged cells. Cells arrive one at a time
(about 30 a day, measured in the note's step 1). For a pass judged at cell i, the OPERATIVE figure over its life can
take its prior from:

  A    every cell to date, refitted at every checkpoint (as built, P1)
  B    the cells up to its first measured reading, frozen (the prediction of record, read as the operative figure)
  V    the latest vintage, refitted only when the count first reaches 30 * 2**k
  A_J  as A, with the positive-part James-Stein factor in place of the moment Z
  B_J  as B, with the same factor

THE WORLDS are A7's (`scripts/mc_rl023_forward_expectation.py`, `world`, imported, not copied), streamed in the order
generated, plus DRIFT: the first half of the stream from MAIN, the second from SPARSE (fewer real edges arriving).

WHAT IS SCORED, per option, over every pass that reaches a measured reading:
  life_rmse      sqrt of the mean over passes of the mean over its life checkpoints of (figure - true forward)^2
  flip_rate      share of passes whose figure changes sign during its life (a non-positive expectation is the
                 stop-out calculator's own refusal, so a flip turns a limit on or off)
  move_p90       90th percentile over passes of max |figure(t) - figure(first measured)|
  z_low_early    among passes first measured at n <= 60, the share with Z < 0.05 at that reading
  early_rmse     life_rmse over passes first measured at n <= 120

Run:  py -3.14 scripts/mc_cl722_p1_placement.py --run-on 2026-11-18
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for p in (REPO, REPO / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import mc_rl023_forward_expectation as G  # noqa: E402  - the gate's own world and estimator, reused

R24 = {
    "red": ["a planted pass whose refitted figure crosses zero mid-life is counted as a flip",
            "a planted pass judged at n = 10 has its frozen (B) prior taken at n = 30, the floor, not at 10"],
    "green": ["a pass that is the LAST cell of its stream has identical A, B and V figures (no later cell exists)",
              "at the full stream, option A's figure equals the gate's own EB_HC (`candidates`) to 1e-9"],
    "same_path": "one stream per world and replicate; options differ only in which cells their prior is fitted on",
    "seeds": {"fixed": [101, 103], "fresh": "the ordinal of --run-on, plus 1"},
}
OUT = REPO / "artifacts" / "mc_cl722_p1_placement"
FLOOR = 30                 # PRIOR_MIN_CELLS in forward_expectation.py (A7, chosen a priori)
CELLS = 3000               # chosen a priori: about 100 days at the measured 30 judged cells a day
REPS = 40                  # chosen a priori: replicates per seed and world
STEP = 30                  # checkpoint spacing in cells: one day at the measured rate
OPTIONS = ("A", "B", "V", "A_J", "B_J")
WORLD_NAMES = tuple(G.WORLDS) + ("DRIFT",)

# The gate's EB_HC noise term, as `candidates` computes it.
_V_DEV, _V_HO = 252 / G.N_DEV, 252 / G.N_HO
_C_DEV = (1 + 1 + G.N_DEV / (G.N_DEV + G.N_HO)) / 5
_C_HO = (1 + 1 + G.N_HO / (G.N_DEV + G.N_HO)) / 5
V = _C_DEV ** 2 * _V_DEV + _C_HO ** 2 * _V_HO + 0.01


def hc_of(figs: dict) -> np.ndarray:
    """The engine-converted mean, exactly as `G.candidates` builds it."""
    gap = figs["holdout"] - figs["replay"]
    return np.vstack([figs["dev"] - gap, figs["holdout"] - gap, figs["replay"], figs["wf"] - gap,
                      figs["full"] - gap]).mean(axis=0)


def stream(rng, wname: str):
    if wname == "DRIFT":
        f1, t1, p1 = G.world(rng, CELLS // 2, G.WORLDS["MAIN"])
        f2, t2, p2 = G.world(rng, CELLS - CELLS // 2, G.WORLDS["SPARSE"])
        figs = {k: np.concatenate([f1[k], f2[k]]) for k in f1}
        return figs, np.concatenate([t1, t2]), np.concatenate([p1, p2])
    return G.world(rng, CELLS, G.WORLDS[wname])


class Priors:
    """Moment prior on the first n cells, O(1) per n from cumulative sums."""

    def __init__(self, hc: np.ndarray):
        self.c1 = np.concatenate([[0.0], np.cumsum(hc)])
        self.c2 = np.concatenate([[0.0], np.cumsum(hc * hc)])

    def m_s(self, n: int):
        m = self.c1[n] / n
        s = self.c2[n] - n * m * m            # sum of squared deviations
        return m, max(s, 0.0)

    def z(self, n: int, js: bool):
        m, s = self.m_s(n)
        if js:
            b = min(1.0, (n - 3) * V / s) if s > 0 else 1.0
            return m, 1.0 - b
        tau2 = max(s / n - V, 1e-9)           # the gate's population variance less v, floored
        return m, tau2 / (tau2 + V)


def vintage(n: int) -> int:
    k = FLOOR
    while k * 2 <= n:
        k *= 2
    return k


def figure(pr: Priors, x: float, n: int, js: bool) -> tuple:
    m, z = pr.z(n, js)
    return m + z * (x - m), z


def pass_paths(pr: Priors, x: float, i: int, n_end: int) -> dict:
    """Each option's figure at every life checkpoint of a pass judged as cell i (0-based)."""
    n_first = max(i + 1, FLOOR)
    if n_first > n_end:
        return {}
    cps = [n_first] + list(range(n_first + STEP, n_end + 1, STEP))
    if cps[-1] != n_end:
        cps.append(n_end)
    out = {}
    fb, zb = figure(pr, x, n_first, False)
    fbj, zbj = figure(pr, x, n_first, True)
    out["A"] = [figure(pr, x, n, False)[0] for n in cps]
    out["B"] = [fb] * len(cps)
    out["V"] = [figure(pr, x, vintage(n), False)[0] for n in cps]
    out["A_J"] = [figure(pr, x, n, True)[0] for n in cps]
    out["B_J"] = [fbj] * len(cps)
    out["_z_first"] = {"moment": zb, "js": zbj}
    out["_n_first"] = n_first
    return out


def flips(path) -> bool:
    s = np.sign(path)
    return bool((s != s[0]).any())


def run_world(seed: int, w_index: int, wname: str) -> dict:
    acc = {o: {"sq": [], "flip": [], "move": [], "early_sq": []} for o in OPTIONS}
    z_early = {"moment": [], "js": []}
    unfitted_at_judgement = passes_total = 0
    for rep in range(REPS):
        rng = np.random.default_rng(seed * 1000 + w_index * 100 + rep)
        figs, truth, passed = stream(rng, wname)
        hc = hc_of(figs)
        pr = Priors(hc)
        for i in np.flatnonzero(passed):
            passes_total += 1
            unfitted_at_judgement += int(i + 1 < FLOOR)
            p = pass_paths(pr, float(hc[i]), int(i), CELLS)
            if not p:
                continue
            if p["_n_first"] <= 60:
                z_early["moment"].append(p["_z_first"]["moment"] < 0.05)
                z_early["js"].append(p["_z_first"]["js"] < 0.05)
            for o in OPTIONS:
                path = np.asarray(p[o])
                se = float(((path - truth[i]) ** 2).mean())
                acc[o]["sq"].append(se)
                if p["_n_first"] <= 120:
                    acc[o]["early_sq"].append(se)
                acc[o]["flip"].append(flips(path))
                acc[o]["move"].append(float(np.abs(path - path[0]).max()))
    res = {"passes": passes_total, "unfitted_at_judgement": unfitted_at_judgement,
           "z_low_early": {k: (float(np.mean(v)) if v else None) for k, v in z_early.items()},
           "n_early_passes": len(z_early["moment"])}
    for o in OPTIONS:
        a = acc[o]
        res[o] = {"life_rmse": float(np.sqrt(np.mean(a["sq"]))),
                  "early_rmse": float(np.sqrt(np.mean(a["early_sq"]))) if a["early_sq"] else None,
                  "flip_rate": float(np.mean(a["flip"])),
                  "move_p90": float(np.percentile(a["move"], 90))}
    return res


def plants() -> dict:
    """R24: red plants must be caught, green twins must hold."""
    out = {}
    # red 1: a pass whose refit crosses zero. Its own hc is +0.3; the first 30 cells centre the prior high, the rest
    # pull m far below zero with tau2 small, so A's figure crosses from positive to negative.
    hc = np.concatenate([np.full(15, 2.0), np.full(15, 1.0), [0.3], np.full(600, -1.5)])
    pr = Priors(hc)
    p = pass_paths(pr, 0.3, 30, len(hc))
    out["red_flip_counted"] = flips(np.asarray(p["A"]))
    # red 2: judged at n = 10: B's prior is taken at the floor.
    p2 = pass_paths(Priors(np.random.default_rng(5).normal(0, 1, 200)), 0.5, 9, 200)
    out["red_frozen_at_floor"] = p2["_n_first"] == FLOOR
    # green 1: the pass is the last cell, so A, B and V agree.
    # 480 = 30 * 2**4, a vintage, so V's prior is the same 480 cells.
    h3 = np.random.default_rng(6).normal(0.2, 0.8, 480)
    p3 = pass_paths(Priors(h3), float(h3[-1]), 479, 480)
    out["green_last_cell_identical"] = bool(len(p3["A"]) == 1 and np.isclose(p3["A"][0], p3["B"][0])
                                            and np.isclose(p3["A"][0], p3["V"][0]))
    # green 2: A at the full stream is the gate's EB_HC.
    rng = np.random.default_rng(7)
    figs, _, passed = G.world(rng, 2000, G.WORLDS["MAIN"])
    hc4 = hc_of(figs)
    gate = G.candidates(figs)["EB_HC"]
    pr4 = Priors(hc4)
    ours = np.array([figure(pr4, float(hc4[j]), 2000, False)[0] for j in range(2000)])
    out["green_A_is_gate_eb_hc"] = bool(np.abs(ours - gate).max() < 1e-9)
    return out


def verdict(per_seed: list) -> dict:
    """The pre-registered criteria, verbatim from the note's step 4 section."""
    main = [r["MAIN"] for r in per_seed]
    a_beats_b = all(m["B"]["life_rmse"] - m["A"]["life_rmse"] >= 0.02 for m in main)
    b_holds = all(m["B"]["life_rmse"] <= m["A"]["life_rmse"] + 0.02 for m in main)
    a_flips = all(m["A"]["flip_rate"] >= 0.01 for m in main)
    if a_beats_b:
        c1 = "REFIT: A beats B by at least 0.02 life RMSE on every seed in MAIN"
    elif b_holds and a_flips:
        c1 = "FROZEN: B is within 0.02 of A on every seed in MAIN and A flips sign on at least 1% of passes"
    else:
        c1 = "NO MATERIAL DIFFERENCE: neither branch of C1 holds"
    if not any(m["A"]["flip_rate"] >= 0.01 for m in main):
        c2 = "V DROPPED: A flips on under 1% of passes on every seed, so V's added number buys nothing"
    elif all(m["V"]["life_rmse"] <= m["A"]["life_rmse"] + 0.01 and
             m["V"]["flip_rate"] <= 0.5 * m["A"]["flip_rate"] for m in main):
        c2 = "V ADOPTED over A (still a new number, surfaced for the ruler)"
    else:
        c2 = "V DROPPED: it fails the RMSE or the flip criterion on some seed"

    def js_wins(o, oj):
        return all(m[o]["early_rmse"] is not None and m[oj]["early_rmse"] is not None and
                   m[o]["early_rmse"] - m[oj]["early_rmse"] >= 0.02 for m in main)
    c3 = ("J MATERIAL: goes to the ruler as a change to R-L02-3's estimator"
          if (js_wins("A", "A_J") or js_wins("B", "B_J")) else
          "J DROPPED: under 0.02 early RMSE gain on some seed; the gated estimator stands")
    return {"C1": c1, "C2": c2, "C3": c3}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    a = ap.parse_args(argv)
    fresh = _dt.date.fromisoformat(a.run_on).toordinal() + 1
    pl = plants()
    if not all(pl.values()):
        print(json.dumps({"plants": pl, "verdict": "PLANTS FAILED: no result is read"}))
        return 1
    seeds = R24["seeds"]["fixed"] + [fresh]
    per_seed = [{w: run_world(s, wi, w) for wi, w in enumerate(WORLD_NAMES)} for s in seeds]
    res = {"run_on": a.run_on, "seeds": seeds, "plants": pl, "per_seed": per_seed,
           "verdict": verdict(per_seed), "R24": R24,
           "design": {"cells": CELLS, "reps": REPS, "step": STEP, "floor": FLOOR, "v": V}}
    from adaptive_apex.governance import gate_report
    OUT.mkdir(parents=True, exist_ok=True)
    path = gate_report.write_record(json.dumps(res, indent=1, sort_keys=True) + "\n",
                                    str(OUT / f"mc_cl722_p1_{a.run_on}.json"))
    print(json.dumps({"verdict": res["verdict"], "plants": pl, "record": str(path)}))
    for s, r in zip(seeds, per_seed):
        for w in WORLD_NAMES:
            print(s, w, r[w]["passes"], "  ".join(
                f"{o}={r[w][o]['life_rmse']:.3f}/{r[w][o]['flip_rate']:.3f}/{r[w][o]['move_p90']:.3f}"
                for o in OPTIONS), "zlow", r[w]["z_low_early"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
