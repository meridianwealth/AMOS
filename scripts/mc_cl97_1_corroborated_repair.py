"""R-CL97-1 gate (F18 / CL-97, session A2, 2026-12-02): may the neighbour rule
ALTER a daily series, and only where the instrument's own 1h reading refutes
the print?

PRE-REGISTERED in research/R-CL97-1-bad-print-alter.md, "Step 4 -
pre-registration" (commit 593adf9b), before this file existed. Worlds W0-W5,
options A (refute-gated, previous close), B (watch), C (every flagged one-bar
spike); criteria C1-C4 and the RED plant are read from that section and not
changed here.

    py -3.14 scripts/mc_cl97_1_corroborated_repair.py [--seed N] [--series 40]

Deterministic: numpy Generator on the seed; no clock. Prints one JSON verdict.

Form correction, 2026-12-02: this gate first landed in the same commit as its
results (dec83fed), which `tools/ask_readiness.py` refuses (G1: a gate is
committed alone, after the pre-registration and before any scored run). It is
recommitted alone here, logic unchanged, and both seeds are re-run on it.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from adaptive_apex.research.outlier_policy import load_policy, scan_with_policy  # noqa: E402

R24 = {
    "red": ["option C alters a planted REAL move in W2 or W5 (the store's NOK.US case)"],
    "green": ["W0, the clean twin: option A alters no bar"],
    "seeds": {"fixed": [20261202], "fresh": "--seed (20261203 pre-registered)"},
}
BARS = 2000
PLANTS = 3
SHAPE = 0.8          # share of the jump the next bar must undo (step 3, refinement 4)
REFUTE = 0.5         # the 1h reading refutes below this share of the jump (refinement 3)
SENSITIVITY = (1 / 3, 2 / 3)


def _returns(rng, sd):
    # Student-t(4) scaled to sd: var of t4 is 2
    return rng.standard_t(4, BARS) * sd / math.sqrt(2.0)


def _plant_idx(rng, lo=30, hi=BARS - 30):
    idx = set()
    while len(idx) < PLANTS:
        i = int(rng.integers(lo, hi))
        if all(abs(i - j) > 60 for j in idx):
            idx.add(i)
    return sorted(idx)


def world(rng, kind, sd=0.02):
    """-> (true_px, daily_px, h1_day_returns (list, None where uncovered), real_idx, glitch_idx)"""
    r = _returns(rng, sd)
    real, glitch = [], []
    if kind in ("W2", "W5"):
        lo_hi = (0.02, 0.06) if kind == "W5" else (0.3, 1.5)
        for i in _plant_idx(rng):
            s = rng.uniform(*lo_hi) * (1 if rng.random() < 0.5 else -1)
            r[i] += s
            r[i + 1] -= s
            real.append(i)
    true_px = 100.0 * np.exp(np.cumsum(r))
    daily = true_px.copy()
    if kind in ("W1", "W3", "W4"):
        for i in _plant_idx(rng):
            s = rng.uniform(0.3, 1.5) * (1 if rng.random() < 0.5 else -1)
            daily[i] = true_px[i] * math.exp(s)
            glitch.append(i)
    src = daily if kind == "W3" else true_px
    noise = rng.normal(0.0, 0.1 * sd, BARS)
    h1 = [None] + [math.log(src[i] / src[i - 1]) + noise[i] for i in range(1, BARS)]
    if kind == "W4":
        h1 = [None] * 1000 + h1[1000:]
    return true_px, daily, h1, real, glitch


def repair(daily, h1, policy, option, refute=REFUTE):
    """The option applied to one daily series -> (repaired, altered indices)."""
    px = list(map(float, daily))
    if option == "B":
        return px, []
    scan = scan_with_policy(px, policy)
    altered = []
    out = list(px)
    for e in scan.exclusions:
        i = e.index
        if i < 1 or i + 1 >= len(px) or px[i - 1] <= 0 or px[i] <= 0 or px[i + 1] <= 0:
            continue
        up = math.log(px[i] / px[i - 1])
        back = math.log(px[i + 1] / px[i])
        if up == 0 or -back / up < SHAPE:
            continue
        if option == "A":
            x = h1[i] if h1 is not None else None
            if x is None:
                continue
            refuted = abs(x) < refute * abs(up) or x * up < 0
            if not refuted:
                continue
        out[i] = out[i - 1]          # previous close: no new price that day
        altered.append(i)
    return out, altered


def reversal_sharpe(px):
    r = np.diff(np.log(np.asarray(px, dtype=float)))
    pnl = -np.sign(r[:-1]) * r[1:]
    sd = pnl.std(ddof=1)
    return float(pnl.mean() / sd * math.sqrt(252)) if sd > 0 else 0.0


def run(seed, n_series):
    policy = load_policy(".")
    rng = np.random.default_rng(seed)
    kinds = ["W0", "W1", "W2", "W3", "W4", "W5"]
    opts = {"A": REFUTE, "C": None, "B": None}
    res = {k: {o: {"altered": 0, "real_altered": 0, "glitch": 0, "glitch_repaired": 0,
                   "sharpe_err": []} for o in list(opts) + [f"A@{t:.3f}" for t in SENSITIVITY]}
           for k in kinds}
    for k in kinds:
        for _ in range(n_series):
            true_px, daily, h1, real, glitch = world(rng, k, 0.0005 if k == "W5" else 0.02)
            s_true = reversal_sharpe(true_px)
            runs = [("A", "A", REFUTE), ("B", "B", None), ("C", "C", None)]
            runs += [(f"A@{t:.3f}", "A", t) for t in SENSITIVITY]
            for name, opt, t in runs:
                rep, alt = repair(daily, h1, policy, opt, t if t is not None else REFUTE)
                cell = res[k][name]
                cell["altered"] += len(alt)
                cell["real_altered"] += sum(1 for i in alt if i in real or (k == "W3" and i in glitch))
                cell["glitch"] += len(glitch)
                cell["glitch_repaired"] += sum(1 for i in alt if i in glitch) if k != "W3" else 0
                cell["sharpe_err"].append(abs(reversal_sharpe(rep) - s_true))
    for k in kinds:
        for o, cell in res[k].items():
            cell["sharpe_err"] = round(float(np.mean(cell["sharpe_err"])), 6)
            g = cell["glitch"]
            cell["repaired_share"] = round(cell["glitch_repaired"] / g, 4) if g and k != "W3" else None
    A, B, C = (lambda k: res[k]["A"]), (lambda k: res[k]["B"]), (lambda k: res[k]["C"])
    verdict = {
        "C1_A_alters_no_real_or_replicated": all(A(k)["altered"] == 0 for k in ("W2", "W3", "W5")),
        "C2_A_repairs_90pct_W1": (A("W1")["repaired_share"] or 0) >= 0.90,
        "C3_A_sharpe_err_below_B_W1_W4": all(A(k)["sharpe_err"] < B(k)["sharpe_err"] for k in ("W1", "W4")),
        "C4_A_alters_nothing_in_W0": A("W0")["altered"] == 0,
        "PLANT_RED_C_alters_real": C("W2")["real_altered"] > 0 or C("W5")["real_altered"] > 0,
    }
    ok = all(verdict.values())
    return {"seed": seed, "series": n_series, "verdict": "GREEN" if ok else "RED",
            "criteria": verdict, "R24": R24, "results": res}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--series", type=int, default=40)
    a = ap.parse_args(argv)
    out = run(a.seed, a.series)
    print(json.dumps(out, sort_keys=True))
    return 0 if out["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
