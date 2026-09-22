"""Corwin-Schultz (2012) high-low spread estimator — the ONE implementation
the cost registry's derived spreads come from (registered 2026-09-22 for
the US-equity tiered schedules; the fx crosses' figures of 2026-09-11 were
computed the same way in a session script that was not kept, which is
why this module exists: a derived figure must be re-derivable by running
the code that derived it).

METHOD (Corwin & Schultz 2012, J. Finance 67(2), grade A): for each pair
of consecutive trading days,
    beta  = ln(H1/L1)^2 + ln(H2/L2)^2
    gamma = ln(max(H1,H2) / min(L1,L2))^2
    alpha = (sqrt(2 beta) - sqrt(beta)) / (3 - 2 sqrt 2) - sqrt(gamma / (3 - 2 sqrt 2))
    S     = 2 (e^alpha - 1) / (1 + e^alpha)
Negative two-day estimates are floored at zero (the paper's own
recommendation, and the fx entry's stated convention); the estimate over
a window is the mean of the two-day estimates. The result is a FULL
spread as a fraction of price; the registry charges it per side,
deliberately conservative (ISUS convention).

LIMITS, STATED: the estimator assumes the daily high and low are trades
that straddle the spread and no overnight drift; on thin OTC names with
few trades a day it is noisy and biased upward, which is the conservative
direction for a cost. It is an estimate of the effective spread, never a
quoted or filled one.

DETERMINISM: pure functions of the supplied series; dates threaded.
"""

from __future__ import annotations

import csv
import math
from typing import Iterable, List, Optional, Sequence, Tuple

_K = 3.0 - 2.0 * math.sqrt(2.0)


class SpreadEstimateMisuse(Exception):
    pass


def two_day_spread(h1: float, l1: float, h2: float, l2: float) -> float:
    """One two-day Corwin-Schultz estimate, floored at zero."""
    if min(h1, l1, h2, l2) <= 0 or h1 < l1 or h2 < l2:
        raise SpreadEstimateMisuse("highs and lows must be positive with H >= L")
    beta = math.log(h1 / l1) ** 2 + math.log(h2 / l2) ** 2
    gamma = math.log(max(h1, h2) / min(l1, l2)) ** 2
    alpha = (math.sqrt(2 * beta) - math.sqrt(beta)) / _K - math.sqrt(gamma / _K)
    s = 2 * (math.exp(alpha) - 1) / (1 + math.exp(alpha))
    return max(0.0, s)


def cs_spread_bps(highs: Sequence[float], lows: Sequence[float]) -> Tuple[float, int]:
    """Mean two-day estimate over the series, in basis points of price,
    with the number of two-day pairs used. Refuses fewer than 2 bars."""
    if len(highs) != len(lows) or len(highs) < 2:
        raise SpreadEstimateMisuse("need matched highs and lows, at least two bars")
    ests = [two_day_spread(highs[i], lows[i], highs[i + 1], lows[i + 1])
            for i in range(len(highs) - 1)]
    return 1e4 * sum(ests) / len(ests), len(ests)


def cs_spread_from_ohlcv_csv(path: str, *, start: str, end: str) -> dict:
    """Read the estate's `<sym>_ohlcv.csv` (date,open,high,low,close,...)
    between two ISO dates inclusive and estimate. Returns the figure, the
    window actually used and the bar count — the provenance a registry
    entry cites."""
    highs: List[float] = []
    lows: List[float] = []
    first = last = None
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            d = r["date"][:10]
            if d < start or d > end:
                continue
            try:
                h, l = float(r["high"]), float(r["low"])
            except (KeyError, ValueError):
                continue
            if h <= 0 or l <= 0 or h < l:
                continue
            highs.append(h)
            lows.append(l)
            first = first or d
            last = d
    if len(highs) < 2:
        raise SpreadEstimateMisuse(f"{path}: fewer than two usable bars in {start}..{end}")
    bps, n = cs_spread_bps(highs, lows)
    return {"spread_bps": round(bps, 2), "pairs": n, "first": first, "last": last,
            "method": "Corwin-Schultz 2012, two-day estimates floored at zero, mean"}


# ---------------------------------------------------------------- Abdi-Ranaldo

