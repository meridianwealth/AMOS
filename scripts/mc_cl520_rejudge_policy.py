"""CL-520 / R-CL520-1: when is a judged row re-checked after its delay figure
changes, and may a re-check PROMOTE as well as retire? Three designs, break-tested.

    py -3.14 scripts/mc_cl520_rejudge_policy.py [--seeds 520 1148 20261111] [--out PATH]

Hussain, 2026-11-11, on R-CL520-1: *"can we not just re check the delay itself
and then even keep an option of promoting as well? breaktest both proposal"*.

R24 — PRE-REGISTERED 2026-11-11 before the first run (session A6's fork).

THE DESIGNS
  AS-BUILT  (R-CL520-1, provisional; `fill_convention.bound_rejudges_due`): a row
            priced on the A-PRIORI bound owes one re-run when a derived or
            measured bound appears; RETIRE-ONLY. A row priced on a DERIVED bound is
            never re-run again (the basis prefix check).
  P1        re-measure the bound on a schedule and re-check a row only when the
            new bound moved MATERIALLY from the figure the row was priced on:
            |ln b_new - ln b_old| > 1.96 * sqrt(s_old^2 + s_new^2), where s is the
            bootstrap sd of ln(bound) at that n (s = 0 for a declared figure).
            Retire-only.
  P2a       re-check (as-built's trigger), and a fail that passes under the new
            figure is PROMOTED; the re-check is not counted.
  P2b-row   P2a, but the re-check is counted for THAT row as a second look:
            the promotion bar is Sidak over two looks, t > PHI^-1(1 - 0.025/2).
  P2b-pool  P2a, but the re-checks are added to the KC4 pool count:
            `pool_deflation.expected_bar_change(K, K + M)` scales the bar.
  P2c       a promotion needs a pass on FRESH bars after the re-check (a forward
            holdout of the same length), never the reused holdout.

THE JUDGE PROXY. A row passes when its holdout t-stat exceeds T_PASS = 1.96,
the research judge of `scripts/mc_cl476_fill_convention.py` (its T_PASS);
one-sided nominal false-pass 0.025 on a null. Grade E: a proxy, not the judge.

THE VERDICT-FLIP WORLD. Per-bar returns at fill delay d:
  r_t(d) = mu(d) + sigma * (sqrt(1 - w) * e_t + sqrt(w) * z_t(d)),
  mu(d) = mu0 * exp(-d / tau).
e_t is SHARED across delays (the holdout is reused); z_t(d) is the part of the
bar return that depends on when the fill lands, drawn afresh per delay figure.
So a re-check is a partly new look at the same data.
  * w in {0.1, 0.3, 0.6}.
  * T = 5,000 bars.
  * Nulls: mu0 = 0.
  * Fast edges: tau = 1,800 s, t at d = 0 ~ N(3, 1).
  * Slow edges: tau = 360,000 s.
  * Old figure: the declared 3,600 s. New: 5 s (the cutover).

THE DELAY WORLD (P1). Close-to-decision delays are lognormal, as in
`scripts/mc_f153_broker_bars.py` I3: median 2 to 20 s, sigma 0.3 to 1.0. The
bound is `execution_delay.quantile_upper_bound(xs, 0.9)`, at n in {29, 100, 200}.
  * Stationary: two samples of one process.
  * Drift: the second sample's median is 2x the first. Two scales: seconds
    (5 to 10 s) and hour (1,800 to 3,600 s, an hourly cycle slowing).

CRITERIA (95% Wilson or two-proportion CIs; ties go to the simpler design,
AS-BUILT):
  C1  P1 false re-check on a stationary process: upper CI <= 0.10 at each n.
  C2  P1 power: cutover fire rate >= 0.99; drift fire rate reported per n.
  C3  P1 misses vs AS-BUILT on the cutover: re-checks it skips that AS-BUILT
      makes, upper CI <= 0.01. Drift: verdict flips each design misses,
      reported (AS-BUILT re-runs nothing once a row is priced on a derived
      bound).
  C4  AS-BUILT baseline: the false-retire rate on real edges at the cutover,
      and missed retirements (nulls that passed and still pass).
  C5  A P2 version HOLDS iff, in EVERY w world:
      (i)  its pipeline null false-pass rate (first pass or promoted) is not
           materially above AS-BUILT's: the two-proportion 95% CI upper bound of
           the difference is <= 0.005, the a-priori tolerance of one fifth of the
           nominal 0.025; and
      (ii) its true-promotion rate on fast edges that failed only at the old
           figure has a CI lower bound above 0.

PLANTS (each must read RED on its own target, or the gate is RED):
  PL1  P2a (no counting) is materially above AS-BUILT on C5 (i) in at least one
       w world.
  PL2  P1 with no materiality test (fire on any change) has a stationary fire
       rate >= 0.5.
  PL3  a "retire-only" that silently promotes adds a pass on some world (G1 RED).
TWIN G1: AS-BUILT never adds a pass, on every world.

AMENDMENT 1 (gate, trial 1 crashed at serialisation with no verdict read):
numpy booleans are cast to int before the record is written, and the P2b-pool
bar scale had been written as 1 + `expected_bar_change`, but that function
returns the RATIO sqrt(ln K'/ln K), so the scale is the ratio itself. Neither
change touches a criterion; trial 1 is counted.

Seeds 520, 1148 and 20261111 (fresh); 20,000 nulls and 2,000 edges of each kind
per world. The gate is GREEN when G1 holds and every plant is RED. The design
verdicts are FINDINGS reported beside it, never edited to make the gate GREEN.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.runtime.execution_delay import quantile_upper_bound  # noqa: E402
from adaptive_apex.research import pool_deflation as pdf  # noqa: E402

T_PASS = 1.96
T_SIDAK2 = 2.2414027276          # PHI^-1(1 - 0.025/2)
T = 5000
D_OLD, D_NEW = 3600.0, 5.0
W_WORLDS = (0.1, 0.3, 0.6)
N_NULL, N_EDGE = 20000, 2000
POOL_K = 5000                    # order of the KC4 pool (pool_deflation docstring: "about 5,000")
TOL = 0.005


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def diff_ci(k1, n1, k2, n2, z=1.96):
    p1, p2 = k1 / n1, k2 / n2
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2) or 1e-12
    d = p1 - p2
    return (d - z * se, d + z * se)


def tstat(rng, mu_bar, sigma, n, w, shared):
    """t-stat of n strategies' holdout means at one delay figure. `shared`:
    the e_t part, summarised as each strategy's mean of e over T bars."""
    z = rng.standard_normal(n) / math.sqrt(T)               # mean of z_t(d) over T
    m = mu_bar + sigma * (math.sqrt(1 - w) * shared + math.sqrt(w) * z)
    return m / (sigma / math.sqrt(T))


