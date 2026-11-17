"""MONTE CARLO gate for S1-1's lower 95% bound at n = 63 (F53 / CL-746; research note §C, Simulation).

    py -3.14 scripts/mc_cl746.py              # seeds 7, 11 and 746
    py -3.14 scripts/mc_cl746.py --seed N     # plus a fresh seed

ON THE SHIPPED PATH: every reading goes through `health/s42_instruments.windows` and `.continuation`.

THE WORLD: a book whose per-period excess over its buy-and-hold comparator has TRUE mean 0 (no edge),
AR(1) with rho in RHOS, innovations Student-t with df in DFS (inf = normal), scaled to a daily sd of 1%.
The comparator itself is a positive-drift random walk, so "buy-and-hold" is the better comparator and the
excess is book minus it. Every world is one complete 63-period window.

MEASURED: the false-MET rate, the share of zero-edge worlds whose lower bound exceeds 0 (nominal 2.5%).

PLANTS (each must read RED, i.e. violate the shipped behaviour):
  best-of    uncounted trials: read MET if ANY of the overlapping 63-windows over a 126-period record (step
             1) is MET. The false-MET rate must be >= 3x the shipped one.
  identical  a book identical to its baseline (excess 0 every day) must read NOT_MET under the shipped path
             on every seed; the plant reads it MET when the bound is taken as >= 0 instead of > 0.
  zero-edge  S1-6 on a zero-edge window must read NOT_MET at GBP 1,000,000 of capital and GBP 0 of cost.

DECISION RULE (pre-registered in the note before the first run, every seed):
  1. shipped false-MET <= FALSE_MAX (0.05, chosen a priori) at every rho <= 0.2 and every df;
  2. at rho 0.4 the false-MET is REPORTED, not gated (Lo 2002: the IID bound undercovers there);
  3. best-of false-MET >= 3x shipped at rho 0, df inf;
  4. identical: shipped NOT_MET on every seed, plant MET;
  5. zero-edge: S1-6 NOT_MET on every zero-edge world whose bound is <= 0, at any capital and cost.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.health import s42_instruments as S  # noqa: E402

SEEDS = (7, 11, 746)
RHOS = (0.0, 0.2, 0.4)
DFS = (math.inf, 4.0)
WORLDS = 4000
FALSE_MAX = 0.05
SD = 0.01
ARTIFACT = os.path.join("artifacts", "gate", "mc_cl746.json")

#: R-24 (Hussain, 2026-10-03; ledger addendum 549).
R24 = {
    "red": [
        "best-of: MET if any overlapping window is MET inflates false-MET >= 3x (uncounted trials)",
        "identical: a book equal to its baseline read MET when the bound is taken as >= 0",
        "zero-edge: S1-6 must read NOT_MET at any capital and cost when the bound is <= 0",
    ],
    "green": "one pre-registered non-overlapping 63-window, lower = mean - Z_95 sd/sqrt(n) > 0, zeros kept",
    "decision": "adopt iff false-MET <= 0.05 at rho <= 0.2 every df; best-of >= 3x; identical NOT_MET; "
                "zero-edge NOT_MET",
}


def _t(rng: random.Random, df: float) -> float:
    z = rng.gauss(0.0, 1.0)
    if math.isinf(df):
        return z
    chi = sum(rng.gauss(0.0, 1.0) ** 2 for _ in range(int(df)))
    return z / math.sqrt(chi / df) / math.sqrt(df / (df - 2.0))      # unit variance


def _excess(rng: random.Random, n: int, rho: float, df: float):
    x, out = 0.0, []
    scale = SD * math.sqrt(1.0 - rho * rho)
    for _ in range(n):
        x = rho * x + scale * _t(rng, df)
        out.append(x)
    return out


def _series(rng: random.Random, n: int, rho: float, df: float):
    ex = _excess(rng, n, rho, df)
    hold = [0.0005 + SD * rng.gauss(0.0, 1.0) for _ in range(n)]
    hold = [h if h != 0 else 1e-9 for h in hold]
    dates = [f"2027-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(n)]
    return [(d, h + e, h) for d, h, e in zip(dates, hold, ex)]


def _shipped_met(series) -> bool:
    w = S.windows(series)[0]
    # the gate only counts a world where buy-and-hold is the better comparator, as built
    return w.met


def run(seeds):
    res = {}
    for seed in seeds:
        rng = random.Random(seed)
        r = {}
        for rho in RHOS:
            for df in DFS:
                fm = 0
                for _ in range(WORLDS):
                    fm += _shipped_met(_series(rng, S.WINDOW, rho, df))
                r[f"rho={rho},df={df}"] = fm / WORLDS
        # best-of plant
        bo = 0
        for _ in range(WORLDS):
            s = _series(rng, 2 * S.WINDOW, 0.0, math.inf)
            bo += any(S.windows(s[k:k + S.WINDOW])[0].met for k in range(S.WINDOW + 1))
        r["best-of"] = bo / WORLDS
        # identical plant
        ident = [(f"2027-{1 + i // 28:02d}-{1 + i % 28:02d}", 0.001, 0.001) for i in range(S.WINDOW)]
        w = S.windows(ident)[0]
        r["identical_shipped_met"] = w.met
        r["identical_plant_met"] = w.lower >= 0.0
        # zero-edge S1-6
        bad = 0
        cost0 = S.Cost("2000-01-01", 0.0, 0.0, "sim")
        for _ in range(500):
            w = S.windows(_series(rng, S.WINDOW, 0.0, math.inf))[0]
            if w.lower <= 0.0 and S.continuation(w, equity_gbp=1e6, cost=cost0).state != S.NOT_MET:
                bad += 1
        r["zero_edge_violations"] = bad
        res[seed] = r
    return res


def verdict(res):
    fails = []
    for seed, r in res.items():
        for rho in RHOS:
            if rho > 0.2:
                continue
            for df in DFS:
                v = r[f"rho={rho},df={df}"]
                if v > FALSE_MAX:
                    fails.append(f"seed {seed}: false-MET {v:.4f} > {FALSE_MAX} at rho {rho} df {df}")
        base = r[f"rho=0.0,df={math.inf}"]
        if r["best-of"] < 3 * base:
            fails.append(f"seed {seed}: best-of plant {r['best-of']:.4f} < 3x shipped {base:.4f} (not RED)")
        if r["identical_shipped_met"] or not r["identical_plant_met"]:
            fails.append(f"seed {seed}: identical book: shipped MET {r['identical_shipped_met']}, "
                         f"plant MET {r['identical_plant_met']}")
        if r["zero_edge_violations"]:
            fails.append(f"seed {seed}: zero-edge S1-6 not NOT_MET in {r['zero_edge_violations']} worlds")
    return ("GREEN" if not fails else "RED"), fails


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append", default=[])
    a = ap.parse_args(argv)
    seeds = list(SEEDS) + a.seed
    res = run(seeds)
    v, fails = verdict(res)
    rec = {"gate": "mc_cl746", "seeds": seeds, "rhos": list(RHOS), "dfs": [str(d) for d in DFS],
           "worlds": WORLDS, "false_max": FALSE_MAX, "results": {str(k): x for k, x in res.items()},
           "fails": fails, "verdict": v, "R24": R24}
    from adaptive_apex.governance import gate_report
    gate_report.write_record(json.dumps(rec, indent=1, default=str) + "\n", ARTIFACT)
    for seed, r in res.items():
        print(seed, {k: (round(x, 4) if isinstance(x, float) else x) for k, x in r.items()})
    for f in fails:
        print("FAIL", f)
    print(f"VERDICT {v}")
    return 0 if v == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