def ar_spread_bps(highs: Sequence[float], lows: Sequence[float],
                  closes: Sequence[float]) -> Tuple[float, int]:
    """Abdi & Ranaldo (2017, RFS 30(12), grade A): the close-high-low
    estimator. With eta_t = (ln H_t + ln L_t) / 2 the log mid-range and
    c_t = ln C_t,   S^2 = 4 E[(c_t - eta_t)(c_t - eta_{t+1})], S = sqrt(max(0, .)).

    WHY IT IS HERE (2026-09-22, the US-equity registration's own
    break-test): Corwin-Schultz read AMD's spread as 75 bps and CHRW's as
    60 because a volatile stock's daily RANGE is volatility, not spread —
    the paper's own caveat, and the direction that makes a cost wrong by
    construction and the containment dial too wide (the unsafe direction
    for the gate). Abdi-Ranaldo uses the close's position against the
    mid-range and is robust to that; it is the point estimate for
    exchange-listed names, with Corwin-Schultz recorded beside it as the
    upper bound. On thin names with few trades a day both are noisy."""
    n = len(closes)
    if not (len(highs) == len(lows) == n) or n < 3:
        raise SpreadEstimateMisuse("need matched H, L, C, at least three bars")
    eta = [0.5 * (math.log(h) + math.log(l)) for h, l in zip(highs, lows)]
    c = [math.log(x) for x in closes]
    prods = [(c[t] - eta[t]) * (c[t] - eta[t + 1]) for t in range(n - 1)]
    s2 = 4.0 * sum(prods) / len(prods)
    return 1e4 * math.sqrt(max(0.0, s2)), len(prods)


def ar_spread_from_ohlcv_csv(path: str, *, start: str, end: str) -> dict:
    highs: List[float] = []
    lows: List[float] = []
    closes: List[float] = []
    first = last = None
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            d = r["date"][:10]
            if d < start or d > end:
                continue
            try:
                h, l, cl = float(r["high"]), float(r["low"]), float(r["close"])
            except (KeyError, ValueError):
                continue
            if h <= 0 or l <= 0 or cl <= 0 or h < l:
                continue
            highs.append(h); lows.append(l); closes.append(cl)
            first = first or d
            last = d
    if len(closes) < 3:
        raise SpreadEstimateMisuse(f"{path}: fewer than three usable bars in {start}..{end}")
    bps, n = ar_spread_bps(highs, lows, closes)
    return {"spread_bps": round(bps, 2), "pairs": n, "first": first, "last": last,
            "method": "Abdi-Ranaldo 2017 close-high-low, S = sqrt(max(0, 4 E[(c-eta)(c-eta+1)]))"}


# ---------------------------------------------------------------------- Roll

def roll_spread_bps(closes: Sequence[float]) -> Tuple[float, int]:
    """Roll (1984, J. Finance 39(4), grade A): S = 2 sqrt(-cov(dp_t, dp_t+1))
    on log price changes; a positive autocovariance (no bounce visible)
    reads ZERO, never a negative spread. Meant for a bar frequency at
    which bid-ask bounce dominates the price change — intraday closes,
    not daily (the 2026-09-22 planted worlds: at daily frequency on a
    3%-vol name the range estimators read volatility as spread and the
    close estimators read nothing; at 15-minute frequency the bounce is
    the signal)."""
    n = len(closes)
    if n < 4:
        raise SpreadEstimateMisuse("need at least four closes")
    lp = [math.log(x) for x in closes if x > 0]
    if len(lp) != n:
        raise SpreadEstimateMisuse("closes must be positive")
    d = [lp[i + 1] - lp[i] for i in range(n - 1)]
    m = sum(d) / len(d)
    cov = sum((d[i] - m) * (d[i + 1] - m) for i in range(len(d) - 1)) / (len(d) - 1)
    return (1e4 * 2.0 * math.sqrt(-cov) if cov < 0 else 0.0), len(d) - 1


def roll_spread_from_close_csv(path: str, *, start: str, end: str) -> dict:
    """The estate's intraday cache is `date,value` closes (market_data's
    `_eodhd_intraday`). Window by ISO date prefix, inclusive."""
    closes: List[float] = []
    first = last = None
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            d = r["date"][:10]
            if d < start or d > end:
                continue
            try:
                v = float(r["value"])
            except (KeyError, ValueError):
                continue
            if v <= 0:
                continue
            closes.append(v)
            first = first or r["date"]
            last = r["date"]
    if len(closes) < 4:
        raise SpreadEstimateMisuse(f"{path}: fewer than four usable closes in {start}..{end}")
    bps, n = roll_spread_bps(closes)
    return {"spread_bps": round(bps, 2), "pairs": n, "first": first, "last": last,
            "method": "Roll 1984 on intraday closes, 2 sqrt(-autocov), zero when no bounce"}
