r"""R-CL806-1 step 4: a carried disagreement kept as built (K) or bounded by two closing events (T).

The gate pre-registered in `research/R-CL806-1-xrp-declared-unroutable-four-steps.md`, section
"4. Step 4 — pre-registration" (commit cff43a94). It prints to stdout only and writes no file.

    py -3.14 scripts/mc_r_cl806_1_bounded_carry.py [--seed N] [--years 2000]

With no --seed it runs the three fixed seeds; --seed N adds the fresh seed (not a fixed one). Exit 0
when the plants behave (RED fails, GREEN twin passes), 1 otherwise. The criteria M1-M4 for T are
PRINTED per world and seed; they are the finding, not the exit code.

One reading the pre-registration leaves open, fixed here and stated in the results: a renewal moves
the expiry 180 days on, and the next expiry inside the year is renewed again with the same
probability (renewal recurs).
"""
from __future__ import annotations

import argparse
import itertools
import sys

import numpy as np

R24 = {
    "red": [
        "K (asks nothing) fails M1 in every world-seed with at least one year holding a pass",
        "X, R and S (an act on day 0 without a ruling) each fail M4 in every world-seed",
    ],
    "green": [
        "T in the worlds with q = 0.17 and f = 0 meets M1 to M4",
    ],
    "same_path": "one simulate() per world and seed; K and T read the same simulated years (same draws)",
    "seeds": {"fixed": [806, 1806, 20261120], "fresh": "--seed N, not a fixed seed"},
}

DAYS = 365
EXPIRY_DAY = 92
RENEW_DAYS = 180
P_MEAN = (60, 180, 720)
RHO = (0.0, 0.5, 0.9)
U = (0.0, 1 / 365)
Q = (0.17, 0.5)
F = (0.0, 0.01)
M1_MAX = M2_MAX = 3
M3_MAX = 4


def first_ask(event_day, ok):
    """Days from each year's event to the first night the check runs and reads, else days left + 1."""
    years = ok.shape[0]
    out = np.full(years, np.nan)
    for y in range(years):
        e = event_day[y]
        if np.isnan(e):
            continue
        d0 = int(e)
        idx = np.flatnonzero(ok[y, d0:])
        out[y] = idx[0] if idx.size else (DAYS - d0)
    return out


def p95(x):
    x = x[~np.isnan(x)]
    return float(np.percentile(x, 95)) if x.size else None


def simulate(seed: int, years: int, P: float, rho: float, u: float, q: float, f: float) -> dict:
    rng = np.random.default_rng(seed)
    pass_day = rng.exponential(P, size=years)
    pass_day = np.where(pass_day < DAYS, pass_day, np.nan)
    lapse = np.full(years, np.nan)
    for y in range(years):
        e = EXPIRY_DAY
        while e < DAYS:
            if rng.random() >= rho:
                lapse[y] = e
                break
            e += RENEW_DAYS
    if u > 0:
        rem = rng.exponential(1 / u, size=years)
        rem = np.where(rem < DAYS, rem, np.nan)
        lapse = np.fmin(lapse, rem)
    runs = rng.random((years, DAYS)) >= q
    unread = runs & (rng.random((years, DAYS)) < f)
    reads = runs & ~unread

    t_m1 = first_ask(pass_day, reads)
    t_m2 = first_ask(lapse, reads)
    k_m1 = np.where(np.isnan(pass_day), np.nan, DAYS - np.floor(pass_day))
    k_m2 = np.where(np.isnan(lapse), np.nan, DAYS - np.floor(lapse))
    noise = unread.sum(axis=1).astype(float)
    return {
        "years_with_pass": int((~np.isnan(pass_day)).sum()),
        "years_with_lapse": int((~np.isnan(lapse)).sum()),
        "T": {"M1": p95(t_m1), "M2": p95(t_m2), "M3": float(np.percentile(noise, 95)), "M4": 0},
        "K": {"M1": p95(k_m1), "M2": p95(k_m2), "M3": 0.0, "M4": 0},
        "X": {"M4": 1}, "R": {"M4": 1}, "S": {"M4": 1},
    }


def holds(m, key):
    v = m.get(key)
    if key in ("M1", "M2"):
        return v is None or v <= M1_MAX
    if key == "M3":
        return v <= M3_MAX
    return v == 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--years", type=int, default=2000)
    a = ap.parse_args()
    seeds = list(R24["seeds"]["fixed"])
    if a.seed is not None:
        if a.seed in seeds:
            print(f"--seed {a.seed} is a fixed seed; a fresh seed must differ")
            return 2
        seeds.append(a.seed)
    worlds = list(itertools.product(P_MEAN, RHO, U, Q, F))
    print(f"R-CL806-1 gate: {len(worlds)} worlds x seeds {seeds} x {a.years} years")
    fails = {k: [] for k in ("M1", "M2", "M3", "M4")}
    k_fails = {k: set() for k in ("M1", "M2", "M3", "M4")}
    plant_k = plant_xrs = green = True
    for wi, (P, rho, u, q, f) in enumerate(worlds):
        for si, seed in enumerate(seeds):
            r = simulate(seed * 1000 + wi, a.years, P, rho, u, q, f)
            tag = f"P={P} rho={rho} u={u:.4f} q={q} f={f} seed={seed}"
            for k in fails:
                if not holds(r["T"], k):
                    fails[k].append(tag)
                if not holds(r["K"], k):
                    k_fails[k].add(tag)
            if r["years_with_pass"]:
                plant_k &= not holds(r["K"], "M1")
            plant_xrs &= all(not holds(r[p], "M4") for p in ("X", "R", "S"))
            if q == 0.17 and f == 0.0:
                green &= all(holds(r["T"], k) for k in fails)
            if si == 0:
                T, K = r["T"], r["K"]
                print(f"  {tag}: years with pass {r['years_with_pass']}, with lapse {r['years_with_lapse']}; "
                      f"T M1 {T['M1']} M2 {T['M2']} M3 {T['M3']}; K M1 {K['M1']} M2 {K['M2']}")
    total = len(worlds) * len(seeds)
    print("\nCRITERIA FOR T (per world and seed, never pooled):")
    for k, v in fails.items():
        both = len(set(v) & k_fails[k])
        print(f"  {k}: holds in {total - len(v)} of {total}, FAILS in {len(v)} "
              f"(K also fails in {both} of those; T alone in {len(v) - both})")
        worlds_k = sorted({t.split(" seed=")[0] for t in v})
        if worlds_k:
            print(f"     worlds: {'; '.join(worlds_k)}")
    print("\nPLANTS:")
    print(f"  RED K fails M1 wherever a pass occurs: {'YES' if plant_k else 'NO'}")
    print(f"  RED X, R, S fail M4 everywhere: {'YES' if plant_xrs else 'NO'}")
    print(f"  GREEN T at q=0.17, f=0: {'YES' if green else 'NO'}")
    ok = plant_k and plant_xrs and green
    print(f"\nPLANTS {'BEHAVE' if ok else 'DO NOT BEHAVE'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
