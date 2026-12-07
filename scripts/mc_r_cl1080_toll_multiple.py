"""F10 / CL-1080 -- the gate for R-CL1080's pre-registration
(research/R-CL1080-toll-multiple-heldout.md section 4, committed at 37f2ab4f
before this file).

Does the confirmatory read the pre-registration declares have the size and
power to decide whether the toll multiple 2.0 (or 3.0) separates and pays on
held-out replays, and does it refuse the harm world? WORLDS (W0, W0b, W1, W2,
W3) and CRITERIA (C1-C5) are the pre-registration's, carried in R24 below;
every figure is the note's, chosen a priori or derived there with its reason.

* x (the gate's development ratio) lognormal, log-median ln X_MED, log-sd
  X_LOGSD, redrawn below X_FLOOR. y = mu(x) + Y_SCALE * t(Y_DF).
* T1 one-sided Mann-Whitney y(x >= M) > y(X_FLOOR <= x < M); T2 one-sided exact
  sign test P(y > 1) > 0.5 on x >= M; T3 one-sided Mann-Whitney y(x >= M_ALT) >
  y(M <= x < M_ALT); each at ALPHA, with the materiality gaps.
* N: the smallest of N_GRID at which C1-C5 hold on both fixed seeds.

Synthetic only: reads no store, writes only the record named by --out (a
scratch path), never the wall clock. Run after this file's own commit.

Usage:
    py -3.14 scripts/mc_r_cl1080_toll_multiple.py --out OUT.json [--worlds 1000] [--seed S]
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
from scipy.stats import binomtest, mannwhitneyu  # noqa: E402

R24 = {
    "red": ["W2 harm: the multiple removes the winners; T1 must NOT reject and the verdict must not read SUPPORTED (C5)",
            "W0 / W0b size: no link from x to y, and a kept median exactly at cost; T1 and T2 reject at most SIZE_BOUND (C1, C2, C3)"],
    "green": ["W1 power: removed cells at 0.35x cost, kept at 2.25x (step 1's medians); T1 and T2 each reject at least POWER (C4)"],
    "same_path": "every world draws x by draw_x and y by mu(x) + noise into the same tests() and the same criteria(); only mu differs",
    "seeds": {"fixed": [1080, 20261207], "fresh": "20261208, passed with --seed, reported and not judged"},
    "PREREG": "37f2ab4f", "SEEDS": (1080, 20261207), "N_WORLDS": 1000,
    "X_MED": 2.15, "X_LOGSD": 0.77, "X_FLOOR": 1.0, "Y_SCALE": 2.9, "Y_DF": 3,
    "M": 2.0, "M_ALT": 3.0, "ALPHA": 0.0167, "SIZE_BOUND": 0.07, "POWER": 0.80,
    "N_GRID": (30, 45, 60, 90, 120), "MATERIAL_GAP": 0.5, "MATERIAL_KEPT": 1.0,
    "MU_W0": 0.82, "MU_W0B": 1.0, "MU_LOW": 0.35, "MU_HIGH": 2.25,
    "MU_W3": (0.35, 0.31, 2.93), "CONFIRM_FROM": "2026-12-08",
}

WORLDS = {
    "W0": lambda x: np.full_like(x, R24["MU_W0"]),
    "W0b": lambda x: np.full_like(x, R24["MU_W0B"]),
    "W1": lambda x: np.where(x >= R24["M"], R24["MU_HIGH"], R24["MU_LOW"]),
    "W2": lambda x: np.where(x >= R24["M"], R24["MU_LOW"], R24["MU_HIGH"]),
    "W3": lambda x: np.where(x >= R24["M_ALT"], R24["MU_W3"][2],
                             np.where(x >= R24["M"], R24["MU_W3"][1], R24["MU_W3"][0])),
}


def draw_x(rng, n):
    x = np.exp(math.log(R24["X_MED"]) + R24["X_LOGSD"] * rng.standard_normal(n))
    bad = x < R24["X_FLOOR"]
    while bad.any():
        x[bad] = np.exp(math.log(R24["X_MED"]) + R24["X_LOGSD"] * rng.standard_normal(bad.sum()))
        bad = x < R24["X_FLOOR"]
    return x


def _mw(a, b):
    if len(a) == 0 or len(b) == 0:
        return 1.0
    return float(mannwhitneyu(a, b, alternative="greater").pvalue)


def tests(x, y):
    """The read's three tests and the verdict, exactly as section 4.1 states."""
    m, ma, al = R24["M"], R24["M_ALT"], R24["ALPHA"]
    kept, removed = y[x >= m], y[x < m]
    p1 = _mw(kept, removed)
    gap1 = (float(np.median(kept)) - float(np.median(removed))) if len(kept) and len(removed) else -math.inf
    p2 = float(binomtest(int((kept > 1.0).sum()), len(kept), 0.5, alternative="greater").pvalue) \
        if len(kept) else 1.0
    kmed = float(np.median(kept)) if len(kept) else -math.inf
    hi, mid = y[x >= ma], y[(x >= m) & (x < ma)]
    p3 = _mw(hi, mid)
    gap3 = (float(np.median(hi)) - float(np.median(mid))) if len(hi) and len(mid) else -math.inf
    t1 = p1 < al and gap1 >= R24["MATERIAL_GAP"]
    t2 = p2 < al and kmed >= R24["MATERIAL_KEPT"]
    t3 = p3 < al and gap3 >= R24["MATERIAL_GAP"]
    return {"t1_reject": p1 < al, "t2_reject": p2 < al, "t3_reject": p3 < al,
            "supported": t1 and t2, "alt_supported": t1 and t2 and t3, "gap1": gap1, "kept_med": kmed}


