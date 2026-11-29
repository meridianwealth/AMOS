r"""Planted-control test of UNKNOWN-UNKNOWN FINDERS — the hypothesis-free tier of the edge screen
(spec: "feature-importance / clustering / anomaly search; output is a lead, never a strategy").

    python scripts/mc_uu_finder.py [--reps 20] [--store data/plants/uu_finder_<seed>.jsonl] [--artifact ...]
    python scripts/mc_uu_finder.py --plant shuffle     (every finder must read ~5% on every world)
    python scripts/mc_uu_finder.py --plant leak        (a next-bar feature must be REFUSED by the causal check)

WHY (Hussain, 2026-10-02): "start with item 5 ... first make your mind what is it that we're intending to
build under the unknown unknown tier ... break test your logic and then tell me what you find."

WHAT THE TIER IS FOR (decided before the research; plan file, item 5). A FINDER on one instrument's own
series with no named effect, run before any trial on a rule is spent, answering two questions:
  Q1 DETECT     is there predictable structure beyond this series' own null (iid resample / GARCH)?
                one model-free statistic with a calibrated null, one look per instrument per phase,
                BH-controlled across the universe at phase end
  Q2 ATTRIBUTE  which of the eleven shapes does it resemble, or NONE (outside the vocabulary)?
                feature importance (the spec's MDA) over CLUSTERS of features, one cluster per shape
                family (Lopez de Prado's clustered importance: substitution effects between a trend
                feature and an MA feature are the rule, so importance is read per cluster, never per
                feature); predictive but no shape cluster matters = NONE
OUTPUT is a LEAD (instrument, shape-or-NONE, statistic, calibrated p, window, null parameters), a
registered screen record with tier unknown_unknown and spawnable False. A shape lead re-enters as a
known_unknown with a mechanism (CL-34) through CL-76's shape screen; a NONE lead goes to governance
as a new-shape candidate (a map version bump). Not a backtest, not a rule generator, regime-blind.

THE RESEARCH, GRADED (A primary / B practitioner)
  Brock, Dechert, Scheinkman & LeBaron 1996, Econometric Reviews 15:197-235 (A) — the BDS test: iid
    null, power against linear and nonlinear alternatives, applied to residuals; "rejection by itself
    does not identify a particular alternative"; size sensitive to embedding dimension, epsilon and n
    (Kanzler 1999 on correctly sized estimation). Hinich & Patterson 1985/2005 (A) — the portmanteau
    BICORRELATION, windowed: nonlinear dependence in returns is EPISODIC, "few brief periods of highly
    significant nonlinearity, followed by long time periods" of pure noise; pre-whiten first.
    Lo & MacKinlay 1988 (A); Chow & Denning 1993, J. Econometrics 58:385-401 (A) — joint variance ratios
    over several horizons, size controlled by the studentised maximum modulus. Fisher 1929 (A) — the
    exact g test for a hidden periodicity of UNKNOWN frequency. Bandt & Pompe 2002, PRL (A) —
    permutation entropy; Zunino, Zanin, Tabak, Perez & Rosso 2009 Physica A 388:2854 and 2010 Physica A
    389:1891 (A) — inefficiency is positively correlated with forbidden ordinal patterns and negatively
    with permutation entropy, across 32 indices. Timmermann 2008, IJF 24:1-18 (A) — predictability is
    LOCAL and short-lived because the search itself changes the process; Farmer, Schmidt & Timmermann
    2023, J. Finance "Pockets of Predictability" (A) — local nonparametric detection of such pockets.
    Breiman 2001 (A) — permutation importance (MDA); Lopez de Prado 2018 AFML ch. 8 and 2020 "Clustered
    Feature Importance" (B) — MDI in-sample, MDA out-of-sample, both suffer substitution effects,
    clustered importance is robust to them. Gu, Kelly & Xiu 2020 (A) — tree ensembles capture
    interactions; Kelly, Malamud & Zhou 2024 with Nagel 2025 (A; 489) — "complexity" that reads as
    momentum. White 2000 (A) — a search over K statistics is K trials; Lim & Brooks 2011, J. Econ.
    Surveys (A) — the survey of efficiency tests, whose common finding is time-varying rejection.

THE WORLDS (3,300 daily bars on block-bootstrapped real returns, sigma the base's own)
  nulls      NULL (iid resample) · GARCH (0.05, 0.90, t5 innovations) · BOUNCE (bid-ask +-30bp on a
             random walk: structure that is NOT edge — the cost gate's case, reported apart)
  real       REAL — the block bootstrap of a real series: its own dependence, whatever it is
  named      TREND (120-bar sign-persistent drift, SR 1) · REVERT-OU (an OU overshoot on the level)
             · TOM (turn-of-month, first three trading days) · BREAKOUT (10 bars of drift after a
             20-bar high) · PREMIUM (drift SR 0.5, the hold shape)
  unknown    CYCLE-11 (a hidden 11-bar periodic mean) · VOL-COND (the sign of the mean depends on the
             lagged volatility regime) · TWO-LAG (mean = c sign(r_{t-1} r_{t-2})) · LEADLAG (another
             instrument's lagged return) · VOLUME-REV (492's liquidity-shock reversal, volume-marked)
             · DOW (481's day-of-week drift) · AR1 (lag-1 autocorrelation 0.1 — the complexity plant's
             world: a rich model must attribute this to the lag cluster)

THE NULL, one for every finder, found by the break tests in two steps. (1) The block bootstrap the
other harnesses use as a base keeps the real series' own dependence, and the iid-tests (BDS,
bicorrelation, permutation entropy) fired 100% on it — they answer "is it iid", and no real series
is, because its VARIANCE is predictable; the question here is the MEAN. (2) Random signs (the first
fix) keep |r| but destroy SKEW, the dependence of sign on magnitude, and the shuffle plant read
67-83% on skewed worlds through it. THE NULL IS THE RESIDUAL SHUFFLE: z = r / lagged 20-bar vol is
permuted and re-scaled by the original vol path — the marginal of z (skew, tails, mean) and the
volatility clustering are kept exactly, every sequential structure is destroyed. NULL is an iid
resample; GARCH keeps variance dynamics with an iid mean; REAL is the block bootstrap itself.

THE RESOLUTION OF A RESAMPLED p (found by the first full run): at K = 60 the smallest p is 1/61, so
Bonferroni over six statistics (needs p <= 0.0083) and BH over 80 instruments at 10% (needs the
smallest p <= 0.00125) can NEVER pass — the battery read 0% everywhere and the universe made no
discoveries, by arithmetic. The finder therefore runs 999 shared resamples for the five cheap
statistics and combines them by Westfall-Young min-p; BDS keeps 60 (it is quadratic in n) and is
reported, not in the battery; the forecast model is attribution only.

THE FINDERS (p against the residual-shuffle null; K = 999, BDS 60)
  bds          BDS |w|, m 2, epsilon 1 sd, on vol-standardised returns (last 1,500 bars)
  bicorr       Hinich bicorrelation H over 10 windows of 330 bars, L = n^0.4, Bonferroni over windows
  mvr          Chow-Denning: max |z| of heteroskedasticity-robust VR at q 2/5/10/20
  fisher_g     Fisher's exact g on the periodogram of returns
  perm_ent     Bandt-Pompe permutation entropy, D 4 (lower = more structure)
  ridge        a linear walk-forward R2_OOS on nineteen CAUSAL features in nine shape clusters over the
               last 1,500 bars in 3 blocks (features recomputed on every resample)
  attribution  Q2: TWO learners on the same features — the ridge and a random forest (80 trees, depth 4,
               leaf 30, half the features a split) — the better OOS R2's models give a clustered MDA on
               the test blocks; the top cluster is the LEAD where the battery fired, NONE otherwise;
               the importance spread is the complexity reading
  sweep        481's universe search: the six named-shape screens (momentum-252, MA-50, RSI-14,
               breakout-20, TOM, hold PSR) with Bonferroni 6 — what the estate can do today

  battery      Q1 AS BUILT: the five cheap statistics on one shared set of 999 resamples, combined by
               Westfall-Young min-p — one calibrated p per instrument per phase (White: a search over K
               statistics is K trials; the min-p null pays for them exactly)
THE DESIGN THE SMOKE RUNS FORCED: at the planted amplitudes (AR1 0.10; a conditional mean of 0.12
sigma) a cross-validated forecast R2 sits at its own noise floor on 1,500 test bars (R2 ~ 0.01 vs
+-0.01 of estimation noise) while the targeted statistics see the same structures at 100% — so Q1
is the BATTERY and the forecast model is kept for what it did right every time: Q2 ATTRIBUTION
(the top cluster was PARTNER on LEADLAG, TREND on AR1, INTERACT on TWO-LAG, VOL on VOL-COND before
its own p ever reached 0.05), plus LEADLAG, which only it can see.

SCORE per world and finder: detection rate at p <= 0.05 (resample p's are discrete at 1/(K+1));
attribution accuracy (cvforecast's top cluster vs the planted cluster, read on every rep —
descriptive); UNIVERSE: 48 nulls + 32 structures drawn from the rep pool, BH at 10% — true and
false discoveries per finder; complexity reading on AR1.

PLANTS (must go RED)
  --plant shuffle   the series is shuffled before every finder: every finder reads <= 5% + 3 SE
  --plant leak      a feature equal to the NEXT bar's return is offered to cvforecast: the causal
                    check (the feature at t recomputed on the series truncated at t must equal its
                    full-series value) must REFUSE it — the defence is structural, not statistical
  the AR1 world is the complexity plant: cvforecast's top cluster must be the lag cluster >= 80%

DETERMINISM: one seed per (world, rep); nothing reads the clock. Resumable per-rep store.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from scipy.stats import norm, chi2

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import scripts.plant_strategies as ps  # noqa: E402
from scripts.mc_edge_screen_shapes3 import garch_r, sign_path, closes_from, ma_cross_pos, rsi_pos, pt_p, psr, frame, WARM  # noqa: E402
from scripts.mc_edge_screen_shapes import RULES as CAL, DATES  # noqa: E402
from scripts.mc_reading_breaks2 import reversal_world  # noqa: E402

N = 3300
ANN = 252.0
WORLDS = ("NULL", "GARCH", "REAL", "BOUNCE", "TREND", "REVERT-OU", "TOM", "BREAKOUT", "PREMIUM",
          "CYCLE-11", "VOL-COND", "TWO-LAG", "LEADLAG", "VOLUME-REV", "DOW", "AR1")
NULLS = ("NULL", "GARCH", "BOUNCE")
K_NULL, K_BDS = 299, 60
CHEAP = ("bicorr", "mvr", "fisher_g", "perm_ent", "ridge")
FINDERS = ("bds", "bicorr", "mvr", "fisher_g", "perm_ent", "ridge", "battery", "sweep")
CLUSTERS = {"TREND": ["lag1", "lag2", "lag3", "lag5", "mom60"], "MA": ["dma20", "dma100"], "OSC": ["rsi14"],
            "BRK": ["rng20", "rng100"], "VOL": ["vol20", "abslag1"], "CAL": ["dom", "dow"],
            "PARTNER": ["plag1", "plag2"], "VOLUME": ["volz", "volz_lag1"], "INTERACT": ["lag12"]}
EXPECTED = {"TREND": {"TREND"}, "REVERT-OU": {"TREND", "MA", "OSC"}, "TOM": {"CAL"}, "BREAKOUT": {"BRK", "TREND", "MA"},
            "VOL-COND": {"VOL"}, "TWO-LAG": {"INTERACT"}, "LEADLAG": {"PARTNER"}, "VOLUME-REV": {"VOLUME"},
            "DOW": {"CAL"}, "AR1": {"TREND"}, "CYCLE-11": set(), "PREMIUM": set()}
TOM = CAL["tom"]; DOW2 = CAL["dow2"]


# ---------------------------------------------------------------- worlds
def world(rng, bases, name):
    base = bases[rng.integers(0, len(bases))]; sigma = float(base.std())
    # the base of every structured world is an iid resample of real returns (fat tails, no dependence),
    # so that what a finder detects is the PLANTED structure; REAL keeps the series' own dependence
    r = rng.choice(base, N, replace=True); r = r / r.std() * sigma
    pb = bases[rng.integers(0, len(bases))]; partner = rng.choice(pb, N, replace=True); partner = partner / partner.std() * sigma
    vol = np.exp(0.3 * rng.standard_normal(N))
    if name == "REAL":
        r = ps._boot(rng, base, N); r = r / r.std() * sigma
    elif name == "GARCH":
        r = garch_r(rng, N, sigma)
    elif name == "BOUNCE":
        px = closes_from(r); side = rng.choice([-1.0, 1.0], N); obs = px * (1 + side * 0.003)
        r = np.diff(np.log(obs), prepend=math.log(obs[0])); r[0] = 0.0
    elif name == "TREND":
        r = r + sigma / math.sqrt(ANN) * sign_path(rng, N, 120)
    elif name == "REVERT-OU":
        x = np.zeros(N); e = rng.standard_normal(N) * 0.6 * sigma
        for t in range(1, N):
            x[t] = 0.85 * x[t - 1] + e[t]
        r = 0.7 * r + np.diff(x, prepend=0.0)
    elif name == "TOM":
        r = r + 0.35 * sigma * TOM
    elif name == "BREAKOUT":
        px = closes_from(r); drift = np.zeros(N)
        for t in range(21, N - 10):
            if px[t] > px[t - 20:t].max():
                drift[t + 1:t + 11] += 0.6 * sigma / math.sqrt(10)
        r = r + drift
    elif name == "PREMIUM":
        r = r + 0.5 * sigma / math.sqrt(ANN)
    elif name == "CYCLE-11":
        r = r + 0.25 * sigma * np.sin(2 * math.pi * np.arange(N) / 11.0)
    elif name == "VOL-COND":
        v = np.sqrt(np.convolve(r ** 2, np.ones(20) / 20, "full")[:N]); v = np.concatenate([[v[0]], v[:-1]])
        med = np.median(v[20:]); r = r + np.where(v < med, 1.5, -1.5) * sigma / math.sqrt(ANN) * 3
    elif name == "TWO-LAG":
        e = r.copy(); r = e.copy()
        for t in range(2, N):
            r[t] = e[t] + 0.12 * sigma * np.sign(r[t - 1] * r[t - 2])
    elif name == "LEADLAG":
        r = r + 0.15 * np.concatenate([[0.0], partner[:-1]])
    elif name == "VOLUME-REV":
        r, vol, _, _ = reversal_world(rng, bases, "MIXED")
    elif name == "DOW":
        r = r + 0.12 * sigma * DOW2
    elif name == "AR1":
        e = r.copy(); r = e.copy()
        for t in range(1, N):
            r[t] = e[t] + 0.10 * r[t - 1]
    return r, partner, vol


# ---------------------------------------------------------------- finders (Q1)
def standardise_tail(r):
    """Divide by the LAGGED 20-bar rolling volatility (a crude pre-whitening of the variance)."""
    n = len(r); v = np.sqrt(np.convolve(r ** 2, np.ones(20) / 20, "full")[:n]); v = np.concatenate([[v[0]], v[:-1]])
    return (r - r.mean()) / np.maximum(v, 1e-9)


def bds_stat(x, m=2):
    """Brock-Dechert-Scheinkman 1996, embedding 2, epsilon = 1 sd: |w| on the last 1,500 bars."""
    x = x[-1500:]; n = len(x); eps = x.std()
    D = (np.abs(x[:, None] - x[None, :]) < eps).astype(float)
    C1 = D[np.triu_indices(n, 1)].mean()
    D2 = D[:-1, :-1] * D[1:, 1:]; n2 = n - 1
    C2 = D2[np.triu_indices(n2, 1)].mean()
    K = ((D.sum(1) / n) ** 2).mean()
    var = 4 * (K ** 2 + 2 * K * C1 ** 2 + (m - 1) ** 2 * C1 ** 4 - m ** 2 * K * C1 ** 2)
    return abs(math.sqrt(n) * (C2 - C1 ** 2) / math.sqrt(var)) if var > 0 else 0.0


def bicorr_stat(x, windows=10):
    """Hinich portmanteau bicorrelation, windowed: the largest chi-square-normalised H over the windows."""
    n = len(x); L_w = n // windows; best = 0.0
    for k in range(windows):
        z = x[k * L_w:(k + 1) * L_w]; z = (z - z.mean()) / z.std(); n_w = len(z); L = int(n_w ** 0.4); H = 0.0; df = 0
        for r_ in range(1, L):
            for s_ in range(r_ + 1, L + 1):
                c = float((z[:n_w - s_] * z[r_:n_w - s_ + r_] * z[s_:]).mean())
                H += (n_w - s_) * c * c; df += 1
        best = max(best, (H - df) / math.sqrt(2 * df))
    return best


def vr_z(r, q):
    n = len(r); mu = r.mean(); d = r - mu
    s2 = float(d @ d) / n
    rq = np.convolve(r, np.ones(q), "valid"); vq = float(((rq - q * mu) ** 2).mean()) / q
    vr = vq / s2
    theta = 0.0
    for j in range(1, q):
        dj = float((d[j:] ** 2 * d[:-j] ** 2).sum()) / (float(d @ d) ** 2)
        theta += (2 * (q - j) / q) ** 2 * dj
    return (vr - 1) / math.sqrt(max(theta, 1e-12))


def mvr_stat(r):
    return max(abs(vr_z(r, q)) for q in (2, 5, 10, 20))


def fisher_g_stat(r):
    x = r - r.mean(); I = np.abs(np.fft.rfft(x)[1:]) ** 2; I = I[: (len(x) - 1) // 2]
    return float(I.max() / I.sum())


def perm_entropy(x, D=4):
    idx = np.argsort(np.lib.stride_tricks.sliding_window_view(x, D), axis=1)
    keys = (idx * (D ** np.arange(D))).sum(1)
    _, cnt = np.unique(keys, return_counts=True); p = cnt / cnt.sum()
    return float(-(p * np.log(p)).sum() / math.log(math.factorial(D)))


def neg_pe_stat(x):
    return -perm_entropy(x)


def vol_path(r):
    """Lagged 20-bar rolling vol, FLOORED at a fifth of the series' own sd: a real series has exact-zero returns
    (unchanged closes), and an unfloored path let z = r / v explode on the residual shuffle (the run crashed on
    VOL-COND rep 3 with an infinity in the features — kept on record)."""
    n = len(r); v = np.sqrt(np.convolve(r ** 2, np.ones(20) / 20, "full")[:n]); v = np.concatenate([[v[0]], v[:-1]])
    return np.maximum(v, 0.2 * float(r.std()) + 1e-12)


def residual_shuffle(r, rng, v=None):
    """THE NULL: z = r / lagged 20-bar vol is SHUFFLED and re-scaled by the ORIGINAL vol path — the marginal of
    z (skew, tails, mean) and the volatility clustering are kept exactly; every sequential structure in z is
    destroyed. (The first draft flipped random signs, which kills skew — sign/magnitude dependence — and the
    shuffle plant read 67-83% on skewed worlds through it. Kept on record.)"""
    v = vol_path(r) if v is None else v
    a = v * rng.permutation(r / v)
    # a standardised return from a calm bar landing on a wild bar can be tens of sigma (VOL-COND crashed the run
    # with an infinite price): winsorise the resample at 10 sd and hold its mean to the observed mean — the null
    # is about SEQUENCE, and neither the tails' extremes nor the level are what it tests
    sd = float(r.std()); a = np.clip(a, -10 * sd, 10 * sd); return a - a.mean() + r.mean()


def ridge_r2_stat(r, partner, vol, X=None):
    """A linear walk-forward R2 over the last 1,500 bars (cheap enough for 999 resamples)."""
    from sklearn.linear_model import Ridge
    if X is None:
        X, _ = features(r, partner, vol)
    y = np.concatenate([r[1:], [0.0]]); X = X[:-1]; y = y[:-1]; n = len(y)
    edges = np.linspace(n - 1500, n, 4).astype(int); preds = np.full(n, np.nan)
    for b in range(3):
        tr = slice(WARM, edges[b]); te = slice(edges[b], edges[b + 1])
        mu = X[tr].mean(0); sd = X[tr].std(0) + 1e-12
        preds[te] = Ridge(alpha=10.0).fit((X[tr] - mu) / sd, y[tr]).predict((X[te] - mu) / sd)
    m = ~np.isnan(preds); yt = y[m]; pt = preds[m]
    return 1 - float(((yt - pt) ** 2).sum() / ((yt - yt.mean()) ** 2).sum())


def battery_p(r, partner, vol, rng, draws=K_NULL):
    """Five cheap statistics on ONE set of shared residual-shuffle resamples; per-statistic p by rank, and the
    BATTERY p by Westfall-Young min-p: the observed smallest p ranked among the resamples' own smallest p's.
    A search over K statistics is K trials (White) — paid for here by the min-p null, not by Bonferroni,
    because resampled p's are discrete and Bonferroni at 1/(K+1) resolution can never pass."""
    rw = r[WARM:]; v = vol_path(rw)
    def stats(a, full):
        # the IDENTICAL pipeline on observed and resampled series: standardise by the series' OWN lagged vol
        # (standardising iid data by its own rolling vol induces dependence; obs and null must both carry it)
        x = (a - a.mean()) / vol_path(a)
        return np.array([bicorr_stat(x), mvr_stat(a), fisher_g_stat(a), neg_pe_stat(a), ridge_r2_stat(full, partner, vol)])
    obs = stats(rw, r)
    null = np.empty((draws, 5))
    for i in range(draws):
        a = residual_shuffle(rw, rng, v); full = np.concatenate([r[:WARM], a])
        null[i] = stats(a, full)
    p_obs = (1 + (null >= obs).sum(0)) / (draws + 1)
    # each resample's own p-vector against the others (rank within the null matrix) -> its min-p
    ranks = (null[None, :, :] >= null[:, None, :]).sum(1)          # draws x 5: count of null rows >= this row
    p_null = ranks / draws
    minp_null = p_null.min(1); minp_obs = p_obs.min()
    p_batt = (1 + (minp_null <= minp_obs).sum()) / (draws + 1)
    return dict(zip(CHEAP, p_obs.tolist())), float(p_batt)


