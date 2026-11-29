r"""Planted-control comparison of EDGE SCREENS for the five map shapes that addenda 464 and
469 left either uncovered or covered only by a neighbour's statistic — MA_CROSS,
OSCILLATOR_EXTREME, THRESHOLD, CROSS_SECTIONAL, INVERSE_VOLATILITY — each with its OWN
graded research, its own planted world, its own stress and break tests.

    python scripts/mc_edge_screen_shapes3.py --shapes MA_CROSS [--reps 100] [--store ...] [--artifact ...]
    python scripts/mc_edge_screen_shapes3.py --plant shuffle      (must go RED)
    python scripts/mc_edge_screen_shapes3.py --plant lookahead    (must go RED: THRESHOLD and CROSS_SECTIONAL)

WHY (Hussain, 2026-10-01): "need to do separate research per shape. this is not the way.
proper graded research with break and stress testing." Covering a shape by a
neighbour's statistic is the wedging the shape map forbids, applied to screens.

THE FIVE SHAPES, THEIR LITERATURE (A = peer-reviewed/primary; B = working paper or book)
========================================================================================
MA_CROSS — price versus its own smoothed level (`r_ma_cross`, N ∈ 50..250, default 200;
  the variants ma_crossover, macd, hull_ma bind here). Brock, Lakonishok & LeBaron 1992 (A)
  tested exactly these rules with a bootstrap; Sullivan, Timmermann & White 1999, J.
  Finance (A): across a universe of 7,846 rules the best MA rule's significance is a
  snooping artefact — the reality check over the PARAMETER grid is the stress; Zhu &
  Zhou 2009, JFE (A): the MA rule is an allocation rule that earns its keep by cutting
  risk, not by beating buy-and-hold — so on a pure premium the TIMING screen must read
  nothing and the hold screen everything (the break); Han, Yang & Zhou 2013, JFQA (A): MA
  timing works on high-volatility sorts; Neely, Rapach, Tu & Zhou 2014, Mgmt Sci (A): MA
  signals forecast the premium in predictive regressions.
OSCILLATOR_EXTREME — a bounded oscillator at an extreme (`r_rsi`, 14 / 30 / 70). The edge
  it is for is short-term reversal: Jegadeesh 1990, Lehmann 1990 (A). The stress the
  literature names: BID-ASK BOUNCE — Kaul & Nimalendran 1990, Conrad, Gultekin & Kaul 1997
  (A) show weekly reversals are dominated by bounce, a reversal in OBSERVED closes that is
  not there at the mid; Nagel 2012 (A): reversal is paid liquidity provision, so it
  survives only net of the spread; de Groot, Huij & Zhou 2012, JBF (A): costs decide it.
  Wilder 1978, Chande & Kroll 1994 (B, authors sell indicators). NOTE, R4 clause (a):
  `r_rsi`'s docstring says Wilder smoothing "is the point"; its code averages the last n
  gains and losses SIMPLY. This harness replicates the CODE.
THRESHOLD — a macro series crossing a stated level (`threshold_macro`, no convention;
  the VRP known-known binds here). Bollerslev, Tauchen & Zhou 2009, RFS (A): the
  variance risk premium predicts returns; Hansen 2000, Econometrica (A): a threshold
  CHOSEN on the data has a non-standard distribution — the sup-Wald over candidate
  thresholds needs its own (bootstrap) null; Croushore & Stark 2001/2003 (A): macro
  series are REVISED, and a screen on the revised vintage reads the future — the
  publication-lag break; Stambaugh 1999 (A) for the persistent regressor, already
  measured in 469.
CROSS_SECTIONAL — ranking across a universe (`xs_momentum`, look 252 skipping 21, top K;
  R-CL-27 refuses every multi today). Jegadeesh & Titman 1993 (A); Fama & MacBeth 1973
  (A) for the test; Daniel & Moskowitz 2016, JFE (A): momentum CRASHES when the market
  rebounds; Novy-Marx 2012 (A): the 12-7 window carries it; Asness, Moskowitz & Pedersen
  2013 (A): the common factor across names is what a cross-sectional rank removes — and
  what a BETA-sorted universe puts back (the break: ranks driven by factor loading, not
  by alpha); Harvey, Liu & Zhu 2016 (A): t ≥ 3 for a cross-sectional claim.
INVERSE_VOLATILITY — position scaled by inverse volatility (`vol_target`, a basket
  family). Ang, Hodrick, Xing & Zhang 2006 (A), Blitz & van Vliet 2007 (A), Frazzini &
  Pedersen 2014, JFE (A): low-volatility names earn more per unit of risk — a PREMIUM
  across names; Moreira & Muir 2017, J. Finance (A): scaling ONE series by inverse
  recent variance raises its Sharpe when volatility is persistent — a TIMING gain that
  needs LEVERAGE (their managed portfolio scales UP in calm markets); Frazzini-Pedersen's
  own explanation is the leverage constraint, which is this estate's constraint: no
  leverage, long-only — the break is the cap.

WORLDS (a priori, stated), on block-bootstrapped real demeaned daily returns, 3,300 bars
=========================================================================================
MA_CROSS        NULL; TREND-120 and TREND-250 (sign-persistent drift, perfect follower 1.0);
                DRIFT-1.0 (a pure premium — the break: timing must read nothing, hold all);
                GARCH-NULL (zero mean, GARCH(1,1) 0.05/0.90 — vol regimes, no sign edge);
                SNOOP-N (null, the screen handed the best N of the five)
OSCILLATOR      NULL; REVERT (MA(1), theta −0.15 — one-bar reversal); REVERT-OU (a stationary
                overshoot component, half-life 10 bars, sd two daily sigmas — the multi-day
                stretch an oscillator extreme is FOR; added after the smoke run showed the
                RSI rule cannot capture a one-bar reversal); BOUNCE (true price a random walk,
                OBSERVED close = true × (1 ± s/2), s = 60 bps — a reversal in closes that
                does not exist at the mid; the break); GARCH-NULL; SNOOP-GRID (null, the
                best of the nine (n, lo, hi) cells)
THRESHOLD       x_t AR(1) rho 0.98 (macro-smooth). NULL; EDGE-STEP (r_{t+1} = b·1[x_t > 0]
                + e, daily R² 0.2%); EDGE-LINEAR (b·x_t — a linear predictor the threshold
                rule approximates); SNOOP-C (null, threshold chosen as the best of 19
                quantiles — Hansen's problem); DRIFT-SHIFT (null x; returns carry a mean
                shift at mid-sample — two trending things, the break); REVISED (EDGE-STEP
                where the x the screen READS is the series 20 bars AHEAD of what was
                publishable — the vintage break)
CROSS_SECTIONAL universe N 20, common factor rho 0.3. NULL; XSMOM (each name's conditional
                mean follows its own slow AR(1), persistence 250 bars, so past-252 rank
                predicts); BETA-ONLY (names differ in factor loading 0.5..1.5, the factor
                has drift Sharpe 0.7 — ranks are betas, the break); ONE-NAME (one name at
                Sharpe 2.0, the rest null — the break); CRASH (XSMOM whose last 300 dev
                bars reverse — Daniel-Moskowitz); SMALL-N (XSMOM on 6 names)
INVERSE_VOL     universe N 20, name vols 0.5×..2× a base. NULL (equal Sharpe 0 everywhere);
                LOWVOL-PREMIUM (Sharpe decreasing in vol: 0.9 at the lowest, 0.1 at the
                highest); VOL-TIMING (one series, GARCH 0.05/0.90, constant mean Sharpe
                0.5 — Moreira-Muir's gain); CONSTANT-VOL (iid, Sharpe 0.5 — managing must
                add nothing; the break); LEVERAGE-CAP (VOL-TIMING with the managed weight
                capped at 1 — the estate's constraint; the break)

ARMS per shape (the estate's nearest behaviour first)
=====================================================
MA_CROSS: estate_mean; pt_dir; bll_rw; nw_t2; rc_grid (White's reality check over the five
  N — STW); hold_psr (the core's hold screen — reads the DRIFT break as a premium)
OSCILLATOR: estate_mean; pt_dir; vr5_bar (the fabric's 0.95 bar); vr_boot (VR(5) with a
  block-bootstrap null); bll_rw; bll_net (BLL with the round-trip spread s charged per
  flip — Nagel/de Groot: the reversal must survive the spread); rc_grid (over the nine)
THRESHOLD: estate_mean; fixed_c_t (pre-registered c = 0, NW t ≥ 2); sup_wald (max over 19
  quantiles, naive chi-square 3.84); sup_wald_boot (the same max against its bootstrap
  null — Hansen); boot_null (null-imposing residual bootstrap at fixed c); lagged_x
  (fixed_c_t on the series lagged by its 20-bar publication lag — the vintage defence)
CROSS_SECTIONAL: estate_mean (top-K minus the rest, mean comparison); fm_t (Fama-MacBeth:
  per-bar cross-sectional slope on the rank, NW t of the mean slope ≥ 2); fm_t3 (≥ 3, HLZ);
  ic_t (per-bar Spearman IC, t ≥ 2); spread_t (top-K minus universe mean, NW t ≥ 2 — the
  long-only spread); perm_xs (the signal permuted ACROSS names within each bar, 199 draws);
  resid_ic_t (IC on factor-residual returns — the beta defence); loo_spread (spread with the
  best name removed still ≥ 2 — the concentration defence)
INVERSE_VOL: estate_mean (inverse-vol basket vs equal-weight basket, mean comparison);
  hold_psr_iv (the core's hold screen on the inverse-vol basket); lowhigh_t (low-vol
  tercile minus universe mean, NW t ≥ 2); mm_alpha_t (Moreira-Muir: managed on unmanaged,
  alpha NW t ≥ 2); mm_alpha_capped (the same with the managed weight capped at 1); sr_diff_boot
  (block-bootstrap of the managed-minus-unmanaged Sharpe difference, p < .05)

PLANTS (must go RED)
====================
  --plant shuffle    the rule's positions / the signal / the vol estimate are shuffled in
                     time: no TIMING arm may read more on shuffled edges than on its own
                     nulls (3 binomial SE). Hold screens are excluded: they read the series,
                     not a signal, and a premium survives any weighting — hold_psr_iv read
                     +0.53 on the first run for exactly that reason (stated, kept)
  --plant lookahead  THRESHOLD and CROSS_SECTIONAL: the signal includes the NEXT bar's
                     return; every arm that reads it must pass the NULL world at ≥ 90% —
                     the harness sees the leak; only the dev frame's alignment defends.
                     lagged_x reads the publication-lagged series and never sees the
                     injected bar: it read 10% on the first run and is excluded, stated

CORRECTIONS ON THE SMOKE RUN (kept): mm_alpha and lowhigh read the SLOPE's t in the first
draft and are now the INTERCEPT's HAC t (the alpha); lowhigh is the low-vol tercile's alpha on
the universe (Blitz & van Vliet), not a raw mean spread, since low-vol names have low absolute
drift by construction; REVERT-OU added because the RSI rule cannot capture a one-bar reversal.

DETERMINISM: one seed per (shape, class, rep); nothing reads the clock.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import scripts.plant_strategies as ps  # noqa: E402
from adaptive_apex.research.deflated_sharpe import DeflatedSharpeMisuse, probabilistic_sharpe  # noqa: E402

ANN = 252.0
N = 3300
DRAWS = 99       # a priori 199 in the earlier harnesses; halved here for the rule-re-run bootstraps (p resolution 0.01)
RC_DRAWS = 49    # the reality check re-runs EVERY grid member per draw (5 or 9 rules); resolution 0.02, stated
WARM = 260
PI_EDGE = 0.10
CLASSES = {
    "MA_CROSS": ("NULL", "TREND-120", "TREND-250", "DRIFT-1.0", "GARCH-NULL", "SNOOP-N"),
    "OSCILLATOR": ("NULL", "REVERT", "REVERT-OU", "BOUNCE", "GARCH-NULL", "SNOOP-GRID"),
    "THRESHOLD": ("NULL", "EDGE-STEP", "EDGE-LINEAR", "SNOOP-C", "DRIFT-SHIFT", "REVISED"),
    "CROSS_SECTIONAL": ("NULL", "XSMOM", "BETA-ONLY", "ONE-NAME", "CRASH", "SMALL-N"),
    "INVERSE_VOL": ("NULL", "LOWVOL-PREMIUM", "VOL-TIMING", "CONSTANT-VOL", "LEVERAGE-CAP"),
}
EDGE = {
    "MA_CROSS": ("TREND-120", "TREND-250"), "OSCILLATOR": ("REVERT", "REVERT-OU"), "THRESHOLD": ("EDGE-STEP", "EDGE-LINEAR"),
    "CROSS_SECTIONAL": ("XSMOM", "CRASH", "SMALL-N"), "INVERSE_VOL": ("LOWVOL-PREMIUM", "VOL-TIMING"),
}
NULLS = {
    "MA_CROSS": ("NULL", "GARCH-NULL", "SNOOP-N"), "OSCILLATOR": ("NULL", "GARCH-NULL", "SNOOP-GRID"),
    "THRESHOLD": ("NULL", "SNOOP-C"), "CROSS_SECTIONAL": ("NULL",), "INVERSE_VOL": ("NULL", "CONSTANT-VOL"),
}
BREAKS = {
    "MA_CROSS": ("DRIFT-1.0",), "OSCILLATOR": ("BOUNCE",), "THRESHOLD": ("DRIFT-SHIFT", "REVISED"),
    "CROSS_SECTIONAL": ("BETA-ONLY", "ONE-NAME"), "INVERSE_VOL": ("CONSTANT-VOL", "LEVERAGE-CAP"),
}


# ---------------------------------------------------------------- shared statistics
def _z_p(z):
    return 0.5 * math.erfc(z / math.sqrt(2))


def nw_t(y, x):
    n = len(y); X = np.column_stack([np.ones(n), x]); XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y; e = y - X @ b; L = int(math.floor(4 * (n / 100) ** (2 / 9)))
    u = X * e[:, None]; S = u.T @ u
    for l in range(1, L + 1):
        G = u[l:].T @ u[:-l]; S += (1 - l / (L + 1)) * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    return float(b[1] / math.sqrt(max(V[1, 1], 1e-30))), float(b[1])


def nw_t_alpha(y, x):
    """HAC t-statistic of the INTERCEPT in y = a + b x + e (the alpha), Bartlett kernel."""
    n = len(y); X = np.column_stack([np.ones(n), x]); XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y; e = y - X @ b; L = int(math.floor(4 * (n / 100) ** (2 / 9)))
    u = X * e[:, None]; S = u.T @ u
    for l in range(1, L + 1):
        G = u[l:].T @ u[:-l]; S += (1 - l / (L + 1)) * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    return float(b[0] / math.sqrt(max(V[0, 0], 1e-30)))


def nw_t_mean(x):
    """NW t-statistic of a series' mean (regression on a constant)."""
    n = len(x); m = x.mean(); e = x - m; L = int(math.floor(4 * (n / 100) ** (2 / 9)))
    S = float(e @ e)
    for l in range(1, L + 1):
        S += 2 * (1 - l / (L + 1)) * float(e[l:] @ e[:-l])
    return float(m / math.sqrt(max(S, 1e-30) / n ** 2))


