r"""F15 PREMIUM-AND-BUCKET-ROUTE gate (CL-46, CL-74, CL-75): three pre-registered
Monte Carlos, each deciding one design by a rule fixed before it ran.

    py -3.14 scripts/mc_f15_premium_bucket_route.py [--seed 20261026] [--reps 400]
    py -3.14 scripts/mc_f15_premium_bucket_route.py --plant random-loo         (RED)
    py -3.14 scripts/mc_f15_premium_bucket_route.py --plant holdout-nominate   (RED)
    py -3.14 scripts/mc_f15_premium_bucket_route.py --plant sweep-quota        (RED)

The rules are `artifacts/mc_f15_premium_bucket_route/preregistration.md` (sha1 in
`prereg_sha1.txt`, carried on every record). MC-1 measures the module
`adaptive_apex/research/bucket_verdict.py` itself (its functions, not a copy) on
addendum 461's world (`scripts/mc_bucket_concentration.py` `make_bucket`, reused),
extended to N 40 and 184 and a QUARTER class; MC-2 the hold nominator
(`screen_core.hold_screen_psr`, called) end to end against the hold route's doors;
MC-3 the quota look inside a bucket.

Invariants (the gate is GREEN only if all hold and every plant ran RED):
  I1 R-A applied: the module's equal-means test is R-A's choice on this seed, or the
     default Hotelling while Hotelling holds its own WIDE size clause (amendment 3)
  I2 R-C: verdict validity (WIDE -> BUCKET_WIDE >= 85%; ONE -> SINGLE_NAME >= 85%;
     QUARTER at N >= 40 not BUCKET_WIDE >= 70%; NULL passes <= 7%)
  I3 R-B applied: the module's LOO_BAR is the bar R-B selects
  I4 R-D applied: the module's nominator is R-D's choice on this seed, or the default
     N1 while R-D passes an arm at all (amendment 3: a seed split keeps the default);
     and the holdout-nominate plant at least doubles the Sharpe-0 false pass
  I5 R-F applied: the quota policy the module declares is the one R-F selects, and
     it beats SWEEP by >= 1.0 member
  I6 the module's LOO ratio and Hotelling agree with 461's reference functions to
     1e-9 on the same matrices (oracle), and the gate's replicated verdict equals
     the module's `read` on sampled matrices
  I7 determinism: MC-3 and an MC-1 slice give identical numbers run twice

DETERMINISM: every world is drawn from numpy Generators seeded from --seed and a
fixed per-table offset; nothing reads the clock.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.research import bucket_verdict as bv  # noqa: E402
from adaptive_apex.research import hold_route as hr  # noqa: E402
from adaptive_apex.prospecting import presence as pr  # noqa: E402
from adaptive_apex.research.deflated_sharpe import probabilistic_sharpe  # noqa: E402
import scripts.mc_bucket_concentration as bc  # noqa: E402
import scripts.plant_strategies as ps  # noqa: E402

OUT = REPO / "artifacts" / "mc_f15_premium_bucket_route"
ANN = 252.0

R24 = {
    "red": [
        "--plant random-loo: the LOO ratio drops a RANDOM member - I2 RED (ONE no longer read SINGLE_NAME)",
        "--plant holdout-nominate: the hold nominator reads the HOLDOUT - I4 RED (reuse inflates the Sharpe-0 pass)",
        "--plant sweep-quota: the quota look keeps sweep order - I5 RED (beats SWEEP by < 1 member)",
    ],
    "green": [
        "I1 the module's equal-means test is the one rule R-A selects",
        "I2 verdict validity per rule R-C",
        "I3 the module's LOO bar is the one rule R-B selects",
        "I4 the module's hold nominator is the one rule R-D selects; the reuse plant is visible",
        "I5 the module's quota policy is the one rule R-F selects and beats SWEEP by >= 1 member",
        "I6 the module's LOO ratio and Hotelling equal 461's reference functions to 1e-9",
        "I7 the same seed run twice gives identical numbers",
    ],
    "same_path": "each plant runs the same world builders and the same module functions; only the "
                 "one step the plant names is swapped",
    "seeds": {"fixed": [20261026, 7], "fresh": "1026, run once and recorded"},
}

CLASSES = ("NULL", "WIDE", "UNEQUAL", "HALF", "ONE", "QUARTER")
ALPHA = 0.05      # amendment 3: the materiality standard for every rule


def rate_fails(k, n, bar, good):
    """A rate-against-bar clause FAILS only if an exact one-sided binomial test
    rejects 'the true rate is on the good side' (good: 'ge' or 'le')."""
    from scipy.stats import binomtest
    if n == 0:
        return False
    alt = "less" if good == "ge" else "greater"
    return binomtest(int(k), int(n), bar, alternative=alt).pvalue < ALPHA


def beats(k1, n1, k2, n2, margin=0.0):
    """A two-arm clause HOLDS only if a one-sided z-test rejects
    p1 - p2 <= margin."""
    from scipy.stats import norm
    if not n1 or not n2:
        return False
    p1, p2 = k1 / n1, k2 / n2
    se = math.sqrt(max(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2, 1e-12))
    return (1 - norm.cdf((p1 - p2 - margin) / se)) < ALPHA
LOO_GRID = (0.3, 0.4, 0.5, 0.6, 0.7)


# =============================================================== MC-1
def make_bucket(rng, bases, cls, n, N, rho, gaussian):
    if cls != "QUARTER":
        return bc.make_bucket(rng, bases, cls, n, N, rho, gaussian)[0]
    vf = math.sqrt(rho + (1.0 - rho) / N)
    s0 = bc.BASKET_SR * vf
    k = max(N // 4, 1)
    drift = np.zeros(N)
    drift[rng.choice(N, k, replace=False)] = s0 * N / k
    if gaussian:
        F = rng.standard_normal(n); E = rng.standard_normal((N, n))
    else:
        F = bc._boot_unit(rng, bases[rng.integers(0, len(bases))], n)
        E = np.stack([bc._boot_unit(rng, bases[rng.integers(0, len(bases))], n) for _ in range(N)])
    R = math.sqrt(rho) * F[None, :] + math.sqrt(1.0 - rho) * E
    return R + (drift / math.sqrt(ANN))[:, None]


def mc1_table(seed, bases, reps, Ns, ns, rho, gaussian, plant=None):
    rng = np.random.default_rng(seed)
    out = {}
    for N in Ns:
        for n in ns:
            for cls in CLASSES:
                if cls == "QUARTER" and N < 12:
                    continue
                c = {"baskets": 0, "passed": 0, "hot_defined": 0, "hot_flag": 0, "disp_flag": 0,
                     "verdict": {v: 0 for v in bv.VERDICTS}, "loo_flag": {str(b): 0 for b in LOO_GRID}}
                for r in range(reps):
                    R = make_bucket(rng, bases, cls, n, N, rho, gaussian)
                    c["baskets"] += 1
                    if n < bv.MIN_BARS:                      # the module's domain, first
                        c["verdict"][bv.UNMEASURED] += 1
                        continue
                    passed = bv.basket_doors(R.mean(0))[0]
                    if not passed:
                        c["verdict"][bv.NO_EDGE] += 1
                        continue
                    c["passed"] += 1
                    if plant == "random-loo":
                        drop = int(rng.integers(0, N))
                        full = bv._sr(R.mean(0)); rest = bv._sr(np.delete(R, drop, 0).mean(0))
                        ratio = rest / full if full > 0 else float("nan")
                    else:
                        ratio = bv.loo_ratio(R)[0]
                    for b in LOO_GRID:
                        c["loo_flag"][str(b)] += int(np.isfinite(ratio) and ratio < b)
                    hp = bv.hotelling_p(R)
                    _vs = int(rng.integers(0, 2 ** 31))
                    if hp is not None:
                        c["hot_defined"] += 1
                        c["hot_flag"] += int(hp < bv.EQUAL_MEANS_ALPHA)
                    dp = bv.dispersion_p(R, seed=int(rng.integers(0, 2 ** 31)))
                    c["disp_flag"] += int(dp is not None and dp < bv.EQUAL_MEANS_ALPHA)
                    # the verdict, by the module's own rule, with the plant's ratio
                    if np.isfinite(ratio) and ratio < bv.LOO_BAR:
                        v = bv.SINGLE_NAME
                    elif bv.equal_means_p(R, seed=_vs)[1] is None:
                        v = bv.UNMEASURED
                    elif bv.equal_means_p(R, seed=_vs)[1] < bv.EQUAL_MEANS_ALPHA:
                        v = bv.MIXED
                    else:
                        v = bv.BUCKET_WIDE
                    c["verdict"][v] += 1
                out[f"N{N}|n{n}|{cls}"] = c
    return out


def _rate(c, key):
    return (c[key] / c["passed"]) if c["passed"] else None


def rule_RA(tables):
    """Dispersion everywhere iff, wherever both are defined, its WIDE flag rate
    is not significantly above .07 AND its HALF power is significantly above
    hotelling's - .10 (amendment 3); else the default, hotelling-where-defined."""
    ok, rows = True, []
    for name, t in tables.items():
        for key, c in t.items():
            N, n, cls = key.split("|")
            if not c["passed"] or c["hot_defined"] < c["passed"]:
                continue
            P = c["passed"]
            if cls == "WIDE" and rate_fails(c["disp_flag"], P, 0.07, "le"):
                ok = False; rows.append((name, key, "WIDE disp", c["disp_flag"] / P))
            if cls == "HALF" and not beats(c["disp_flag"], P, c["hot_flag"], P, -0.10):
                ok = False; rows.append((name, key, "HALF disp not >= hot-0.10",
                                         c["disp_flag"] / P, c["hot_flag"] / P))
    return (bv.DISPERSION if ok else bv.HOTELLING), rows


