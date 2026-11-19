"""F03 / CL-814, R-CL814-1: do the passes judged before R-CL476-1 owe the first
tradable price before T2? O1 (status quo), O3 (hold on the SE word) and O4 (a
one-time re-check at the executable fill that can only hold), break-tested.

    py -3.14 scripts/mc_cl814_first_tradable.py [--seed N] [--rows 20000]

PRE-REGISTERED in research/R-CL814-first-tradable.md, STEP 4 (bf219c52), before
this file was written. The world, policies, criteria C1-C4 and the decision
rule are that section's; nothing here may differ from it. Prints to stdout
only and writes no file.

THE WORLD (grade E: a proxy, not the judge), in t-stat space over T bars:
  t_same = t_true + E                           (the legacy decision-close look)
  t_exec = t_true * (1 - k) + sqrt(w) * E + sqrt(1 - w) * Z
E is the holdout's shared noise (the holdout is reused); Z is the part that
depends on when the fill lands. Half the candidates are nulls (t_true = 0);
half are edges with t_true ~ N(2.5, 1) (FRAGILE: N(1.9, 0.5)). A candidate is
a legacy PASS when t_same > T_PASS. Truth: GOOD when t_true * (1 - k) > 0.
Families: GAP k ~ U(0.6, 1.6); TREND k ~ U(0, 0.3); NONE k = 0;
FRAGILE = GAP's k with the smaller edge.
"""

from __future__ import annotations

import argparse
import math
import random

#: one-sided 5%, the proxy for KC4's SPA p < 0.05 (pre-registration, step 4)
T_PASS = 1.645
WS = (0.3, 0.6, 0.9)
FAMILIES = ("GAP", "TREND", "NONE", "FRAGILE")
FIXED_SEEDS = (814, 1019, 20261119)
Z95 = 1.959963984540054

R24 = {
    "red": ["GAP at w=0.6: O1 BAD-PROMOTED >= 0.25 (the planted defect)"],
    "green": ["NONE at w=0.6: no timing effect, the same simulate() path"],
    "same_path": "simulate()",
    "seeds": {"fixed": [814, 1019, 20261119], "fresh": "--seed"},
}


def wilson(k: int, n: int):
    if n == 0:
        return (float("nan"), float("nan"), float("nan"))
    p = k / n
    d = 1 + Z95 ** 2 / n
    c = (p + Z95 ** 2 / (2 * n)) / d
    h = Z95 * math.sqrt(p * (1 - p) / n + Z95 ** 2 / (4 * n * n)) / d
    return (p, c - h, c + h)


def diff_ci(k1: int, n1: int, k2: int, n2: int):
    """(p1 - p2) with a Wald two-proportion 95% CI."""
    p1, p2 = k1 / n1, k2 / n2
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return (p1 - p2, p1 - p2 - Z95 * se, p1 - p2 + Z95 * se)


def _k(rng, family):
    if family in ("GAP", "FRAGILE"):
        return rng.uniform(0.6, 1.6)
    if family == "TREND":
        return rng.uniform(0.0, 0.3)
    return 0.0


def simulate(family: str, w: float, seed: int, rows: int) -> dict:
    """One (family, w, seed) cell: counts per policy of BAD passes promoted and
    GOOD passes held."""
    rng = random.Random(f"{seed}|{family}|{w}")
    c = {p: {"bad_prom": 0, "good_held": 0} for p in ("O1", "O3", "O4")}
    n_bad = n_good = 0
    for i in range(rows):
        if i % 2 == 0:
            t_true = 0.0
        elif family == "FRAGILE":
            t_true = rng.gauss(1.9, 0.5)
        else:
            t_true = rng.gauss(2.5, 1.0)
        k = _k(rng, family)
        e, z = rng.gauss(0, 1), rng.gauss(0, 1)
        t_same = t_true + e
        if t_same <= T_PASS:
            continue
        t_exec = t_true * (1 - k) + math.sqrt(w) * e + math.sqrt(1 - w) * z
        good = t_true * (1 - k) > 0
        held = {"O1": False,
                "O3": (t_exec - t_same) < -1.0,
                "O4": t_exec <= T_PASS}
        if good:
            n_good += 1
        else:
            n_bad += 1
        for p, h in held.items():
            if good and h:
                c[p]["good_held"] += 1
            if not good and not h:
                c[p]["bad_prom"] += 1
    return {"n_bad": n_bad, "n_good": n_good, "counts": c}