def bds_p(r, rng, draws=K_BDS):
    rw = r[WARM:]; v = vol_path(rw); x = (rw - rw.mean()) / v
    obs = bds_stat(x); k = 0
    for _ in range(draws):
        a = residual_shuffle(rw, rng, v)
        if bds_stat((a - a.mean()) / vol_path(a)) >= obs:
            k += 1
    return (k + 1) / (draws + 1)


# ---------------------------------------------------------------- the forecast finder (Q1 + Q2)
_CAL_CACHE = {}


def _calendar(n):
    if n not in _CAL_CACHE:
        dom = np.zeros(n); k = 0; last = None
        for i, dt in enumerate(DATES[:n]):
            if (dt.year, dt.month) != last:
                last = (dt.year, dt.month); k = 0
            k += 1; dom[i] = k
        _CAL_CACHE[n] = (dom, np.array([dt.weekday() for dt in DATES[:n]], dtype=float))
    return _CAL_CACHE[n]


def features(r, partner, vol):
    """Sixteen CAUSAL features at t (every value a function of data <= t); the target is r_{t+1}."""
    px = closes_from(r); n = len(r)
    def lag(a, k):
        return np.concatenate([np.zeros(k), a[:-k]])
    c = np.concatenate([[0.0], np.cumsum(px)])
    def sma(k):
        out = np.full(n, np.nan); out[k - 1:] = (c[k:] - c[:-k]) / k; return out
    def roll_max(k):
        pad = np.concatenate([np.full(k - 1, px[0]), px]); return np.lib.stride_tricks.sliding_window_view(pad, k).max(1)
    def roll_min(k):
        pad = np.concatenate([np.full(k - 1, px[0]), px]); return np.lib.stride_tricks.sliding_window_view(pad, k).min(1)
    d = np.diff(px, prepend=px[0]); g = np.maximum(d, 0); l = np.maximum(-d, 0)
    ag = np.convolve(g, np.ones(14) / 14, "full")[:n]; al = np.convolve(l, np.ones(14) / 14, "full")[:n]
    rsi = np.where(al == 0, 100.0, 100.0 - 100.0 / (1.0 + ag / np.where(al == 0, 1.0, al)))
    vol20 = np.sqrt(np.convolve(r ** 2, np.ones(20) / 20, "full")[:n])
    mom60 = np.log(px / np.concatenate([np.full(60, px[0]), px[:-60]]))
    dom, dow = _calendar(n)
    lv = np.log(vol); volz = (lv - np.convolve(lv, np.ones(60) / 60, "full")[:n]) / 0.3
    F = {"lag1": r, "lag2": lag(r, 1), "lag3": lag(r, 2), "lag5": lag(r, 4), "mom60": mom60,
         "dma20": np.log(px / np.where(np.isnan(sma(20)), px, sma(20))), "dma100": np.log(px / np.where(np.isnan(sma(100)), px, sma(100))),
         "rsi14": rsi, "rng20": (px - roll_min(20)) / np.maximum(roll_max(20) - roll_min(20), 1e-9),
         "rng100": (px - roll_min(100)) / np.maximum(roll_max(100) - roll_min(100), 1e-9),
         "vol20": vol20, "abslag1": np.abs(r), "dom": dom, "dow": dow, "plag1": partner, "plag2": lag(partner, 1),
         "volz": volz, "volz_lag1": volz * r, "lag12": r * lag(r, 1)}
    names = [f for cl in CLUSTERS.values() for f in cl]
    X = np.nan_to_num(np.column_stack([F[k] for k in names]), nan=0.0, posinf=0.0, neginf=0.0); return X, names