def hotelling_holds_size(tables):
    """The DEFAULT arm's own clause: wherever Hotelling is defined, its WIDE
    flag rate is not significantly above 0.07."""
    for t in tables.values():
        for key, c in t.items():
            if key.endswith("|WIDE") and c["hot_defined"] and \
                    rate_fails(c["hot_flag"], c["hot_defined"], 0.07, "le"):
                return False
    return True


def rule_RB(tables):
    """0.5 stands unless a bar raises ONE power >= .10 with WIDE/UNEQUAL flags
    no higher than 0.5's in EVERY world where ONE passes."""
    best = 0.5
    for b in (0.3, 0.4, 0.6, 0.7):
        good, any_world = True, False
        for t in tables.values():
            for key, c in t.items():
                N, n, cls = key.split("|")
                if cls != "ONE" or not c["passed"]:
                    continue
                any_world = True
                P = c["passed"]
                if not beats(c["loo_flag"][str(b)], P, c["loo_flag"]["0.5"], P, 0.10):
                    good = False
                for cl2 in ("WIDE", "UNEQUAL"):
                    c2 = t.get(f"{N}|{n}|{cl2}")
                    if c2 and c2["passed"] and beats(c2["loo_flag"][str(b)], c2["passed"],
                                                     c2["loo_flag"]["0.5"], c2["passed"], 0.0):
                        good = False
        if good and any_world:
            best = b
            break
    return best


