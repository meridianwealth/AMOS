r"""F53 S1-1 read rule, STEP 4 (session A10): the pre-registered simulation.
Committed with research/R-F53-S1-breadth.md section 9 BEFORE its first run.

THE MODEL. The book's daily excess over its comparator is i.i.d. normal with
sd 1 and mean IR / sqrt(252), at book IR 0, 0.5, 1.0 and 2.0. S1-1 is read once
per 63-period window, for 12 windows (756 periods, 3 years). An option PASSES a
path the first time it reads MET at any look. Every draw comes from a seeded
RNG; no clock is read.

THE OPTIONS:
  O0  as ruled: window k alone, lower = mean - z95 * s / sqrt(63); MET on ANY window
  O1  one pre-registered look at window 12, on all 756 periods
  O3  the anytime-valid boundary, read at every window on the cumulative series:
      mean_t - containment.uniform_half_width(s^2, t) > 0 (the SHIPPED function, rho 1/30)
  O5  group-sequential with a Pocock constant: cumulative z_t = mean_t / (s / sqrt t) > c at any
      of the 12 looks, where c is calibrated under IR 0 on a SEPARATE seed so that the overall
      false pass is 5%

Run:  py -3.14 scripts/mc_s11_read_rule.py
"""
from __future__ import annotations

import math
import os
import random
import statistics as st
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from adaptive_apex.testing.containment import uniform_half_width  # noqa: E402

R24 = {
    "red": ["O0 as ruled: false pass by window 12 at IR 0 is >= 0.30 (the inflation reproduced)"],
    "green": "O3 (step 3's recommendation): false pass <= 0.065 at IR 0, read at every window",
    "decision": "H1: O1, O3 and O5 each read <= 0.065 false pass at IR 0 on every seed. Recommend O3 "
                "unless O5's power by window 12 exceeds O3's by >= 0.10 at IR 1.0 or 2.0 on every "
                "seed (the step-3 overturn); then recommend O5, with K and the final date put to "
                "Hussain. The plant must be RED, or no verdict is read",
}

SEEDS = (7, 11, 767, 31117)
CAL_SEED = 20261118         # the calibration of O5's constant, separate from every scoring seed
PATHS = 4000                # chosen a priori: SE about 0.0035 at 0.05, about 0.008 at 0.5
WIN, K = 63, 12
IRS = (0.0, 0.5, 1.0, 2.0)
Z95 = 1.6448536269514722     # one-sided 95%, as s42_instruments' per-window lower bound


def _path(rng, mu):
    return [rng.gauss(mu, 1.0) for _ in range(WIN * K)]


def _cum_stats(xs, t):
    m = st.fmean(xs[:t])
    v = st.variance(xs[:t])
    return m, v


def calibrate_pocock() -> float:
    rng = random.Random(CAL_SEED)
    maxima = []
    for _ in range(20000):
        xs = _path(rng, 0.0)
        best = -1e9
        for k in range(1, K + 1):
            t = WIN * k
            m, v = _cum_stats(xs, t)
            best = max(best, m / math.sqrt(v / t))
        maxima.append(best)
    maxima.sort()
    return maxima[int(0.95 * len(maxima))]


def passes(xs, c):
    out = {}
    o0 = False
    for k in range(K):
        blk = xs[k * WIN:(k + 1) * WIN]
        if st.fmean(blk) - Z95 * st.stdev(blk) / math.sqrt(WIN) > 0:
            o0 = True
            break
    out["O0"] = o0
    m, v = _cum_stats(xs, WIN * K)
    out["O1"] = m - Z95 * math.sqrt(v / (WIN * K)) > 0
    o3 = o5 = False
    for k in range(1, K + 1):
        t = WIN * k
        m, v = _cum_stats(xs, t)
        o3 = o3 or (m - uniform_half_width(v, t) > 0)
        o5 = o5 or (m / math.sqrt(v / t) > c)
    out["O3"], out["O5"] = o3, o5
    return out


def main() -> int:
    c = calibrate_pocock()
    print(f"O5 Pocock constant, calibrated under IR 0 on seed {CAL_SEED}: {c:.4f}")
    ok = True
    for seed in SEEDS:
        print(f"seed {seed}")
        res = {}
        for ir in IRS:
            rng = random.Random(f"{seed}:{ir}")
            mu = ir / math.sqrt(252)
            hits = {"O0": 0, "O1": 0, "O3": 0, "O5": 0}
            for _ in range(PATHS):
                for key, v in passes(_path(rng, mu), c).items():
                    hits[key] += v
            res[ir] = {key: v / PATHS for key, v in hits.items()}
            print(f"  IR {ir:.1f}: " + "  ".join(f"{key} {v:.3f}" for key, v in res[ir].items()))
        plant = res[0.0]["O0"] >= 0.30
        h1 = all(res[0.0][o] <= 0.065 for o in ("O1", "O3", "O5"))
        over = all(res[ir]["O5"] - res[ir]["O3"] >= 0.10 for ir in (1.0,)) or \
            all(res[ir]["O5"] - res[ir]["O3"] >= 0.10 for ir in (2.0,))
        print(f"  plant RED {plant}  H1 {h1}  OVERTURN (O5 beats O3 by >= 0.10 at IR 1 or 2) {over}")
        ok &= plant and h1
    print("VERDICT:", "read the overturn lines (H1 and the plant hold)" if ok
          else "NOT CONFIRMED: read the hypotheses above")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