def score(seeds, rows) -> dict:
    out, verdict = {}, {}
    for fam in FAMILIES:
        for w in WS:
            agg = {"n_bad": 0, "n_good": 0,
                   "counts": {p: {"bad_prom": 0, "good_held": 0}
                              for p in ("O1", "O3", "O4")}}
            for s in seeds:
                r = simulate(fam, w, s, rows)
                agg["n_bad"] += r["n_bad"]
                agg["n_good"] += r["n_good"]
                for p in agg["counts"]:
                    for m in ("bad_prom", "good_held"):
                        agg["counts"][p][m] += r["counts"][p][m]
            nb, ng, cc = agg["n_bad"], agg["n_good"], agg["counts"]
            cell = {"n_bad": nb, "n_good": ng}
            for p in cc:
                cell[p] = {"BAD_PROMOTED": wilson(cc[p]["bad_prom"], nb),
                           "FALSE_HOLD": wilson(cc[p]["good_held"], ng)}
            cell["O4_minus_O1_bad"] = diff_ci(cc["O4"]["bad_prom"], nb,
                                              cc["O1"]["bad_prom"], nb)
            cell["O4_minus_O3_bad"] = diff_ci(cc["O4"]["bad_prom"], nb,
                                              cc["O3"]["bad_prom"], nb)
            out[f"{fam}|w={w}"] = cell
    # the pre-registered criteria
    c1 = all(out[f"{f}|w={w}"]["O4_minus_O1_bad"][2] < 0
             for f in ("GAP", "FRAGILE") for w in WS)
    c2 = all(out[f"{f}|w={w}"]["O4_minus_O3_bad"][0] <= 0
             and out[f"{f}|w={w}"]["O4_minus_O3_bad"][2] <= 0.02
             for f in ("GAP", "FRAGILE") for w in WS)
    c3 = all(out[f"{f}|w={w}"]["O4"]["FALSE_HOLD"][2] <= 0.25
             for f in FAMILIES for w in WS if w >= 0.6
             if out[f"{f}|w={w}"]["n_good"] > 0)
    c4_detail = {}
    for w in WS:
        d = out[f"NONE|w={w}"]["O4_minus_O1_bad"]
        c4_detail[str(w)] = d
    c4 = all(d[1] <= 0 <= d[2] for d in c4_detail.values())
    red = out["GAP|w=0.6"]["O1"]["BAD_PROMOTED"][0] >= 0.25
    verdict = {"C1": c1, "C2": c2, "C3": c3, "C4": c4,
               "C4_O4_minus_O1_bad_in_NONE": c4_detail,
               "RED_plant_planted": red}
    return {"cells": out, "verdict": verdict}


def _fmt(t):
    return "%.4f [%.4f, %.4f]" % t


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None,
                    help="one fresh seed; without it the fixed seeds run")
    ap.add_argument("--rows", type=int, default=20000)
    a = ap.parse_args()
    seeds = (a.seed,) if a.seed is not None else FIXED_SEEDS
    res = score(seeds, a.rows)
    print(f"mc_cl814_first_tradable seeds={list(seeds)} rows={a.rows} "
          f"T_PASS={T_PASS}")
    for key, cell in res["cells"].items():
        print(f"{key}: n_bad={cell['n_bad']} n_good={cell['n_good']}")
        for p in ("O1", "O3", "O4"):
            print(f"  {p} BAD_PROMOTED {_fmt(cell[p]['BAD_PROMOTED'])}"
                  f"  FALSE_HOLD {_fmt(cell[p]['FALSE_HOLD'])}")
        print(f"  O4-O1 bad {_fmt(cell['O4_minus_O1_bad'])}"
              f"  O4-O3 bad {_fmt(cell['O4_minus_O3_bad'])}")
    v = res["verdict"]
    print("VERDICT", {k: v[k] for k in ("C1", "C2", "C3", "C4",
                                         "RED_plant_planted")})
    print("C4 detail (O4 - O1 BAD_PROMOTED in NONE, by w):",
          {w: _fmt(d) for w, d in v["C4_O4_minus_O1_bad_in_NONE"].items()})
    try:
        from adaptive_apex.research.pool_deflation import expected_bar_change
        print("trial count: expected_bar_change(235113, 235126) =",
              "%.7f" % expected_bar_change(235113, 235126))
    except Exception as exc:  # the arithmetic is a reader's aid only
        print("trial count: not computed:", exc)
    return 0


if __name__ == "__main__":
    import sys
    sys.path.insert(0, __import__("os").path.dirname(
        __import__("os").path.dirname(__import__("os").path.abspath(__file__))))
    raise SystemExit(main())
