r"""F53 S1-3 n_eff, STEP 4 (session A10): the pre-registered simulation.
Committed with research/R-F53-S1-breadth.md section 5 BEFORE its first run.

THE QUESTION. T-R3 (promotion_judge.shortfall_ci_gate) reads a 95% CI on a
pool's MEAN per-fill shortfall once the pool holds n >= 30 fills. S1-3 mirrors
that floor. Does the CI's coverage of the true mean shortfall depend on
  (a) rho_w, the WITHIN-member correlation of shortfalls (Kish's object), or
  (b) rho_r, the CROSS-member correlation of daily RETURNS (live-review's N1)?

THE MODEL. A pool of m members, k fills each (n = m*k = 30). A fill's
shortfall is  mu + u_i + e_ij,  with u_i ~ N(0, rho_w) a member effect and
e_ij ~ N(0, 1 - rho_w), so the intraclass correlation is rho_w. Member returns
are drawn with correlation rho_r and do NOT enter the shortfall. That is the
claim being tested: return correlation is a different object. Every draw comes
from a seeded RNG; no clock is read.

THE READERS, each a 95% two-sided interval on mu:
  RAW     mean +- 1.96 s / sqrt(n)                          (T-R3 today, N0)
  N1      the RAW width x sqrt(1 + (m-1) rho_r_hat)         (live-review's formula, rho_r_hat
                                                             from 54 return days)
  KISH    the RAW width x sqrt(1 + (k-1) rho_w_hat)         (the one-way ANOVA ICC, truncated
                                                             at 0; Kish's own form)
Coverage = the share of draws whose interval holds mu.

Run:  py -3.14 scripts/mc_s13_neff.py
"""
from __future__ import annotations

import math
import random
import statistics as st

R24 = {
    "red": ["RAW at rho_w = 0.30 (m 2, k 15): coverage < 0.90, the model reaches clustering"],
    "green": "coverage of RAW is governed by rho_w, not rho_r; N1 repairs nothing it should",
    "decision": "H1: RAW coverage at rho_w 0 is >= 0.93 for EVERY rho_r. H2: N1 at rho_w 0 and "
                "rho_r 0.74 is >= 0.98 (it discounts with no cause), and N1 at rho_w 0.30 and "
                "rho_r 0 equals RAW within 0.01 (it repairs nothing). If H1 and H2 hold on every "
                "seed, N1 stays dropped. Overturn of the step-3 recommendation: if RAW coverage "
                "at rho_w 0.10 (chosen a priori as a plausible floor for same-instrument cost "
                "clustering) is < 0.90 at either pool shape, the recommendation moves to: n_eff "
                "(Kish, within-member) belongs IN T-R3 by section 46.3, and S1-3's N4 becomes a "
                "gate-change proposal",
}

SEEDS = (7, 11, 767, 31117)
DRAWS = 4000            # chosen a priori: a coverage SE of about 0.0035 at 0.95
SHAPES = ((2, 15), (3, 10))          # (members, fills each): the leading pools' shapes, scaled to n 30
RHO_W = (0.0, 0.05, 0.10, 0.30)
RHO_R = (0.0, 0.57, 0.74)            # 0.57 and 0.74: LF04.09's CHF pair on 54 and 30 days
RET_DAYS = 54
Z = 1.959963984540054


def _icc(groups):
    k = len(groups[0])
    m = len(groups)
    grand = st.fmean(x for g in groups for x in g)
    msb = k * sum((st.fmean(g) - grand) ** 2 for g in groups) / (m - 1)
    msw = sum((x - st.fmean(g)) ** 2 for g in groups for x in g) / (m * (k - 1))
    r = (msb - msw) / (msb + (k - 1) * msw) if (msb + (k - 1) * msw) > 0 else 0.0
    return max(0.0, r)


def _rho_r_hat(rng, m, rho_r):
    common = [rng.gauss(0, 1) for _ in range(RET_DAYS)]
    series = [[math.sqrt(rho_r) * c + math.sqrt(1 - rho_r) * rng.gauss(0, 1) for c in common]
              for _ in range(m)]
    rs = []
    for i in range(m):
        for j in range(i + 1, m):
            rs.append(st.correlation(series[i], series[j]))
    return max(0.0, st.fmean(rs))


def cell(seed, m, k, rho_w, rho_r):
    rng = random.Random(f"{seed}:{m}:{k}:{rho_w}:{rho_r}")
    hit = {"RAW": 0, "N1": 0, "KISH": 0}
    for _ in range(DRAWS):
        groups = []
        for _i in range(m):
            u = rng.gauss(0, math.sqrt(rho_w)) if rho_w > 0 else 0.0
            groups.append([u + rng.gauss(0, math.sqrt(1 - rho_w)) for _j in range(k)])
        xs = [x for g in groups for x in g]
        n = len(xs)
        mean, s = st.fmean(xs), st.stdev(xs)
        w = Z * s / math.sqrt(n)
        widths = {"RAW": w,
                  "N1": w * math.sqrt(1 + (m - 1) * _rho_r_hat(rng, m, rho_r)),
                  "KISH": w * math.sqrt(1 + (k - 1) * _icc(groups))}
        for key, wd in widths.items():
            hit[key] += abs(mean) <= wd          # the true mu is 0
    return {key: v / DRAWS for key, v in hit.items()}


def main() -> int:
    ok = True
    for seed in SEEDS:
        print(f"seed {seed}")
        res = {}
        for (m, k) in SHAPES:
            for rw in RHO_W:
                for rr in RHO_R:
                    res[(m, k, rw, rr)] = c = cell(seed, m, k, rw, rr)
                    print(f"  m {m} k {k} rho_w {rw:.2f} rho_r {rr:.2f}: "
                          + "  ".join(f"{key} {v:.3f}" for key, v in c.items()))
        plant = res[(2, 15, 0.30, 0.0)]["RAW"] < 0.90
        h1 = all(res[(m, k, 0.0, rr)]["RAW"] >= 0.93 for (m, k) in SHAPES for rr in RHO_R)
        h2 = all(res[(m, k, 0.0, 0.74)]["N1"] >= 0.98 for (m, k) in SHAPES) and \
            all(abs(res[(m, k, 0.30, 0.0)]["N1"] - res[(m, k, 0.30, 0.0)]["RAW"]) <= 0.01 for (m, k) in SHAPES)
        over = any(res[(m, k, 0.10, rr)]["RAW"] < 0.90 for (m, k) in SHAPES for rr in RHO_R)
        print(f"  plant RED {plant}  H1 {h1}  H2 {h2}  OVERTURN (RAW < 0.90 at rho_w 0.10) {over}")
        ok &= plant and h1 and h2
    print("VERDICT:", "N1 stays dropped" if ok else "NOT CONFIRMED: read the hypotheses above")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