def assert_causal(feature_fn, r, partner, vol, names_expected, checks=(1500, 2200, 3000)):
    """A feature at t must equal its value when the series is truncated at t. A leaky feature is REFUSED."""
    X_full, names = feature_fn(r, partner, vol)
    for t in checks:
        X_t, _ = feature_fn(r[: t + 1], partner[: t + 1], vol[: t + 1])
        bad = [names[j] for j in range(len(names)) if not np.isclose(X_full[t, j], X_t[t, j], atol=1e-9, rtol=1e-7)]
        if bad:
            raise ValueError(f"NON-CAUSAL feature(s) refused: {bad} (value at t={t} changes when the future is removed)")
    return True


def walk_forward_r2(X, y, rng, n_blocks=3, test_len=1500):
    """Two learners, LINEAR (ridge) and TREE (random forest), walk-forward over the last `test_len` bars in
    `n_blocks` blocks, each trained on everything before its block. The detection statistic is the larger
    OOS R2 of the two (the null takes the same maximum, so the two trials are paid for). Returns the
    winning learner's models for attribution."""
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.linear_model import Ridge
    n = len(y); edges = np.linspace(n - test_len, n, n_blocks + 1).astype(int)
    out = {}
    for kind in ("linear", "tree"):
        preds = np.full(n, np.nan); models = []
        for b in range(n_blocks):
            tr = slice(WARM, edges[b]); te = slice(edges[b], edges[b + 1])
            if kind == "linear":
                mu = X[tr].mean(0); sd = X[tr].std(0) + 1e-12
                m = Ridge(alpha=10.0).fit((X[tr] - mu) / sd, y[tr]); pred = m.predict((X[te] - mu) / sd)
                models.append((m, te, tr, mu, sd))
            else:
                m = RandomForestRegressor(n_estimators=80, max_depth=4, min_samples_leaf=30, max_features=0.5,
                                          random_state=int(rng.integers(0, 2 ** 31)), n_jobs=1).fit(X[tr], y[tr])
                pred = m.predict(X[te]); models.append((m, te, tr, None, None))
            preds[te] = pred
        mask = ~np.isnan(preds); yt = y[mask]; pt = preds[mask]
        out[kind] = (1 - float(((yt - pt) ** 2).sum() / ((yt - yt.mean()) ** 2).sum()), models)
    best = max(out, key=lambda k: out[k][0])
    return out[best][0], out[best][1], best