def run_cell(rng, world, n, n_worlds):
    acc = {"t1_reject": 0, "t2_reject": 0, "t3_reject": 0, "supported": 0, "alt_supported": 0}
    gaps = []
    for _ in range(n_worlds):
        x = draw_x(rng, n)
        y = WORLDS[world](x) + R24["Y_SCALE"] * rng.standard_t(R24["Y_DF"], size=n)
        r = tests(x, y)
        for k in acc:
            acc[k] += bool(r[k])
        gaps.append(r["gap1"])
    out = {k: v / n_worlds for k, v in acc.items()}
    out["median_gap1"] = float(np.median([g for g in gaps if math.isfinite(g)])) if gaps else None
    return out


def criteria(cells):
    sb, pw = R24["SIZE_BOUND"], R24["POWER"]
    return {
        "C1": cells["W0"]["t1_reject"] <= sb,
        "C2": cells["W0"]["t2_reject"] <= sb,
        "C3": cells["W0b"]["t2_reject"] <= sb,
        "C4": cells["W1"]["t1_reject"] >= pw and cells["W1"]["t2_reject"] >= pw,
        "C5": cells["W2"]["t1_reject"] <= sb and cells["W2"]["supported"] <= sb,
    }


def run_seed(seed, n_worlds):
    out = {}
    for n in R24["N_GRID"]:
        rng = np.random.default_rng([seed, n])
        cells = {w: run_cell(rng, w, n, n_worlds) for w in WORLDS}
        out[n] = {"cells": cells, "criteria": criteria(cells)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--worlds", type=int, default=R24["N_WORLDS"])
    ap.add_argument("--seed", type=int, help="a fresh seed, reported and not judged")
    a = ap.parse_args(argv)
    seeds = list(R24["SEEDS"]) + ([a.seed] if a.seed is not None else [])
    res = {str(s): run_seed(s, a.worlds) for s in seeds}
    chosen = None
    for n in R24["N_GRID"]:
        if all(all(res[str(s)][n]["criteria"].values()) for s in R24["SEEDS"]):
            chosen = n
            break
    record = {"kind": "mc_r_cl1080_toll_multiple", "prereg": R24["PREREG"],
              "worlds": a.worlds, "seeds": seeds,
              "results": {s: {str(n): v for n, v in r.items()} for s, r in res.items()},
              "n_chosen": chosen,
              "verdict": ("READ RUNS at N = %d" % chosen) if chosen
              else "NO N in the grid meets C1-C5 on both fixed seeds: the confirmatory read is NOT run"}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(record, indent=1, default=str) + "\n", a.out)
    for s in seeds:
        for n in R24["N_GRID"]:
            c = res[str(s)][n]
            print(s, n, {k: int(v) for k, v in c["criteria"].items()},
                  {w: (round(v["t1_reject"], 3), round(v["t2_reject"], 3), round(v["t3_reject"], 3),
                       round(v["supported"], 3)) for w, v in c["cells"].items()}, flush=True)
    print(record["verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
