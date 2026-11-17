"""CL-740 Monte Carlo: Rule A on the SHIPPED path (`milestone_score.rule_a_class`).

Rule A's two numbers are RULED (ledger note 03c8f3b0): at least 5 occasions
per class, NOT_MET at KC4_SIGNIFICANCE_LEVEL. What this build chose is the
reduction of one sweep date to one occasion: the SIGN of the mean outcome of
that date's proposals. This simulation asks whether that reduction keeps the
ruled test honest — a proposer no worse than the current value must read
NOT_MET at most alpha of the time — and how often a harmful one is caught.

Each world: n occasions, k proposals per occasion, each proposal WINS with
probability p (else loses), independently. Rows are written in the regime
record's shape and read through `rule_a_class` with `regime_claim`.

R24 below names the plants, the healthy run and the seeds.

Run:  py -3.14 scripts/mc_cl740_rule_a.py             # fixed seeds
      py -3.14 scripts/mc_cl740_rule_a.py --seed 7    # a fresh seed
      py -3.14 scripts/mc_cl740_rule_a.py --plant-struck
"""
from __future__ import annotations

import argparse
import datetime as dt
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from adaptive_apex.health import milestone_score as M  # noqa: E402

R24 = {
    "red": [
        "--plant-struck: the reader struck by CL-740, which read MET whenever "
        "the no-change head had scored anything. Its NOT_MET rate is 0 in "
        "every world, including p = 0.2, so it can never fail (I2 RED).",
    ],
    "healthy": "p = 0.5 (a proposer no better and no worse than the current "
               "value): NOT_MET at most alpha, at every n and k (I1).",
    "invariants": {
        "I1": "size: NOT_MET rate <= 0.05 + 2 standard errors at p = 0.5",
        # ~~"I2": "the test can fail: NOT_MET rate > 0.5 at p = 0.2, n >= 8"~~
        # Struck 2026-11-17, same session, before landing: RED on seeds 4 and 9
        # at n 8 k 1 (0.481, 0.490). Not the build: the EXACT sign test at n 8
        # needs 7 losses, and its analytic power at p 0.2 is 0.503, so the bar
        # was my arithmetic. Restated against the analytic power. The finding
        # is kept: at one proposal per occasion, Rule A catches a proposer
        # that loses 80% of the time only about half the time at 8 occasions.
        "I2": "at k = 1 the NOT_MET rate matches the exact sign test's analytic "
              "power within 3 standard errors (the occasion reduction loses no "
              "power at one proposal per occasion), and at k = 3 it is at least that",
        "I3": "below 5 occasions nothing is ever NOT_MET",
    },
    "seeds": {"fixed": [1, 2, 3, 4]},
}
TRIALS = 2000
GRID_N = (4, 5, 8, 12, 23)
GRID_K = (1, 3)
GRID_P = (0.5, 0.35, 0.2, 0.75)
RUN_ON = "2026-11-17"


def world(rng, n, k, p):
    rows = []
    base = dt.date(2026, 9, 1)
    for o in range(n):
        day = (base + dt.timedelta(days=o)).isoformat()
        for j in range(k):
            pid = f"RP-{day}-{j}"
            win = rng.random() < p
            rows.append({"kind": "raised", "proposal_id": pid, "run_on": day,
                         "declared_share": 0.30, "horizon_tick": 0})
            rows.append({"kind": "resolved", "proposal_id": pid, "run_on": day,
                         "scores": {"no_change": {"actual_share": 0.10 if win else 0.29},
                                    "if_applied": {"actual_share": 0.28 if win else 0.10}}})
    return rows


def struck(rows):
    return "MET" if any(r.get("kind") == "resolved" for r in rows) else "UNMEASURED"


def analytic_power(n, p_win, alpha=0.05):
    from math import comb
    q = 1.0 - p_win
    return sum(comb(n, L) * q ** L * p_win ** (n - L) for L in range(n + 1)
               if M.sign_test_p(L, n - L) < alpha)


def run(seed, plant):
    from adaptive_apex.research.regime_proposals import tick_of
    rng = random.Random(seed)
    out = {}
    for n in GRID_N:
        for k in GRID_K:
            for p in GRID_P:
                bad = 0
                for _ in range(TRIALS):
                    rows = world(rng, n, k, p)
                    if plant:
                        state = struck(rows)
                    else:
                        state = M.rule_a_class(rows, RUN_ON, claim=M.regime_claim,
                                               tick_of=tick_of)["state"]
                    bad += state == "NOT_MET"
                out[(n, k, p)] = bad / TRIALS
    return out


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--seed", type=int, action="append")
    a.add_argument("--plant-struck", action="store_true")
    a = a.parse_args(argv)
    fails = []
    for seed in a.seed or R24["seeds"]["fixed"]:
        res = run(seed, a.plant_struck)
        se = (0.05 * 0.95 / TRIALS) ** 0.5
        for (n, k, p), rate in sorted(res.items()):
            print(f"seed {seed} n {n:2d} k {k} p {p:.2f}: NOT_MET {rate:.3f}")
            if p == 0.5 and rate > 0.05 + 2 * se:
                fails.append(f"I1 seed {seed} n {n} k {k}: {rate:.3f}")
            if n >= 5 and p < 0.5:
                pw = analytic_power(n, p)
                se_p = (max(pw * (1 - pw), 1e-4) / TRIALS) ** 0.5
                if (k == 1 and abs(rate - pw) > 3 * se_p) or (k > 1 and rate < pw - 3 * se_p):
                    fails.append(f"I2 seed {seed} n {n} k {k} p {p}: {rate:.3f} "
                                 f"vs analytic {pw:.3f}")
            if n < 5 and rate > 0:
                fails.append(f"I3 seed {seed} n {n} k {k}: {rate:.3f}")
    print("RED: " + "; ".join(fails) if fails else "GREEN")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