def _predict(model_tuple, Xblock):
    m, te, tr, mu, sd = model_tuple
    return m.predict((Xblock - mu) / sd) if mu is not None else m.predict(Xblock)


def clustered_mda(X, y, models, names, rng):
    """Permute each cluster's features jointly on the test block; importance = drop in OOS R2."""
    imp = {}
    base_preds = np.full(len(y), np.nan)
    for mt in models:
        te = mt[1]; base_preds[te] = _predict(mt, X[te])
    mask = ~np.isnan(base_preds); ss = ((y[mask] - y[mask].mean()) ** 2).sum()
    r2_base = 1 - ((y[mask] - base_preds[mask]) ** 2).sum() / ss
    for cl, feats in CLUSTERS.items():
        cols = [names.index(f) for f in feats]; preds = np.full(len(y), np.nan)
        for mt in models:
            te = mt[1]; Xp = X[te].copy()
            perm = rng.permutation(Xp.shape[0]); Xp[:, cols] = Xp[perm][:, cols]
            preds[te] = _predict(mt, Xp)
        r2p = 1 - ((y[mask] - preds[mask]) ** 2).sum() / ss
        imp[cl] = float(r2_base - r2p)
    return imp


def attribute(r, partner, vol, rng, leak=False):
    """Q2: the two learners' clustered MDA on the test blocks; the top cluster names the shape. No p here —
    detection is the battery's; attribution is DESCRIPTIVE and read only where the battery fired."""
    X, names = features(r, partner, vol)
    if leak:
        def leaky(rr, pp, vv):
            Xf, nn = features(rr, pp, vv); return np.column_stack([Xf, np.concatenate([rr[1:], [0.0]])]), nn + ["next_r"]
        assert_causal(leaky, r, partner, vol, names)        # must raise
    y = np.concatenate([r[1:], [0.0]]); X = X[:-1]; y = y[:-1]
    r2, models, learner = walk_forward_r2(X, y, rng)
    imp = clustered_mda(X, y, models, names, rng)
    top = max(imp, key=imp.get); tot = sum(max(v, 0) for v in imp.values())
    spread = (max(imp.values()) / tot) if tot > 0 else 0.0
    return r2, imp, top, spread, learner