def rule_RC(base):
    """R-C's four clauses, on the declared domain (amendment 2); below it every
    verdict must read UNMEASURED."""
    fails = []
    for key, c in base.items():
        N, n, cls = key.split("|")
        Nv = int(N[1:])
        if int(n[1:]) < bv.MIN_BARS:
            if c["verdict"][bv.UNMEASURED] != c["baskets"]:
                fails.append((key, "below domain not UNMEASURED", c["verdict"]))
            continue
        if cls == "NULL" and rate_fails(c["passed"], c["baskets"], 0.07, "le"):
            fails.append((key, "NULL pass", c["passed"] / c["baskets"]))
        if not c["passed"]:
            continue
        v = c["verdict"]; P = c["passed"]
        if cls == "WIDE" and rate_fails(v[bv.BUCKET_WIDE], P, 0.85, "ge"):
            fails.append((key, "WIDE->BUCKET_WIDE", v[bv.BUCKET_WIDE] / P))
        if cls == "ONE" and Nv in (6, 12) and rate_fails(v[bv.SINGLE_NAME], P, 0.85, "ge"):
            fails.append((key, "ONE->SINGLE_NAME", v[bv.SINGLE_NAME] / P))
        if cls == "QUARTER" and Nv >= 40 and rate_fails(P - v[bv.BUCKET_WIDE], P, 0.70, "ge"):
            fails.append((key, "QUARTER not wide", 1 - v[bv.BUCKET_WIDE] / P))
    return fails