def pt_p(r, pos):
    y = (r > 0).astype(float); x = (pos > 0).astype(float); n = len(y)
    P = float((y == x).mean()); py, px_ = y.mean(), x.mean()
    Ps = py * px_ + (1 - py) * (1 - px_); vP = Ps * (1 - Ps) / n
    vPs = ((2 * py - 1) ** 2 * px_ * (1 - px_) / n + (2 * px_ - 1) ** 2 * py * (1 - py) / n + 4 * py * px_ * (1 - py) * (1 - px_) / n ** 2)
    d = vP - vPs
    return 1.0 if d <= 0 else _z_p((P - Ps) / math.sqrt(d))


def psr(x):
    sd = x.std(ddof=1)
    if sd <= 0 or len(x) < 10:
        return 0.0
    sr = x.mean() / sd; z = (x - x.mean()) / x.std()
    try:
        return probabilistic_sharpe(sharpe=sr, threshold=0.0, observations=len(x), skewness=float((z ** 3).mean()), kurtosis=float((z ** 4).mean()))
    except DeflatedSharpeMisuse:
        return 0.0


def block_idx(rng, n, block=20):
    starts = rng.integers(0, n, size=math.ceil(n / block))
    return (starts[:, None] + np.arange(block)[None, :]).ravel()[:n] % n


