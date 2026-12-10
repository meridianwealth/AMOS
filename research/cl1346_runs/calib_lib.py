"""CL-1346 measurement leg: shared vectorised statistics (no RNG of its own;
every caller passes a numpy Generator seeded with a declared seed).

door_p_vec reproduces adaptive_apex/research/batch_control.door_p =
1 - PSR(SR, 0) (deflated_sharpe.probabilistic_sharpe): SR = mean / sd(ddof 1),
skew and NON-excess kurtosis as population moments (ddof 0), as the judge's
`moments` gives them; denom <= 0 -> door_p None, returned here as NaN.
p = 1 - Phi(SR sqrt(n-1) / sqrt(1 - skew SR + (kurt-1)/4 SR^2)), computed with
ndtr(-z) so tail p is exact to double precision.
"""
import numpy as np
from scipy.special import ndtr
from scipy.stats import t as tdist


def stats_rows(X):
    """X (draws, n). Returns sr (ddof1), skew, kurt (pop), n."""
    n = X.shape[1]
    m = X.mean(axis=1)
    D = X - m[:, None]
    v0 = (D * D).mean(axis=1)
    sd1 = np.sqrt(v0 * n / (n - 1))
    with np.errstate(divide="ignore", invalid="ignore"):
        sr = np.where(sd1 > 0, m / sd1, 0.0)
        s0 = np.sqrt(v0)
        Z = D / np.where(s0 > 0, s0, 1.0)[:, None]
        Z2 = Z * Z
        sk = np.where(s0 > 0, (Z2 * Z).mean(axis=1), 0.0)
        ku = np.where(s0 > 0, (Z2 * Z2).mean(axis=1), 3.0)
    return sr, sk, ku, n


def door_p_vec(sr, sk, ku, n):
    denom = 1.0 - sk * sr + (ku - 1.0) / 4.0 * sr * sr
    with np.errstate(divide="ignore", invalid="ignore"):
        z = sr * np.sqrt(n - 1) / np.sqrt(denom)
    p = ndtr(-z)
    p = np.where(denom > 0, p, np.nan)
    return np.clip(p, 0.0, 1.0)


def batch_means_p(X, k):
    """Ibragimov-Mueller (2010): k contiguous equal blocks (the last k*m bars,
    m = n // k), one-sided t-test of the k block means, k-1 df."""
    n = X.shape[1]
    m = n // k
    B = X[:, n - k * m:].reshape(X.shape[0], k, m).mean(axis=2)
    mb = B.mean(axis=1)
    sb = B.std(axis=1, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(sb > 0, mb / (sb / np.sqrt(k)), 0.0)
    return tdist.sf(t, k - 1)


def cbb_index(rng, draws, n, L):
    """Circular block bootstrap indices, (draws, n). L=1 is IID."""
    if L <= 1:
        return rng.integers(0, n, size=(draws, n))
    nb = -(-n // L)
    starts = rng.integers(0, n, size=(draws, nb))
    idx = (starts[:, :, None] + np.arange(L)[None, None, :]) % n
    return idx.reshape(draws, nb * L)[:, :n]


def chunk_rows(n, target=1_500_000):
    return max(1, int(target // max(n, 1)))