# =============================================================== MC-2
def _series(rng, bases, T, sr, ar=0.0, gaussian=False):
    e = rng.standard_normal(T) if gaussian else bc._boot_unit(rng, bases[rng.integers(0, len(bases))], T)
    if ar:
        x = np.empty(T); prev = 0.0
        for t in range(T):
            prev = ar * prev + e[t]; x[t] = prev
        e = x / x.std()
    return e + sr / math.sqrt(ANN)


def _ma_rule(r, fast=50, slow=200):
    p = np.cumsum(r)
    out = np.zeros_like(r)
    cs = np.concatenate([[0.0], np.cumsum(p)])
    for t in range(slow, len(r)):
        f = (cs[t] - cs[t - fast]) / fast; s = (cs[t] - cs[t - slow]) / slow
        out[t] = r[t] if f > s else 0.0          # decide at t-1's prices, earn at t
    return out[slow:]


def psr_lo(x):
    x = np.asarray(x, float)
    rho1 = float(np.corrcoef(x[:-1], x[1:])[0, 1])
    n_eff = min(len(x), max(10, int(len(x) * (1 - rho1) / (1 + rho1))))
    sr = float(x.mean() / x.std(ddof=1)); sk, ku = bv._moments(x)
    return probabilistic_sharpe(sharpe=sr, threshold=0.0, observations=n_eff, skewness=sk, kurtosis=ku)


def mc2_table(seed, bases, reps, plant=None, ar=0.0):
    rng = np.random.default_rng(seed)
    res = {}
    for T in (1100, 3300):
        for sr in (0.0, 0.25, 0.5, 1.0):
            k = {"N1_nom": 0, "N1_pass": 0, "N2_nom": 0, "N2_pass": 0, "LO_nom": 0, "LO_pass": 0, "reps": reps}
            for _ in range(reps):
                r = _series(rng, bases, T, sr, ar=ar)
                dev_n = int(T * 0.75)
                dev, held = r[:dev_n], r[dev_n:]
                screen = held if plant == "holdout-nominate" else dev
                n1 = hr.nominate_hold(screen, nominator=hr.N1)[0]
                passes = bv.basket_doors(held)[0]
                k["N1_nom"] += n1; k["N1_pass"] += int(n1 and passes)
                tm = _ma_rule(dev)
                n2 = n1 and bv._sr(dev[200:]) > bv._sr(tm)
                k["N2_nom"] += int(n2); k["N2_pass"] += int(n2 and passes)
                lo = psr_lo(screen) >= hr.NOMINATE_PSR
                k["LO_nom"] += int(lo); k["LO_pass"] += int(lo and passes)
            res[f"T{T}|sr{sr}"] = k
    return res


