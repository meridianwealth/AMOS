"""S1 of R-CL845-P1 (pre-registered at 226a6213): can E1's bar tell a real sampling gain from none?

Worlds: each of 106 pairs has a true spread level mu_i (taken from step 1's measured read1
spreads, research/data/R-CL845-P1/read1.jsonl) and an Ornstein-Uhlenbeck deviation with
decorrelation time tau and stationary s.d. 0.25 * mu_i (CHOSEN A PRIORI: the sim measures
discrimination, not level). Arm A samples 3 times 1.2 s apart; arm B 3 times 150 s apart; a
read is the median of its samples (the shipped fold). Two reads 450 s apart (one cycle) give
a churn |read2 - read1| per pair; two pair-sets per world, scored by E1's registered bar:
PASS p90(B) <= 0.5 p90(A) and median(B) <= median(A) in BOTH sets; FAIL p90(B) > 0.8 p90(A) in
EITHER; else INCONCLUSIVE.

DEVIATION FROM THE PRE-REGISTRATION, stated: tau = infinity is degenerate (a frozen book has
zero churn in BOTH arms, and 0 <= 0.5 * 0 would read PASS), so the RED plant is tau = 10000 s,
a book persistent across both reads, where no sampler can help.

    py -3.14 scripts/mc_cl845_p1_sampling.py [--seed N]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import statistics
import sys

R24 = {
    "red": [
        "case `tau=10000s persistent book -> not PASS`: no sampler can help a book that holds "
        "across both reads, so arm B must not pass E1's bar",
    ],
    "green": [
        "case `tau=2s fast book -> B beats A`: on a book that decorrelates in seconds, B's churn "
        "p90 must be below A's (the direction E1 looks for); whether it clears the 0.5 bar is the "
        "POWER finding, reported, not asserted",
    ],
    "same_path": "the same OU sampler and the same E1 scorer over every tau world",
    "seeds": {"fixed": [7, 11], "fresh": "--seed N; each seed must reproduce exactly"},
    "derived_by": "pair levels from step 1's measured read1 spreads (research/data/R-CL845-P1/"
                  "read1.jsonl); noise s.d. 0.25 x level and the tau grid chosen a priori in "
                  "the pre-registration (226a6213)",
}

TAUS = [2.0, 30.0, 150.0, 600.0, 10000.0]
GAP_S, A_DT, B_DT, N_SAMPLES = 450.0, 1.2, 150.0, 3
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def levels():
    rows = [json.loads(x) for x in open(os.path.join(
        HERE, "research/data/R-CL845-P1/read1.jsonl"), encoding="utf-8") if x.strip()]
    maj = {"BTC-USD", "ETH-USD", "SOL-USD"}
    return [max(0.5, float(r["quoted_spread_bps_median"])) for r in rows
            if r.get("instrument") not in maj]


def ou_path(rng, times, tau, sd):
    x, t, out = rng.gauss(0.0, sd), 0.0, []
    for s in times:
        dt = s - t
        a = math.exp(-dt / tau)
        x = x * a + sd * math.sqrt(max(0.0, 1.0 - a * a)) * rng.gauss(0.0, 1.0)
        out.append(x)
        t = s
    return out


def churns(rng, mus, tau, dt):
    times = [k * dt for k in range(N_SAMPLES)] + [GAP_S + k * dt for k in range(N_SAMPLES)]
    out = []
    for mu in mus:
        p = ou_path(rng, times, tau, 0.25 * mu)
        r1 = statistics.median(max(0.01, mu + v) for v in p[:N_SAMPLES])
        r2 = statistics.median(max(0.01, mu + v) for v in p[N_SAMPLES:])
        out.append(abs(r2 - r1))
    return out


def q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))]


def score(sets):
    """E1's registered bar over [(A churns, B churns), (A, B)]."""
    if any(q(b, .9) > 0.8 * q(a, .9) for a, b in sets):
        return "FAIL"
    if all(q(b, .9) <= 0.5 * q(a, .9) and statistics.median(b) <= statistics.median(a)
           for a, b in sets):
        return "PASS"
    return "INCONCLUSIVE"


def run(seed):
    rng = random.Random(seed)
    mus = levels()
    res = {}
    for tau in TAUS:
        sets = [(churns(rng, mus, tau, A_DT), churns(rng, mus, tau, B_DT)) for _ in range(2)]
        res[tau] = {"verdict": score(sets),
                    "ratio_p90": [round(q(b, .9) / q(a, .9), 3) for a, b in sets]}
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    a = ap.parse_args(argv)
    seeds = [7, 11] + ([a.seed] if a.seed is not None else [])
    fails = []
    for s in seeds:
        r, r2 = run(s), run(s)
        if r != r2:
            fails.append(f"seed {s} does not reproduce")
        for tau, v in r.items():
            print(f"seed {s} tau {tau:>7.0f}s: {v['verdict']:<12} p90 B/A {v['ratio_p90']}")
        if r[10000.0]["verdict"] == "PASS":
            fails.append(f"seed {s}: RED plant (tau=10000 s) PASSED")
        if not all(x < 1.0 for x in r[2.0]["ratio_p90"]):
            fails.append(f"seed {s}: GREEN plant (tau=2 s) B not below A")
    if fails:
        print("MC CL845-P1 SAMPLING RED -", "; ".join(fails))
        return 1
    print("MC CL845-P1 SAMPLING GREEN - plants hold; the 0.5-bar verdict per tau above is the "
          "POWER finding")
    return 0


if __name__ == "__main__":
    sys.exit(main())
