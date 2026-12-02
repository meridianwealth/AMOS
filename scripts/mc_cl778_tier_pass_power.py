r"""F212 / CL-778 step 4 GATE: can the pre-registered judged run at 76 RT
resolve the Kraken tier's pass gain? (research/R-CL778-kraken-tier-route.md
section 14, pre-registered at fcc0b77c; this gate is committed alone after it.)

Worlds are binomial draws read through the estate's OWN reader,
`cost_sensitivity.judged_point`, the same function the real run's result is read
by (same path). Pre-registered checks:

  RED   n judged = 11 at the reference rate reads CENSORED in >= 95% of draws
        (the standing weekly leg's size: its zero says nothing).
  GREEN n judged = 374 at the reference rate is not CENSORED in >= 80% of draws.
  NULL  a p = 0 world never reports k >= 1.

REPORTED, NOT GATING (stated outside the pre-registration, found while writing
this gate): `judged_point` resolves ANY zero once judged >= the rule-of-three need,
so GREEN holds by construction at a fixed n of 374. The design's real exposure is
the JUDGED COUNT itself: 680 sampled at a judged share of 0.55 (11 of 20, the
standing leg's 80 RT point) gives judged ~ Binomial(680, 0.55), and the run reads
CENSORED whenever that falls under 373. The gate prints that probability; the
share's own uncertainty (11 of 20) is carried by drawing the share from
Beta(11 + 1, 9 + 1) per world.

Run: py -3.14 scripts/mc_cl778_tier_pass_power.py [--seed N] [--worlds W]
"""
from __future__ import annotations

import argparse
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from adaptive_apex.research import cost_sensitivity as CS  # noqa: E402

R24 = {
    "red": [
        "n judged = 11 at the reference rate 8.06e-03 reads CENSORED in >= 95% of draws",
        "a p = 0 world reports k >= 1 in no draw",
    ],
    "green": [
        "n judged = 374 at the reference rate 8.06e-03 is not CENSORED in >= 80% of draws",
    ],
    "same_path": "every world is read by adaptive_apex.research.cost_sensitivity.judged_point, the real run's reader",
    "seeds": {"fixed": [778, 1778, 20261202], "fresh": "--seed N, not a fixed seed"},
}

REFERENCE = 0.008062234794908063   # derived from data: the standing weekly leg's reference_pass_rate, 2026-12-01
CANDIDATES = 1426                  # derived from data: toll-clearing crypto cells at 80 RT, same summary
SAMPLED = 680                      # pre-registered, section 14
SHARE_K, SHARE_N = 11, 20          # derived from data: judged 11 of 20 sampled at 80 RT, 2026-12-01
RED_MIN, GREEN_MIN = 0.95, 0.80    # pre-registered, section 14


def _status(rng, n, p):
    k = int(rng.binomial(n, p)) if n > 0 else 0
    r = CS.judged_point(cost_rt_bps=76.0, judged=n, final_pass=k,
                        candidate_cells=CANDIDATES, reference_pass_rate=REFERENCE)
    return r["status"], k


def run(seed: int, worlds: int) -> dict:
    rng = np.random.default_rng(seed)
    red = sum(_status(rng, 11, REFERENCE)[0] == CS.CENSORED for _ in range(worlds)) / worlds
    green = sum(_status(rng, 374, REFERENCE)[0] != CS.CENSORED for _ in range(worlds)) / worlds
    null_k = sum(_status(rng, 374, 0.0)[1] >= 1 for _ in range(worlds))
    need = math.ceil(CS.RULE_OF_THREE / REFERENCE)
    shares = rng.beta(SHARE_K + 1, SHARE_N - SHARE_K + 1, size=worlds)
    judged = rng.binomial(SAMPLED, shares)
    design_resolves = float(np.mean(judged >= need))
    seen = []
    for n in judged[:min(worlds, 2000)]:
        st, k = _status(rng, int(n), REFERENCE)
        seen.append(k >= 1)
    return {"seed": seed, "worlds": worlds, "red_censored_at_11": red,
            "green_resolved_at_374": green, "null_false_k": null_k,
            "need": need, "design_P_judged_ge_need": design_resolves,
            "design_P_sees_a_pass_at_reference": float(np.mean(seen)),
            "red_ok": red >= RED_MIN and null_k == 0, "green_ok": green >= GREEN_MIN}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=20000)
    a = ap.parse_args(argv)
    seeds = a.seed or list(R24["seeds"]["fixed"])
    ok = True
    for s in seeds:
        r = run(s, a.worlds)
        ok = ok and r["red_ok"] and r["green_ok"]
        print(r)
    print("GATE", "GREEN" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
