r"""Planted-control comparison of BUCKET CONCENTRATION statistics: when a bucket of
instruments passes as a basket, which statistic says whether the edge is carried by
the bucket or by one member — and which one the estate should adopt.

    python scripts/mc_bucket_concentration.py [--reps 400] [--seed 20261001]
                                              [--artifact artifacts/mc_bucket_concentration.json]
    python scripts/mc_bucket_concentration.py --plant random-loo      (must go RED)
    python scripts/mc_bucket_concentration.py --plant never-flag      (must go RED)

WHY (Hussain, 2026-10-01): "do we have a research backed solution for it?" — addendum
459 found that the leave-one-out DOOR flags the one-instrument bucket and ALSO nine of
fourteen genuine bucket-wide passes, and that the LOO Sharpe RATIO separated the nine
planted buckets; that was a reading on nine buckets, not a validated statistic. This
harness plants hundreds of buckets per class and measures every candidate the graded
research produced, against the estate's nearest existing behaviour.

THE QUESTION, STATED
====================
A bucket passes as an equal-weight basket (the hold route's doors: PSR >= 0.95 at 0 and
MinTRL <= n on the holdout). Two questions follow, and they are different:
  Q1  SINGLE-NAME: does the pass survive without its largest contributor? (ONE must be
      flagged; WIDE and UNEQUAL must not)
  Q2  HOMOGENEITY: do the members share the edge? (ONE and HALF flagged; WIDE not —
      UNEQUAL is the honest grey case and is reported, not scored)

CANDIDATES (graded; A = peer-reviewed/primary, B = practitioner/working paper)
=============================================================================
  loo_ratio      jackknife influence of the top member on the basket Sharpe:
                 SR(basket without top) / SR(basket). Flag if < 0.5 — "the rest carry
                 less than half". Tukey 1958 / Efron 1982 (A). The leave-a-window-out
                 caveat (arXiv 2605.30292, B) concerns leaving out TIME points in a
                 dependent series; here a MEMBER is left out, time intact — stated.
  loo_ratio_ci   the same ratio with a circular-block-bootstrap interval, members
                 resampled JOINTLY in time so their dependence is kept — the Ledoit &
                 Wolf 2008 construction for two dependent performance measures (A;
                 block 20, 199 draws, the top member re-chosen inside each draw so the
                 selection is part of the statistic). Flag if the 95% UPPER bound < 0.5
                 (conservative) — the liberal version (lower bound < 0.5) is reported.
  loo_door       addendum 459's door: the LOO basket fails PSR/MinTRL. The incumbent.
  hotelling      Hotelling T-squared on the N-1 member-minus-last mean differences,
                 F(N-1, n-N+1): H0 all member means equal (Hotelling 1931, A; the same
                 form as the GRS joint-intercept test, Gibbons-Ross-Shanken 1989 /
                 Kamstra-Shi 2021 eq. 5, A). Flag if p < 0.05. Answers Q2, not Q1.
                 iid-normal assumption stated; no HAC correction here.
  grs_any        the GRS form on the member MEANS themselves, F(N, n-N): H0 all member
                 means zero. NOT a concentration statistic — it rejects on ONE because
                 one alpha is enough. Reported to show it answers "is there an edge
                 anywhere in the bucket", which is the cell question, not the bucket one.
  enc_contrib    Meucci 2009 / Deguest et al. 2013 effective number (A): exp(entropy)
                 of the members' positive mean contributions, bounded 1..N. Flag if
                 < N/2. The estate's `trial_clustering` participation ratio is the
                 risk-side cousin (CL-18/CL-35).
  breadth_count  Grinold 1989 breadth (A): members whose holdout mean is positive.
                 Flag if <= N/2. (Independent-bet counting is the fundamental law's own
                 open problem — Ding 2010 working paper, B — so this is the crude count.)
  median_member  the median member's annualised Sharpe. Flag if <= 0. Practitioner
                 rule of thumb (B), kept because it is the simplest reading.
  share_top      addendum 459's share-of-basket-mean, unbounded. Flag if > 0.5. Baseline.
  abs_share      459's bounded share. Flag if > 0.5. Baseline.
  estate_cells   what the estate does today — judges MEMBERS as cells, never the
                 bucket: each member's own PSR/MinTRL doors; "edge somewhere" if any
                 member passes; "bucket-wide" if more than half pass. Reported for both.

THE WORLD (a priori, stated)
============================
Members r_m = sigma (sqrt(rho) F + sqrt(1-rho) e_m), F and e_m unit-scale circular
block bootstraps (L=20) of real demeaned daily series — fat tails and the
within-bucket correlation of `plant_buckets.py` (rho 0.3). Holdout n = 1,085 bars (459's
basket holdout). The basket's planted Sharpe is held at 0.9 in EVERY edge class so the
basket passes at a comparable rate and only the DISTRIBUTION across members differs:
  NULL      no member has an edge
  WIDE      every member drift s0, s0 = 0.9 * 0.645  (basket vol factor at rho 0.3, N 6)
  UNEQUAL   members drift s0 * (0.5, 0.7, 0.9, 1.1, 1.3, 1.5)  — wide, not equal
  HALF      three members 2 s0, three null
  ONE       one member 6 s0, five null
Metrics are computed ONLY on baskets that PASS the basket doors, because that is when
a concentration statistic is read. Break tests re-run the table at rho 0 / 0.6, N 3 /
12, n 500, with a Gaussian world in place of the bootstrapped one, and with the basket
planted at 0.7 and 0.6 — the MARGINAL pass, where the single member is weaker (2.7 /
2.3 instead of 3.5) and 459's B-ONE at 1.5 showed the share readings fail.

PLANTS (must go RED)
====================
  --plant random-loo   loo_ratio drops a RANDOM member instead of the top one: its
                       ONE flag rate must collapse (the selection step is the statistic)
  --plant never-flag   a statistic that never flags: ONE flag rate 0 — the metric must
                       read it as RED, not as "specific"

DETERMINISM: one seed; nothing reads the clock.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.research.deflated_sharpe import (  # noqa: E402
    DeflatedSharpeMisuse, minimum_track_record_length, probabilistic_sharpe)
import scripts.plant_strategies as ps  # noqa: E402

ANN = 252.0
BLOCK = 20
BASKET_SR = 0.9
PSR_BAR = 0.95
CLASSES = ("NULL", "WIDE", "UNEQUAL", "HALF", "ONE")


# ---------------------------------------------------------------- world
def _boot_unit(rng, base, n):
    return ps._boot(rng, base, n) / (float(base.std()) or 1e-12)


def make_bucket(rng, bases, cls, n, N, rho, gaussian, basket_sr=BASKET_SR):
    """Members (N x n) daily log returns at unit sigma; the member drifts per class."""
    vf = math.sqrt(rho + (1.0 - rho) / N)          # basket vol / member vol
    s0 = basket_sr * vf                            # per-member drift Sharpe giving the basket its planted Sharpe when WIDE
    if cls == "NULL":
        drift = np.zeros(N)
    elif cls == "WIDE":
        drift = np.full(N, s0)
    elif cls == "UNEQUAL":
        drift = s0 * np.linspace(0.5, 1.5, N)
    elif cls == "HALF":
        drift = np.zeros(N); drift[rng.choice(N, N // 2, replace=False)] = s0 * N / (N // 2)
    elif cls == "ONE":
        drift = np.zeros(N); drift[rng.integers(0, N)] = s0 * N
    else:
        raise ValueError(cls)
    if gaussian:
        F = rng.standard_normal(n); E = rng.standard_normal((N, n))
    else:
        F = _boot_unit(rng, bases[rng.integers(0, len(bases))], n)
        E = np.stack([_boot_unit(rng, bases[rng.integers(0, len(bases))], n) for _ in range(N)])
    R = math.sqrt(rho) * F[None, :] + math.sqrt(1.0 - rho) * E
    return R + (drift / math.sqrt(ANN))[:, None], drift


# ---------------------------------------------------------------- statistics
def _sr(x):
    sd = x.std(ddof=1)
    return float(x.mean() / sd) if sd > 0 else 0.0


def _moments(x):
    m = x.mean(); sd = x.std()
    if sd == 0:
        return 0.0, 3.0
    z = (x - m) / sd
    return float((z ** 3).mean()), float((z ** 4).mean())


def doors(x):
    n = len(x); sr = _sr(x); sk, ku = _moments(x)
    try:
        psr = probabilistic_sharpe(sharpe=sr, threshold=0.0, observations=n, skewness=sk, kurtosis=ku)
    except DeflatedSharpeMisuse:
        return False
    if sr <= 0:
        return False
    try:
        mintrl = minimum_track_record_length(sharpe=sr, threshold=0.0, skewness=sk, kurtosis=ku)
    except DeflatedSharpeMisuse:
        return False
    return bool(psr >= PSR_BAR and mintrl <= n)


def loo_ratio(R, drop=None):
    full = R.mean(0); i = int(np.argmax(R.mean(1))) if drop is None else drop
    rest = np.delete(R, i, axis=0).mean(0)
    s = _sr(full)
    return (_sr(rest) / s) if s > 0 else float("nan"), i


def loo_ratio_ci(R, rng, draws=199, block=BLOCK):
    """Circular block bootstrap over TIME, members resampled jointly; top member re-chosen per draw."""
    N, n = R.shape; vals = []
    for _ in range(draws):
        starts = rng.integers(0, n, size=math.ceil(n / block))
        idx = (starts[:, None] + np.arange(block)[None, :]).ravel()[:n] % n
        vals.append(loo_ratio(R[:, idx])[0])
    vals = np.array([v for v in vals if np.isfinite(v)])
    if len(vals) < 20:
        return float("nan"), float("nan")
    return float(np.quantile(vals, 0.025)), float(np.quantile(vals, 0.975))


def hotelling_equal_means(R):
    """H0: all member means equal. T2 on the N-1 differences; F(N-1, n-N+1). Returns p."""
    from math import lgamma
    N, n = R.shape
    D = (R[:-1] - R[-1][None, :]).T                   # n x (N-1)
    d = D.mean(0); S = np.cov(D, rowvar=False, ddof=1)
    try:
        t2 = n * float(d @ np.linalg.solve(S, d))
    except np.linalg.LinAlgError:
        return float("nan")
    p_, q_ = N - 1, n - N + 1
    f = t2 * q_ / (p_ * (n - 1))
    return _f_sf(f, p_, q_)


def grs_any_alpha(R):
    """H0: all member means zero (the GRS form with no factor). F(N, n-N). Returns p."""
    N, n = R.shape
    m = R.mean(1); S = np.cov(R, ddof=1)
    try:
        t2 = n * float(m @ np.linalg.solve(S, m))
    except np.linalg.LinAlgError:
        return float("nan")
    f = t2 * (n - N) / (N * (n - 1))
    return _f_sf(f, N, n - N)


def _f_sf(f, d1, d2):
    """Survival function of F(d1, d2) via the regularised incomplete beta (no scipy)."""
    if not np.isfinite(f) or f <= 0:
        return 1.0
    x = d2 / (d2 + d1 * f)
    return float(_betainc(d2 / 2.0, d1 / 2.0, x))


def _betainc(a, b, x):
    """Regularised incomplete beta I_x(a,b) by continued fraction (Numerical Recipes betacf)."""
    from math import lgamma, exp, log
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = lgamma(a + b) - lgamma(a) - lgamma(b) + a * log(x) + b * log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return exp(lbeta) * _betacf(a, b, x) / a
    return 1.0 - exp(lbeta) * _betacf(b, a, 1 - x) / b


def _betacf(a, b, x, maxit=300, eps=3e-14):
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > 1e-300 else 1e-300); h = d
    for m in range(1, maxit + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d; d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / (c if abs(c) > 1e-300 else 1e-300); h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d; d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / (c if abs(c) > 1e-300 else 1e-300); de = d * c; h *= de
        if abs(de - 1.0) < eps:
            break
    return h


def enc_contrib(R):
    c = np.clip(R.mean(1), 0, None)
    if c.sum() <= 0:
        return 1.0
    p = c / c.sum(); p = p[p > 0]
    return float(np.exp(-(p * np.log(p)).sum()))


def all_statistics(R, rng, plant=None):
    N, n = R.shape
    means = R.mean(1); top = int(np.argmax(means))
    full = R.mean(0); sr_full = _sr(full)
    ratio, _ = loo_ratio(R, drop=(int(rng.integers(0, N)) if plant == "random-loo" else None))
    lo, hi = loo_ratio_ci(R, rng)
    rest = np.delete(R, top, axis=0).mean(0)
    tot = means.sum(); tot_abs = np.abs(means).sum()
    member_sr = np.array([_sr(R[i]) for i in range(N)]) * math.sqrt(ANN)
    member_pass = [doors(R[i]) for i in range(N)]
    out = {
        "loo_ratio": ratio < 0.5,
        "loo_ratio_ci": hi < 0.5,
        "loo_ratio_ci_liberal": lo < 0.5,
        "loo_door": not doors(rest),
        "hotelling": hotelling_equal_means(R) < 0.05,
        "grs_any": grs_any_alpha(R) < 0.05,
        "enc_contrib": enc_contrib(R) < N / 2,
        "breadth_count": int((means > 0).sum()) <= N // 2,
        "median_member": float(np.median(member_sr)) <= 0,
        "share_top": (means[top] / tot if tot > 0 else 0.0) > 0.5,
        "abs_share": (max(means[top], 0) / tot_abs if tot_abs > 0 else 0.0) > 0.5,
        "estate_cells_any": any(member_pass),
        "estate_cells_majority": sum(member_pass) > N / 2,
    }
    if plant == "never-flag":
        out["loo_ratio"] = False
    return {k: bool(v) for k, v in out.items()}, {"ratio": ratio, "ci": (lo, hi), "sr_full": sr_full * math.sqrt(ANN)}


# ---------------------------------------------------------------- run
STATS = ["loo_ratio", "loo_ratio_ci", "loo_ratio_ci_liberal", "loo_door", "hotelling", "grs_any", "enc_contrib",
         "breadth_count", "median_member", "share_top", "abs_share", "estate_cells_any", "estate_cells_majority"]


def run_table(rng, bases, reps, n, N, rho, gaussian, plant=None, basket_sr=BASKET_SR):
    table = {}
    for cls in CLASSES:
        passed = 0; flags = {s: 0 for s in STATS}; ratios = []
        for _ in range(reps):
            R, _ = make_bucket(rng, bases, cls, n, N, rho, gaussian, basket_sr)
            if not doors(R.mean(0)):
                continue
            passed += 1
            f, extra = all_statistics(R, rng, plant)
            for s in STATS:
                flags[s] += f[s]
            ratios.append(extra["ratio"])
        table[cls] = {"reps": reps, "basket_pass": passed, "basket_pass_rate": passed / reps,
                      "flag_rate": {s: (flags[s] / passed if passed else None) for s in STATS},
                      "loo_ratio_median": float(np.nanmedian(ratios)) if ratios else None}
    return table


def score(table):
    """Q1 single-name: ONE flagged, WIDE and UNEQUAL not. Q2 homogeneity: ONE and HALF flagged, WIDE not."""
    out = {}
    for s in STATS:
        f = {c: table[c]["flag_rate"][s] for c in CLASSES}
        if any(v is None for v in f.values()):
            out[s] = None; continue
        out[s] = {"Q1_power_ONE": f["ONE"], "Q1_false_WIDE": f["WIDE"], "Q1_false_UNEQUAL": f["UNEQUAL"],
                  "Q1_score": f["ONE"] - max(f["WIDE"], f["UNEQUAL"]),
                  "Q2_power_ONE_HALF": (f["ONE"] + f["HALF"]) / 2, "Q2_false_WIDE": f["WIDE"],
                  "Q2_score": (f["ONE"] + f["HALF"]) / 2 - f["WIDE"],
                  "NULL_passing_flagged": f["NULL"]}
    return out


def fmt(table, title):
    print(f"\n{title}")
    print("basket pass rate: " + "  ".join(f"{c} {table[c]['basket_pass_rate']*100:.0f}% ({table[c]['basket_pass']})" for c in CLASSES))
    print(f"{'flag rate among PASSING baskets':32s}" + "".join(f"{c:>9s}" for c in CLASSES))
    for s in STATS:
        row = [table[c]["flag_rate"][s] for c in CLASSES]
        print(f"  {s:30s}" + "".join(f"{(v*100 if v is not None else float('nan')):8.0f}%" for v in row))
    print("  loo_ratio median              " + "".join(f"{(table[c]['loo_ratio_median'] if table[c]['loo_ratio_median'] is not None else float('nan')):9.2f}" for c in CLASSES))


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--seed", type=int, default=20261001)
    ap.add_argument("--plant", choices=["random-loo", "never-flag"], default=None)
    ap.add_argument("--no-break-tests", action="store_true")
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    rng = np.random.default_rng(a.seed)
    bases = ps._bases()
    base = run_table(rng, bases, a.reps, 1085, 6, 0.3, False, a.plant)
    fmt(base, f"BASE WORLD — n 1,085, N 6, rho 0.3, bootstrapped real tails, reps {a.reps}" + (f", PLANT {a.plant}" if a.plant else ""))
    sc = score(base)
    print("\nscores (Q1 = ONE flagged minus worst false flag on WIDE/UNEQUAL; Q2 = mean(ONE,HALF) minus WIDE)")
    for s in STATS:
        v = sc[s]
        if v:
            print(f"  {s:30s} Q1 {v['Q1_score']:+.2f}  (power {v['Q1_power_ONE']*100:.0f}%, false WIDE {v['Q1_false_WIDE']*100:.0f}%, UNEQUAL {v['Q1_false_UNEQUAL']*100:.0f}%)   Q2 {v['Q2_score']:+.2f}")
    payload = {"seed": a.seed, "reps": a.reps, "plant": a.plant, "base": base, "scores": sc, "break_tests": {}}
    if a.plant:
        v = sc["loo_ratio"]
        red = v is None or v["Q1_power_ONE"] < 0.5
        payload["plant_result"] = "RED" if red else "GREEN"
        print(f"\nPLANT {a.plant}: loo_ratio ONE power {v['Q1_power_ONE']*100 if v else float('nan'):.0f}% -> {'RED (the harness sees the broken statistic)' if red else 'GREEN — the harness cannot see it; FIX THE HARNESS'}")
    elif not a.no_break_tests:
        reps = max(a.reps // 2, 100)
        for name, (n, N, rho, g, bsr) in {"rho 0.0": (1085, 6, 0.0, False, 0.9), "rho 0.6": (1085, 6, 0.6, False, 0.9),
                                          "N 3": (1085, 3, 0.3, False, 0.9), "N 12": (1085, 12, 0.3, False, 0.9),
                                          "n 500": (500, 6, 0.3, False, 0.9), "gaussian": (1085, 6, 0.3, True, 0.9),
                                          "weak basket 0.7": (1085, 6, 0.3, False, 0.7),
                                          "weak basket 0.6": (1085, 6, 0.3, False, 0.6)}.items():
            t = run_table(rng, bases, reps, n, N, rho, g, basket_sr=bsr)
            fmt(t, f"BREAK TEST — {name} (reps {reps})")
            payload["break_tests"][name] = {"table": t, "scores": score(t)}
        print("\nQ1 score by world (loo_ratio / loo_ratio_ci / hotelling / loo_door / abs_share):")
        for name, bt in [("base", {"scores": sc})] + list(payload["break_tests"].items()):
            s_ = bt["scores"]
            print(f"  {name:10s} " + "  ".join(f"{k} {s_[k]['Q1_score']:+.2f}" if s_[k] else f"{k} n/a" for k in ("loo_ratio", "loo_ratio_ci", "hotelling", "loo_door", "abs_share")))
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True, default=str), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
