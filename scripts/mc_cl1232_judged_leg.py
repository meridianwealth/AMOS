r"""F287 / CL-1232 gate: does the weekly judged leg, as built, (C1) never read an
uninformative crypto zero as RESOLVED, (C2) spend each week on cells not yet
judged, and (C3) judge the registry's own round trip whatever the budget buys?
research/R-CL1232-judged-leg-by-construction.md, sections 6-8.

Every world is read through the estate's own functions:
`cost_sensitivity.judged_point` (C1), `cost_sensitivity.point_seed` with the
runner's own draw `random.Random(seed).sample(cells, limit)` (C2), and
`cost_sensitivity.judging_order` (C3).

Figures, each with its basis (R1):
  P_CRYPTO_K, P_CRYPTO_N  1, 2228  derived from data: crypto rows of the live
                          bg_passes / bg_failures, 2026-12-24
  P_ALL                   57 / 7220 derived from data: every class, same stores
  CANDIDATES              710      derived from data: toll-clearing crypto cells
                          at 160 bps, cost_sensitivity_latest.json 2026-12-17
  LIMIT, WEEKS            20, 36   derived from data: cells_per_point and the
                          36 dated runs 2026-09-19..2026-12-17
  POINTS_JUDGED           the per-run count of points the budget reached,
                          derived from the same 36 summaries (10 - skipped)
  CHURN_CELLS             1        derived from data, AFTER run 1 (RED, research/
                          data/R-CL1232/mc_gate_run1_RED.txt): run 1's a-priori
                          2% weekly churn (14 cells) re-shuffled the sorted list
                          so a fixed seed rotated anyway, which the store denies:
                          at 160 bps the live 36 runs judged 112 distinct cells
                          against 456 expected without replacement (0.246).
                          0 replacements gives 0.044 and 1 gives 0.634; 1 is the
                          bracket that favours HEAD, so a fail there is a fail.
  bars                    C1 <= 0.10 (the rule of three's own ~0.05 miss at
                          its need, doubled for the rate's sampling error);
                          C2 >= 0.90 of the without-replacement coverage;
                          C3 = 1.0. Chosen a priori, fixed before the run.

Run: py -3.14 scripts/mc_cl1232_judged_leg.py [--seed N] [--worlds W]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from adaptive_apex.research import cost_sensitivity as CS  # noqa: E402

R24 = {
    "red": [
        "P1 HEAD-SEED: one fixed seed every week; must fail C2 (distinct cells judged)",
        "P2 HEAD-ORDER: ascending order; must fail C3 (registry point judged every run)",
        "P3 ALL-CLASS-REF: pooled counts read against the all-class rate; must fail C1",
    ],
    "green": [
        "SHIPPED: point_seed per run and point, judging_order registry-first, pooled "
        "counts against the crypto rate; must pass C1, C2 and C3",
    ],
    "same_path": "plants and SHIPPED read the SAME worlds through the same estate "
                 "functions (judged_point, the runner's seeded sample, judging_order)",
    "seeds": {"fixed": [1232, 20261224], "fresh": "--seed N"},
}

P_CRYPTO_K, P_CRYPTO_N = 1, 2228
P_ALL = 57 / 7220
CANDIDATES, LIMIT, WEEKS, CHURN_CELLS = 710, 20, 36, 1
LIVE_HEAD_C2 = 112 / (710 * (1 - (1 - 20 / 710) ** 36))   # derived from data (above)
POINTS_JUDGED = [10, 10, 10, 7, 10, 9, 6, 7, 7, 7, 10, 10, 10, 10, 10, 9, 7, 8, 6, 10,
                 9, 10, 10, 9, 6, 9, 6, 3, 6, 5, 4, 7, 10, 6, 3, 6]
C1_MAX, C2_MIN = 0.10, 0.90
#: The registry's own crypto round trip on the measured summary's day, through the ONE resolver the weekly
#: runner reads (testing/cost_dial; BTC-USD/kraken), never a literal (T1c, tests/test_cost_registry_conformance.py).
RUN_DAY = "2026-12-17"


def registry_rt(on=RUN_DAY):
    from adaptive_apex.testing.cost_dial import CostDial, resolve_cost_dial
    d = resolve_cost_dial(instrument="BTC-USD.CC", on=on, notional_usd=1000.0)
    if not isinstance(d, CostDial):
        raise SystemExit(f"no registry round trip for BTC-USD.CC on {on}: {d}")
    return float(d.dial_bps)


def c1(rng, worlds, ref_of, reg):
    """Share of zero-pass readings called RESOLVED while the world's true rate
    makes a zero at that n likely (n < 3 / p_true): the zero said nothing."""
    bad = tot = 0
    for _ in range(worlds):
        p = rng.beta(P_CRYPTO_K + 1, P_CRYPTO_N - P_CRYPTO_K + 1)
        n = int(rng.integers(100, 3000))                 # a pooled count over weeks
        k = int(rng.binomial(n, p))
        if k:
            continue
        r = CS.judged_point(cost_rt_bps=reg, judged=n, final_pass=0,
                            candidate_cells=CANDIDATES, reference_pass_rate=ref_of(rng))
        tot += 1
        bad += r["status"] == CS.RESOLVED and n < 3.0 / p
    return bad / max(1, tot)


def c2(seed, rotate, reg):
    """Distinct cells judged over WEEKS, over the expected without-replacement
    coverage N * (1 - (1 - LIMIT / N) ** WEEKS)."""
    pool = [f"c{i}" for i in range(CANDIDATES)]
    nxt, seen, rnd = CANDIDATES, set(), random.Random(seed)
    for w in range(WEEKS):
        s = CS.point_seed(20260916, f"2026-W{w:02d}", reg) if rotate else 20260916
        seen.update(random.Random(int(s)).sample(sorted(pool), LIMIT))
        for _ in range(CHURN_CELLS):
            pool[rnd.randrange(CANDIDATES)] = f"c{nxt}"
            nxt += 1
    expected = CANDIDATES * (1 - (1 - LIMIT / CANDIDATES) ** WEEKS)
    return len(seen) / expected


def c3(order, reg):
    return sum(1 for k in POINTS_JUDGED if reg in order[:k]) / len(POINTS_JUDGED)


def run(seed, worlds):
    rng = np.random.default_rng(seed)
    crypto = lambda r: (P_CRYPTO_K + 0.0) / P_CRYPTO_N
    allc = lambda r: P_ALL
    asc = list(CS.CRYPTO_GRID_BPS)
    rt = registry_rt()
    reg = CS.judging_order(CS.CRYPTO_GRID_BPS, rt)
    out = {
        "P1_HEAD_SEED": {"C2": c2(seed, rotate=False, reg=rt), "C2_live_store": LIVE_HEAD_C2},
        "P2_HEAD_ORDER": {"C3": c3(asc, rt)},
        "P3_ALL_CLASS_REF": {"C1": c1(rng, worlds, allc, rt)},
        "SHIPPED": {"C1": c1(rng, worlds, crypto, rt), "C2": c2(seed, rotate=True, reg=rt), "C3": c3(reg, rt)},
    }
    ok = {
        "P1 fails C2": out["P1_HEAD_SEED"]["C2"] < C2_MIN,
        "P2 fails C3": out["P2_HEAD_ORDER"]["C3"] < 1.0,
        "P3 fails C1": out["P3_ALL_CLASS_REF"]["C1"] > C1_MAX,
        "SHIPPED passes C1": out["SHIPPED"]["C1"] <= C1_MAX,
        "SHIPPED passes C2": out["SHIPPED"]["C2"] >= C2_MIN,
        "SHIPPED passes C3": out["SHIPPED"]["C3"] == 1.0,
    }
    return out, ok


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=4000)
    a = ap.parse_args(argv)
    seeds = a.seed or R24["seeds"]["fixed"]
    green = True
    for s in seeds:
        out, ok = run(s, a.worlds)
        green &= all(ok.values())
        print(json.dumps({"seed": s, "out": {k: {m: round(v, 4) for m, v in d.items()}
                                             for k, d in out.items()},
                          "checks": ok}))
    print("GATE", "GREEN" if green else "RED")
    return 0 if green else 1


if __name__ == "__main__":
    raise SystemExit(main())