def flip_world(rng, w):
    sigma = 1.0
    res = {}
    kinds = {"null": (N_NULL, 0.0, 1800.0), "fast": (N_EDGE, None, 1800.0),
             "slow": (N_EDGE, None, 360000.0)}
    for kind, (n, mu0, tau) in kinds.items():
        shared = rng.standard_normal(n) / math.sqrt(T)
        if mu0 is None:
            t0 = rng.normal(3.0, 1.0, n)
            mu0v = t0 * sigma / math.sqrt(T)
        else:
            mu0v = np.zeros(n)
        mu_old = mu0v * math.exp(-D_OLD / tau)
        mu_new = mu0v * math.exp(-D_NEW / tau)
        t_old = tstat(rng, mu_old, sigma, n, w, shared)
        t_new = tstat(rng, mu_new, sigma, n, w, shared)
        # P2c: a fresh forward holdout at the new figure (no shared part)
        t_fresh = tstat(rng, mu_new, sigma, n, 1.0, np.zeros(n))
        res[kind] = (t_old, t_new, t_fresh, n)
    return res


def designs(t_old, t_new, t_fresh, m_rechecks, plant_promote=False):
    first = t_old > T_PASS
    out = {}
    asb = first & (t_new > T_PASS)                       # retire-only
    if plant_promote:
        asb = asb | (~first & (t_new > T_PASS + 0.5))     # PL3: a silent promotion
    out["AS-BUILT"] = asb
    out["P2a"] = (t_new > T_PASS)
    out["P2b-row"] = asb | (~first & (t_new > T_SIDAK2))
    scale = pdf.expected_bar_change(POOL_K, POOL_K + m_rechecks)   # a RATIO, sqrt(ln K'/ln K)
    out["P2b-pool"] = asb | (~first & (t_new > T_PASS * scale))
    out["P2c"] = asb | (~first & (t_fresh > T_PASS))
    return out, first, scale


