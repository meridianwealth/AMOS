"""F03 / CL-814, R-CL814-2: how the one re-check of a legacy pass attributes a
fail to the fill. P0 (as built), P1 (the pair, whole verdict), P3 (door by
door), P3L (door by door on the pass's own legacy doors) and P2 (a Sharpe
shift of k standard errors), break-tested against addendum 665's own case.

    py -3.14 scripts/mc_cl814_2_attributable_pair.py [--seed N] [--rows 50000]

PRE-REGISTERED in research/R-CL814-2-attributable-pair.md, "Step 4 -
pre-registration" (fd123bbd), before this file was written. The world, the
policies, criteria C1-C4, the plants and the decision rule are that section's;
nothing here may differ from it. Prints to stdout only and writes no file.

THE WORLD (grade E: a proxy of the judge), in door-margin units (1 = one
holdout standard error):
  close  c_j = mu_j + e_j          mu_j ~ N(0.5, 1), e_j ~ N(0, 1), shared
  fill   f_j = c_j - a_j*d - h_j   a_j ~ U(0.5, 1.5), h_j ~ N(0, 0.2^2)
  family NONE d = 0 (50%), SMALL d ~ U(0, 0.3) (30%), GAP d ~ U(0.5, 1.5) (20%)
  legacy pass: all four legacy c_j >= 0
  today, drift D: legacy thresholds D*b_j, b_j ~ U(0, 1); a new door
  (D > 0) with g_c = nu + e, nu ~ N(1, 1), g_f = g_c - a*d - h, threshold 2D
  truth T665: some legacy f_j < 0; null: mu_4 < 0
"""

from __future__ import annotations

import argparse
import math
import random

LEGACY = 4                      # kc1, kc2, kc3, KC4 (door index 3 is KC4)
DRIFTS = (0.0, 0.3, 0.6, 1.0)
FIXED_SEEDS = (8142, 1120, 20261120)
POLICIES = ("P0", "P1", "P3", "P3L", "P2_k0.5", "P2_k1", "P2_k2", "ALL")
Z95 = 1.959963984540054

R24 = {
    "red": ["ALL fails C2 at D=0 (holds every pass)",
            "P0 fails C2 at D=0.6 (the drift hold step 1 measured)"],
    "green": ["P3L at D=0: recall 1.0 and false holds 0.0 (its rule IS T665 there)"],
    "same_path": "simulate()",
    "seeds": {"fixed": [8142, 1120, 20261120], "fresh": "--seed"},
}


def wilson(k: int, n: int):
    if n == 0:
        return (float("nan"), float("nan"), float("nan"))
    p = k / n
    d = 1 + Z95 ** 2 / n
    c = (p + Z95 ** 2 / (2 * n)) / d
    h = Z95 * math.sqrt(p * (1 - p) / n + Z95 ** 2 / (4 * n * n)) / d
    return (p, c - h, c + h)


def _d(rng) -> float:
    u = rng.random()
    if u < 0.5:
        return 0.0
    if u < 0.8:
        return rng.uniform(0.0, 0.3)
    return rng.uniform(0.5, 1.5)


def holds(c, f, t, gc, gf, tn, has_new) -> dict:
    """Which policies hold this legacy pass, read on today's judge."""
    close_pass = all(c[j] >= t[j] for j in range(LEGACY)) and (not has_new or gc >= tn)
    fill_pass = all(f[j] >= t[j] for j in range(LEGACY)) and (not has_new or gf >= tn)
    flip_l = any(c[j] >= t[j] and f[j] < t[j] for j in range(LEGACY))
    flip_n = has_new and gc >= tn and gf < tn
    shift = f[3] - c[3]
    return {"P0": not fill_pass,
            "P1": close_pass and not fill_pass,
            "P3": flip_l or flip_n,
            "P3L": flip_l,
            "P2_k0.5": shift <= -0.5, "P2_k1": shift <= -1.0, "P2_k2": shift <= -2.0,
            "ALL": True}


def simulate(drift: float, seed: int, rows: int) -> dict:
    """One (D, seed) cell: per policy, holds among T665 and among the rest,
    and the nulls left unheld."""
    rng = random.Random(f"{seed}|{drift}")
    has_new = drift > 0
    out = {p: {"held_t": 0, "held_f": 0, "unheld": 0, "unheld_null": 0}
           for p in POLICIES}
    n_t = n_f = n_pass = n_null = 0
    for _ in range(rows):
        mu = [rng.gauss(0.5, 1.0) for _ in range(LEGACY)]
        e = [rng.gauss(0.0, 1.0) for _ in range(LEGACY)]
        c = [mu[j] + e[j] for j in range(LEGACY)]
        d = _d(rng)
        a = [rng.uniform(0.5, 1.5) for _ in range(LEGACY)]
        h = [rng.gauss(0.0, 0.2) for _ in range(LEGACY)]
        f = [c[j] - a[j] * d - h[j] for j in range(LEGACY)]
        b = [rng.uniform(0.0, 1.0) for _ in range(LEGACY)]
        nu, en = rng.gauss(1.0, 1.0), rng.gauss(0.0, 1.0)
        an, hn = rng.uniform(0.5, 1.5), rng.gauss(0.0, 0.2)
        if not all(x >= 0.0 for x in c):
            continue                                   # not a legacy pass
        n_pass += 1
        null = mu[3] < 0.0
        n_null += null
        t = [drift * b[j] for j in range(LEGACY)]
        gc = nu + en
        gf = gc - an * d - hn
        tn = 2.0 * drift
        truth = any(x < 0.0 for x in f)
        n_t += truth
        n_f += not truth
        for p, held in holds(c, f, t, gc, gf, tn, has_new).items():
            o = out[p]
            if held:
                o["held_t" if truth else "held_f"] += 1
            else:
                o["unheld"] += 1
                o["unheld_null"] += null
    return {"drift": drift, "seed": seed, "passes": n_pass, "t665": n_t,
            "not_t665": n_f, "nulls": n_null, "policies": out}


