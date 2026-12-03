"""CL-401 / R-CL401-1 step 4: the gate of the pre-registration at 861198cb (research/R-F115-basket-paper-route.md,
"Step 4 — pre-registration of the cadence simulation"). Session A1, 2026-12-03.

Simulates a bucket basket's cadences (BH, M21 on each of its 21 phases, TR21, D1) on worlds carrying the step-3
calibration, and applies the pre-registered plants (P1-P4) and rules (R1-R3) exactly as written there. Research
only: it writes one record through the governed writer and touches no store.

    py -3.14 scripts/mc_cl401_basket_cadence.py [--seed N ...] [--write artifacts/mc_cl401_basket_cadence/run1.json]
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import prereg_feasibility as PF  # noqa: E402

R24 = {
    "red": ["P1 the plant cell (relative AR share 0.6) of each class reads mean (TR21 - BH) Sharpe >= +0.02"],
    "green": ["P2 the no-reversion cell (share 0) of each class reads mean (TR21 - BH) Sharpe < +0.02"],
    "same_path": "the same world generator, policies and Sharpe over the same N, bars and cost; only the "
                 "transitory share differs (0.6 against 0)",
    "seeds": {"fixed": [401, 20261203], "fresh": "int(\"861198cb\", 16), the pre-registration's commit"},
}

PREREG = "861198cb"
WORLDS, BARS, MIN_WORLDS = 300, 900, 200
DRIFT, PHI_U, PHASES = 3e-4, 0.9, 21
MATERIAL = 0.02
CLASSES = {  # factor sd, relative sd, calibrated share, N, side cost, annualisation (step 3; step 1)
    "crypto": dict(fsd=0.03752111940130974, rsd=0.02974042495301564, share=0.22053006501901223, n=41,
                   side=0.008, ann=365.0),
    "equity": dict(fsd=0.010694200155517995, rsd=0.015347371513073901, share=0.24310431770242552, n=70,
                   side=0.000551, ann=252.0),
}
CELLS = {"calibrated": None, "no_reversion": 0.0, "plant": 0.6}


def world(rng, c, share):
    """Member log returns (W, T, N): factor + change in relative log price (random walk + AR(1) part)."""
    W, T, N = WORLDS, BARS, c["n"]
    rel2 = c["rsd"] ** 2
    a = math.sqrt((1.0 - share) * rel2)
    vu = share * rel2 / (2.0 * (1.0 - PHI_U))
    b = math.sqrt(vu * (1.0 - PHI_U ** 2))
    f = rng.normal(DRIFT, c["fsd"], size=(W, T, 1))
    p = rng.normal(0.0, 1.0, size=(W, T, N)) * a
    e = rng.normal(0.0, 1.0, size=(W, T, N)) * b
    u = np.empty((W, T + 1, N))
    u[:, 0] = rng.normal(0.0, 1.0, size=(W, N)) * math.sqrt(vu)
    for t in range(T):
        u[:, t + 1] = PHI_U * u[:, t] + e[:, t]
    return f + p + np.diff(u, axis=1)


def _ends(r, side):
    r[..., 0] = (1 + r[..., 0]) * (1 - side) - 1
    r[..., -1] = (1 + r[..., -1]) * (1 - side) - 1
    return r


def bh(g, side):
    v = np.cumprod(g, axis=1).mean(2)                       # (W, T) value of 1/N held
    r = np.concatenate([v[:, :1] - 1, v[:, 1:] / v[:, :-1] - 1], axis=1)
    wend = np.cumprod(g, axis=1)[:, -1]
    return _ends(r, side), (wend / wend.sum(1, keepdims=True)).max(1)


def m21_phases(g, side):
    W, T, N = g.shape
    w = np.full((W, PHASES, N), 1.0 / N)
    out = np.empty((W, PHASES, T))
    ph = np.arange(PHASES)
    for t in range(T):
        x = w * g[:, t][:, None, :]
        R = x.sum(-1) - 1.0
        w = x / (1.0 + R)[..., None]
        if t + 1 < T:
            due = ((t + 1 - ph) % PHASES == 0)[None, :]
            tc = np.where(due, side * np.abs(w - 1.0 / N).sum(-1), 0.0)
            R = (1 + R) * (1 - tc) - 1
            w = np.where(due[..., None], 1.0 / N, w)
        out[:, :, t] = R
    return _ends(out, side)


def tr21(g, side):
    W, T, N = g.shape
    h = np.full((W, PHASES, N), 1.0 / N / PHASES)
    out = np.empty((W, T))
    for t in range(T):
        before = h.sum((1, 2))
        h = h * g[:, t][:, None, :]
        after = h.sum((1, 2))
        if t + 1 < T:
            k = t % PHASES
            v = h[:, k].sum(-1)
            tc = side * np.abs(h[:, k] - (v / N)[:, None]).sum(-1)
            h[:, k] = ((v - tc) / N)[:, None]
            after = after - tc
        out[:, t] = after / before - 1
    w = h.sum(1)
    return _ends(out, side), (w / w.sum(1, keepdims=True)).max(1)


def d1(g, side):
    N = g.shape[2]
    R = g.mean(2) - 1.0
    turn = np.abs(g / (N * (1 + R))[..., None] - 1.0 / N).sum(2)
    return _ends((1 + R) * (1 - side * turn) - 1, side)


def sharpe(r, ann):
    return r.mean(-1) / r.std(-1, ddof=1) * math.sqrt(ann)


def cell(seed, cls, share):
    c = CLASSES[cls]
    rng = np.random.default_rng(seed)
    g = np.exp(world(rng, c, share))
    rb, wb = bh(g, c["side"])
    rt, wt = tr21(g, c["side"])
    rm = m21_phases(g, c["side"])
    rd = d1(g, c["side"])
    s_bh, s_tr, s_d1 = sharpe(rb, c["ann"]), sharpe(rt, c["ann"]), sharpe(rd, c["ann"])
    s_m = sharpe(rm, c["ann"])                                  # (W, 21)
    return {"worlds": int(g.shape[0]), "share": share,
            "sharpe": {"BH": float(s_bh.mean()), "TR21": float(s_tr.mean()), "D1": float(s_d1.mean()),
                       "M21_phase_mean": float(s_m.mean()), "M21_phase0": float(s_m[:, 0].mean())},
            "TR21_minus_BH": float((s_tr - s_bh).mean()),
            "TR21_minus_BH_share_positive": float((s_tr > s_bh).mean()),
            "D1_minus_BH": float((s_d1 - s_bh).mean()),
            "TR21_minus_M21_phase_mean": float((s_tr - s_m.mean(1)).mean()),
            "M21_phase_spread": float((s_m.max(1) - s_m.min(1)).mean()),
            "max_weight_x_1_over_N": {"BH": float(wb.mean() * c["n"]), "TR21": float(wt.mean() * c["n"])}}


def run(seed):
    res = {}
    for i, cls in enumerate(CLASSES):
        for j, (name, sh) in enumerate(CELLS.items()):
            share = CLASSES[cls]["share"] if sh is None else sh
            res[f"{cls}_{name}"] = cell(seed * 10 + i * 3 + j, cls, share)
    plants = {}
    for cls in CLASSES:
        plants[f"P1_{cls}"] = res[f"{cls}_plant"]["TR21_minus_BH"] >= MATERIAL
        plants[f"P2_{cls}"] = res[f"{cls}_no_reversion"]["TR21_minus_BH"] < MATERIAL
        for name in CELLS:
            plants[f"P3_{cls}_{name}"] = abs(res[f"{cls}_{name}"]["TR21_minus_M21_phase_mean"]) <= 0.01
    plants["P4_crypto"] = res["crypto_no_reversion"]["D1_minus_BH"] <= 0
    void = not all(plants.values())
    r1 = {cls: (res[f"{cls}_calibrated"]["TR21_minus_BH"] >= -MATERIAL
                and res[f"{cls}_no_reversion"]["TR21_minus_BH"] >= -MATERIAL) for cls in CLASSES}
    r2 = any(res[f"{cls}_calibrated"]["M21_phase_spread"] >= MATERIAL for cls in CLASSES)
    verdict = None if void else {cls: ("TR21" if r2 else "M21") if r1[cls] else "BH" for cls in CLASSES}
    return {"seed": seed, "cells": res, "plants": plants, "void": void, "R1": r1, "R2": r2, "verdict": verdict}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--write", default="")
    a = ap.parse_args(argv)
    seeds = a.seed or (R24["seeds"]["fixed"] + [int(PREREG, 16)])
    names = ("crypto_calibrated", "crypto_no_reversion", "equity_calibrated", "equity_no_reversion")
    # read BEFORE any Sharpe is computed: each deciding input's count of simulated worlds, per seed
    feas = PF.require_inputs({n: PF.times_entry(WORLDS, minimum=MIN_WORLDS) for n in names})
    runs = [run(s) for s in seeds]
    verdicts = [json.dumps(r["verdict"], sort_keys=True) for r in runs]
    if any(r["void"] for r in runs):
        final = "VOID"
    elif len(set(verdicts)) > 1:
        final = "seed-dependent: (b-M21)"
    else:
        final = runs[0]["verdict"]
    out = {"gate": "mc_cl401_basket_cadence", "prereg": PREREG, "seeds": seeds, "feasibility": feas,
           "runs": runs, "R3_same_on_every_seed": len(set(verdicts)) == 1, "final": final}
    text = json.dumps(out, indent=1, sort_keys=True)
    if a.write:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text + "\n", a.write)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
