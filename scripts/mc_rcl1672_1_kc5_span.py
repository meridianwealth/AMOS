"""R-CL1672-1 step 4 gate (F01 / CL-1672, session A12, 2026-12-24): does span length
move KC1's VOTE? Pre-registered in research/R-CL1672-1-kc5-electorate-at-judgement-four-steps.md
section 4 (commit 55d5636bf) before this file existed. Prints to stdout; writes no file.

    py -3.14 scripts/mc_rcl1672_1_kc5_span.py --seed <an unseen integer>
"""
from __future__ import annotations

import argparse
import itertools
import math
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE / "scripts")]

import run_specifications as RS  # noqa: E402  (its own rpm and KC1_MULTIPLE)

R24 = {
    "red": ["S1: each asset votes on its own full span (M1: the defect must show, |rate(6008) - rate(2314)| >= 0.10 in EDGE)"],
    "green": ["S2': every asset votes on the trailing common window of L_min bars (M2 EDGE and M3 NULL: every span pair within 0.04)",
              "M4: under S2', EDGE minus NULL vote rate >= 0.10"],
    "same_path": "run_specifications.rpm and the KC1 rule r_s and r_b and r_b > 0 and r_s / r_b >= KC1_MULTIPLE, on the same drawn series",
    "seeds": {"fixed": [1672, 20261224], "fresh": "--seed <an unseen integer>, printed"},
}

FIXED = (1672, 20261224)
SPANS = (2314, 3369, 4522, 6008)          # the O3 caches' lengths (note step 1)
PER_SPAN = 500
SIGMA, MU = 0.04, 0.0005
EDGE_P = {"EDGE": 0.06, "NULL": 0.0}
BAND, M1_MIN, M4_MIN = 0.04, 0.10, 0.10

#: registration 2 (note section 6, a9f6406a2): n and band changed, new seeds; the rest as registration 1
REG2 = {"per_span": 2000, "band": 0.05, "fixed": (16722, 20261225)}


def vote(rets, strat):
    r_s, r_b = RS.rpm(strat), RS.rpm(rets)
    return bool(r_s and r_b and r_b > 0 and r_s / r_b >= RS.KC1_MULTIPLE)


def one_asset(rng, n, p):
    rets = [rng.gauss(MU, SIGMA) for _ in range(n)]
    strat = []
    for r in rets:
        s = (1 if r > 0 else 0) if rng.random() < p else (1 if rng.random() < 0.5 else 0)
        strat.append(s * r)
    return rets, strat


def run(seed, per_span=PER_SPAN):
    rng = random.Random(seed)
    L_min = min(SPANS)
    out = {}
    for world, p in EDGE_P.items():
        for arm in ("S1", "S2'"):
            out[(world, arm)] = {}
        for L in SPANS:
            v1 = v2 = 0
            for _ in range(per_span):
                rets, strat = one_asset(rng, L, p)
                v1 += vote(rets, strat)
                v2 += vote(rets[-L_min:], strat[-L_min:])
            out[(world, "S1")][L] = v1 / per_span
            out[(world, "S2'")][L] = v2 / per_span
    return out


def judge(o, band=BAND):
    s1 = o[("EDGE", "S1")]
    m1 = abs(s1[6008] - s1[2314])
    spread = lambda d: max(abs(a - b) for a, b in itertools.combinations(d.values(), 2))
    m2, m3 = spread(o[("EDGE", "S2'")]), spread(o[("NULL", "S2'")])
    m4 = min(o[("EDGE", "S2'")][L] - o[("NULL", "S2'")][L] for L in SPANS)
    return {"M1": (m1, m1 >= M1_MIN), "M2": (m2, m2 <= band), "M3": (m3, m3 <= band),
            "M4": (m4, m4 >= M4_MIN)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--registration", type=int, choices=(1, 2), default=1)
    a = ap.parse_args(argv)
    fixed, per, band = ((FIXED, PER_SPAN, BAND) if a.registration == 1
                        else (REG2["fixed"], REG2["per_span"], REG2["band"]))
    if a.seed in FIXED + REG2["fixed"]:
        ap.error(f"--seed {a.seed} is a fixed seed; give an unseen one")
    print(f"registration {a.registration}: {per} assets per span, band {band}")
    allok = True
    for seed in fixed + (a.seed,):
        o = run(seed, per)
        j = judge(o, band)
        print(f"seed {seed}{' (fresh)' if seed == a.seed else ''}")
        for k, d in o.items():
            print(f"  {k[0]:4} {k[1]:3} " + "  ".join(f"L={L}: {d[L]:.3f}" for L in SPANS))
        for m, (val, ok) in j.items():
            print(f"  {m}: {val:+.3f} {'HOLDS' if ok else 'FAILS'}")
            allok &= ok
    print("ALL CRITERIA HOLD ON ALL SEEDS" if allok else "A CRITERION FAILS: see the decision rule, note section 4")
    return 0


if __name__ == "__main__":
    sys.exit(main())