def rule_RD(t, t_ar):
    """Amendment 3: rate-vs-bar clauses fail only if significant; an arm
    replaces the default N1 only on a significant comparison."""
    def ok(arm, tab):
        r = tab["T3300|sr0.0"]["reps"]
        bad = (rate_fails(tab["T3300|sr0.0"][f"{arm}_pass"], r, 0.05, "le")
               or rate_fails(tab["T1100|sr0.0"][f"{arm}_pass"], r, 0.05, "le")
               or rate_fails(tab["T3300|sr1.0"][f"{arm}_pass"], r, 0.50, "ge"))
        return not bad
    chosen = hr.N1 if ok("N1", t) else None
    if chosen is None:
        return None
    r = t["T3300|sr0.0"]["reps"]
    z1 = sum(t[k]["N1_nom"] for k in t if k.endswith("sr0.0"))
    z2 = sum(t[k]["N2_nom"] for k in t if k.endswith("sr0.0"))
    n0 = 2 * r
    fewer = beats(z1, n0, z2, n0, 0.25 * z1 / n0)
    lossy = any(rate_fails(t[k]["N1_pass"] - t[k]["N2_pass"], t[k]["reps"], 0.05, "le")
                for k in t)
    if ok("N2", t) and fewer and not lossy:
        chosen = hr.N2
    elif ok("LO", t):
        f_lo = t_ar["T3300|sr0.0"]["LO_pass"] + t_ar["T1100|sr0.0"]["LO_pass"]
        f_n1 = t_ar["T3300|sr0.0"]["N1_pass"] + t_ar["T1100|sr0.0"]["N1_pass"]
        if beats(f_n1, n0, f_lo, n0, 0.0):
            chosen = hr.N1_LO
    return chosen


def mc2_bessembinder(seed, bases, reps):
    """Six names, two carry (SR 1.6), four do not (SR -0.2); their basket beside them."""
    rng = np.random.default_rng(seed)
    single = {"nom": 0, "lost": 0}; basket = {"nom": 0, "lost": 0}
    for _ in range(reps):
        T = 3300; dev_n = int(T * 0.75)
        srs = np.array([1.6, 1.6, -0.2, -0.2, -0.2, -0.2])
        F = bc._boot_unit(rng, bases[rng.integers(0, len(bases))], T)
        R = np.stack([math.sqrt(0.3) * F + math.sqrt(0.7) * bc._boot_unit(rng, bases[rng.integers(0, len(bases))], T)
                      + s / math.sqrt(ANN) for s in srs])
        for x, acc in [(R[i], single) for i in range(6)] + [(R.mean(0), basket)]:
            d, h = x[:dev_n], x[dev_n:]
            if hr.nominate_hold(d, nominator=hr.N1)[0]:
                acc["nom"] += 1
                acc["lost"] += int(bv._sr(h) < 0.5 * bv._sr(d))
    for acc in (single, basket):
        acc["retention_loss"] = acc["lost"] / acc["nom"] if acc["nom"] else None
    return {"single": single, "basket": basket}


# =============================================================== MC-3
POLICIES = ("SWEEP", "FEWEST", "MAXVAR", "APT", "THOMPSON")


def mc3(seed, buckets=400, M=20, K=20):
    rng = np.random.default_rng(seed)
    tot = {p: {"correct": 0, "wrong": 0} for p in POLICIES}
    per = {p: [] for p in POLICIES}
    for _ in range(buckets):
        p_true = rng.choice([0.1, 0.5, 0.9], size=M, p=[0.4, 0.2, 0.4])
        att0 = np.array([rng.choice([1, 2, 3, int(rng.integers(4, 11))], p=[0.64, 0.16, 0.08, 0.12]) for _ in range(M)])
        hit0 = rng.binomial(att0, p_true)
        looks = rng.random((M, 200))                      # common random numbers across policies
        for pol in POLICIES:
            a = hit0.astype(float).copy(); n = att0.astype(float).copy(); used = np.zeros(M, int)
            prng = np.random.default_rng(int(rng.integers(0, 2 ** 31)))
            for _k in range(K):
                states = [pr.quota_state(int(a[i]), int(n[i])) for i in range(M)]
                if pol == "SWEEP":
                    i = 0
                else:
                    i = pr.choose_quota_member([(f"m{j}", int(a[j]), int(n[j])) for j in range(M)],
                                               policy=pol, rng=prng)
                    if i is None:
                        break
                    i = int(i[1:])
                hit = looks[i, used[i]] < p_true[i]; used[i] += 1
                a[i] += hit; n[i] += 1
            right = 0
            for i in range(M):
                st = pr.quota_state(int(a[i]), int(n[i]))
                if st == pr.UNDECIDED:
                    continue
                truth = {0.9: pr.STATE_PRESENT, 0.1: pr.STATE_ABSENT}.get(float(p_true[i]))
                tot[pol]["correct" if st == truth else "wrong"] += 1
                right += int(st == truth)
            per[pol].append(right)
    out = {p: {k: v / buckets for k, v in d.items()} for p, d in tot.items()}
    for p in POLICIES:
        out[p]["per_bucket"] = per[p]
    return out


