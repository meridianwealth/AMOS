"""
Universe viability measures (Milestone 8).

Ported from the Meridian reference `stage0/universe_measurement.py` — only
the volatility-ratio part, per this milestone's own scope. The rest of that
module (effective breadth, years-to-evidence) belongs to the research-side
correlation-breadth question Milestone 0 already answered (open-items #4),
not to a per-decision runtime measure.

`vol_ratio` is portfolio volatility divided by the sum of individual
volatilities — the concentration measure `domain-C-revisions.md` calls "the
one to carry into the live system regardless of the test suite": one number,
computable every tick from data already held, answering "am I actually
diversified" directly. Floor is 1/sqrt(n) (fully independent positions); 1.0
means one position wearing n names.

At Apex's current n=1 (BTC-USD only) this is trivially 1.0, sitting exactly
on the 1/sqrt(1) floor — correct today, and correct without amendment the
moment a second instrument is added.
"""

from __future__ import annotations

import numpy as np


def vol_ratio(returns: np.ndarray, weights: np.ndarray | None = None) -> float:
    """Portfolio vol / sum of individual vols. Floor is 1/sqrt(n).

    `returns`: T x n array, one column per instrument's return series.
    `weights`: length-n, defaults to equal weight across the n columns.
    """
    returns = np.asarray(returns, dtype=float)
    if returns.ndim != 2:
        raise ValueError(f"returns must be a T x n array, got shape {returns.shape}")
    n = returns.shape[1]
    if n == 0:
        raise ValueError("returns has no instrument columns")

    w = np.ones(n) / n if weights is None else np.asarray(weights, dtype=float)
    if w.shape != (n,):
        raise ValueError(f"weights must have shape ({n},), got {w.shape}")

    individual_vol_sum = (w * returns.std(axis=0)).sum()
    if individual_vol_sum == 0.0:
        raise ValueError(
            "sum of individual volatilities is zero — every instrument's "
            "return series is constant, vol_ratio is undefined"
        )
    return float((returns @ w).std() / individual_vol_sum)