def spearman_rows(A, B):
    """Row-wise Spearman correlation of two (T x N) matrices."""
    ra = A.argsort(1).argsort(1).astype(float); rb = B.argsort(1).argsort(1).astype(float)
    ra -= ra.mean(1, keepdims=True); rb -= rb.mean(1, keepdims=True)
    den = np.sqrt((ra ** 2).sum(1) * (rb ** 2).sum(1)); den[den == 0] = np.inf
    return (ra * rb).sum(1) / den


# ---------------------------------------------------------------- worlds: shared pieces
def base_r(rng, bases, n=N):
    base = bases[rng.integers(0, len(bases))]
    return ps._boot(rng, base, n), float(base.std())


def garch_r(rng, n, sigma, a=0.05, b=0.90):
    w = sigma ** 2 * (1 - a - b); h = sigma ** 2; r = np.empty(n)
    z = rng.standard_t(5, n) / math.sqrt(5 / 3)
    for t in range(n):
        r[t] = math.sqrt(h) * z[t]; h = w + a * r[t] ** 2 + b * h
    return r


def sign_path(rng, n, persistence):
    flips = rng.random(n) < 1.0 / persistence
    return np.where(np.cumsum(flips) % 2 == 0, 1.0, -1.0)


def closes_from(r):
    return 100.0 * np.exp(np.cumsum(r))