def _paired_beats(x, y, margin):
    """One-sided paired t-test that mean(x - y) > margin."""
    from scipy.stats import ttest_1samp
    d = np.asarray(x, float) - np.asarray(y, float) - margin
    if np.allclose(d, d[0]):
        return bool(d[0] > 0)
    return ttest_1samp(d, 0.0, alternative="greater").pvalue < ALPHA


def rule_RF(t, plant=None):
    """Amendment 3: the simplest policy the best does NOT significantly beat;
    it must beat SWEEP by more than 1.0 member significantly (paired)."""
    order = ("FEWEST", "MAXVAR", "APT", "THOMPSON")
    best = max(order, key=lambda p: t[p]["correct"])
    chosen = next(p for p in order
                  if p == best or not _paired_beats(t[best]["per_bucket"], t[p]["per_bucket"], 0.0))
    if plant == "sweep-quota":
        chosen = "SWEEP"
    margin = t[chosen]["correct"] - t["SWEEP"]["correct"]
    sig = (chosen != "SWEEP" and
           _paired_beats(t[chosen]["per_bucket"], t["SWEEP"]["per_bucket"], 1.0))
    return chosen, (margin if sig else 0.0)


# =============================================================== oracle
def oracle(seed, bases):
    rng = np.random.default_rng(seed); worst = 0.0
    for _ in range(40):
        R = make_bucket(rng, bases, "HALF", 750, 6, 0.3, False)
        a, b = bv.loo_ratio(R)[0], bc.loo_ratio(R)[0]
        h1, h2 = bv.hotelling_p(R), bc.hotelling_equal_means(R)
        worst = max(worst, abs(a - b), abs((h1 or 0) - (h2 or 0)))
    return worst


def verdict_agreement(seed, bases):
    """The gate replicates the verdict rule (so a plant can swap one step);
    this proves the replica IS the module's `read` on the same matrices."""
    rng = np.random.default_rng(seed); bad = 0
    for cls in CLASSES:
        for N in (6, 40):
            R = make_bucket(rng, bases, cls, 750, N, 0.3, False)
            s = int(rng.integers(0, 2 ** 31))
            got = bv.read(R, [f"m{i}" for i in range(N)], seed=s).verdict
            if not bv.basket_doors(R.mean(0))[0]:
                want = bv.NO_EDGE
            else:
                ratio = bv.loo_ratio(R)[0]; p = bv.equal_means_p(R, seed=s)[1]
                want = (bv.SINGLE_NAME if np.isfinite(ratio) and ratio < bv.LOO_BAR else
                        bv.UNMEASURED if p is None else
                        bv.MIXED if p < bv.EQUAL_MEANS_ALPHA else bv.BUCKET_WIDE)
            bad += int(got != want)
    return bad


