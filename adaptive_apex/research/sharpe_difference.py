"""Ledoit-Wolf test for the difference of two Sharpe ratios — studentized,
time-series bootstrap, one-sided. R-CL-28's and T-R19's shared engine.

**THE GAP, NAMED BEFORE THE BUILD (R3).** R-CL-28 admits a
multi-instrument strategy only if it BEATS its 1/N references under a
proper test, and T-R19 demotes a running multi the same way — and the
estate has no test for a Sharpe DIFFERENCE. Hansen-SPA answers "is the
best of many better than a benchmark"; this answers "is THIS ONE better
than THAT ONE", paired, dependence and fat tails respected. What the
system does in its absence: 1/N wins by default in the literature
(DeMiguel-Garlappi-Uppal 2009, grade A — 14 models, none reliably beats
1/N out of sample), and an untested multi admission would be exactly the
overclaim that result warns against.

RESEARCH, GRADED
=================
* Ledoit & Wolf 2008, "Robust performance hypothesis testing with the
  Sharpe ratio", J. Empirical Finance — grade A. Prescription: compare
  Sharpe ratios via a STUDENTIZED time-series bootstrap on the paired
  series; the naive Jobson-Korkie test over-rejects under fat tails and
  serial dependence.
* Politis & Romano 1994 stationary bootstrap — grade A; the resampler is
  `hansen_spa._stationary_bootstrap_indices`, REUSED (no fourth copy),
  drawing JOINT time indices so cross-correlation between the two
  strategies survives every resample.
* Politis & White 2004 (+ Patton-Politis-White 2009 correction),
  automatic block length — grade A. Implemented compactly below on the
  DIFFERENCE series' influence terms (the quantity whose dependence
  matters); flat-top lag window, correlogram-based lag cutoff.
* Counter-source read: Memmel 2003's correction of Jobson-Korkie (the
  analytic route) — rejected for this estate because its normality
  assumption is exactly what crypto returns break; the bootstrap route
  costs compute and buys honesty.

STUDENTIZATION, STATED PLAINLY: each resample's difference is divided by
ITS OWN delta-method standard error (gradient of Sharpe in the joint
moments — the LW variance form), and the observed difference by the
original's; the p-value compares studentized quantities. The delta se is
the iid form; SERIAL dependence is carried by the block resampling, which
is the LW construction.

DETERMINISM: seeded resampler, threaded; no clock.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

import numpy as np

from adaptive_apex.research.hansen_spa import _stationary_bootstrap_indices

DEFAULT_ALPHA = 0.05      #: the judge's alpha (R-CL-28, verbatim)
DEFAULT_RESAMPLES = 999


class SharpeDiffMisuse(Exception):
    pass


@dataclass(frozen=True)
class SharpeDiffResult:
    diff: float
    se: float
    t_stat: float
    p_value: float
    block_length: float
    n_periods: int
    n_resamples: int
    better: bool
    basis: str


def _sharpe(x: np.ndarray) -> float:
    sd = x.std(ddof=1)
    if sd == 0:
        return 0.0
    return float(x.mean() / sd)


def _diff_and_se(a: np.ndarray, b: np.ndarray):
    """Delta-method se of Sh(a) - Sh(b) from the joint influence series."""
    n = len(a)
    ma, mb = a.mean(), b.mean()
    va = a.var(ddof=1)
    vb = b.var(ddof=1)
    if va <= 0 or vb <= 0:
        return _sharpe(a) - _sharpe(b), float("inf")
    sa, sb = math.sqrt(va), math.sqrt(vb)
    # gradients: dSh/dmu = 1/sigma ; dSh/dvar = -mu/(2 sigma^3)
    u = ((a - ma) / sa - (ma / (2 * sa ** 3)) * ((a - ma) ** 2 - va)
         - (b - mb) / sb + (mb / (2 * sb ** 3)) * ((b - mb) ** 2 - vb))
    se = float(u.std(ddof=1) / math.sqrt(n))
    return (ma / sa) - (mb / sb), se


def politis_white_block_length(series: Sequence[float]) -> float:
    """Compact Politis-White (2004; PPW 2009) automatic block length for
    the stationary bootstrap, on the supplied series. Flat-top lag
    window; correlogram cutoff at the first run of insignificant lags;
    result clipped to [1, n/3]."""
    x = np.asarray(list(series), dtype=float)
    n = len(x)
    if n < 30:
        raise SharpeDiffMisuse(f"{n} periods is below any honest block "
                               "estimate (30 floor, a priori)")
    x = x - x.mean()
    K = max(5, int(math.sqrt(math.log10(n))))
    m_max = int(math.ceil(math.sqrt(n))) + K
    acov = np.array([np.dot(x[:n - k], x[k:]) / n for k in range(m_max + 1)])
    acorr = acov / acov[0] if acov[0] > 0 else np.zeros_like(acov)
    band = 2.0 * math.sqrt(math.log10(n) / n)
    m_hat = 1
    for m in range(1, len(acorr) - K):
        if all(abs(acorr[m + j]) < band for j in range(K)):
            m_hat = m
            break
    else:
        m_hat = m_max - K
    M = min(2 * m_hat, m_max)

    def lam(t: float) -> float:  # flat-top trapezoid
        at = abs(t)
        return 1.0 if at <= 0.5 else max(0.0, 2.0 * (1.0 - at))

    ks = np.arange(-M, M + 1)
    w = np.array([lam(k / M) if M > 0 else 1.0 for k in ks])
    g = np.array([acov[abs(k)] for k in ks])
    G = float(np.sum(w * np.abs(ks) * g))
    D = (4.0 / 3.0) * float(np.sum(w * g)) ** 2
    if D <= 0:
        return 1.0
    b = ((2.0 * G * G) / D) ** (1.0 / 3.0) * n ** (1.0 / 3.0)
    return float(min(max(1.0, b), n / 3.0))


def ledoit_wolf_test(candidate: Sequence[float],
                     reference: Sequence[float], *,
                     alpha: float = DEFAULT_ALPHA,
                     n_resamples: int = DEFAULT_RESAMPLES,
                     seed: int) -> SharpeDiffResult:
    """One-sided: H1 = the candidate's Sharpe exceeds the reference's.
    `better=True` only when p <= alpha. Series must be paired per-period
    returns on the SAME periods, same costs (R-CL-28's wording)."""
    a = np.asarray(list(candidate), dtype=float)
    b = np.asarray(list(reference), dtype=float)
    if len(a) != len(b):
        raise SharpeDiffMisuse("paired test needs equal-length series")
    n = len(a)
    if n < 30:
        raise SharpeDiffMisuse(f"{n} paired periods < 30 floor")
    d_hat, se_hat = _diff_and_se(a, b)
    if not math.isfinite(se_hat) or se_hat <= 0:
        raise SharpeDiffMisuse("degenerate variance — no test is honest here")
    t_hat = d_hat / se_hat

    # Block length from the influence of the DIFFERENCE, the quantity
    # whose serial dependence the resampler must respect.
    block = politis_white_block_length(a - b)
    import random as _random
    rng = _random.Random(seed)  # the reused resampler's own RNG contract
    exceed = 0
    for _ in range(n_resamples):
        idx = _stationary_bootstrap_indices(n, block, rng)
        d_star, se_star = _diff_and_se(a[idx], b[idx])
        if not math.isfinite(se_star) or se_star <= 0:
            continue
        if (d_star - d_hat) / se_star >= t_hat:
            exceed += 1
    p = (exceed + 1) / (n_resamples + 1)
    return SharpeDiffResult(
        diff=d_hat, se=se_hat, t_stat=t_hat, p_value=p,
        block_length=block, n_periods=n, n_resamples=n_resamples,
        better=(p <= alpha),
        basis=(f"Ledoit-Wolf studentized stationary bootstrap, one-sided "
               f"alpha={alpha}, B={n_resamples}, Politis-White block "
               f"{block:.1f} on the difference influence; resampler reused "
               "from hansen_spa (no fourth copy); delta-method "
               "studentization, block resampling carries the dependence"))
