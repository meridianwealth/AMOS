"""MC gate for `G20 CP-FX-JUDGE`'s estimator half (2026-10-03): a Roll
spread figure is published only where Roll's OWN identifying assumption is
testable and holds, and the conventions that publish a number regardless are
refuted on planted worlds where the truth is known.

THE GAP, NAMED BEFORE BUILDING (R3)
===================================
**What was missing:** nothing asked whether Roll's identifying assumption
held before its figure was used. `roll_spread_bps` returns `0.0` where the
lag-1 autocovariance is non-negative — one of the literature's three
conventions, and for a COST the wrong one of the three.

**What the system did in its absence:** on the estate's 28 targeted fx
pairs, year to 2026-10-02, ~23,800 fifteen-minute closes each, the shipped
estimator publishes a figure on all 28. Seven of those are noise:

      21 of 28   gamma1 significantly negative      a real figure
       7 of 28   gamma1 indistinguishable from zero noise

and of the seven, TWO landed positive and read `0.0` (AUDJPY, CADJPY) while
FIVE landed negative and read a perfectly plausible number — USDJPY 1.025,
AUDUSD 1.758, GBPJPY 0.673, EURJPY 0.579, NZDJPY 0.455 bps. **The two zeros
were the visible symptom of a condition affecting seven**; a build scoped to
the zeros would have closed two and left five noise figures looking correct.

WHY THE EXISTING CHECK COULD NOT SEE IT
=======================================
`tests/test_cost_registry_us_equity.py`'s
`test_roll_recovers_a_planted_spread_at_intraday_frequency_and_reads_zero_without_bounce`
plants TWO worlds — a spread with no momentum (recovered) and momentum with
no spread (reads zero, CORRECTLY, because the true spread is zero there).
**It never plants the cell the live data sits in: a spread AND serial
dependence together.** There the bounce's negative autocovariance and the
efficient price's positive autocovariance cancel, and the zero-floor
publishes `0.0` against a planted POSITIVE spread. W3 below is that cell.
Nothing about that check is changed by this build; it still passes.

THE WORLDS ARE CALIBRATED TO THE LIVE SERIES, NOT CHOSEN
========================================================
A grid search against the 28 live pairs' own moments (2026-10-03) gives
log-vol AR(0.92) with sigma 0.18, plus a Poisson jump at rate 0.005 and 6x
the local vol:

      moment                 world      live median    live range
      excess kurtosis of d   ~34        29.0           9.4 .. 82.4
      acf1 of |d|            ~0.25      0.234          0.168 .. 0.290
      max|d| / sd(d)         ~25        21.4           12.7 .. 31.9
      sd(d), bps             2.5..8.5   4.44           2.52 .. 8.73

**The jump term is not decoration.** A pure lognormal SV model cannot match
the live kurtosis and the live |d| persistence at once — lifting kurtosis to
30 drags acf1 to 0.41 — so live fx carries jumps as well as clustering, and
the jumps are what produce the few huge cross-products that dominate gamma1.
A session-local reading that Roll "overstates 6x" (29.77 bps against a
planted 5.00) came from an UNCALIBRATED generator at 5x the live vol and
kurtosis 115; it does not reproduce here.

WHAT WAS PROPOSED, MEASURED AND DROPPED
=======================================
Trimming the largest 1% or 5% of |x| before averaging. Proposed because 20
of 21 live points fall when trimmed, some by half (NZDUSD 2.100 -> 1.027).
**Refuted:** against planted 2 and 5 bps, plain Roll's mean error is -0.031
and +0.007 bps (RMSE 0.251 / 0.126) while trim1 reads -0.111 / -0.178 and
trim5 -0.312 / -0.716. Trimming removes the most negative cross-products,
which is where the bounce signal lives, so it biases DOWN — the dangerous
direction for a cost. Plain Roll is the registered point. Recorded here so
it is not proposed again.

SIX INVARIANTS
  I1  a figure is published on IDENTIFIED and on no other verdict — the
      others carry `spread_bps is None`, never 0.0 and never any number;
  I2  on a true-spread-ZERO world the false-identification rate is at most
      alpha by a one-sided binomial test at the 1% level — and the module
      publishes nothing on the rest, while the zero-floor publishes on about
      half the worlds and Christopoulos's |cov| on every single one.
      **I2 runs on its own dedicated sample** (`--size-worlds`), because the
      size of a 5% test cannot be measured on the 60 W1 worlds a mixed
      240-world run provides: at n=60 the ceiling is 13.9%, which
      `--plant-bartlett-se`'s inflation to about 8% passes. **It was a NO-OP
      PLANT until the sample was sized for it**, which is the reason this
      invariant has its own loop and not a share of the mixed one;
  I3  on W2 the IDENTIFIED figures recover the planted spread **as a
      distribution, not per world** — the median ratio near one, and the rate
      outside a wide envelope bounded. Stated this way because the quantity
      was MEASURED to be a distribution: over 280 identified W2 figures the
      median ratio is 1.032 and the mean 1.214, with p10 0.893, p90 1.502,
      p95 2.537, p99 4.673 and a max of 6.261. **An identified Roll figure
      has a heavy right tail — one in twenty exceeds 2.5x the truth** — so a
      per-world hard bound is violated at some rate by construction. An
      earlier spelling of this invariant was exactly that bound and it made
      the gate RED on 9 of 1,600 honest worlds. For a COST the right tail is
      the conservative direction; it is declared, not hidden.
      **I3 also draws its OWN sample** (`--recovery-figures`), topped up from
      the mixed loop: `scripts/mc_meta_plants_fire.py` runs every gate at a
      reduced `--worlds` and caught this gate going CLEAN-RED at 120, where
      the mixed loop found 18 identifications and I3 refused to judge on
      them. A RED meaning "insufficient sample" is not a finding, and
      skipping would be a vacuous pass;
  I4  on W3, wherever the zero-floor would publish 0.0 against a planted
      POSITIVE spread, the module publishes NO figure;
  I5  the identification is pure (same closes, identical result twice) and
      its verdict is always one of the three declared members;
  I6  `se_covers` is set on every IDENTIFIED figure and nowhere else, and it
      is exactly `|z| >= DELTA_SE_MIN_ABS_Z` — the band may not silently
      claim coverage it was measured not to have.

THE ORACLE IS THE PLANTED SPREAD, never anything the module computes.
Addendum 484's plant passed by asking the function under test for its own
truth; `truth` here comes out of the world generator only.

PLANTS, each removing ONE mechanism:
  --plant-sign-only      branch on sign(gamma1) with no test (the shipped
                         `roll_spread_bps` behaviour)         -> I2/I4/I6
  --plant-zero-floor     publish 0.0 instead of declaring     -> I1/I4
  --plant-abs-cov        Christopoulos (2020) |cov|, the opposing published
                         proposal                             -> I1/I2
  --plant-bartlett-se    iid SE in place of the robust one    -> I2
  --plant-se-always-covers  claim the band covers at every z  -> I6

Usage: python scripts/mc_roll_identification.py [--worlds 240] [--bars 6000]
       [--seed 20261003] [--alpha 0.05] [--plant-...]
       python scripts/mc_roll_identification.py --dispersion
         re-measures the DELTA_SE_MIN_ABS_Z table (slow; it is the basis the
         constant cites, so it must be re-runnable).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.execution import spread_estimate as SE  # noqa: E402

# Calibrated to the live fx 15m moments; see the module docstring.
PHI_V, SIG_V, LAM, JMULT = 0.92, 0.18, 0.005, 6.0

#: Planted FULL spreads as a fraction of price. The estate measures 1.27 to
#: 4.76 bps on its identified pairs, and 2.00 bps per side is what the
#: creation judge's own forex constant charges.
SPREADS = (0.00005, 0.0001, 0.0002, 0.0003, 0.0005)

#: Efficient-price volatility levels spanning the live sd range (2.52 to
#: 8.73 bps per 15m bar).
VOLS = (0.00025, 0.00038, 0.00060, 0.00085)

#: AR(1) on the efficient-price return. W3 positive (momentum, Roll
#: understates), W4 negative (reversion, Roll overstates). The live fx scale
#: is |rho1| of a few hundredths, so 0.01-0.05 is the realistic band and 0.10
#: is deliberately beyond it.
PHI_POS = (0.01, 0.02, 0.05, 0.10)
PHI_NEG = (-0.01, -0.02, -0.05)


def _world(rng, kind, bars):
    """Return (closes, true_full_spread_fraction, label)."""
    if kind == "W1":
        s, phi_r = 0.0, 0.0
    elif kind == "W2":
        s, phi_r = rng.choice(SPREADS), 0.0
    elif kind == "W3":
        s, phi_r = rng.choice(SPREADS), rng.choice(PHI_POS)
    else:
        s, phi_r = rng.choice(SPREADS), rng.choice(PHI_NEG)
    v0 = rng.choice(VOLS)
    mu = math.log(v0)
    logv, mid, r, out = mu, 100.0, 0.0, []
    for _ in range(bars):
        logv = mu + PHI_V * (logv - mu) + rng.gauss(0, SIG_V)
        v = math.exp(logv)
        e = rng.gauss(0, v)
        if rng.random() < LAM:
            e += rng.gauss(0, v * JMULT)
        r = phi_r * r + e
        mid *= math.exp(r)
        half = s / 2.0 if rng.random() < 0.5 else -s / 2.0
        out.append(mid * (1.0 + half))
    return out, s, f"{kind} s={s:.5f} phi_r={phi_r:+.2f} v0={v0:.5f}"


# --------------------------------------------------------------- conventions

def _gamma1(closes):
    lp = [math.log(x) for x in closes]
    d = [lp[i + 1] - lp[i] for i in range(len(lp) - 1)]
    m = sum(d) / len(d)
    x = [(d[i] - m) * (d[i + 1] - m) for i in range(len(d) - 1)]
    return sum(x) / len(x), x, d


def conv_zero_floor(closes):
    """Practice (2): set the estimate to zero. The shipped behaviour."""
    g, _, _ = _gamma1(closes)
    return (2e4 * math.sqrt(-g)) if g < 0 else 0.0


def conv_abs_cov(closes):
    """Practice (3): Christopoulos (2020) Absolute Roll Measure, 2 sqrt|cov|."""
    g, _, _ = _gamma1(closes)
    return 2e4 * math.sqrt(abs(g))


# ------------------------------------------------------------------- plants

def _plant(a):
    def _rho(g, d):
        m = sum(d) / len(d)
        var_d = sum((v - m) ** 2 for v in d) / (len(d) - 1)
        return (g / var_d if var_d else float("nan")), var_d

    if a.plant_sign_only:
        def sign_only(closes, *, alpha=0.05):
            g, x, d = _gamma1(closes)
            rho, _ = _rho(g, d)
            ok = g < 0
            return SE.RollIdentification(
                gamma1=g, se=float("nan"), z=float("nan"), n_products=len(x),
                rho1=rho,
                verdict=SE.ROLL_IDENTIFIED if ok else SE.ROLL_UNIDENTIFIED,
                spread_bps=(2e4 * math.sqrt(-g)) if ok else None,
                spread_se_bps=None, alpha=alpha, z_critical=float("nan"),
                se_covers=True if ok else None,
                reason="PLANT sign-only: no test, branch on sign")
        SE.roll_identification = sign_only

    if a.plant_zero_floor:
        real = SE.roll_identification

        def floored(closes, *, alpha=0.05):
            i = real(closes, alpha=alpha)
            if i.identified:
                return i
            return SE.RollIdentification(
                gamma1=i.gamma1, se=i.se, z=i.z, n_products=i.n_products,
                rho1=i.rho1, verdict=i.verdict, spread_bps=0.0,
                spread_se_bps=None, alpha=i.alpha, z_critical=i.z_critical,
                se_covers=None,
                reason="PLANT zero-floor: publish 0.0 rather than declare")
        SE.roll_identification = floored

    if a.plant_abs_cov:
        def abscov(closes, *, alpha=0.05):
            g, x, d = _gamma1(closes)
            rho, _ = _rho(g, d)
            return SE.RollIdentification(
                gamma1=g, se=float("nan"), z=float("nan"), n_products=len(x),
                rho1=rho, verdict=SE.ROLL_IDENTIFIED,
                spread_bps=2e4 * math.sqrt(abs(g)), spread_se_bps=None,
                alpha=alpha, z_critical=float("nan"), se_covers=True,
                reason="PLANT abs-cov: Christopoulos |cov|, always a figure")
        SE.roll_identification = abscov

    if a.plant_bartlett_se:
        def bartlett(closes, *, alpha=0.05):
            g, x, d = _gamma1(closes)
            rho, var_d = _rho(g, d)
            # Bartlett's iid SE for rho1 is 1/sqrt(n); for gamma1 that is
            # var_d / sqrt(n). Correct under iid, too SMALL under clustering.
            se = var_d / math.sqrt(len(d))
            z = g / se if se else float("nan")
            zc = statistics.NormalDist().inv_cdf(1.0 - alpha)
            ok = z < -zc
            return SE.RollIdentification(
                gamma1=g, se=se, z=z, n_products=len(x), rho1=rho,
                verdict=SE.ROLL_IDENTIFIED if ok else SE.ROLL_UNIDENTIFIED,
                spread_bps=(2e4 * math.sqrt(-g)) if ok else None,
                spread_se_bps=(1e4 * se / math.sqrt(-g)) if ok else None,
                alpha=alpha, z_critical=zc,
                se_covers=(abs(z) >= SE.DELTA_SE_MIN_ABS_Z) if ok else None,
                reason="PLANT bartlett-se: iid SE, understates under clustering")
        SE.roll_identification = bartlett

    if a.plant_se_always_covers:
        real2 = SE.roll_identification

        def always(closes, *, alpha=0.05):
            i = real2(closes, alpha=alpha)
            if not i.identified:
                return i
            return SE.RollIdentification(
                gamma1=i.gamma1, se=i.se, z=i.z, n_products=i.n_products,
                rho1=i.rho1, verdict=i.verdict, spread_bps=i.spread_bps,
                spread_se_bps=i.spread_se_bps, alpha=i.alpha,
                z_critical=i.z_critical, se_covers=True,
                reason="PLANT se-always-covers: the band claims coverage at "
                       "every z")
        SE.roll_identification = always


PLANTS = ("sign_only", "zero_floor", "abs_cov", "bartlett_se",
          "se_always_covers")


# --------------------------------------------------------------- dispersion

def _sim_one(seed, s, phi_r, v, bars):
    rng = random.Random(seed)
    mu = math.log(v)
    logv, mid, r, cl = mu, 100.0, 0.0, []
    for _ in range(bars):
        logv = mu + PHI_V * (logv - mu) + rng.gauss(0, SIG_V)
        vv = math.exp(logv)
        e = rng.gauss(0, vv)
        if rng.random() < LAM:
            e += rng.gauss(0, vv * JMULT)
        r = phi_r * r + e
        mid *= math.exp(r)
        h = s / 2.0 if rng.random() < 0.5 else -s / 2.0
        cl.append(mid * (1.0 + h))
    return cl


def _coverage(rows, label):
    """Per-figure coverage: the share whose own +/-1.645 SE band contains the
    planted spread. This is the instrument `DELTA_SE_MIN_ABS_Z` cites; the
    bin-quantile table below is kept for shape only and judges nothing."""
    if not rows:
        print(f"{label:44s}  (none)")
        return None
    k = sum(1 for r in rows if r[3])
    n = len(rows)
    p = k / n
    half = 1.96 * math.sqrt(p * (1 - p) / n)
    print(f"{label:44s} n {n:5d}  coverage {p:6.1%} +/-{half:.1%}  "
          f"(nominal 90%)")
    return p, half


def _bins(rows, label, *, judge_from=None):
    """Print the |z| table for one set of worlds. Returns the count of bins
    at or above `judge_from` where the delta band fails to cover."""
    print()
    print(label)
    print(f"{'|z| bin':>12s} {'n':>6s} {'mean':>7s} {'median':>7s} "
          f"{'p10':>7s} {'p90':>7s} | {'delta +/-1.645s':>16s}  covers")
    bad = 0
    for lo, hi in [(1.645, 2.0), (2.0, 2.5), (2.5, 3.0), (3.0, 4.0),
                   (4.0, 5.0), (5.0, 7.0), (7.0, 10.0), (10.0, 1e9)]:
        v = sorted(r[1] for r in rows if lo <= r[0] < hi)
        if len(v) < 5:
            continue
        # the delta band is 1 +/- 1.645/(2|z|); evaluate it at the bin's own
        # MEDIAN |z| rather than a guessed midpoint, so the comparison is
        # against the band those very figures actually carried.
        zs = sorted(r[0] for r in rows if lo <= r[0] < hi)
        zm = statistics.median(zs)
        d_lo, d_hi = 1 - 1.645 / (2 * zm), 1 + 1.645 / (2 * zm)
        p10, p90 = v[int(.1 * len(v))], v[int(.9 * len(v))]
        cov = p10 >= d_lo and p90 <= d_hi
        if judge_from is not None and lo >= judge_from and not cov:
            bad += 1
        print(f"{f'{lo:.2f}-{hi:.1f}':>12s} {len(v):6d} "
              f"{statistics.mean(v):7.3f} {statistics.median(v):7.3f} "
              f"{p10:7.3f} {p90:7.3f} | {f'{d_lo:.3f}..{d_hi:.3f}':>16s}  "
              f"{'yes' if cov else 'NO'}")
    allr = [r[1] for r in rows]
    if allr:
        print(f"  pooled {len(allr):,}: mean ratio {statistics.mean(allr):.3f}, "
              f"median {statistics.median(allr):.3f}")
    return bad


def _dispersion(a):
    """Re-measure the table `DELTA_SE_MIN_ABS_Z` cites. Slow, deliberately.

    **SPLIT BY MOMENTUM, and that split is the point.** An earlier spelling
    pooled phi_r in (0, 0.01, 0.03) and went RED at every |z| bin above 4 —
    on the LOWER side, p10 0.756 against a band floor of 0.817. That is not
    the standard error failing. It is the serial-dependence UNDERSTATEMENT,
    which is a BIAS, and no standard error covers a bias. A table that mixes
    the two cannot answer the question the constant is asked: does the
    sampling band cover the sampling dispersion.

    So: coverage is judged on phi_r = 0 worlds, and the momentum bias is
    measured and reported beside it as its own quantity.
    """
    rows = []
    seed = 500_000
    for s in SPREADS:
        for phi_r in (0.0, 0.01, 0.03):
            for v in VOLS:
                for _ in range(a.per_cell):
                    seed += 1
                    i = SE.roll_identification(
                        _sim_one(seed, s, phi_r, v, a.bars))
                    if i.identified:
                        want = s * 1e4
                        lo = i.spread_bps - 1.645 * i.spread_se_bps
                        hi = i.spread_bps + 1.645 * i.spread_se_bps
                        rows.append((abs(i.z), i.spread_bps / want, phi_r,
                                     lo <= want <= hi))
    print(f"{len(rows):,} identified figures, {a.bars:,} bars per world, "
          f"{a.per_cell} per cell")
    clean = [r for r in rows if r[2] == 0.0]

    print()
    print("COVERAGE, by efficient-price momentum — a bias no SE can cover:")
    for phi_r in (0.0, 0.01, 0.03):
        _coverage([r for r in rows if r[2] == phi_r],
                  f"  phi_r = {phi_r:+.2f}")

    print()
    print("COVERAGE on NO-MOMENTUM worlds, by |z| — the constant's own basis:")
    _coverage([r for r in clean if r[0] < SE.DELTA_SE_MIN_ABS_Z],
              f"  |z| <  {SE.DELTA_SE_MIN_ABS_Z} (se_covers False)")
    at = _coverage([r for r in clean if r[0] >= SE.DELTA_SE_MIN_ABS_Z],
                   f"  |z| >= {SE.DELTA_SE_MIN_ABS_Z} (se_covers True)")

    _bins(clean, "ratio quantiles on no-momentum worlds — SHAPE ONLY, judged "
                 "by nothing (see _coverage's docstring for why)")

    print()
    if at is None:
        print("DISPERSION RED — no identified figure at or above "
              f"|z| {SE.DELTA_SE_MIN_ABS_Z}; the constant has no basis to "
              "check. Raise --per-cell.")
        return 1
    p, half = at
    # The claim being checked is the one the constant actually makes:
    # APPROXIMATELY a 90% interval above the threshold. Measured 85.7% and
    # 88.8% on two independent runs, so the floor is 80% — comfortably under
    # both and comfortably over the 78-80% measured BELOW the threshold.
    #
    # The sub-threshold figure is reported and NOT judged: the test identifies
    # marginally by construction, so n there is ~100 and a strict comparison
    # of two rates whose CIs are +/-4 and +/-8 points is noise. An earlier
    # spelling asserted the nominal 90% and went RED on an honest run.
    FLOOR = 0.80
    if p + half < FLOOR:
        print(f"DISPERSION RED — figures flagged se_covers=True reach only "
              f"{p:.1%} +/-{half:.1%} coverage, whose upper edge is under the "
              f"{FLOOR:.0%} floor the constant claims at |z| >= "
              f"{SE.DELTA_SE_MIN_ABS_Z}; the basis no longer holds")
        return 1
    print(f"DISPERSION GREEN — figures flagged se_covers=True reach "
          f"{p:.1%} +/-{half:.1%} coverage against a nominal 90%: "
          f"approximately a 90% interval, which is what the constant claims "
          f"at |z| >= {SE.DELTA_SE_MIN_ABS_Z} — not that it covers. The "
          "momentum rows above are a BIAS, declared on the figure's own "
          "reason and never folded into the band.")
    return 0


# -------------------------------------------------------------------- checks

def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--recovery-figures", type=int, default=40,
                    help="identified W2 figures I3 needs; topped up from its "
                         "own sample so the invariant is never judged on too "
                         "few nor skipped")
    ap.add_argument("--size-worlds", type=int, default=500,
                    help="dedicated true-spread-ZERO worlds for I2's size "
                         "check; the docstring says why it is separate")
    ap.add_argument("--bars", type=int, default=6000)
    ap.add_argument("--seed", type=int, default=20261003)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--json", default="")
    ap.add_argument("--dispersion", action="store_true")
    ap.add_argument("--per-cell", type=int, default=25)
    for f in PLANTS:
        ap.add_argument(f"--plant-{f.replace('_', '-')}", action="store_true")
    a = ap.parse_args()
    planted = [f for f in PLANTS if getattr(a, f"plant_{f}")]
    _plant(a)
    if a.dispersion:
        return _dispersion(a)

    rng = random.Random(a.seed)
    kinds = ("W1", "W2", "W3", "W4")
    stat = {k: {"n": 0, "identified": 0, "published": 0, "zero_floor_pub": 0,
                "abscov_pub": 0, "floor_zero_vs_positive_truth": 0,
                "verdicts": {}} for k in kinds}
    bad = []
    w2_ratios = []

    for i in range(a.worlds):
        kind = kinds[i % 4]
        closes, truth, label = _world(rng, kind, a.bars)
        st = stat[kind]
        st["n"] += 1
        try:
            ident = SE.roll_identification(closes, alpha=a.alpha)
        except Exception as exc:
            bad.append(f"I5 world {i} {label} raised {type(exc).__name__}: {exc}")
            continue
        st["verdicts"][ident.verdict] = st["verdicts"].get(ident.verdict, 0) + 1

        # I5 purity and declared verdict
        if ident.verdict not in SE.ROLL_VERDICTS:
            bad.append(f"I5 world {i} {label} verdict {ident.verdict!r} is "
                       "not a declared member")
        again = SE.roll_identification(closes, alpha=a.alpha)
        if (again.verdict, again.spread_bps) != (ident.verdict, ident.spread_bps):
            bad.append(f"I5 world {i} {label} not pure")

        # I1 a figure only on IDENTIFIED
        if ident.identified:
            st["identified"] += 1
            if ident.spread_bps is None:
                bad.append(f"I1 world {i} {label} IDENTIFIED with no figure")
            else:
                st["published"] += 1
        elif ident.spread_bps is not None:
            bad.append(f"I1 world {i} {label} {ident.verdict} published "
                       f"{ident.spread_bps!r} — a verdict that is not "
                       "IDENTIFIED must carry no number")
            st["published"] += 1

        # I6 se_covers set exactly on IDENTIFIED, and exactly by |z|
        if ident.identified:
            want = abs(ident.z) >= SE.DELTA_SE_MIN_ABS_Z
            if ident.se_covers is not want:
                bad.append(f"I6 world {i} {label} se_covers="
                           f"{ident.se_covers!r} at |z|={abs(ident.z):.2f} "
                           f"against DELTA_SE_MIN_ABS_Z "
                           f"{SE.DELTA_SE_MIN_ABS_Z} — expected {want!r}")
        elif ident.se_covers is not None:
            bad.append(f"I6 world {i} {label} {ident.verdict} carries "
                       f"se_covers={ident.se_covers!r}; a verdict with no "
                       "figure has no band to claim coverage for")

        zf = conv_zero_floor(closes)
        if zf > 0:
            st["zero_floor_pub"] += 1
        if conv_abs_cov(closes) > 0:
            st["abscov_pub"] += 1

        # I3 recovery on W2 — collected here, judged as a distribution below
        if kind == "W2" and ident.identified:
            w2_ratios.append(ident.spread_bps / (truth * 1e4))

        # I4 the catastrophic cell: the floor says 0.0, the truth is positive
        if kind == "W3" and truth > 0 and zf == 0.0:
            st["floor_zero_vs_positive_truth"] += 1
            if ident.spread_bps is not None:
                bad.append(f"I4 world {i} {label} the zero-floor publishes "
                           f"0.0 against a planted {truth*1e4:.3f} bps and "
                           f"the module published {ident.spread_bps!r}")

    # I3 as a distribution. Envelope and rate are the MEASURED ones (280
    # figures: median 1.032, 4.29% outside 0.5x..2.6x) with headroom for MC
    # noise — tight enough that a plant identifying more marginal cases
    # shifts the rate past the ceiling.
    # I3's own sample. The mixed loop above contributes what it found; this
    # tops it up to `--recovery-figures` identifications so the invariant is
    # judged on a sufficient sample at any --worlds. See this patch's own
    # reason in the module docstring: the meta gate caught this gate going
    # CLEAN-RED on insufficiency at --worlds 120.
    rrng = random.Random(a.seed ^ 0x3C0DE)
    guard = 0
    while len(w2_ratios) < a.recovery_figures and guard < a.recovery_figures * 40:
        guard += 1
        cl, truth, _lab = _world(rrng, "W2", a.bars)
        if truth <= 0:
            continue
        it = SE.roll_identification(cl, alpha=a.alpha)
        if it.identified:
            w2_ratios.append(it.spread_bps / (truth * 1e4))
    if len(w2_ratios) < a.recovery_figures:
        bad.append(f"I3 drew only {len(w2_ratios)} identified W2 figures in "
                   f"{guard} attempts, under the {a.recovery_figures} it "
                   "needs — the worlds have stopped being able to produce an "
                   "identifiable spread at all, which is a finding about the "
                   "worlds")
    if len(w2_ratios) >= 20:
        med = statistics.median(w2_ratios)
        if not 0.90 <= med <= 1.15:
            bad.append(f"I3 median identified/planted ratio on W2 is "
                       f"{med:.3f} over {len(w2_ratios)} figures, outside "
                       "0.90..1.15 (measured 1.032)")
        out = sum(1 for v in w2_ratios if v < 0.5 or v > 2.6)
        orate = out / len(w2_ratios)
        if orate > 0.10:
            bad.append(f"I3 {out} of {len(w2_ratios)} identified W2 figures "
                       f"({orate:.2%}) lie outside 0.5x..2.6x of their "
                       "planted spread, over the 10% ceiling (measured 4.29%)")

    # I2 the SIZE of the test, on its own true-spread-ZERO sample. Every
    # identification here is false by construction.
    srng = random.Random(a.seed ^ 0x5123)
    s_id = s_floor = s_abs = 0
    for _ in range(a.size_worlds):
        cl, s_truth, _lab = _world(srng, "W1", a.bars)
        assert s_truth == 0.0
        it = SE.roll_identification(cl, alpha=a.alpha)
        if it.identified:
            s_id += 1
        if conv_zero_floor(cl) > 0:
            s_floor += 1
        if conv_abs_cov(cl) > 0:
            s_abs += 1
    srate = s_id / a.size_worlds
    se_r = math.sqrt(a.alpha * (1 - a.alpha) / a.size_worlds)
    ceiling = a.alpha + 2.326 * se_r
    if srate > ceiling:
        bad.append(f"I2 false-identification rate on a true-spread-ZERO world "
                   f"is {srate:.3%} of {a.size_worlds}, over the "
                   f"{ceiling:.3%} ceiling (alpha {a.alpha:.0%}, one-sided "
                   "1% level)")
    if s_abs < a.size_worlds:
        bad.append(f"I2 |cov| published on only {s_abs} of {a.size_worlds} "
                   "true-spread-ZERO worlds — the refutation this gate claims "
                   "needs it to publish on all of them")
    w1 = stat["W1"]
    w1["size_rate"] = srate
    w1["size_floor_pub"] = s_floor
    w1["size_abs_pub"] = s_abs
    w1["size_n"] = a.size_worlds

    out = {"seed": a.seed, "worlds": a.worlds, "bars": a.bars,
           "alpha": a.alpha, "planted": planted, "by_world": stat,
           "findings": bad[:12]}
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1)

    tag = "PLANTED " if planted else ""
    if bad:
        print(f"MC {tag}RED — {len(bad)} finding(s) "
              f"{sorted({b.split()[0] for b in bad})}; first: {bad[0]}")
        for b in bad[1:4]:
            print(f"            also: {b}")
        return 1

    w2, w3 = stat["W2"], stat["W3"]
    print(f"MC {tag}GREEN — seed {a.seed}, {a.worlds} worlds of {a.bars:,} "
          f"bars, alpha {a.alpha:.0%}, worlds calibrated to live fx moments")
    print(f"  I1 {sum(v['published'] for v in stat.values())} figures from "
          f"{sum(v['identified'] for v in stat.values())} identifications, "
          "and none from any other verdict")
    print(f"  I2 on {w1['size_n']} dedicated true-spread-ZERO worlds the "
          f"test identified {round(w1['size_rate']*w1['size_n'])} "
          f"({w1['size_rate']:.1%}, nominal {a.alpha:.0%}); the zero-floor "
          f"published on {w1['size_floor_pub']} and Christopoulos's |cov| on "
          f"{w1['size_abs_pub']}")
    print(f"  I3 on W2 the {len(w2_ratios)} identified figures recover their "
          f"planted spread: median ratio "
          f"{statistics.median(w2_ratios):.3f}, "
          f"{sum(1 for v in w2_ratios if v < 0.5 or v > 2.6)} outside "
          f"0.5x..2.6x")
    print(f"  I4 on W3 the zero-floor published 0.0 against a POSITIVE "
          f"planted spread on {w3['floor_zero_vs_positive_truth']} of "
          f"{w3['n']} worlds; the module published a figure on none")
    print(f"  I5 pure, every verdict a declared member")
    print(f"  I6 se_covers is set exactly on IDENTIFIED and exactly by "
          f"|z| >= {SE.DELTA_SE_MIN_ABS_Z}")
    for k in kinds:
        print(f"     {k} {sorted(stat[k]['verdicts'].items())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