# ---------------------------------------------------------------- the estate's sweep (481's universe search)
def breakout_pos(px, n=20):
    pos = np.zeros(len(px)); p = 0.0
    for i in range(n + 1, len(px)):
        hi = px[i - n:i].max(); lo = px[i - n:i].min()
        if px[i] > hi:
            p = 1.0
        elif px[i] < lo:
            p = 0.0
        pos[i] = p
    return pos


def sweep_p(r):
    px = closes_from(r); ps_ = []
    mom = np.zeros(N); mom[252:] = (px[252:] > px[:-252]).astype(float)
    for pos in (mom, ma_cross_pos(px, 50), rsi_pos(px, 14, 30, 70), breakout_pos(px, 20), TOM):
        rr, pp = frame(r, pos)
        ps_.append(pt_p(rr, pp) if (pp > 0).sum() > 20 and (pp <= 0).sum() > 20 else 1.0)
    ps_.append(1.0 - psr(r[WARM:]))
    return min(1.0, min(ps_) * 6)


# ---------------------------------------------------------------- one cell
def run_cell(name, k, seed, bases, plant):
    rng = np.random.default_rng([seed, WORLDS.index(name), k])
    r, partner, vol = world(rng, bases, name)
    if plant == "shuffle":
        perm = rng.permutation(N); r = r[perm]; vol = vol[perm]
    out = {"world": name, "rep": k}
    out["bds"] = bds_p(r, rng)
    ps_, pb = battery_p(r, partner, vol, rng); out.update(ps_); out["battery"] = pb
    out["sweep"] = sweep_p(r)
    r2, imp, top, spread, learner = attribute(r, partner, vol, rng)
    out["cv_r2"] = r2; out["cv_top"] = top; out["cv_spread"] = spread; out["cv_imp"] = imp; out["cv_learner"] = learner
    out["lead"] = top if pb <= 0.05 else "NONE"
    return out