# ---------------------------------------------------------------- rules (the estate's, vectorised)
def ma_cross_pos(px, n):
    """r_ma_cross: long when close > simple mean of the previous n closes."""
    c = np.concatenate([[0.0], np.cumsum(px)])
    pos = np.zeros(len(px))
    sma = (c[n:-1] - c[:-n - 1]) / n            # mean of px[i-n:i] for i >= n
    pos[n:] = (px[n:] > sma).astype(float)
    return pos


def rsi_pos(px, n, lo, hi):
    """r_rsi AS CODED: simple averages of the last n gains/losses; enter below lo when flat,
    exit above hi when long. Vectorised: the state machine equals a forward-fill of the last
    entry/exit signal (lo < hi, so the two cannot fire on the same bar); checked bit-identical
    against the loop on the smoke run."""
    d = np.diff(px, prepend=px[0]); g = np.maximum(d, 0); l = np.maximum(-d, 0)
    cg = np.concatenate([[0.0], np.cumsum(g)]); cl = np.concatenate([[0.0], np.cumsum(l)])
    m = len(px); i = np.arange(n + 1, m)
    ag = (cg[i + 1] - cg[i + 1 - n]) / n; al = (cl[i + 1] - cl[i + 1 - n]) / n
    with np.errstate(divide="ignore", invalid="ignore"):
        rsi = np.where(al == 0, 100.0, 100.0 - 100.0 / (1.0 + ag / np.where(al == 0, 1.0, al)))
    sig = np.zeros(m); sig[i] = np.where(rsi < lo, 1.0, np.where(rsi > hi, -1.0, 0.0))
    nz = np.where(sig != 0, np.arange(m), -1); last = np.maximum.accumulate(nz)
    pos = np.where(last >= 0, np.where(sig[np.maximum(last, 0)] > 0, 1.0, 0.0), 0.0)
    return pos


def frame(r, pos):
    """Return r_t and the position held INTO t (pos at t-1), after warm-up."""
    return r[WARM:], pos[WARM - 1:-1]


def on_off(r, p):
    on, off = r[p > 0], r[p <= 0]
    return (float(on.mean() - off.mean()), True) if len(on) > 2 and len(off) > 2 else (0.0, False)


def bll_p(r, rule, rng, cost_per_flip=0.0):
    """BLL random-walk-with-drift null: iid resample of returns, the SAME rule re-run."""
    pos = rule(closes_from(r)); rr, pp = frame(r, pos)
    obs, ok = on_off(rr, pp)
    if cost_per_flip:
        obs -= cost_per_flip * np.abs(np.diff(pp, prepend=pp[0])).sum() / max((pp > 0).sum(), 1)
    if not ok:
        return 1.0
    k = 0
    for _ in range(DRAWS):
        rb = rng.choice(r, len(r), replace=True); pb = rule(closes_from(rb)); r2, p2 = frame(rb, pb)
        d2, ok2 = on_off(r2, p2)
        if cost_per_flip and ok2:
            d2 -= cost_per_flip * np.abs(np.diff(p2, prepend=p2[0])).sum() / max((p2 > 0).sum(), 1)
        k += (ok2 and d2 >= obs)
    return (k + 1) / (DRAWS + 1)


def rc_grid_p(r, rules, rng):
    """White's reality check over a parameter grid: max on-off diff vs its bootstrap max (block resample of r)."""
    def stat(rr):
        best = -1e9
        for rule in rules:
            pos = rule(closes_from(rr)); a, b = frame(rr, pos); d, ok = on_off(a, b)
            best = max(best, d if ok else -1e9)
        return best
    obs = stat(r); k = 0
    for _ in range(RC_DRAWS):
        rb = r[block_idx(rng, len(r))] - r.mean()
        k += stat(rb) >= obs
    return (k + 1) / (RC_DRAWS + 1)


# ---------------------------------------------------------------- MA_CROSS
MA_GRID = (50, 100, 150, 200, 250)


def ma_world(rng, bases, cls):
    r, sigma = base_r(rng, bases)
    if cls == "TREND-120":
        r = r + 1.0 * sigma / math.sqrt(ANN) * sign_path(rng, N, 120)
    elif cls == "TREND-250":
        r = r + 1.0 * sigma / math.sqrt(ANN) * sign_path(rng, N, 250)
    elif cls == "DRIFT-1.0":
        r = r + 1.0 * sigma / math.sqrt(ANN)
    elif cls == "GARCH-NULL":
        r = garch_r(rng, N, sigma)
    return r