def run(seed, reps, plant=None):
    bases = ps._bases()
    base = mc1_table(seed + 1, bases, reps, (6, 12, 40, 184), (250, 750), 0.3, False, plant)
    brk = {"rho0.6": mc1_table(seed + 2, bases, max(reps // 2, 40), (6, 40), (750,), 0.6, False, plant),
           "gaussian": mc1_table(seed + 3, bases, max(reps // 2, 40), (6, 40), (750,), 0.3, True, plant)}
    tables = {"base": base, **brk}
    ra, ra_rows = rule_RA(tables)
    rb = rule_RB(tables)
    rc = rule_RC(base)
    t2 = mc2_table(seed + 4, bases, reps * 3, plant)
    t2_ar = mc2_table(seed + 5, bases, reps * 3, plant, ar=0.2)
    rd = rule_RD(t2, t2_ar)
    t2_plant = mc2_table(seed + 4, bases, reps * 3, "holdout-nominate") if plant != "holdout-nominate" else t2
    z = lambda t: (t["T1100|sr0.0"]["N1_pass"] + t["T3300|sr0.0"]["N1_pass"])
    reuse_ratio = (z(t2_plant) / z(t2)) if z(t2) else float("inf")
    bess = mc2_bessembinder(seed + 6, bases, max(reps, 100))
    t3 = mc3(seed + 7)
    rf, rf_margin = rule_RF(t3, plant)
    o = oracle(seed + 8, bases)
    agree_bad = verdict_agreement(seed + 10, bases)
    det = (mc3(seed + 7) == t3 and
           mc1_table(seed + 9, bases, 10, (6,), (750,), 0.3, False) ==
           mc1_table(seed + 9, bases, 10, (6,), (750,), 0.3, False))
    g = {
        # amendment 3: the DEFAULT (hotelling-where-defined) stands unless both
        # fixed seeds replace it; on a seed whose rule prefers dispersion, the
        # default must still hold its own size clause.
        "I1": "GREEN" if (bv.EQUAL_MEANS_TEST == ra or
                          (bv.EQUAL_MEANS_TEST == bv.HOTELLING and hotelling_holds_size(tables)))
              else "RED",
        "I2": "GREEN" if not rc else "RED",
        "I3": "GREEN" if bv.LOO_BAR == rb else "RED",
        # measured, never forced: under the plant the table IS the reuse world, so
        # R-D is applied to it and the reuse ratio reads 1.0
        # amendment 3: the DEFAULT arm (N1) stands unless both fixed seeds
        # replace it, so one seed's replacement is not a contradiction; the
        # module's arm must itself pass R-D's bar clauses on THIS seed.
        "I4": "GREEN" if ((rd == hr.NOMINATOR or (hr.NOMINATOR == hr.N1 and rd is not None))
                          and reuse_ratio >= 2.0) else "RED",
        "I5": "GREEN" if (pr.QUOTA_POLICY == rf and rf_margin >= 1.0) else "RED",
        "I6": "GREEN" if (o < 1e-9 and agree_bad == 0) else "RED",
        "I7": "GREEN" if det else "RED",
    }
    return {"seed": seed, "reps": reps, "plant": plant,
            "decisions": {"R-A": ra, "R-A_misses": ra_rows, "R-B": rb, "R-C_fails": rc,
                          "R-D": rd, "R-D_reuse_ratio": reuse_ratio, "R-E": bess,
                          "R-F": rf, "R-F_margin_vs_sweep": rf_margin},
            "mc1": tables, "mc2": t2, "mc2_ar0.2": t2_ar, "mc3": t3, "oracle_max_abs": o, "verdict_replica_mismatches": agree_bad,
            "verdicts": g, "overall": "GREEN" if all(v == "GREEN" for v in g.values()) else "RED"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261026)
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--plant", default="", choices=("", "random-loo", "holdout-nominate", "sweep-quota"))
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    sha = (OUT / "prereg_sha1.txt").read_text(encoding="utf-8").strip()
    body = run(a.seed, a.reps, a.plant or None)
    body["prereg_sha1"] = sha
    body["plants_declared"] = len(R24["red"])
    name = (f"plant_{a.plant}_seed{a.seed}.json" if a.plant else f"gate_seed{a.seed}.json")
    text = json.dumps(body, indent=1, sort_keys=True, default=str)
    held = gate_report.write_record(text, Path(a.out) if a.out else OUT / name)
    print(json.dumps({"verdicts": body["verdicts"], "overall": body["overall"],
                      "decisions": {k: v for k, v in body["decisions"].items() if k != "R-A_misses"}},
                     default=str))
    print(f"record: {held}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