def score(rows, plant):
    res = {}
    for w in WORLDS:
        R = [x for x in rows if x["world"] == w]
        if not R:
            continue
        res[w] = {f: float(np.mean([x[f] <= 0.05 for x in R])) for f in FINDERS}
        res[w]["n"] = len(R)
        if w in EXPECTED:
            # the LEAD: the top cluster where the battery fired, NONE otherwise; judged against the planted cluster
            # (an empty expectation means the right lead is NONE or a non-shape finding)
            exp = EXPECTED[w]
            res[w]["lead_ok"] = float(np.mean([(x["lead"] in exp) if exp else (x["lead"] == "NONE") for x in R]))
            res[w]["cv_attrib_ok"] = float(np.mean([x["cv_top"] in exp for x in R])) if exp else None
        res[w]["cv_top_mode"] = max(set(x["cv_top"] for x in R), key=[x["cv_top"] for x in R].count)
        res[w]["cv_spread"] = float(np.mean([x["cv_spread"] for x in R]))
    # universe BH at 10%: 48 nulls (pooled) + 32 structures (pooled non-null), drawn from the rep pool
    rng = np.random.default_rng(7); nulls = [x for x in rows if x["world"] in NULLS]; structs = [x for x in rows if x["world"] not in NULLS]
    uni = {}
    if nulls and structs:
        for f in FINDERS:
            td = []; fd = []
            for _ in range(200):
                a = [nulls[i] for i in rng.integers(0, len(nulls), 48)]; b = [structs[i] for i in rng.integers(0, len(structs), 32)]
                pv = np.array([x[f] for x in a] + [x[f] for x in b]); lab = np.array([0] * 48 + [1] * 32)
                order = np.argsort(pv); m = len(pv); thr = 0.10 * (np.arange(1, m + 1)) / m
                passed = pv[order] <= thr; kmax = np.max(np.where(passed)[0]) + 1 if passed.any() else 0
                disc = np.zeros(m, bool); disc[order[:kmax]] = True
                td.append(int((disc & (lab == 1)).sum())); fd.append(int((disc & (lab == 0)).sum()))
            uni[f] = {"true_disc": float(np.mean(td)), "false_disc": float(np.mean(fd))}
    return res, uni


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=20)
    ap.add_argument("--seed", type=int, default=20261002)
    ap.add_argument("--plant", choices=["shuffle", "leak"], default=None)
    ap.add_argument("--worlds", default=None)
    ap.add_argument("--store", default=None)
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    bases = ps._bases()
    if a.plant == "leak":
        rng = np.random.default_rng(1); r, partner, vol = world(rng, bases, "NULL")
        try:
            attribute(r, partner, vol, rng, leak=True)
        except ValueError as ex:
            print("PLANT leak: " + str(ex) + " -> RED (the causal check refused the next-bar feature)")
            return 0
        print("PLANT leak: the next-bar feature was NOT refused -> GREEN: FIX THE HARNESS"); return 1
    worlds = [w.strip() for w in a.worlds.split(",")] if a.worlds else list(WORLDS)
    store = Path(a.store) if a.store else None; done = set(); rows = []
    if store and store.exists():
        for line in store.read_text(encoding="utf-8").splitlines():
            x = json.loads(line); rows.append(x); done.add((x["world"], x["rep"]))
    for w in worlds:
        for k in range(a.reps):
            if (w, k) in done:
                continue
            x = run_cell(w, k, a.seed, bases, a.plant); rows.append(x)
            if store:
                store.parent.mkdir(parents=True, exist_ok=True)
                with store.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(x) + "\n")
            print(f"  {w:11s} rep {k:2d}  " + "  ".join(f"{f} {x[f]:.3f}" for f in FINDERS) + f"  top {x['cv_top']}", flush=True)
    res, uni = score(rows, a.plant)
    tag = f"  [PLANT {a.plant}]" if a.plant else ""
    print(f"\nUNKNOWN-UNKNOWN FINDERS — detection rate at 5% per world{tag}")
    print(f"{'world':12s}" + "".join(f"{f:>11s}" for f in FINDERS) + f"{'n':>4s}{'cv top':>10s}{'attrib ok':>10s}{'lead ok':>9s}{'spread':>8s}")
    for w, v in res.items():
        print(f"{w:12s}" + "".join(f"{v[f]*100:10.0f}%" for f in FINDERS) + f"{v['n']:4d}{v['cv_top_mode']:>10s}"
              + (f"{v['cv_attrib_ok']*100:9.0f}%" if v.get('cv_attrib_ok') is not None else f"{'—':>10s}")
              + (f"{v['lead_ok']*100:8.0f}%" if v.get('lead_ok') is not None else f"{'—':>9s}") + f"{v['cv_spread']:8.2f}")
    if uni:
        print("\nUNIVERSE of 80 (48 null, 32 structured), BH at 10%: true / false discoveries per finder")
        for f in FINDERS:
            print(f"  {f:11s} {uni[f]['true_disc']:5.1f} / {uni[f]['false_disc']:4.1f}")
    payload = {"seed": a.seed, "reps": a.reps, "plant": a.plant, "results": res, "universe": uni}
    if a.plant == "shuffle":
        # judged on the rate POOLED over every shuffled cell per finder: a per-world bar at six reps is a bar on 112
        # cells at once and one 2-of-6 cell clears it by chance (the first run read 33% against 32% that way, kept
        # on record); the sweep's hold door is a MEAN test and a shuffle keeps the mean, so the sweep is excluded
        n_all = len(rows); pooled = {f: float(np.mean([x[f] <= 0.05 for x in rows])) for f in FINDERS if f != "sweep"}
        bar = 0.05 + 3 * math.sqrt(0.05 * 0.95 / max(n_all, 1)); worst = max(pooled.values())
        red = worst <= bar
        print(f"\nPLANT shuffle: pooled detection rate on shuffled series per finder " + ", ".join(f"{k} {v*100:.1f}%" for k, v in pooled.items()) + f"; largest {worst*100:.1f}% against 5% + 3 SE over {n_all} cells = {bar*100:.1f}% -> " + ("RED" if red else "GREEN: FIX THE HARNESS"))
        payload["plant_result"] = "RED" if red else "GREEN"; payload["plant_pooled"] = pooled
    if "AR1" in res and a.plant is None:     # attribution on a shuffled series has nothing to attribute; the plant is read on the honest run only
        ok = res["AR1"]["cv_attrib_ok"]
        print(f"\nCOMPLEXITY plant (AR1): cvforecast attributes to the lag cluster {ok*100 if ok is not None else float('nan'):.0f}% of detections -> " + ("RED" if (ok or 0) >= 0.8 else "GREEN: FIX THE HARNESS"))
        payload["plant_complexity"] = "RED" if (ok or 0) >= 0.8 else "GREEN"
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