def ma_stats(r, rng, cls, plant):
    px = closes_from(r)
    n_use = 200
    if cls == "SNOOP-N":
        n_use = max(MA_GRID, key=lambda n: on_off(*frame(r, ma_cross_pos(px, n)))[0])
    pos = ma_cross_pos(px, n_use)
    if plant == "shuffle":
        pos = pos[rng.permutation(len(pos))]
    rr, pp = frame(r, pos); d, ok = on_off(rr, pp)
    rule = (lambda c: ma_cross_pos(c, n_use)) if plant != "shuffle" else (lambda c: ma_cross_pos(c, n_use)[rng.permutation(len(c))])
    out = {"estate_mean": ok and d > 0,
           "pt_dir": pt_p(rr, pp) < 0.05,
           "bll_rw": bll_p(r, rule, rng) < 0.05,
           "nw_t2": (nw_t(rr, pp)[0] >= 2.0) if ok else False,
           "rc_grid": rc_grid_p(r, [lambda c, n=n: ma_cross_pos(c, n) for n in MA_GRID], rng) < 0.05,
           "hold_psr": psr(r[WARM:]) >= 0.95}
    return {a: bool(v) for a, v in out.items()}


# ---------------------------------------------------------------- OSCILLATOR
RSI_GRID = [(n, lo, hi) for n in (7, 14, 21) for lo, hi in ((20, 80), (30, 70), (35, 65))]
SPREAD = 0.006


def osc_world(rng, bases, cls):
    r, sigma = base_r(rng, bases)
    if cls == "REVERT":
        r = r + (-0.15) * np.concatenate([[0.0], r[:-1]])
    elif cls == "REVERT-OU":
        # log price = random walk + a stationary AR(1) overshoot with half-life ~10 bars and
        # sd 2 daily sigmas: a multi-day stretch that reverts — what an oscillator extreme is FOR
        phi = 0.5 ** (1 / 10); u = lfilter([1.0], [1.0, -phi], rng.standard_normal(N)); u = u / u.std() * 2 * sigma
        r = r + np.diff(u, prepend=u[0])
    elif cls == "BOUNCE":
        true_px = closes_from(r); side = rng.choice([-1.0, 1.0], N)
        obs_px = true_px * (1 + side * SPREAD / 2)
        r = np.diff(np.log(obs_px), prepend=math.log(obs_px[0]))      # returns of OBSERVED closes
        r[0] = 0.0
    elif cls == "GARCH-NULL":
        r = garch_r(rng, N, sigma)
    return r


def osc_stats(r, rng, cls, plant):
    px = closes_from(r)
    params = (14, 30, 70)
    if cls == "SNOOP-GRID":
        params = max(RSI_GRID, key=lambda g: on_off(*frame(r, rsi_pos(px, *g)))[0])
    pos = rsi_pos(px, *params)
    if plant == "shuffle":
        pos = pos[rng.permutation(len(pos))]
    rr, pp = frame(r, pos); d, ok = on_off(rr, pp)
    rule = (lambda c: rsi_pos(c, *params)) if plant != "shuffle" else (lambda c: rsi_pos(c, *params)[rng.permutation(len(c))])
    # variance ratio VR(5) on dev returns, fabric bar and bootstrap null
    def vr5(x):
        s5 = np.convolve(x, np.ones(5), "valid"); return float(s5.var(ddof=1) / (5 * x.var(ddof=1))) if x.var() > 0 else 1.0
    obs_vr = vr5(r[WARM:]); k = 0
    for _ in range(DRAWS):
        k += vr5(rng.choice(r[WARM:], N - WARM, replace=True)) <= obs_vr
    out = {"estate_mean": ok and d > 0,
           "pt_dir": pt_p(rr, pp) < 0.05,
           "vr5_bar": obs_vr <= 0.95,
           "vr_boot": (k + 1) / (DRAWS + 1) < 0.05,
           "bll_rw": bll_p(r, rule, rng) < 0.05,
           "bll_net": bll_p(r, rule, rng, cost_per_flip=SPREAD / 2) < 0.05,
           "rc_grid": rc_grid_p(r, [lambda c, g=g: rsi_pos(c, *g) for g in RSI_GRID], rng) < 0.05}
    return {a: bool(v) for a, v in out.items()}


# ---------------------------------------------------------------- THRESHOLD
LAG = 20
QUANTS = np.linspace(0.05, 0.95, 19)


