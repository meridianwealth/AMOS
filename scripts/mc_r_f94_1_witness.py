r"""R-F94-1 step 4: what creation charges a name whose vendor series carries per-bar error — kept as
built (C), the declared constant (B), or a quote witness that replaces Roll when it exists (G).

The gate pre-registered in `research/R-F94-1-roll-print-bounce-four-steps.md`, section
"4. Step 4 — pre-registration" (commit 7367afdf). It prints to stdout only and writes no file.

    py -3.14 scripts/mc_r_f94_1_witness.py [--seed N]

With no --seed it runs the three fixed seeds; --seed N adds the fresh seed (not a fixed one). Exit 0
when the plants behave (RED fails, GREEN twin passes), 1 otherwise. The criteria M1-M3 for G are
PRINTED per world and seed; they are the finding, not the exit code.

Every policy is computed on the SHIPPED primitives: `spread_estimate.roll_identification` (C's
Roll), `spread_estimate.quote_statistics` (G's p90), `cell_cost.ROLL_UPPER_Z` and
`cell_cost.MIN_QUOTE_SAMPLES`.

Readings the pre-registration leaves open, fixed here and stated in the results: each series is
scored on 50 cells (40 x 50 = 2,000 per world, as registered); the efficient walk and the bounce
sign and the vendor error are drawn per series; a cell's noise is drawn per cell; one
numpy Generator per (seed, world index), so every policy reads the same draws.
"""
from __future__ import annotations

import argparse
import itertools
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptive_apex.execution.spread_estimate import quote_statistics, roll_identification  # noqa: E402
from adaptive_apex.research.cell_cost import MIN_QUOTE_SAMPLES, ROLL_UPPER_Z  # noqa: E402

R24 = {
    "red": [
        "B (the 11.02 bps constant) fails M1 in every world with s = 30 or s = 87",
        "a planted G reading the MEDIAN of ONE sample drawn at s x 0.5, with no minimum count, "
        "fails M1 in the s = 87 worlds",
    ],
    "green": [
        "G meets M1 in the s = 87, e = 0, w = 1 world (Roll is right and the quote agrees)",
    ],
    "same_path": "one simulate() per world and seed; TRUE, C, B and G read the same draws",
    "seeds": {"fixed": [94, 1094, 20261120], "fresh": "--seed N, not a fixed seed"},
}

N_SERIES = 40
N_CLOSES = 7800
CELLS_PER_SERIES = 50
EFF_SD_BPS = 40.0
S_BPS = (5.0, 15.0, 30.0, 87.0)
E_BPS = (0.0, 43.2)
W = (0, 1)
N_QUOTES = 10
QUOTE_SIGMA = 0.3
CELL_NOISE_BPS = 5.0
FEES_BPS = 10.00
CONSTANT_BPS = 11.02
TOLL_MULT = 1.0
GROSS_31 = (-303.7, -296.9, -264.9, -257.7, -211.6, -211.6, -96.9, -49.3, -25.8, -24.3, -16.6,
            -2.7, 4.2, 4.5, 7.1, 7.1, 19.7, 19.7, 28.7, 29.5, 29.6, 36.2, 41.8, 41.9, 53.2, 64.0,
            66.7, 84.7, 92.5, 94.3, 95.7)
M1_MAX = 0.02
M2_RATIO = 0.5


def series(rng, s_bps: float, e_bps: float) -> list:
    eff = np.cumsum(rng.normal(0.0, EFF_SD_BPS / 1e4, N_CLOSES))
    sign = np.where(rng.random(N_CLOSES) < 0.5, 1.0, -1.0)
    obs = 1000.0 * np.exp(eff) * (1.0 + sign * (s_bps / 1e4) / 2.0)
    if e_bps > 0:
        obs = obs * (1.0 + rng.normal(0.0, e_bps / 1e4, N_CLOSES))
    return obs.tolist()


def charge_c(closes) -> float:
    ident = roll_identification(closes)
    if ident.identified:
        hi = float(ident.spread_bps) + ROLL_UPPER_Z * float(ident.spread_se_bps or 0.0)
        return max(FEES_BPS + hi, CONSTANT_BPS)
    return max(FEES_BPS, CONSTANT_BPS)


def charge_g(c_charge: float, quotes) -> float:
    if len(quotes) >= MIN_QUOTE_SAMPLES:
        return FEES_BPS + float(quote_statistics(quotes)["p90_spread_bps"])
    return c_charge