def score(cell: dict) -> dict:
    """Per policy: recall, false-hold rate and the null shares, with C1-C4."""
    res = {}
    base_null = cell["nulls"] / cell["passes"] if cell["passes"] else float("nan")
    for p, o in cell["policies"].items():
        rec = wilson(o["held_t"], cell["t665"])
        fh = wilson(o["held_f"], cell["not_t665"])
        un = (o["unheld_null"] / o["unheld"]) if o["unheld"] else 0.0
        res[p] = {"recall": rec, "false_hold": fh, "unheld_null_share": un,
                  "base_null_share": base_null, "net": rec[0] - fh[0]}
    return res


def verdict(results: list) -> dict:
    """C1-C4 for P3L, the plants, and the decision rule's reading."""
    v = {"C1": True, "C2": True, "C3": True, "C4": True, "fails": []}
    for cell, sc in results:
        dlab = f"D={cell['drift']} seed={cell['seed']}"
        p = sc["P3L"]
        if not p["recall"][0] >= 0.90:
            v["C1"] = False
            v["fails"].append(f"C1 {dlab}: recall {p['recall'][0]:.4f}")
        if not p["false_hold"][0] <= 0.10:
            v["C2"] = False
            v["fails"].append(f"C2 {dlab}: false holds {p['false_hold'][0]:.4f}")
        if cell["drift"] >= 0.3 and not (p["net"] >= sc["P1"]["net"] and p["net"] >= sc["P0"]["net"]):
            v["C3"] = False
            v["fails"].append(f"C3 {dlab}: net {p['net']:.4f} vs P1 {sc['P1']['net']:.4f}, P0 {sc['P0']['net']:.4f}")
        if not p["unheld_null_share"] <= p["base_null_share"] + 0.01:
            v["C4"] = False
            v["fails"].append(f"C4 {dlab}: unheld nulls {p['unheld_null_share']:.4f} vs base {p['base_null_share']:.4f}")
    # plants
    red_all = all(sc["ALL"]["false_hold"][0] > 0.10 for cell, sc in results if cell["drift"] == 0.0)
    red_p0 = all(sc["P0"]["false_hold"][0] > 0.10 for cell, sc in results if cell["drift"] == 0.6)
    green = all(sc["P3L"]["recall"][0] == 1.0 and sc["P3L"]["false_hold"][0] == 0.0
                for cell, sc in results if cell["drift"] == 0.0)
    v["plants"] = {"RED ALL fails C2 at D=0": red_all, "RED P0 fails C2 at D=0.6": red_p0,
                   "GREEN P3L exact at D=0": green}
    # which options meet all four on the same criteria (C3 read against P1 and P0)
    meets = {}
    for pol in ("P0", "P1", "P3", "P3L", "P2_k0.5", "P2_k1", "P2_k2"):
        ok = True
        for cell, sc in results:
            s = sc[pol]
            if s["recall"][0] < 0.90 or s["false_hold"][0] > 0.10:
                ok = False
            if s["unheld_null_share"] > s["base_null_share"] + 0.01:
                ok = False
        meets[pol] = ok
    v["meets_C1_C2_C4"] = meets
    return v


def _fmt(t):
    return f"{t[0]:.4f} [{t[1]:.4f}, {t[2]:.4f}]"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None, help="one fresh seed, not a fixed one")
    ap.add_argument("--rows", type=int, default=50000)
    args = ap.parse_args(argv)
    seeds = list(FIXED_SEEDS)
    if args.seed is not None:
        if args.seed in FIXED_SEEDS:
            ap.error("a fresh seed equal to a fixed seed is no fresh seed")
        seeds.append(args.seed)
    results = []
    for seed in seeds:
        for drift in DRIFTS:
            cell = simulate(drift, seed, args.rows)
            results.append((cell, score(cell)))
    print("R-CL814-2 gate (pre-registration fd123bbd), rows", args.rows, "seeds", seeds)
    for cell, sc in results:
        print(f"\nD={cell['drift']} seed={cell['seed']}: legacy passes {cell['passes']}, "
              f"T665 {cell['t665']}, not T665 {cell['not_t665']}, nulls {cell['nulls']}")
        for p in POLICIES:
            s = sc[p]
            print(f"  {p:8s} recall {_fmt(s['recall'])}  false holds {_fmt(s['false_hold'])}  "
                  f"net {s['net']:+.4f}  unheld nulls {s['unheld_null_share']:.4f} "
                  f"(base {s['base_null_share']:.4f})")
    v = verdict(results)
    print("\nP3L criteria:", {k: v[k] for k in ("C1", "C2", "C3", "C4")})
    for line in v["fails"]:
        print("  FAIL", line)
    print("plants:", v["plants"])
    print("options meeting C1, C2 and C4 everywhere:", v["meets_C1_C2_C4"])
    ok = all(v[k] for k in ("C1", "C2", "C3", "C4"))
    print("VERDICT:", "P3L MEETS C1-C4" if ok else "P3L FAILS " +
          ", ".join(k for k in ("C1", "C2", "C3", "C4") if not v[k]))
    print("PLANTS:", "OK" if all(v["plants"].values()) else "A PLANT DID NOT BEHAVE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