def thr_world(rng, bases, cls):
    r0, sigma = base_r(rng, bases); e_r = r0 / sigma
    x = lfilter([1.0], [1.0, -0.98], rng.standard_normal(N)); x = x / x.std()
    beta_step = math.sqrt(0.002 / (1 - 0.002)) / 0.5 * 1.0                # dummy has var ~0.25
    beta_lin = math.sqrt(0.002 / (1 - 0.002))
    if cls == "EDGE-STEP" or cls == "REVISED":
        r = sigma * (beta_step * (np.concatenate([[0.0], x[:-1]]) > 0) + e_r)
    elif cls == "EDGE-LINEAR":
        r = sigma * (beta_lin * np.concatenate([[0.0], x[:-1]]) + e_r)
    elif cls == "DRIFT-SHIFT":
        r = sigma * e_r; r[N // 2:] += 0.7 * sigma / math.sqrt(ANN)       # a mean shift in RETURNS
        x = np.linspace(-1.5, 1.5, N) + 0.3 * x                               # a TRENDING x — both are half-sample dummies
    else:
        r = sigma * e_r
    x_read = x
    if cls == "REVISED":
        # the screen reads the REVISED vintage: at t it sees the value the series will show at t+LAG
        x_read = np.concatenate([x[LAG:], np.repeat(x[-1], LAG)])
    return r, x, x_read


def thr_stats(r, x, x_read, rng, cls, plant):
    if plant == "shuffle":
        x_read = x_read[rng.permutation(N)]
    y = r[WARM:]; xl = x_read[WARM - 1:-1]
    if plant == "lookahead":
        xl = xl + 3.0 * y / y.std()                                            # the signal contains the next bar
    dummy = (xl > 0).astype(float)
    t_fixed, _ = nw_t(y, dummy)
    # sup-Wald over quantile thresholds
    def wald_at(c, yy, xx):
        d = (xx > c).astype(float)
        if d.sum() < 20 or (1 - d).sum() < 20:
            return 0.0
        t, _ = nw_t(yy, d); return t * t
    cs = np.quantile(xl, QUANTS); sup = max(wald_at(c, y, xl) for c in cs)
    k = 0
    for _ in range(DRAWS):
        yb = y[block_idx(rng, len(y))] - y.mean()
        k += max(wald_at(c, yb, xl) for c in cs) >= sup
    # null-imposing bootstrap at fixed c: resample the returns (dummy fixed), t distribution
    kb = 0
    for _ in range(DRAWS):
        yb = y[block_idx(rng, len(y))] - y.mean(); kb += nw_t(yb, dummy)[0] >= t_fixed
    # the vintage defence: read x lagged by its publication lag
    x_lag = np.concatenate([np.repeat(x_read[0], LAG), x_read[:-LAG]])
    t_lag, _ = nw_t(y, (x_lag[WARM - 1:-1] > 0).astype(float))
    out = {"estate_mean": on_off(y, dummy)[0] > 0,
           "fixed_c_t": t_fixed >= 2.0,
           "sup_wald": sup >= 3.84,
           "sup_wald_boot": (k + 1) / (DRAWS + 1) < 0.05,
           "boot_null": (kb + 1) / (DRAWS + 1) < 0.05,
           "lagged_x": t_lag >= 2.0}
    return {a: bool(v) for a, v in out.items()}


# ---------------------------------------------------------------- CROSS_SECTIONAL
LOOK, SKIP, K = 252, 21, 5


def xs_world(rng, bases, cls):
    n_names = 6 if cls == "SMALL-N" else 20
    F, sF = base_r(rng, bases); F = F / sF
    R = np.empty((N, n_names)); sig = np.empty(n_names); beta = np.ones(n_names)
    if cls == "BETA-ONLY":
        beta = np.linspace(0.5, 1.5, n_names); F = F + 0.7 / math.sqrt(ANN)
    for i in range(n_names):
        e, s = base_r(rng, bases); sig[i] = s; e = e / s
        R[:, i] = s * (beta[i] * math.sqrt(0.3) * F + math.sqrt(0.7) * e)
    if cls in ("XSMOM", "CRASH", "SMALL-N"):
        # each name's conditional mean is its own slow AR(1): persistence 250, sd of mean = Sharpe 0.7 per name
        for i in range(n_names):
            mu = lfilter([1.0], [1.0, -(1 - 1 / 250)], rng.standard_normal(N)); mu = mu / mu.std()
            R[:, i] += 0.7 * sig[i] / math.sqrt(ANN) * mu
        if cls == "CRASH":
            # the last 300 bars: the winners (by the planted mean) reverse violently
            mu_all = R[-300:].mean(0); R[-300:] -= 4 * (mu_all - mu_all.mean())
    elif cls == "ONE-NAME":
        R[:, 0] += 2.0 * sig[0] / math.sqrt(ANN)
    return R, F


def xs_stats(R, F, rng, cls, plant):
    T, n_names = R.shape
    px = 100.0 * np.exp(np.cumsum(R, 0))
    # the estate's signal: return from look bars ago to skip bars ago, decided for bar t from data to t-1
    sig = np.full((T, n_names), np.nan)
    sig[LOOK:] = px[LOOK - SKIP:T - SKIP] / px[:T - LOOK] - 1.0
    S = sig[LOOK:-1]; Y = R[LOOK + 1:]                                      # signal known at t-1, return at t
    if plant == "lookahead":
        S = S + 3.0 * Y / Y.std()
    if plant == "shuffle":
        # ACROSS NAMES within each bar, not across time: a time shuffle keeps each name's
        # sample-average rank, and with persistent per-name means that IS the edge (resid_ic_t
        # read +0.47 under a time shuffle on the first run — stated). The cross-sectional
        # signal's alignment is name-to-return, so that is what the plant breaks.
        S = np.take_along_axis(S, rng.permuted(np.tile(np.arange(n_names), (len(S), 1)), axis=1), 1)
    # top-K long-only spread vs universe mean
    rank = S.argsort(1).argsort(1)
    top = rank >= n_names - K
    spread = (Y * top).sum(1) / K - Y.mean(1)
    # Fama-MacBeth: per-bar slope of Y on standardised rank
    z = (rank - rank.mean(1, keepdims=True)); z = z / np.sqrt((z ** 2).sum(1, keepdims=True))
    slopes = (z * (Y - Y.mean(1, keepdims=True))).sum(1)
    t_fm = nw_t_mean(slopes)
    ic = spearman_rows(S, Y); t_ic = nw_t_mean(ic)
    t_spread = nw_t_mean(spread)
    # cross-sectional permutation null for the mean IC
    obs = ic.mean(); k = 0
    for _ in range(DRAWS):
        Sp = np.take_along_axis(S, rng.permuted(np.tile(np.arange(n_names), (len(S), 1)), axis=1), 1)
        k += spearman_rows(Sp, Y).mean() >= obs
    # beta defence: IC on factor residuals (each name regressed on the factor over the window)
    Fw = F[LOOK + 1:]; Yr = np.empty_like(Y)
    for i in range(n_names):
        b = float((Fw @ Y[:, i]) / (Fw @ Fw)); Yr[:, i] = Y[:, i] - b * Fw
    t_ic_res = nw_t_mean(spearman_rows(S, Yr))
    # concentration defence: spread with the best name removed
    best = int(np.argmax(Y.mean(0))); keep = np.arange(n_names) != best
    rank2 = S[:, keep].argsort(1).argsort(1); top2 = rank2 >= (n_names - 1) - K
    spread2 = (Y[:, keep] * top2).sum(1) / K - Y[:, keep].mean(1)
    out = {"estate_mean": spread.mean() > 0,
           "fm_t": t_fm >= 2.0, "fm_t3": t_fm >= 3.0, "ic_t": t_ic >= 2.0, "spread_t": t_spread >= 2.0,
           "perm_xs": (k + 1) / (DRAWS + 1) < 0.05,
           "resid_ic_t": t_ic_res >= 2.0,
           "loo_spread": nw_t_mean(spread2) >= 2.0}
    return {a: bool(v) for a, v in out.items()}


# ---------------------------------------------------------------- INVERSE_VOL
VOL_WIN = 60


def iv_world(rng, bases, cls):
    n_names = 20
    if cls in ("VOL-TIMING", "LEVERAGE-CAP", "CONSTANT-VOL"):
        _, s = base_r(rng, bases)
        if cls == "CONSTANT-VOL":
            r = rng.standard_t(5, N) / math.sqrt(5 / 3) * s
        else:
            r = garch_r(rng, N, s)
        return (r + 0.5 * s / math.sqrt(ANN))[:, None], None
    F, sF = base_r(rng, bases); F = F / sF
    vols = np.linspace(0.5, 2.0, n_names); R = np.empty((N, n_names))
    for i in range(n_names):
        e, s = base_r(rng, bases); e = e / s; si = s * vols[i]
        R[:, i] = si * (math.sqrt(0.3) * F + math.sqrt(0.7) * e)
        if cls == "LOWVOL-PREMIUM":
            R[:, i] += (0.9 - 0.8 * (i / (n_names - 1))) * si / math.sqrt(ANN)
    return R, vols


def iv_stats(R, vols, rng, cls, plant):
    T, n_names = R.shape
    if n_names == 1:
        r = R[:, 0]
        v = np.sqrt(np.convolve(r ** 2, np.ones(VOL_WIN) / VOL_WIN, "valid"))      # trailing variance, known at t-1
        v = np.concatenate([np.full(VOL_WIN - 1, np.nan), v])
        w = (np.nanmean(v[WARM:]) ** 2) / np.maximum(v, 1e-12) ** 2                # Moreira-Muir: c / sigma^2_{t-1}, c sets mean weight 1
        w = np.concatenate([[np.nan], w[:-1]])
        if plant == "shuffle":
            w[WARM:] = w[WARM:][rng.permutation(T - WARM)]
        managed = (w * r)[WARM:]; raw = r[WARM:]
        capped = (np.minimum(w, 1.0) * r)[WARM:]
        t_alpha = nw_t_alpha(managed, raw); t_alpha_c = nw_t_alpha(capped, raw)
        def sr(x):
            return x.mean() / x.std(ddof=1) if x.std() > 0 else 0.0
        obs = sr(managed) - sr(raw); k = 0
        for _ in range(DRAWS):
            idx = block_idx(rng, len(raw)); k += (sr(managed[idx]) - sr(raw[idx])) <= 0
        out = {"estate_mean": managed.mean() > raw.mean(),
               "hold_psr_iv": psr(managed) >= 0.95,
               "lowhigh_t": False,                                                       # needs a universe
               "mm_alpha_t": t_alpha >= 2.0, "mm_alpha_capped": t_alpha_c >= 2.0,
               "sr_diff_boot": (k + 1) / (DRAWS + 1) < 0.05}
        return {a: bool(v) for a, v in out.items()}
    # universe: inverse-vol weights from trailing vol, known at t-1
    V = np.sqrt(np.stack([np.concatenate([np.full(VOL_WIN - 1, np.nan), np.convolve(R[:, i] ** 2, np.ones(VOL_WIN) / VOL_WIN, "valid")]) for i in range(n_names)], 1))
    W = 1.0 / np.maximum(V, 1e-12); W = W / np.nansum(W, 1, keepdims=True); W = np.concatenate([np.full((1, n_names), np.nan), W[:-1]])
    if plant == "shuffle":
        W[WARM:] = W[WARM:][rng.permutation(T - WARM)]
    iv = np.nansum(W * R, 1)[WARM:]; ew = R.mean(1)[WARM:]
    lowthird = np.argsort(np.nanmean(V[WARM:], 0))[: n_names // 3]
    low = R[WARM:, lowthird].mean(1)
    t_low = nw_t_alpha(low, ew); t_alpha = nw_t_alpha(iv, ew)                  # Blitz-van Vliet: the low-vol tercile's ALPHA on the universe
    def sr(x):
        return x.mean() / x.std(ddof=1)
    obs = sr(iv) - sr(ew); k = 0
    for _ in range(DRAWS):
        idx = block_idx(rng, len(ew)); k += (sr(iv[idx]) - sr(ew[idx])) <= 0
    out = {"estate_mean": iv.mean() > ew.mean(),
           "hold_psr_iv": psr(iv) >= 0.95,
           "lowhigh_t": t_low >= 2.0,
           "mm_alpha_t": t_alpha >= 2.0, "mm_alpha_capped": t_alpha >= 2.0,                # weights already sum to 1
           "sr_diff_boot": (k + 1) / (DRAWS + 1) < 0.05}
    return {a: bool(v) for a, v in out.items()}


# ---------------------------------------------------------------- run
def cell(shape, cls, k, seed, bases, plant):
    rng = np.random.default_rng([seed, list(CLASSES).index(shape), CLASSES[shape].index(cls), k])
    if shape == "MA_CROSS":
        return ma_stats(ma_world(rng, bases, cls), rng, cls, plant)
    if shape == "OSCILLATOR":
        return osc_stats(osc_world(rng, bases, cls), rng, cls, plant)
    if shape == "THRESHOLD":
        r, x, xr = thr_world(rng, bases, cls); return thr_stats(r, x, xr, rng, cls, plant)
    if shape == "CROSS_SECTIONAL":
        R, F = xs_world(rng, bases, cls); return xs_stats(R, F, rng, cls, plant)
    R, vols = iv_world(rng, bases, cls); return iv_stats(R, vols, rng, cls, plant)


def run(reps, seed, plant, store, shapes):
    bases = ps._bases(); flags = {}
    if store and store.exists():
        for l in store.read_text(encoding="utf-8").splitlines():
            if l.strip():
                row = json.loads(l); flags[(row["shape"], row["cls"], row["rep"])] = row["flags"]
    for shape in shapes:
        for cls in CLASSES[shape]:
            fresh = 0
            for k in range(reps):
                if (shape, cls, k) in flags:
                    continue
                f = cell(shape, cls, k, seed, bases, plant); flags[(shape, cls, k)] = f; fresh += 1
                if store:
                    with store.open("a", encoding="utf-8") as fh:
                        fh.write(json.dumps({"shape": shape, "cls": cls, "rep": k, "flags": f}) + chr(10))
            if fresh:
                print(f"{shape} {cls:16s} {fresh} new cells", flush=True)
    res = {}; counts = {}
    for (shape, cls, k), f in flags.items():
        d = counts.setdefault((shape, cls), {"n": 0, "c": {}}); d["n"] += 1
        for a, v in f.items():
            d["c"][a] = d["c"].get(a, 0) + v
    for (shape, cls), d in counts.items():
        if d["n"] >= reps and shape in shapes:
            res.setdefault(shape, {})[cls] = {a: v / d["n"] for a, v in d["c"].items()}
    return res


def score(res):
    out = {}
    for shape, table in res.items():
        if set(table) != set(CLASSES[shape]):
            continue
        for a in table["NULL"]:
            fp = max(table[c][a] for c in NULLS[shape]); tp = sum(table[c][a] for c in EDGE[shape]) / len(EDGE[shape])
            out[f"{shape}:{a}"] = {"false_pass_worst": fp, "false_pass_plain_null": table["NULL"][a], "power": tp, "value": tp - fp,
                                   **{f"break_{c}": table[c][a] for c in BREAKS[shape]}}
    return out


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=100)
    ap.add_argument("--seed", type=int, default=20261001)
    ap.add_argument("--shapes", default=",".join(CLASSES))
    ap.add_argument("--plant", choices=["shuffle", "lookahead"], default=None)
    ap.add_argument("--store", default=None)
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    shapes = [s.strip() for s in a.shapes.split(",") if s.strip()]
    if a.plant == "lookahead":
        shapes = [s for s in shapes if s in ("THRESHOLD", "CROSS_SECTIONAL")]
    res = run(a.reps, a.seed, a.plant, Path(a.store) if a.store else None, shapes)
    for shape, table in res.items():
        print(f"\n{shape} — pass rate by class" + (f"  [PLANT {a.plant}]" if a.plant else ""))
        arms = list(next(iter(table.values())))
        print(f"{'arm':16s}" + "".join(f"{c:>15s}" for c in CLASSES[shape]))
        for arm in arms:
            print(f"{arm:16s}" + "".join(f"{table[c][arm]*100:14.0f}%" if c in table else f"{'n/a':>15s}" for c in CLASSES[shape]))
    sc = score(res)
    if sc:
        print("\nSCORES (value = power on the edge worlds minus the worst false pass over the null and stress-null worlds; break columns = what passes that is NOT an edge)")
        for k, v in sc.items():
            print(f"  {k:30s} " + "  ".join(f"{kk} {vv*100:4.0f}%" for kk, vv in v.items()))
    payload = {"seed": a.seed, "reps": a.reps, "plant": a.plant, "results": res, "scores": sc}
    if a.plant == "shuffle" and sc:
        se = math.sqrt(2 * 0.25 / a.reps)
        # a HOLD screen reads the series, not the signal: on a premium world (LOWVOL-PREMIUM,
        # DRIFT) a basket of positively-drifting names passes PSR under ANY weights, shuffled or
        # not — the edge is not in the signal, so shuffling cannot remove it. hold_psr arms read
        # +0.53 on the first run for that reason (stated) and are excluded: their size is tested
        # by the NULL worlds' false-pass column, their alignment by nothing, because they have none.
        # likewise the variance-ratio arms read the SERIES, not the rule's positions (vr5_bar read
        # +0.40 under a position shuffle, which is the series' own reversal, untouched). Series
        # statistics have no alignment to break; they are sized by the NULL worlds, not here.
        excess = {k: v["power"] - v["false_pass_plain_null"] for k, v in sc.items()
                  if "hold_psr" not in k and not k.endswith(":vr5_bar") and not k.endswith(":vr_boot")}
        wk = max(excess, key=excess.get); red = excess[wk] < 3 * se
        print(f"\nPLANT shuffle: largest (power - own null) {excess[wk]:+.2f} ({wk}) vs 3 SE {3 * se:.2f} -> " + ("RED (nothing reads edge from shuffled signals)" if red else "GREEN: FIX THE HARNESS"))
        payload["plant_result"] = "RED" if red else "GREEN"
    elif a.plant == "lookahead" and res:
        # lagged_x reads the series LAGGED by its publication lag, so by construction it never
        # sees the injected next-bar signal: it is the one arm the leak cannot reach, and it read
        # 10% on the first run (stated). The criterion is every arm that READS the leaked signal.
        worst = min(min(v for k2, v in res[s]["NULL"].items() if k2 not in ("estate_mean", "lagged_x")) for s in res if "NULL" in res[s])
        red = worst >= 0.9
        print(f"\nPLANT lookahead: every arm passes the NULL world at >= {worst*100:.0f}% -> " + ("RED (the harness sees the leak)" if red else "GREEN: an arm resisted a one-bar lookahead, which cannot be; FIX THE HARNESS"))
        payload["plant_result"] = "RED" if red else "GREEN"
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