def run_flip(seed):
    rng = np.random.default_rng([seed, 520])
    worlds = {}
    pl1 = False
    c5 = {d: True for d in ("P2a", "P2b-row", "P2b-pool", "P2c")}
    g1 = True
    pl3 = False
    for w in W_WORLDS:
        wr = flip_world(rng, w)
        m = sum(v[3] for v in wr.values())
        row = {}
        per = {}
        for kind, (to, tn, tf, n) in wr.items():
            out, first, scale = designs(to, tn, tf, m)
            outp, _, _ = designs(to, tn, tf, m, plant_promote=True)
            g1 &= bool(np.all(out["AS-BUILT"] <= first))
            pl3 |= bool(np.any(outp["AS-BUILT"] & ~first))
            per[kind] = {k: int(v.sum()) for k, v in out.items()}
            per[kind]["first_pass"] = int(first.sum())
            per[kind]["failed_first"] = int((~first).sum())
            per[kind]["n"] = n
            if kind == "fast":
                per[kind]["false_retire_asbuilt"] = int((first & ~out["AS-BUILT"]).sum())
                for d in c5:
                    prom = int((out[d] & ~first).sum())
                    lo, hi = wilson(prom, max(1, int((~first).sum())))
                    per[kind][f"{d}_true_promotion"] = [prom, round(lo, 4), round(hi, 4)]
            if kind == "null":
                per[kind]["missed_retire_asbuilt"] = int(out["AS-BUILT"].sum())
            per[kind]["pool_bar_scale"] = round(scale, 5)
        nn = per["null"]["n"]
        k_ab = per["null"]["AS-BUILT"]
        for d in c5:
            lo, hi = diff_ci(per["null"][d], nn, k_ab, nn)
            prom_lo = per["fast"][f"{d}_true_promotion"][1]
            holds = hi <= TOL and prom_lo > 0
            row[d] = {"null_pass": per["null"][d], "asbuilt_null_pass": k_ab,
                      "diff_ci": [round(lo, 5), round(hi, 5)], "holds": holds}
            c5[d] &= holds
            if d == "P2a" and hi > TOL and lo > 0:
                pl1 = True
        worlds[str(w)] = {"per_kind": per, "C5": row}
    return {"worlds": worlds, "C5_holds": c5, "G1": g1, "PL1_red": pl1, "PL3_red": pl3}


def _bound(xs):
    return quantile_upper_bound(list(xs), 0.9)


def _log_sd(rng, xs, b=200):
    xs = np.asarray(xs)
    vals = []
    for _ in range(b):
        u = _bound(rng.choice(xs, size=len(xs), replace=True))
        if u is not None and u > 0:
            vals.append(math.log(u))
    return float(np.std(vals)) if len(vals) > 10 else float("inf")


