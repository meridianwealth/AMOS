r"""Planted-control comparison of EDGE SCREENS for the three shapes addendum 464 left
unmeasured — SEASONALITY, EVENT and RATIO/THRESHOLD (a predictive regression) — with the
stress and break tests the literature names for each.

    python scripts/mc_edge_screen_shapes.py [--reps 200] [--artifact artifacts/mc_edge_screen_shapes.json]
    python scripts/mc_edge_screen_shapes.py --plant shuffle      (must go RED: every arm's power collapses)
    python scripts/mc_edge_screen_shapes.py --plant posthoc      (must go RED: events chosen after seeing returns pass as edge)

WHY (Hussain, 2026-10-01): "is it well researched?" — half; the seasonality, event and
ratio rows of the per-shape table were proposals. "run it. make sure you stress test and
break test your research."

THE THREE SHAPES, THEIR LITERATURE (A = peer-reviewed/primary; B = working paper)
================================================================================
SEASONALITY — a calendar-conditional mean. Estate rule: `r_seasonality` (long the first d
  trading days of each month, d=3 by default). Heston & Sadka 2008 (A) and Keloharju,
  Linnainmaa & Nyberg 2016, J. Finance (A): seasonalities are real and are TESTED by
  cross-sectional regression on same-calendar-period lagged returns. Sullivan, Timmermann
  & White 2001, J. Econometrics (A): the DANGER — against the universe of calendar rules
  that could have been tried, "the significance of calendar trading rules is much
  weaker" (their bootstrap reality check over 100 years). The stress test here is that
  snooping: the screen applied to the BEST of 22 calendar rules on a null series.
EVENT — an abnormal return around a dated trigger. Estate rule: `event` (long from
  `offset` bars before to `hold` bars after; index additions). MacKinlay 1997, JEL (A) and
  Brown & Warner 1985 (A) — whose method, inserting a KNOWN abnormal return into real
  data and asking which test finds it, is exactly this harness's method. Boehmer,
  Musumeci & Poulsen 1991 (A): event-INDUCED variance breaks the classic test; their
  standardised cross-sectional t fixes it. Corrado 1989 (A): a rank test, robust to
  outliers. Kolari & Pynnönen 2010, RFS (A): CLUSTERED event dates (overlapping windows)
  make the standard tests over-reject even at low cross-correlation. Greenwood & Sammon
  2022 (B): the index effect has decayed to ~0 — the event family's own edge may be gone.
RATIO / THRESHOLD — a conditioning variable predicting next-period return. Estate: no
  rule reaches spawn (CL-23); modelled as the threshold rule "long when x > its median".
  Stambaugh 1999 (A): with a PERSISTENT predictor whose innovations correlate with
  returns, OLS is biased and the t-test over-rejects. Campbell & Yogo 2006, JFE (A):
  a pretest and the Bonferroni Q test. Amihud & Hurvich 2004, JFQA (A): reduced-bias
  augmented regression. Kostakis, Magdalinos & Stamatogiannis 2015, RFS (A): IVX,
  valid across unknown persistence. Welch & Goyal 2008 (A): in-sample predictors fail
  out of sample — a screen is on dev only and the judge owns the holdout, stated.

WORLDS (a priori, stated), each on block-bootstrapped real demeaned daily returns
=================================================================================
  SEASONALITY   NULL; TOM (first 3 trading days of the month carry an uplift sized so a
                long-on-those-days rule earns ~Sharpe 0.7 over dev); DOW (one weekday,
                same sizing — a calendar the family does NOT state, so only the universe
                search can see it); OUTLIER-TOM (the SAME total uplift delivered by three
                single days a year — a "seasonal" edge that is three outliers; the
                break test); SNOOP (a null series on which the screen is handed the
                best of 22 calendar rules: 5 weekdays, 12 months, 4 weeks-of-month,
                TOM — STW's universe, small)
  EVENT         NULL (40 random event dates, no abnormal return); CAR (40 events, +2%
                over bars [0,+5], no variance change); CAR+VAR (the same with the window
                variance ×3 — BMP's stress); CLUSTERED (the 40 events in 8 clusters of 5
                within 4 bars — Kolari-Pynnönen's stress, on a NULL and on a CAR world);
                FEW (10 events); ONE-BIG (39 null events and one at +30% — the break test)
  RATIO         x_t AR(1) with rho ∈ {0.5, 0.9, 0.99}; innovation correlation delta ∈
                {0, −0.9} (Stambaugh's dividend-yield case); r_{t+1} = beta x_t + e with
                daily R² = 0.2% (≈ Sharpe 0.7); NULL at each (rho, delta) — the
                rho 0.99 / delta −0.9 null is the over-rejection stress. Innovations are
                an iid resample of a real series (fat tails, no dependence) so a null is a
                null; DEP-NULL / DEP-EDGE keep the block bootstrap's lag-1 autocorrelation,
                under which a predictor built from past returns is predictive by
                construction — the stress a ratio predictor on real data faces

ARMS per shape
==============
  SEASONALITY: estate_mean (on-vs-off mean under the d=3 rule); hac_t (Newey-West t ≥ 2
    on the calendar dummy); pt_dir (Pesaran-Timmermann on the rule's position); perm_year
    (permute the calendar labels WITHIN each year, 199 draws, p < .05 — my proposal);
    rank (Wilcoxon rank-sum of in-window vs out-of-window returns — outlier-robust);
    rc_universe (White's reality check over the 22 calendar rules: the max statistic
    against its bootstrap distribution — STW's method; on non-SNOOP worlds it is the
    screen applied with the universe penalty)
  EVENT: estate_mean (on-vs-off under the event rule, offset 5 / hold 10); classic_t
    (mean CAR over its estimation-window sd — Brown-Warner); bmp_t (each CAR standardised
    by its own pre-event sd, then a t across events); corrado_rank; boot_dates (199 draws
    of pseudo-event date SETS: the real event calendar circularly SHIFTED by a random
    offset, so overlap structure is preserved — my proposal for the clustered case);
    boot_iid_dates (pseudo-events drawn independently — the naive bootstrap)
  RATIO: estate_mean (threshold rule); ols_t2 (t ≥ 2); ols_t3 (HLZ hurdle); nw_t2;
    ah_aug (Amihud-Hurvich augmented regression t, with their rho bias correction);
    ivx (KMS 2015, c=1, alpha=0.95, Wald ≥ 3.84); stambaugh_boot (fit the AR(1), impose
    beta = 0, resample the joint residual PAIRS, 199 draws, p < .05 — the simplest
    robust fix); cy_pretest (Campbell-Yogo's pretest shape: refuse the OLS t when the
    estimated delta is large AND rho is near one — reported as a refusal rate)

SCORE: false pass on every null and stress-null world, power on every edge world, and
the break tests read separately (OUTLIER-TOM and ONE-BIG: an arm that passes them is
reading outliers, not an edge). Judge calls per true edge at prior 0.10, as in 464.

PLANTS (must go RED)
====================
  --plant shuffle   calendar labels / event dates / the predictor are shuffled before
                    the statistics read them: no arm may read MORE on the shuffled edge
                    worlds than on its own nulls (3 binomial SE). The first criterion,
                    "every arm's power < 15%", read GREEN because the estate's mean
                    comparison keeps ~45% on shuffled edges AND ~55-70% on nulls: a
                    coin, not a leak; corrected the same day, both criteria kept here
  --plant posthoc   EVENT only: the 40 "events" are the 40 largest-return days of a
                    NULL series — events chosen after seeing returns. Every arm must
                    pass them as edge (the statistic cannot defend against this; only
                    registration-before-look can — `edge_screen.open_screen`), which is
                    what RED means here: the harness sees the leak

DETERMINISM: one seed; nothing reads the clock.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from scipy.signal import lfilter   # AR(1) recursions, vectorised

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import scripts.plant_strategies as ps  # noqa: E402

ANN = 252.0
N = 3300                      # dev-window bars (454's 75% of 4,400)
PI_EDGE = 0.10
DRAWS = 199
DATES = [dt.date.fromisoformat(d) for d in ps._bdays(N, ps.END)]
TARGET_SR = 0.7


# ---------------------------------------------------------------- shared
def _z_p(z):
    return 0.5 * math.erfc(z / math.sqrt(2))


def nw_t(y, x):
    n = len(y); X = np.column_stack([np.ones(n), x]); XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y; e = y - X @ b; L = int(math.floor(4 * (n / 100) ** (2 / 9)))
    u = X * e[:, None]; S = u.T @ u
    for l in range(1, L + 1):
        G = u[l:].T @ u[:-l]; S += (1 - l / (L + 1)) * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    return float(b[1] / math.sqrt(max(V[1, 1], 1e-30)))


def ols_t(y, x):
    n = len(y); X = np.column_stack([np.ones(n), x]); XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y; e = y - X @ b; s2 = float(e @ e) / (n - 2)
    return float(b[1] / math.sqrt(max(s2 * XtX_inv[1, 1], 1e-30))), float(b[1])


def pt_p(r, pos):
    y = (r > 0).astype(float); x = (pos > 0).astype(float); n = len(y)
    P = float((y == x).mean()); py, px_ = y.mean(), x.mean()
    Ps = py * px_ + (1 - py) * (1 - px_); vP = Ps * (1 - Ps) / n
    vPs = ((2 * py - 1) ** 2 * px_ * (1 - px_) / n + (2 * px_ - 1) ** 2 * py * (1 - py) / n + 4 * py * px_ * (1 - py) * (1 - px_) / n ** 2)
    d = vP - vPs
    return 1.0 if d <= 0 else _z_p((P - Ps) / math.sqrt(d))


def ranksum_p(a, b):
    """Wilcoxon rank-sum (Mann-Whitney), normal approximation, one-sided a > b."""
    allv = np.concatenate([a, b]); ranks = allv.argsort().argsort() + 1.0
    n1, n2 = len(a), len(b); R1 = ranks[:n1].sum(); U = R1 - n1 * (n1 + 1) / 2
    mu = n1 * n2 / 2; sd = math.sqrt(n1 * n2 * (n1 + n2 + 1) / 12)
    return _z_p((U - mu) / sd) if sd > 0 else 1.0


def base_returns(rng, bases):
    base = bases[rng.integers(0, len(bases))]
    return ps._boot(rng, base, N), float(base.std())


# ---------------------------------------------------------------- SEASONALITY
def calendar_rules():
    """22 calendar dummies: 5 weekdays, 12 months, 4 weeks-of-month, turn-of-month (first 3 days)."""
    dom_rank = np.zeros(N, dtype=int); last = None; k = 0
    for i, d in enumerate(DATES):
        if (d.year, d.month) != last:
            last = (d.year, d.month); k = 0
        k += 1; dom_rank[i] = k
    rules = {}
    for w in range(5):
        rules[f"dow{w}"] = np.array([d.weekday() == w for d in DATES], dtype=float)
    for m in range(1, 13):
        rules[f"month{m}"] = np.array([d.month == m for d in DATES], dtype=float)
    for w in range(4):
        rules[f"wom{w}"] = np.array([(r - 1) // 5 == w for r in dom_rank], dtype=float)
    rules["tom"] = (dom_rank <= 3).astype(float)
    return rules


RULES = calendar_rules()
YEARS = np.array([d.year for d in DATES])


def season_world(rng, bases, cls):
    r, sigma = base_returns(rng, bases)
    tom = RULES["tom"]; dow = RULES["dow2"]
    def uplift(mask):
        # a rule long ONLY on the masked days (fraction f) earns SR = sqrt(f) * u * sqrt(252) / sigma,
        # so the per-day uplift for TARGET_SR is u = TARGET_SR * sigma / (sqrt(f) * sqrt(252))
        f = mask.mean(); return TARGET_SR * sigma / (math.sqrt(f) * math.sqrt(ANN))
    if cls == "TOM":
        r = r + uplift(tom) * tom
    elif cls == "DOW":
        r = r + uplift(dow) * dow
    elif cls == "OUTLIER-TOM":
        total = uplift(tom) * tom.sum()
        days = []
        for y in np.unique(YEARS):
            idx = np.where((YEARS == y) & (tom > 0))[0]
            if len(idx):
                days.append(rng.choice(idx))
        r = r.copy(); r[days] += total / len(days)                # the same total, delivered by one day a year
    return r


def season_stats(r, rng, cls, plant=None):
    labels = {k: v.copy() for k, v in RULES.items()}
    if plant == "shuffle":
        perm = rng.permutation(N); labels = {k: v[perm] for k, v in labels.items()}
    tom = labels["tom"]
    if cls == "SNOOP":
        # the screen is handed the BEST of the 22 rules on this (null) series
        best = max(labels, key=lambda k: (r[labels[k] > 0].mean() - r[labels[k] <= 0].mean()) if 0 < labels[k].sum() < N else -1e9)
        tom = labels[best]
    on, off = r[tom > 0], r[tom <= 0]
    diff = on.mean() - off.mean()
    out = {"estate_mean": diff > 0,
           "hac_t": nw_t(r, tom) >= 2.0,
           "pt_dir": pt_p(r, tom) < 0.05,
           "rank": ranksum_p(on, off) < 0.05}
    # within-year label permutation
    k = 0
    for _ in range(DRAWS):
        lab = tom.copy()
        for y in np.unique(YEARS):
            idx = np.where(YEARS == y)[0]; lab[idx] = lab[rng.permutation(idx)]
        k += (r[lab > 0].mean() - r[lab <= 0].mean()) >= diff
    out["perm_year"] = (k + 1) / (DRAWS + 1) < 0.05
    # reality check over the 22-rule universe: max on-off difference vs its bootstrap max
    def stat_all(rr):
        return max((rr[v > 0].mean() - rr[v <= 0].mean()) for v in labels.values())
    obs = stat_all(r); k = 0
    for _ in range(DRAWS):
        # stationary-bootstrap-style circular blocks of 20 on the returns, labels fixed (White 2000's resampling of the data)
        starts = rng.integers(0, N, size=math.ceil(N / 20)); idx = (starts[:, None] + np.arange(20)[None, :]).ravel()[:N] % N
        rb = r[idx] - r.mean()
        k += stat_all(rb) >= obs
    out["rc_universe"] = (k + 1) / (DRAWS + 1) < 0.05
    return {a: bool(v) for a, v in out.items()}


# ---------------------------------------------------------------- EVENT
def event_world(rng, bases, cls):
    r, sigma = base_returns(rng, bases)
    n_ev = 10 if cls == "FEW" else 40
    if cls.startswith("CLUSTERED"):
        centres = rng.choice(np.arange(300, N - 300), 8, replace=False)
        dates = np.sort(np.concatenate([c + rng.integers(0, 4, 5) for c in centres]))
    else:
        dates = np.sort(rng.choice(np.arange(300, N - 20), n_ev, replace=False))
    car = 0.02
    if cls in ("CAR", "CAR+VAR", "CLUSTERED-CAR", "FEW"):
        for d in dates:
            r[d:d + 6] += car / 6
            if cls == "CAR+VAR":
                r[d:d + 6] += (math.sqrt(3) - 1) * sigma * rng.standard_normal(6)
    elif cls == "ONE-BIG":
        r[dates[0]:dates[0] + 6] += 0.30 / 6
    return r, dates


def event_stats(r, dates, rng, plant=None):
    if plant == "shuffle":
        dates = np.sort(rng.choice(np.arange(300, N - 20), len(dates), replace=False))
    if plant == "posthoc":
        dates = np.sort(np.argsort(r)[-40:]); dates = dates[(dates >= 300) & (dates < N - 20)]
    sigma_all = r.std()
    def car_of(d):
        return r[d:d + 6].sum()
    def est_sd(d):
        w = r[max(0, d - 120):d - 5]; return w.std(ddof=1) if len(w) > 10 else sigma_all
    cars = np.array([car_of(d) for d in dates]); sds = np.array([est_sd(d) for d in dates]) * math.sqrt(6)
    n = len(cars)
    # estate: on-vs-off under the event rule, long from 5 before for 10 bars
    pos = np.zeros(N)
    for d in dates:
        pos[max(0, d - 5):d + 5] = 1
    estate = r[pos > 0].mean() > r[pos <= 0].mean()
    classic = cars.mean() / (sds.mean() / math.sqrt(n))
    sc = cars / sds; bmp = sc.mean() / (sc.std(ddof=1) / math.sqrt(n)) if n > 1 else 0.0
    # Corrado rank: rank each event's window-mean against its own 120-bar estimation window
    ranks = []
    for d in dates:
        w = np.concatenate([r[max(0, d - 120):d], r[d:d + 6]])
        ranks.append(((w.argsort().argsort() + 1)[-6:]).mean() - (len(w) + 1) / 2)
    ranks = np.array(ranks); corr = ranks.mean() / (ranks.std(ddof=1) / math.sqrt(n)) if n > 1 else 0.0
    obs = cars.mean()
    # bootstrap of pseudo-event date SETS: the real calendar circularly shifted (overlap preserved)
    k_shift = 0; k_iid = 0; lo, hi = 300, N - 20
    for _ in range(DRAWS):
        shift = int(rng.integers(50, N - 50)); pd = (dates - lo + shift) % (hi - lo) + lo
        k_shift += np.mean([car_of(d) for d in pd]) >= obs
        pi = rng.choice(np.arange(lo, hi), n, replace=False)
        k_iid += np.mean([car_of(d) for d in pi]) >= obs
    return {"estate_mean": bool(estate), "classic_t": bool(classic >= 1.645), "bmp_t": bool(bmp >= 1.645),
            "corrado_rank": bool(corr >= 1.645),
            "boot_dates": bool((k_shift + 1) / (DRAWS + 1) < 0.05), "boot_iid_dates": bool((k_iid + 1) / (DRAWS + 1) < 0.05)}


# ---------------------------------------------------------------- RATIO (predictive regression)
def ratio_world(rng, bases, rho, delta, edge, dep=False):
    """dep=False: an iid resample of a real series (fat tails, NO serial dependence) so the
    null is a null and Stambaugh's effect is isolated. dep=True: the block bootstrap, which
    keeps the real series' own lag-1 autocorrelation — and a predictor built from past
    returns (delta = -0.9) then IS predictive, so that 'null' is not one. Kept as a stress
    world because it is exactly what a ratio predictor on real data faces."""
    base = bases[rng.integers(0, len(bases))]; sigma = float(base.std())
    r0 = ps._boot(rng, base, N) if dep else rng.choice(base, N, replace=True)
    e_r = r0 / sigma                                             # unit-scale real innovations
    e_x = delta * e_r + math.sqrt(1 - delta ** 2) * rng.standard_normal(N)
    x = lfilter([1.0], [1.0, -rho], np.concatenate([[0.0], e_x[1:]]))   # x_t = rho x_{t-1} + e_x,t, x_0 = 0
    beta = 0.0
    if edge:
        R2 = 0.002; var_x = 1.0 / (1 - rho ** 2)
        beta = math.sqrt(R2 / (1 - R2) / var_x)                   # on unit-variance returns
    r = sigma * (beta * np.concatenate([[0.0], x[:-1]]) + e_r)
    return r, x


def ivx_wald(y, x_lag, c=1.0, alpha=0.95):
    n = len(y); dx = np.diff(np.concatenate([[0.0], x_lag])); rho_z = 1 - c / n ** alpha
    z = lfilter([1.0], [1.0, -rho_z], np.concatenate([[0.0], dx[1:]]))
    yd = y - y.mean(); xd = x_lag - x_lag.mean()
    b = float((z @ yd) / (z @ xd)) if abs(z @ xd) > 1e-12 else 0.0
    e = yd - b * xd; s2 = float(e @ e) / (n - 2)
    var_b = s2 * float(z @ z) / (z @ xd) ** 2
    return b * b / max(var_b, 1e-30)


def ratio_stats(r, x, rng, plant=None):
    if plant == "shuffle":
        x = x[rng.permutation(N)]
    y = r[1:]; xl = x[:-1]; n = len(y)
    t_ols, b_ols = ols_t(y, xl)
    # estate: threshold rule long when x > median, mean comparison
    pos = (xl > np.median(xl)).astype(float)
    out = {"estate_mean": r[1:][pos > 0].mean() > r[1:][pos <= 0].mean(),
           "ols_t2": t_ols >= 2.0, "ols_t3": t_ols >= 3.0, "nw_t2": nw_t(y, xl) >= 2.0}
    # Amihud-Hurvich: rho-hat corrected, augmented regression on v-hat
    xt, xm = x[1:], x[:-1]
    rho_hat = float(((xt - xt.mean()) @ (xm - xm.mean())) / ((xm - xm.mean()) @ (xm - xm.mean())))
    rho_c = rho_hat + (1 + 3 * rho_hat) / n + 3 * (1 + 3 * rho_hat) / n ** 2
    v = xt - rho_c * xm
    X = np.column_stack([np.ones(n), xl, v]); XtX_inv = np.linalg.inv(X.T @ X); bb = XtX_inv @ X.T @ y
    e = y - X @ bb; s2 = float(e @ e) / (n - 3)
    out["ah_aug"] = float(bb[1] / math.sqrt(max(s2 * XtX_inv[1, 1], 1e-30))) >= 2.0
    out["ivx"] = ivx_wald(y, xl) >= 3.84
    # Stambaugh bootstrap under beta = 0: resample joint residual pairs, rebuild x and r
    e_x = xt - rho_hat * xm; e_r = y - y.mean(); k = 0
    for _ in range(DRAWS):
        idx = rng.integers(0, n, n); ex, er = e_x[idx], e_r[idx]
        xb = np.concatenate([[0.0], lfilter([1.0], [1.0, -rho_hat], ex)])
        tb, _ = ols_t(er, xb[:-1]); k += tb >= t_ols
    out["stambaugh_boot"] = (k + 1) / (DRAWS + 1) < 0.05
    # Campbell-Yogo pretest shape: refuse OLS when |delta_hat| > 0.5 and rho_hat > 0.95
    e_ols = y - np.column_stack([np.ones(n), xl]) @ (np.linalg.lstsq(np.column_stack([np.ones(n), xl]), y, rcond=None)[0])
    delta_hat = float(np.corrcoef(e_x, e_ols)[0, 1])
    out["cy_pretest_refuses"] = abs(delta_hat) > 0.5 and rho_hat > 0.95
    return {a: bool(v) for a, v in out.items()}


# ---------------------------------------------------------------- run
SEASON_CLASSES = ("NULL", "TOM", "DOW", "OUTLIER-TOM", "SNOOP")
EVENT_CLASSES = ("NULL", "CAR", "CAR+VAR", "CLUSTERED-NULL", "CLUSTERED-CAR", "FEW", "ONE-BIG")
RATIO_CLASSES = tuple(f"{'EDGE' if e else 'NULL'} rho{rho} d{delta}" for rho in (0.5, 0.9, 0.99) for delta in (0.0, -0.9) for e in (False, True)) + (
    "DEP-NULL rho0.99 d-0.9", "DEP-EDGE rho0.99 d-0.9")


def _cell(shape, cls, k, seed, bases, plant):
    if shape == "SEASONALITY":
        rng = np.random.default_rng([seed, 1, SEASON_CLASSES.index(cls), k])
        return season_stats(season_world(rng, bases, cls), rng, cls, plant)
    if shape == "EVENT":
        rng = np.random.default_rng([seed, 2, EVENT_CLASSES.index(cls), k])
        r, dates = event_world(rng, bases, cls)
        return event_stats(r, dates, rng, plant)
    i = RATIO_CLASSES.index(cls)
    edge = "EDGE" in cls; dep = cls.startswith("DEP"); rho = float(cls.split("rho")[1].split()[0]); delta = float(cls.split("d")[-1])
    rng = np.random.default_rng([seed, 3, i, k])
    r, x = ratio_world(rng, bases, rho, delta, edge, dep)
    return ratio_stats(r, x, rng, plant)


def run(reps, seed, plant, store, shapes):
    """Resumable at the (shape, class, rep) level; one store row per cell."""
    bases = ps._bases()
    flags = {}
    if store and store.exists():
        for l in store.read_text(encoding="utf-8").splitlines():
            if l.strip():
                row = json.loads(l); flags[(row["shape"], row["cls"], row["rep"])] = row["flags"]
    plan = [("SEASONALITY", c) for c in SEASON_CLASSES] + [("EVENT", c) for c in EVENT_CLASSES] + \
           ([("RATIO", c) for c in RATIO_CLASSES] if plant != "posthoc" else [])
    plan = [(sh, c) for sh, c in plan if sh in shapes]
    for shape, cls in plan:
        fresh = 0
        for k in range(reps):
            if (shape, cls, k) in flags:
                continue
            f = _cell(shape, cls, k, seed, bases, plant); flags[(shape, cls, k)] = f; fresh += 1
            if store:
                with store.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps({"shape": shape, "cls": cls, "rep": k, "flags": f}) + chr(10))
        if fresh:
            print(f"{shape} {cls:22s} {fresh} new cells", flush=True)
    res = {"SEASONALITY": {}, "EVENT": {}, "RATIO": {}}
    counts = {}
    for (shape, cls, k), f in flags.items():
        d = counts.setdefault((shape, cls), {"n": 0, "c": {}}); d["n"] += 1
        for a, v in f.items():
            d["c"][a] = d["c"].get(a, 0) + v
    for (shape, cls), d in counts.items():
        if d["n"] >= reps:
            res[shape][cls] = {a: v / d["n"] for a, v in d["c"].items()}
    for shape in res:
        for cls, row in res[shape].items():
            print(shape, f"{cls:22s}", " ".join(f"{a} {v*100:3.0f}%" for a, v in row.items()))
    return res


def score(res):
    out = {}
    s = res.get("SEASONALITY") or {}
    for a in (s.get("NULL") or {}):
        # the family STATES the turn-of-month rule, so TOM is the power world; DOW is an edge on a
        # calendar the family does not state — only the universe search (rc_universe) can see it
        fp = max(s["NULL"][a], s["SNOOP"][a]); tp = s["TOM"][a]
        out[f"SEASONALITY:{a}"] = {"false_pass_null": s["NULL"][a], "false_pass_snoop": s["SNOOP"][a], "power": tp,
                                   "power_dow_unstated_calendar": s["DOW"][a],
                                   "break_outlier_tom_passes": s["OUTLIER-TOM"][a], "value": tp - fp}
    e = res.get("EVENT") or {}
    for a in (e.get("NULL") or {}):
        fp = (e["NULL"][a] + e["CLUSTERED-NULL"][a]) / 2; tp = (e["CAR"][a] + e["CAR+VAR"][a] + e["CLUSTERED-CAR"][a] + e["FEW"][a]) / 4
        out[f"EVENT:{a}"] = {"false_pass_null": e["NULL"][a], "false_pass_clustered": e["CLUSTERED-NULL"][a], "power": tp,
                             "break_one_big_passes": e["ONE-BIG"][a], "value": tp - fp}
    r = res.get("RATIO") or {}
    if r:
        for a in next(iter(r.values())):
            nulls = [r[c][a] for c in r if c.startswith("NULL")]; edges = [r[c][a] for c in r if c.startswith("EDGE")]
            worst = max(r[c][a] for c in r if c.startswith("NULL"))
            out[f"RATIO:{a}"] = {"false_pass_mean": sum(nulls) / len(nulls), "false_pass_worst_null": worst,
                                 "power": sum(edges) / len(edges), "value": sum(edges) / len(edges) - worst,
                                 "stress_dep_null_passes": r.get("DEP-NULL rho0.99 d-0.9", {}).get(a),
                                 "stress_dep_edge_passes": r.get("DEP-EDGE rho0.99 d-0.9", {}).get(a)}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--seed", type=int, default=20261001)
    ap.add_argument("--plant", choices=["shuffle", "posthoc"], default=None)
    ap.add_argument("--artifact", default=None)
    ap.add_argument("--store", default=None, help="resumable per-cell store (jsonl)")
    ap.add_argument("--shapes", default="SEASONALITY,EVENT,RATIO")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    shapes = [x.strip() for x in a.shapes.split(",") if x.strip()]
    res = run(a.reps, a.seed, a.plant, Path(a.store) if a.store else None, shapes)
    complete = all(res[sh] for sh in shapes) and all(len(res[sh]) == len({"SEASONALITY": SEASON_CLASSES, "EVENT": EVENT_CLASSES, "RATIO": RATIO_CLASSES}[sh]) for sh in shapes if sh in res)
    if not complete:
        print("not all classes complete yet"); return 0
    for sh in ("SEASONALITY", "EVENT", "RATIO"):
        if sh not in shapes:
            res.pop(sh, None)
    sc = score(res)
    print("\nSCORES (value = power minus the worst false pass; break columns are what an arm passes that is NOT an edge)")
    for k, v in sc.items():
        print(f"  {k:28s} " + "  ".join(f"{kk} {vv*100:4.0f}%" if isinstance(vv, float) else f"{kk} {vv}" for kk, vv in v.items()))
    payload = {"seed": a.seed, "reps": a.reps, "plant": a.plant, "results": res, "scores": sc}
    if a.plant == "shuffle":
        # CORRECTED 2026-10-01: the first criterion was "every arm's power < 15%", and the three
        # estate mean-comparison arms read 43-46% on shuffled edges because they read 53-70% on
        # nulls too: a coin, not a leak. The criterion is now "no arm reads MORE on shuffled edge
        # worlds than on its own nulls", within 3 binomial SE at the reps run.
        reps_c = a.reps
        se = math.sqrt(2 * 0.25 / reps_c)
        excess = {k: v["power"] - max(v.get("false_pass_null", 0), v.get("false_pass_mean", 0)) for k, v in sc.items()
                  if not k.endswith("cy_pretest_refuses") and v.get("power") is not None}
        worst_k = max(excess, key=excess.get); best = excess[worst_k]
        red = best < 3 * se
        print(chr(10) + f"PLANT shuffle: largest (power - own false pass) over every arm and shape {best:+.2f} ({worst_k}) vs 3 SE {3 * se:.2f} at {reps_c} reps -> "
              + ("RED (nothing reads edge from shuffled labels)" if red else "GREEN: an arm reads edge from shuffled labels; FIX THE HARNESS"))
        payload["plant_result"] = "RED" if red else "GREEN"
    elif a.plant == "posthoc":
        worst = min(res["EVENT"]["NULL"][x] for x in ("classic_t", "bmp_t", "corrado_rank", "boot_dates", "boot_iid_dates")) if res.get("EVENT") else 0.0
        red = worst > 0.8
        print(f"\nPLANT posthoc: events chosen after seeing a NULL series pass every event test at >= {worst*100:.0f}% -> {'RED (the harness sees the leak; only registration-before-look defends)' if red else 'GREEN: some test resisted a post-hoc event list, which cannot be; FIX THE HARNESS'}")
        payload["plant_result"] = "RED" if red else "GREEN"
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