def charge_g_planted(c_charge: float, quotes) -> float:
    # RED plant: the median of whatever samples exist, no minimum count.
    if quotes:
        return FEES_BPS + float(quote_statistics(quotes)["median_spread_bps"])
    return c_charge


def simulate(seed: int, wi: int, s: float, e: float, w: int) -> dict:
    rng = np.random.default_rng(seed * 1000 + wi)
    true = FEES_BPS + s
    out = {k: {"fp": 0, "fk": 0} for k in ("TRUE", "C", "B", "G", "G_PLANT")}
    same_cg = True
    n = 0
    for _ in range(N_SERIES):
        closes = series(rng, s, e)
        quotes = (s * np.exp(rng.normal(0.0, QUOTE_SIGMA, N_QUOTES))).tolist() if w else []
        plant_q = [s * 0.5] if w else []
        c = charge_c(closes)
        g = charge_g(c, quotes)
        if not w and g != c:
            same_cg = False
        charges = {"TRUE": true, "C": c, "B": max(FEES_BPS, CONSTANT_BPS), "G": g,
                   "G_PLANT": charge_g_planted(c, plant_q)}
        gross = rng.choice(GROSS_31, CELLS_PER_SERIES) + rng.normal(0.0, CELL_NOISE_BPS, CELLS_PER_SERIES)
        for x in gross:
            n += 1
            for k, ch in charges.items():
                passed = x >= TOLL_MULT * ch
                if passed and x < true:
                    out[k]["fp"] += 1
                if not passed and x >= true:
                    out[k]["fk"] += 1
    res = {k: {"FP": v["fp"] / n, "FK": v["fk"] / n} for k, v in out.items()}
    res["M3_same"] = same_cg
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    a = ap.parse_args()
    seeds = list(R24["seeds"]["fixed"])
    if a.seed is not None:
        if a.seed in seeds:
            print(f"--seed {a.seed} is a fixed seed; a fresh seed must differ")
            return 2
        seeds.append(a.seed)
    worlds = list(itertools.product(S_BPS, E_BPS, W))
    red_b = red_plant = green = True
    g_m1 = g_m2 = g_m3 = True
    print("seed  s   e    w | FP:  C      B      G     | FK:  C      B      G     TRUE | M1 M2 M3")
    for seed in seeds:
        for wi, (s, e, w) in enumerate(worlds):
            r = simulate(seed, wi, s, e, w)
            m1 = r["G"]["FP"] <= M1_MAX
            m2_judged = (w == 1 and e > 0 and s <= 30.0)
            m2 = (r["G"]["FK"] <= M2_RATIO * r["C"]["FK"]) if m2_judged else None
            m3 = r["M3_same"] if w == 0 else None
            g_m1 &= m1
            if m2 is not None:
                g_m2 &= m2
            if m3 is not None:
                g_m3 &= m3
            if s in (30.0, 87.0) and r["B"]["FP"] <= M1_MAX:
                red_b = False
            if s == 87.0 and w == 1 and r["G_PLANT"]["FP"] <= M1_MAX:
                red_plant = False
            if s == 87.0 and e == 0.0 and w == 1 and not m1:
                green = False
            fmt = lambda v: "-" if v is None else ("ok" if v else "FAIL")  # noqa: E731
            print(f"{seed:<5} {s:<4g} {e:<4g} {w} | {r['C']['FP']:.4f} {r['B']['FP']:.4f} {r['G']['FP']:.4f}"
                  f" | {r['C']['FK']:.4f} {r['B']['FK']:.4f} {r['G']['FK']:.4f} {r['TRUE']['FK']:.4f}"
                  f" | {fmt(m1)} {fmt(m2)} {fmt(m3)}")
    print()
    print(f"G across all worlds and seeds: M1 {'HOLDS' if g_m1 else 'FAILS'}, "
          f"M2 {'HOLDS' if g_m2 else 'FAILS'}, M3 {'HOLDS' if g_m3 else 'FAILS'}")
    print(f"RED  B fails M1 at s = 30 and 87 everywhere: {'yes' if red_b else 'NO'}")
    print(f"RED  planted G (median of one sample at s x 0.5) fails M1 at s = 87: {'yes' if red_plant else 'NO'}")
    print(f"GREEN G meets M1 at s = 87, e = 0, w = 1: {'yes' if green else 'NO'}")
    ok = red_b and red_plant and green
    print("plants:", "BEHAVE" if ok else "DO NOT BEHAVE")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