def run_p1(seed, worlds=150):
    rng = np.random.default_rng([seed, 1])
    out = {}
    for n in (29, 100, 200):
        stat = plant = drift_s = drift_h = 0
        cut = 0
        for _ in range(worlds):
            mu = math.log(rng.uniform(2, 20))
            sg = rng.uniform(0.3, 1.0)
            a = np.exp(rng.normal(mu, sg, n))
            bb = np.exp(rng.normal(mu, sg, n))
            b1, b2 = _bound(a), _bound(bb)
            s1, s2 = _log_sd(rng, a), _log_sd(rng, bb)
            thr = 1.96 * math.sqrt(s1 * s1 + s2 * s2)
            stat += int(abs(math.log(b2) - math.log(b1)) > thr)
            plant += int(b2 != b1)
            cut += int(abs(math.log(b2) - math.log(D_OLD)) > 1.96 * s2)
            c = np.exp(rng.normal(mu + math.log(2), sg, n))
            bc, sc = _bound(c), _log_sd(rng, c)
            drift_s += int(abs(math.log(bc) - math.log(b1)) > 1.96 * math.sqrt(s1 * s1 + sc * sc))
            # hour scale: the same shape at 1,800 s doubling to 3,600 s
            ah = a / math.exp(mu) * 1800.0
            ch = c / math.exp(mu) * 1800.0
            bh1, bh2 = _bound(ah), _bound(ch)
            sh1, sh2 = _log_sd(rng, ah), _log_sd(rng, ch)
            drift_h += int(abs(math.log(bh2) - math.log(bh1)) > 1.96 * math.sqrt(sh1 * sh1 + sh2 * sh2))
        out[str(n)] = {"stationary_fire": [stat, *map(lambda x: round(x, 4), wilson(stat, worlds))],
                       "plant_no_test_fire": [plant, *map(lambda x: round(x, 4), wilson(plant, worlds))],
                       "cutover_fire": [cut, *map(lambda x: round(x, 4), wilson(cut, worlds))],
                       "drift2x_seconds_fire": [drift_s, *map(lambda x: round(x, 4), wilson(drift_s, worlds))],
                       "drift2x_hour_fire": [drift_h, *map(lambda x: round(x, 4), wilson(drift_h, worlds))],
                       "worlds": worlds}
    c1 = all(v["stationary_fire"][2] <= 0.10 for v in out.values())
    c2 = all(v["cutover_fire"][1] >= 0.99 or v["cutover_fire"][0] == v["worlds"] for v in out.values())
    c3 = all(v["cutover_fire"][0] == v["worlds"] for v in out.values())
    pl2 = all(v["plant_no_test_fire"][0] / v["worlds"] >= 0.5 for v in out.values())
    return {"by_n": out, "C1": c1, "C2": c2, "C3_cutover_none_missed": c3, "PL2_red": pl2}


def drift_flips(seed):
    """Verdict flips a 2x hour-scale drift (1,800 s to 3,600 s) causes on fast
    edges, and which design re-checks them: AS-BUILT never (priced on a derived
    bound); P1 when its test fires (its measured hour-scale fire rate)."""
    rng = np.random.default_rng([seed, 2])
    sigma, n, tau = 1.0, N_EDGE, 1800.0
    t0 = rng.normal(3.0, 1.0, n)
    mu0 = t0 * sigma / math.sqrt(T)
    shared = rng.standard_normal(n) / math.sqrt(T)
    ta = tstat(rng, mu0 * math.exp(-1800 / tau), sigma, n, 0.3, shared)
    tb = tstat(rng, mu0 * math.exp(-3600 / tau), sigma, n, 0.3, shared)
    flips = int(((ta > T_PASS) & ~(tb > T_PASS)).sum())
    return {"passes_at_1800": int((ta > T_PASS).sum()), "flip_to_fail_at_3600": flips}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="*", default=[520, 1148, 20261111])
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    rows = []
    for s in a.seeds:
        f = run_flip(s)
        p = run_p1(s)
        d = drift_flips(s)
        green = f["G1"] and f["PL1_red"] and f["PL3_red"] and p["PL2_red"]
        rows.append({"seed": s, "flip": f, "p1": p, "drift_flips": d, "GREEN": green})
    ok = all(r["GREEN"] for r in rows)
    text = json.dumps({"gate": "mc_cl520_rejudge_policy", "verdict": "GREEN" if ok else "RED",
                       "seeds": rows}, indent=1)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", a.out)
    print(text)
    print("GREEN" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
