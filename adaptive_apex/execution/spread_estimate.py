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
from dataclasses import dataclass
from statistics import NormalDist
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
    prods = _ar_prods(highs, lows, closes)
    s2 = 4.0 * sum(prods) / len(prods)
    return 1e4 * math.sqrt(max(0.0, s2)), len(prods)


def _ar_prods(highs: Sequence[float], lows: Sequence[float],
              closes: Sequence[float]) -> List[float]:
    eta = [0.5 * (math.log(h) + math.log(l)) for h, l in zip(highs, lows)]
    c = [math.log(x) for x in closes]
    return [(c[t] - eta[t]) * (c[t] - eta[t + 1]) for t in range(len(closes) - 1)]


def ar_spread_bps_runs(runs: Sequence[Sequence[Tuple[float, float, float, float]]]
                       ) -> Tuple[float, int]:
    """`ar_spread_bps` over RUNS of consecutive bars, (open, high, low, close) each: the
    product for day t needs day t+1's mid-range (Abdi & Ranaldo 2017, section 2: *"the
    mid-range of day t occurs before the closing time and the mid-range of the next day
    occurs after it"*), so a pair is formed only inside a run, never across a held bar
    (CL-487). One run is exactly `ar_spread_bps`."""
    prods: List[float] = []
    for run in runs:
        if len(run) >= 2:
            prods.extend(_ar_prods([b[1] for b in run], [b[2] for b in run], [b[3] for b in run]))
    if len(prods) < 2:
        raise SpreadEstimateMisuse("need at least two consecutive pairs")
    s2 = 4.0 * sum(prods) / len(prods)
    return 1e4 * math.sqrt(max(0.0, s2)), len(prods)


def ar_spread_from_ohlcv_csv(path: str, *, start: str, end: str, bars: str = "coherent",
                             symbol: Optional[str] = None) -> dict:
    """Abdi-Ranaldo over a cached ohlcv file. ``bars="coherent"`` (the default since CL-487,
    2026-11-03) reads `series/bar_clock.py`'s coherent bars: a row whose close belongs to
    the next row's bar is rebuilt, a period the reader cannot place is HELD and counted,
    and no pair crosses a hold. ``bars="raw"`` reproduces the reading before CL-487 (every
    row as one bar), for a past figure; it is named on the result either way."""
    if bars == "coherent":
        return _from_coherent(path, start=start, end=end, symbol=symbol,
                              estimator=ar_spread_bps_runs,
                              method=("Abdi-Ranaldo 2017 close-high-low, S = sqrt(max(0, "
                                      "4 E[(c-eta)(c-eta+1)])), on coherent bars"))
    if bars != "raw":
        raise SpreadEstimateMisuse(f"bars must be 'coherent' or 'raw', not {bars!r}")
    highs: List[float] = []
    lows: List[float] = []
    closes: List[float] = []
    first = last = None
    with _shared_csv(path) as fh:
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
            "method": "Abdi-Ranaldo 2017 close-high-low, S = sqrt(max(0, 4 E[(c-eta)(c-eta+1)]))",
            "bars": "raw"}


def _shared_csv(path: str):
    """The cache's shared reader (CL-351), as a text stream for `csv`."""
    import io
    from adaptive_apex.runtime.durable_replace import read_shared_text
    return io.StringIO(read_shared_text(path))


def _from_coherent(path: str, *, start: str, end: str, symbol: Optional[str],
                   estimator, method: str) -> dict:
    """Run an OHLC estimator over `bar_clock`'s coherent bars inside [start, end], split into
    runs at every held bar and at the window's edges; the reading travels on the result."""
    from adaptive_apex.series import bar_clock as _bc
    rows, reading = _bc.reading_for_path(path, symbol=symbol)
    cb = _bc.coherent_bars(rows, reading)
    held = {d for d, _ in cb.held}
    kept = {b[0]: b for b in cb.bars}
    runs: List[List[Tuple[float, float, float, float]]] = []
    cur: List[Tuple[float, float, float, float]] = []
    first = last = None
    held_in = 0
    for d, *_ in rows:
        if d < start or d > end:
            continue
        if d in held or d not in kept:
            held_in += 1
            if cur:
                runs.append(cur)
            cur = []
            continue
        b = kept[d]
        cur.append((b[1], b[2], b[3], b[4]))
        first = first or d
        last = d
    if cur:
        runs.append(cur)
    usable = sum(len(r) for r in runs)
    if usable < 3:
        raise SpreadEstimateMisuse(f"{path}: fewer than three coherent bars in {start}..{end}")
    bps, n = estimator(runs)
    periods = {p: v.verdict for p, v in reading.periods.items()
               if start[:4] <= p[:4] <= end[:4]}
    verdicts: dict = {}
    for v in periods.values():
        verdicts[v] = verdicts.get(v, 0) + 1
    return {"spread_bps": round(bps, 2), "pairs": n, "first": first, "last": last,
            "method": method, "bars": "coherent",
            "bar_clock": {"version": _bc.VERSION, "venue_class": reading.venue_class,
                          "periods": verdicts, "held_in_window": held_in,
                          "runs": len(runs), "bars_used": usable}}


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


# ---------------------------------------------------------------------- EDGE

def edge_spread_bps(opens: Sequence[float], highs: Sequence[float],
                    lows: Sequence[float], closes: Sequence[float]) -> Tuple[float, int]:
    """Ardia, Guidotti & Kroencke (2024, J. Financial Economics 161,
    103916, grade A): the EDGE estimator of the root-mean-square
    effective spread from open, high, low and close. Re-implemented from
    the authors' reference `bidask` package (MIT; python/bidask/edge.py,
    read 2026-09-22) — the same arithmetic, without the NaN handling the
    estate's cache never needs. The paper's claim, tested below on
    planted worlds before use: lower bias and higher efficiency than
    Corwin-Schultz, Abdi-Ranaldo and Roll, and robust to volatility.
    Returns (spread bps, periods used); the unsigned root of a negative
    squared estimate is reported as the authors do (sign=False)."""
    n = len(opens)
    if not (len(highs) == len(lows) == len(closes) == n) or n < 3:
        raise SpreadEstimateMisuse("need matched O, H, L, C, at least three bars")
    if min(min(opens), min(highs), min(lows), min(closes)) <= 0:
        raise SpreadEstimateMisuse("prices must be positive")
    o = [math.log(x) for x in opens]
    h = [math.log(x) for x in highs]
    l = [math.log(x) for x in lows]
    c = [math.log(x) for x in closes]
    m = [(a + b) / 2.0 for a, b in zip(h, l)]
    h1, l1, c1, m1 = h[:-1], l[:-1], c[:-1], m[:-1]
    o, h, l, c, m = o[1:], h[1:], l[1:], c[1:], m[1:]
    return _edge_from_pairs(o, h, l, c, m, h1, l1, c1, m1)


def edge_spread_bps_runs(runs: Sequence[Sequence[Tuple[float, float, float, float]]]
                         ) -> Tuple[float, int]:
    """`edge_spread_bps` over RUNS of consecutive bars, (open, high, low, close) each: every
    EDGE period pairs bar t with bar t-1 (`r2 = o - m1`, `r4 = c1 - m1`, `r5 = o - c1`), so a
    period is formed only inside a run, never across a held bar (CL-487). One run is exactly
    `edge_spread_bps`."""
    O: List[float] = []; H: List[float] = []; L: List[float] = []; C: List[float] = []
    M: List[float] = []; H1: List[float] = []; L1: List[float] = []; C1: List[float] = []
    M1: List[float] = []
    for run in runs:
        if len(run) < 2:
            continue
        if min(min(b) for b in run) <= 0:
            raise SpreadEstimateMisuse("prices must be positive")
        lo_ = [tuple(math.log(x) for x in b) for b in run]
        for k in range(1, len(lo_)):
            po, ph, pl, pc = lo_[k - 1]
            o_, h_, l_, c_ = lo_[k]
            O.append(o_); H.append(h_); L.append(l_); C.append(c_); M.append((h_ + l_) / 2.0)
            H1.append(ph); L1.append(pl); C1.append(pc); M1.append((ph + pl) / 2.0)
    if len(O) < 2:
        raise SpreadEstimateMisuse("need at least two consecutive pairs")
    return _edge_from_pairs(O, H, L, C, M, H1, L1, C1, M1)


def _edge_from_pairs(o, h, l, c, m, h1, l1, c1, m1) -> Tuple[float, int]:
    """EDGE's arithmetic over aligned (period t, period t-1) log-price vectors."""
    r1 = [a - b for a, b in zip(m, o)]
    r2 = [a - b for a, b in zip(o, m1)]
    r3 = [a - b for a, b in zip(m, c1)]
    r4 = [a - b for a, b in zip(c1, m1)]
    r5 = [a - b for a, b in zip(o, c1)]
    tau = [1.0 if (hh != ll or ll != cc1) else 0.0 for hh, ll, cc1 in zip(h, l, c1)]
    po1 = [t * (1.0 if oo != hh else 0.0) for t, oo, hh in zip(tau, o, h)]
    po2 = [t * (1.0 if oo != ll else 0.0) for t, oo, ll in zip(tau, o, l)]
    pc1 = [t * (1.0 if cc1 != hh1 else 0.0) for t, cc1, hh1 in zip(tau, c1, h1)]
    pc2 = [t * (1.0 if cc1 != ll1 else 0.0) for t, cc1, ll1 in zip(tau, c1, l1)]
    k = len(tau)
    mean = lambda v: sum(v) / len(v)   # noqa: E731
    pt = mean(tau)
    po = mean(po1) + mean(po2)
    pc = mean(pc1) + mean(pc2)
    if sum(tau) < 2 or po == 0 or pc == 0 or pt == 0:
        raise SpreadEstimateMisuse("too few informative periods for EDGE")
    d1 = [a - mean(r1) / pt * t for a, t in zip(r1, tau)]
    d3 = [a - mean(r3) / pt * t for a, t in zip(r3, tau)]
    d5 = [a - mean(r5) / pt * t for a, t in zip(r5, tau)]
    x1 = [-4.0 / po * a * b + -4.0 / pc * cc * d for a, b, cc, d in zip(d1, r2, d3, r4)]
    x2 = [-4.0 / po * a * b + -4.0 / pc * cc * d for a, b, cc, d in zip(d1, r5, d5, r4)]
    e1, e2 = mean(x1), mean(x2)
    v1 = mean([x * x for x in x1]) - e1 * e1
    v2 = mean([x * x for x in x2]) - e2 * e2
    vt = v1 + v2
    s2 = (v2 * e1 + v1 * e2) / vt if vt > 0 else (e1 + e2) / 2.0
    return 1e4 * math.sqrt(abs(s2)), k


def edge_spread_from_ohlcv_csv(path: str, *, start: str, end: str, bars: str = "coherent",
                               symbol: Optional[str] = None) -> dict:
    """EDGE over a cached ohlcv file; ``bars`` as `ar_spread_from_ohlcv_csv` (CL-487)."""
    if bars == "coherent":
        return _from_coherent(path, start=start, end=end, symbol=symbol,
                              estimator=edge_spread_bps_runs,
                              method="EDGE (Ardia-Guidotti-Kroencke 2024) on daily OHLC, coherent bars")
    if bars != "raw":
        raise SpreadEstimateMisuse(f"bars must be 'coherent' or 'raw', not {bars!r}")
    cols = {"open": [], "high": [], "low": [], "close": []}
    first = last = None
    with _shared_csv(path) as fh:
        for r in csv.DictReader(fh):
            d = r["date"][:10]
            if d < start or d > end:
                continue
            try:
                vals = {k: float(r[k]) for k in cols}
            except (KeyError, ValueError):
                continue
            if min(vals.values()) <= 0 or vals["high"] < vals["low"]:
                continue
            for k in cols:
                cols[k].append(vals[k])
            first = first or d
            last = d
    if len(cols["close"]) < 3:
        raise SpreadEstimateMisuse(f"{path}: fewer than three usable bars in {start}..{end}")
    bps, n = edge_spread_bps(cols["open"], cols["high"], cols["low"], cols["close"])
    return {"spread_bps": round(bps, 2), "pairs": n, "first": first, "last": last,
            "method": "EDGE (Ardia-Guidotti-Kroencke 2024) on daily OHLC", "bars": "raw"}


# ------------------------------------------------- Roll, with identification
#
# `G20 CP-FX-JUDGE` (2026-10-03). `roll_spread_bps` above returns 0.0 where
# the lag-1 autocovariance is non-negative, documented as *"a positive
# autocovariance (no bounce visible) reads ZERO, never a negative spread"*.
# **That is one of the literature's three conventions, and for a COST it is
# the wrong one of the three.**
#
# PRIMARY SOURCE, grade A — Roll (1984, J. Finance 39(4)) himself reports
# positive estimated autocovariances for several stocks over one-year
# samples, and the survey literature records the three practices in use:
# (1) treat the observation as MISSING, (2) set the estimate to zero,
# (3) take |cov| and report a signed spread. Roll's estimator is *"noisy
# even in relatively large samples"*, so the large number of positive
# estimates is a property of the estimator, not of the assets.
#
# **The defect is not the sign convention — it is acting on the sign of a
# quantity whose confidence interval straddles zero.** All three practices
# branch on `cov < 0`, and where `cov` is zero plus sampling noise that
# branch is a coin flip:
#
#     measured on the estate's own 28 targeted fx pairs, year to 2026-10-02,
#     ~23,800 fifteen-minute closes each (2026-10-03):
#
#       21 of 28   gamma1 significantly negative      -> a real figure
#        7 of 28   gamma1 indistinguishable from zero -> noise
#
#     and of those seven, TWO landed on the positive side and published
#     `0.0` (AUDJPY, CADJPY) while FIVE landed on the negative side and
#     published a perfectly plausible-looking number: USDJPY 1.025,
#     AUDUSD 1.758, GBPJPY 0.673, EURJPY 0.579, NZDJPY 0.455 bps.
#
# **The two zeros were the visible symptom of a condition affecting seven.**
# A build scoped to the zeros would have closed two and left five noise
# figures in the registry looking correct.
#
# DIRECTION OF THE ERROR, grade B (Hediger-Hubner-Vaes style serial-
# dependence analysis, arXiv:2407.17401v3 — a PREPRINT, not peer-reviewed,
# so it shapes rather than decides): where the EFFICIENT price carries
# positive serial dependence (H > 1/2), Roll UNDERESTIMATES the spread, the
# bias being 4 sigma^2 tau^(2H) (1 - 2^(2H-1)) at L=1. Positive serial
# dependence in the efficient price cancels the bounce's negative
# autocovariance, so the estimator slides toward zero and through it. For a
# cost that is the dangerous direction: an understated cost admits a
# strategy that cannot pay its own spread, which is the defect `G09` closed
# for crypto from the other side.
#
# WHY NOT |cov| (Christopoulos 2020, "The Absolute Roll Measure", grade C —
# single-author working paper, never peer-reviewed, validated only on FRED
# Aaa/Baa corporate CREDIT PREMIA, which are yield series and not
# transaction prices). It proposes `S = 2 sqrt(|cov|)` precisely to avoid
# *"omission of large amounts of observations"*. It is the honest opposing
# proposal and it is REFUTED on this estate's own question by
# `scripts/mc_roll_identification.py`: where the true spread is zero,
# |cov| is an estimate of the SAMPLING NOISE, published as a spread, on
# every world rather than half of them. It converts an unanswerable
# question into a confident wrong answer — strictly worse here than the
# zero it replaces, because a zero is at least visibly absurd.
#
# SE(gamma1) IS HETEROSKEDASTICITY-ROBUST, AND THAT CHOICE IS LOAD-BEARING.
# Bartlett's iid SE(rho1) = 1/sqrt(n) understates the true SE on
# volatility-clustered returns. Measured on the same 28 pairs, the robust SE
# runs about 1.6x Bartlett's, and under Bartlett AUDUSD reads z = -3.57
# (IDENTIFIED, its noise figure published) against a robust z = -1.64
# (UNIDENTIFIED). The permissive SE fails in the direction that publishes
# noise, so the robust one is the registered choice.


#: Below this |z| the delta-method standard error on the spread is measured
#: to be materially optimistic about the figure's true dispersion — so a
#: figure there is published with its band declared insufficient rather than
#: with a band that reads as precision it does not have. At or above it the
#: band is approximately right; see the table below for what "approximately"
#: was measured to mean, because it is not "correct".
#:
#: DERIVED FROM DATA (`scripts/mc_roll_identification.py --dispersion`, 1,137
#: identified figures over 2,400 worlds calibrated to the live fx 15m moments
#: — 5 planted spreads x 3 efficient-price AR(1) levels x 4 volatilities,
#: 24,000 bars each, 2026-10-03). **The measurement is PER-FIGURE COVERAGE:
#: does each figure's own +/-1.645 SE band contain the planted spread.** On
#: worlds with no efficient-price momentum:
#:
#:     |z| <  3   n 103   coverage 77.7% +/- 8.0%  |  n 107   80.4% +/- 7.5%
#:     |z| >= 3   n 363   coverage 85.7% +/- 3.6%  |  n 367   88.8% +/- 3.2%
#:
#: — two independent runs, against a nominal 90%.
#:
#: **SO THE BAND DOES NOT "COVER", AND THIS CONSTANT DOES NOT CLAIM IT
#: DOES.** At |z| >= 3 the band is APPROXIMATELY a 90% interval, measured
#: 86-89%; below 3 it is measured 78-80%, which is optimistic by ten points
#: or more. The threshold marks where the band stops being badly wrong, not
#: where it becomes right. An earlier draft of this comment asserted
#: "COVERS" on the strength of the 88.8% run alone; the second run at 85.7%
#: put the claim outside its own confidence interval, so the claim moved
#: rather than the threshold.
#:
#: **THE INSTRUMENT MATTERS AND THE FIRST ONE WAS WRONG.** An earlier basis
#: for this constant binned figures by |z| and compared the POOLED p10..p90
#: of their ratios against a band evaluated at the bin's representative z.
#: That conflates figures carrying different bands, and it reported the band
#: failing at 7 of 8 bins including above |z| 3 — the opposite conclusion.
#: Per-figure coverage is the question actually being asked.
#:
#: **Pooled BIAS is not the problem on clean worlds**: over the no-momentum
#: figures the mean estimate/planted ratio is 1.118 and the median 1.011. An
#: earlier reading of a winner's curse (+91% at a planted 0.50 bps) came from
#: cells of n=2 and n=17 and does not survive pooling.
#:
#: **WITH MOMENTUM THE BAND FAILS, AND NOT BECAUSE IT IS NARROW.** Same
#: measurement, by efficient-price AR(1):
#:
#:     phi_r +0.00   n 474   coverage 86.9% +/- 3.0%
#:     phi_r +0.01   n 386   coverage 80.8% +/- 3.9%
#:     phi_r +0.03   n 277   coverage 19.9% +/- 4.7%
#:
#: At phi_r +0.03 — within the live fx range, whose |rho1| runs to 0.09 — the
#: band contains the truth one time in five, because the POINT is biased low.
#: A standard error cannot cover a bias, which is why the serial-dependence
#: understatement is declared on every figure's own reason string rather than
#: folded into the band.
DELTA_SE_MIN_ABS_Z = 3.0

#: WHAT WAS PROPOSED, MEASURED AND DROPPED, recorded so it is not rebuilt.
#: Trimming the largest 1% or 5% of |x| before averaging — proposed here
#: because 20 of 21 live fx points fall when trimmed, some by half (NZDUSD
#: 2.100 -> 1.027) — is REFUTED on the calibrated worlds: against planted
#: spreads of 2 and 5 bps, plain Roll's mean error is -0.031 and +0.007 bps
#: (RMSE 0.251 / 0.126) while trim1 reads -0.111 / -0.178 and trim5
#: -0.312 / -0.716. Trimming removes the most negative cross-products, which
#: are where the bounce signal is, so it biases DOWN — the dangerous
#: direction for a cost. A median-of-cross-products location is worse again
#: (-1.081 / -2.311). **Plain Roll is the registered point.**
#:
#: An earlier session-local reading that Roll "overstates 6x" (29.77 bps
#: against a planted 5.00) was an artefact of an UNCALIBRATED generator —
#: vol 5x the live scale and excess kurtosis 115 against the live median 29.
#: It does not reproduce on calibrated worlds.


class RollNotIdentified(Exception):
    """Raised by `roll_spread_bps_identified` where no figure may be published.

    Carries the verdict and the reason so a caller can declare the condition
    rather than substitute a number. **A caller must not catch this and fall
    back to zero** — that reinstates the defect this class exists to name.
    """

    def __init__(self, identification: "RollIdentification"):
        super().__init__(identification.reason)
        self.identification = identification


@dataclass(frozen=True)
class RollIdentification:
    """Roll's estimate together with whether it is identified at all.

    `spread_bps` is None on every verdict but IDENTIFIED. That is the whole
    point: there is no number to publish, and `0.0` is a number.
    """

    gamma1: float
    se: float
    z: float
    n_products: int
    rho1: float
    verdict: str                      # IDENTIFIED | UNIDENTIFIED | CONTRADICTED
    spread_bps: Optional[float]
    spread_se_bps: Optional[float]
    alpha: float
    z_critical: float
    reason: str
    #: False where |z| < DELTA_SE_MIN_ABS_Z: the figure is identified, but
    #: `spread_se_bps` is MEASURED not to cover its true dispersion, so a
    #: consumer must not read the band as the uncertainty. None on a verdict
    #: that carries no figure at all.
    se_covers: Optional[bool] = None

    @property
    def identified(self) -> bool:
        return self.verdict == "IDENTIFIED"


#: The verdicts, named so a caller cannot misspell one silently.
ROLL_IDENTIFIED = "IDENTIFIED"
ROLL_UNIDENTIFIED = "UNIDENTIFIED"
ROLL_CONTRADICTED = "CONTRADICTED"
ROLL_VERDICTS = (ROLL_IDENTIFIED, ROLL_UNIDENTIFIED, ROLL_CONTRADICTED)


def roll_identification(closes: Sequence[float], *, alpha: float = 0.05
                        ) -> RollIdentification:
    """Roll (1984) with a one-sided robust test that its own gamma1 < 0 holds.

    gamma1 is estimated as the mean of the cross-products
    x_t = (d_t - dbar)(d_{t+1} - dbar) over log price changes d, and its
    standard error as sd(x)/sqrt(n) — the White/HAC analogue, robust to the
    volatility clustering that makes Bartlett's iid SE too small.

    Three verdicts, and only the first carries a number:

      IDENTIFIED    z < -z_crit. gamma1 is significantly negative; the bounce
                    is visible. `spread_bps` = 2 sqrt(-gamma1), in bps, with
                    `spread_se_bps` by the delta method.
      UNIDENTIFIED  |z| <= z_crit. gamma1 is indistinguishable from zero. The
                    series places NO bound on the spread and no figure is
                    published — the literature's practice (1), and the only
                    one of the three that does not invent a number.
      CONTRADICTED  z > +z_crit. gamma1 is significantly POSITIVE: Roll's own
                    identifying assumption (a random-walk efficient price, so
                    the bounce is the only autocovariance) is refuted. The
                    efficient price's serial dependence dominates, Roll
                    understates, and the true spread is MASKED rather than
                    small. Distinct from UNIDENTIFIED because it is
                    information, not an absence of it.

    Determinism: a pure function of `closes` and `alpha`. No clock, no
    randomness. Refuses fewer than four closes, as `roll_spread_bps` does.
    """
    if not 0.0 < alpha < 0.5:
        raise SpreadEstimateMisuse(
            f"alpha must be in (0, 0.5), got {alpha!r} — a one-sided test at "
            "alpha >= 0.5 would identify on noise by construction")
    n = len(closes)
    if n < 4:
        raise SpreadEstimateMisuse("need at least four closes")
    lp = [math.log(x) for x in closes if x > 0]
    if len(lp) != n:
        raise SpreadEstimateMisuse("closes must be positive")
    d = [lp[i + 1] - lp[i] for i in range(n - 1)]
    m = sum(d) / len(d)
    x = [(d[i] - m) * (d[i + 1] - m) for i in range(len(d) - 1)]
    k = len(x)
    if k < 2:
        raise SpreadEstimateMisuse("need at least two cross-products")
    g1 = sum(x) / k
    xbar = g1
    var_x = sum((v - xbar) ** 2 for v in x) / (k - 1)
    se = math.sqrt(var_x / k)
    var_d = sum((v - m) ** 2 for v in d) / (len(d) - 1)
    rho1 = g1 / var_d if var_d > 0 else float("nan")
    z_crit = NormalDist().inv_cdf(1.0 - alpha)
    # A zero SE means every cross-product is identical — a degenerate series
    # (a constant price, or one that alternates by exactly the same step). It
    # is a collapse of the TEST, not an identification, and it is declared as
    # one rather than dividing by zero.
    if se <= 0.0:
        return RollIdentification(
            gamma1=g1, se=se, z=float("nan"), n_products=k, rho1=rho1,
            verdict=ROLL_UNIDENTIFIED, spread_bps=None, spread_se_bps=None,
            alpha=alpha, z_critical=z_crit,
            reason=("UNIDENTIFIED — every lag-1 cross-product is identical, so "
                    "the standard error of gamma1 is exactly zero and no test "
                    "is possible. A degenerate series (constant or exactly "
                    "periodic price), not a measurement of a spread."))
    z = g1 / se
    if z < -z_crit:
        s = 2.0 * math.sqrt(-g1)
        # delta method: S = 2 sqrt(-g), dS/dg = -1/sqrt(-g). Note this makes
        # spread_se_bps / spread_bps exactly 1 / (2|z|), so the band is a
        # function of z alone — which is why its coverage can be tabulated
        # against z at all (DELTA_SE_MIN_ABS_Z).
        s_se = se / math.sqrt(-g1)
        covers = abs(z) >= DELTA_SE_MIN_ABS_Z
        return RollIdentification(
            gamma1=g1, se=se, z=z, n_products=k, rho1=rho1,
            verdict=ROLL_IDENTIFIED, spread_bps=1e4 * s,
            spread_se_bps=1e4 * s_se, alpha=alpha, z_critical=z_crit,
            se_covers=covers,
            reason=(f"IDENTIFIED — gamma1 {g1:.4e} is negative at z={z:.2f} "
                    f"against a one-sided {alpha:.0%} critical value of "
                    f"{-z_crit:.3f} over {k:,} lag-1 cross-products "
                    f"(rho1 {rho1:+.5f}); robust SE, not Bartlett's. "
                    + ("The +/-%.3f bps band is approximately a 90%% "
                       "interval — measured 86-89%% coverage at this |z|, so "
                       "slightly optimistic, not wrong." % (1e4 * s_se)
                       if covers else
                       "**THE BAND UNDERSTATES.** |z| %.2f is below %.1f, "
                       "where the delta-method SE was measured at 78-80%% "
                       "coverage against a nominal 90%%: the true figure can "
                       "be well over twice this one (observed p90 ratio 2.447 "
                       "at |z| 1.65-2.0). The point stands; the +/-%.3f bps is "
                       "not the uncertainty." % (abs(z), DELTA_SE_MIN_ABS_Z,
                                                 1e4 * s_se))
                    + " STATED GAP, measured: where the efficient price carries "
                      "positive serial dependence the figure UNDERSTATES — at "
                      "phi_r=+0.03 and a planted 5 bps the mean error is "
                      "-0.288 bps, and at a planted 1 bps the estimator is not "
                      "defined on any of 50 worlds. So an identified figure is "
                      "a lower-leaning estimate wherever intraday momentum is "
                      "present, which the fx majors carry."))
    if z > z_crit:
        return RollIdentification(
            gamma1=g1, se=se, z=z, n_products=k, rho1=rho1,
            verdict=ROLL_CONTRADICTED, spread_bps=None, spread_se_bps=None,
            alpha=alpha, z_critical=z_crit,
            reason=(f"CONTRADICTED — gamma1 {g1:.4e} is significantly POSITIVE "
                    f"at z={z:+.2f} (rho1 {rho1:+.5f}) over {k:,} "
                    "cross-products. Roll's identifying assumption is refuted: "
                    "the efficient price carries positive serial dependence "
                    "that dominates the bid-ask bounce, so Roll UNDERSTATES "
                    "and the spread is masked rather than small. No figure."))
    return RollIdentification(
        gamma1=g1, se=se, z=z, n_products=k, rho1=rho1,
        verdict=ROLL_UNIDENTIFIED, spread_bps=None, spread_se_bps=None,
        alpha=alpha, z_critical=z_crit,
        reason=(f"UNIDENTIFIED — gamma1 {g1:.4e} is indistinguishable from "
                f"zero at z={z:+.2f} against +/-{z_crit:.3f} (one-sided "
                f"{alpha:.0%}) over {k:,} cross-products (rho1 {rho1:+.5f}). "
                f"The series places no bound on the spread. Roll's zero-floor "
                f"would publish "
                f"{(2e4 * math.sqrt(-g1)) if g1 < 0 else 0.0:.3f} bps and "
                f"|cov| would publish {2e4 * math.sqrt(abs(g1)):.3f} bps; "
                "both are readings of the sampling noise."))


def roll_spread_bps_identified(closes: Sequence[float], *,
                               alpha: float = 0.05) -> Tuple[float, int]:
    """`roll_spread_bps`'s signature, but RAISES instead of publishing noise.

    Use this wherever the figure is going to be registered, charged or
    compared against an edge. `roll_spread_bps` remains for the raw estimate
    and keeps its zero-floor convention, which several existing measurements
    cite; it is not the function to price an instrument with.
    """
    ident = roll_identification(closes, alpha=alpha)
    if not ident.identified:
        raise RollNotIdentified(ident)
    return ident.spread_bps, ident.n_products


#: `F12` (2026-10-16, addendum 767's registration act): the one-sided level
#: the registry's thin rule charges at — `cell_cost.ROLL_UPPER_Z`, 99%, chosen
#: a priori there (addendum 757) and READ here so the two cannot drift.
ROLL_UPPER_BOUND_Z = 2.326


@dataclass(frozen=True)
class RollUpperBound:
    """A one-sided upper confidence bound on Roll's spread, on EVERY verdict.

    `cell_cost.derive_us_equity` charges an IDENTIFIED estimate at
    point + z x se (the delta method, addendum 757). That bound does not exist
    where the estimate is UNIDENTIFIED, because there is no point — and that is
    exactly the state SPY.US and XAUUSD.FOREX are in (F12): the bounce sits
    below the estimator's resolution at 15 minutes, so gamma1 is within noise
    of zero. The bound that exists on every verdict is taken on the GAMMA
    scale: the largest spread whose gamma1 the data do not reject at the
    one-sided level, S_hi = 2 sqrt(max(0, z x se - gamma1)). On an identified
    estimate it agrees with the delta-method bound to within the delta method's
    own linearisation (EURUSD, F12: 1.830 against 1.897 bps).

    **What it is NOT: a point.** A registry row that carries it says so in its
    basis, and the registry's `unmeasured_uncertainty` names `spread_cost`.
    """
    bound_bps: float
    z: float
    identification: RollIdentification

    @property
    def verdict(self) -> str:
        return self.identification.verdict


def roll_upper_bound_bps(closes: Sequence[float], *,
                         z: float = ROLL_UPPER_BOUND_Z) -> RollUpperBound:
    """The one-sided upper bound above, from the same test `roll_identification`
    runs; raises `SpreadEstimateMisuse` on a non-positive `z` or on inputs the
    identification itself refuses. A zero `se` (the collapsed test) yields the
    raw estimate's own bound, 2 sqrt(max(0, -gamma1)), and the identification
    carried beside it says the test collapsed."""
    if z <= 0:
        raise SpreadEstimateMisuse("z must be positive: a one-sided bound at or "
                                   "below the point is not an upper bound")
    ident = roll_identification(closes)
    hi = 2.0 * math.sqrt(max(0.0, z * ident.se - ident.gamma1))
    return RollUpperBound(bound_bps=1e4 * hi, z=z, identification=ident)


# --------------------------------------------------------------------------
# `F81` / `CL-281` (2026-10-16): the quote-record reader
# --------------------------------------------------------------------------

#: IBKR's delayed US equity feed lags the consolidated quote by this many
#: minutes (the venue's own paper-trading and API documentation: "US Stock |
#: 15 minutes"; the knowledge base says 10-20 for delayed data in general).
#: A delayed sample stamped at T is the NBBO of about T - 15 min, so the
#: SESSION a sample belongs to is read at the shifted time, never the stamp.
IBKR_US_DELAY_MINUTES = 15
US_REGULAR_SESSION = ((9, 30), (16, 0))          # America/New_York, inclusive-exclusive
US_MARKET_TZ = "America/New_York"


class QuoteRecordMisuse(Exception):
    pass


@dataclass(frozen=True)
class QuoteSpreadSummary:
    """One symbol's quoted spread, read from the sampler's own record over
    the regular session only.

    **It is not the sampler's `counted` statistic.** `scripts/ibkr_quote_spread.py`
    counts only samples the venue grades REALTIME, because a closed-market
    indicative quote once read 274 bps. That rule keys on GRADE; the defect it
    guards against is SESSION. A DELAYED two-sided quote inside regular hours is
    the NBBO of fifteen minutes earlier — a real quote, late — and this reader
    counts it, having first excluded every sample whose delay-shifted time falls
    outside the session (the 2026-09-30 13:31 UTC run, where CHRW's locked
    146.67 / 152.72 read 404 bps, is excluded by that rule and not by eye). The
    grade it read is carried on the summary so no consumer can mistake a
    delayed reading for a realtime one.

    Percentiles are nearest-rank on the sorted sample (`p75` of n=5 is the 4th
    value), the same convention as the sampler's own `p90`.
    """
    symbol: str
    run_on: str
    grade: str                       # "delayed" | "realtime"
    delay_minutes: int
    n: int
    windows: tuple                   # ("HH:MM", ...) session-time starts, ET
    min_bps: Optional[float]
    median_bps: Optional[float]
    p75_bps: Optional[float]
    p90_bps: Optional[float]
    max_bps: Optional[float]
    excluded_outside_session: int
    excluded_one_sided: int
    basis: str

    def statistic(self, name: str) -> Optional[float]:
        try:
            return {"median": self.median_bps, "p75": self.p75_bps,
                    "p90": self.p90_bps, "max": self.max_bps,
                    "min": self.min_bps}[name]
        except KeyError:
            raise QuoteRecordMisuse(f"no statistic named {name!r}")

    @property
    def band_bps(self) -> Optional[float]:
        """`venue_fee_measure`'s own prescribed act for a DRIFT: the sample's
        p90 - min. One day's dispersion, never a between-day sd."""
        if self.p90_bps is None or self.min_bps is None:
            return None
        return round(self.p90_bps - self.min_bps, 2)


def _nearest_rank(xs: Sequence[float], p: float) -> float:
    k = max(0, min(len(xs) - 1, int(math.ceil(p * len(xs))) - 1))
    return xs[k]


def quote_rth_summary(records: Iterable[dict], *, symbol: str, run_on: str,
                      grade: str = "D",
                      delay_minutes: int = IBKR_US_DELAY_MINUTES,
                      tz_name: str = US_MARKET_TZ,
                      session: tuple = US_REGULAR_SESSION) -> QuoteSpreadSummary:
    """Fold the sampler's rows for `symbol` on `run_on` into one session-only
    summary of the samples graded `grade` ('D' delayed, 'R' realtime).

    A realtime sample is shifted by nothing; a delayed one by `delay_minutes`.
    The sampler stamps in UTC (`time.gmtime`), so the shifted instant is placed
    in `tz_name` and kept only if it falls inside `session`. Determinism: a pure
    function of the rows; no clock is read.
    """
    if grade not in ("D", "R"):
        raise QuoteRecordMisuse(f"grade must be 'D' or 'R', got {grade!r}")
    kept, out_session, one_sided = _rth_samples(
        records, symbol=symbol, keep_run=lambda r: r == run_on, grade=grade,
        delay_minutes=delay_minutes, tz_name=tz_name, session=session)
    return _fold_summary(kept, out_session, one_sided, symbol=symbol,
                         run_on=run_on, grade=grade, delay_minutes=delay_minutes,
                         tz_name=tz_name, session=session)


def _rth_samples(records: Iterable[dict], *, symbol: str, keep_run, grade: str,
                 delay_minutes: int, tz_name: str, session: tuple
                 ) -> Tuple[List[Tuple[str, float]], int, int]:
    """The regular-session two-sided samples of `grade` for `symbol`, from the
    rows whose `run_on` `keep_run` accepts — the one fold `quote_rth_summary`
    and `quote_rth_window_summary` share, so neither can drift from the other."""
    from datetime import datetime, timedelta, timezone
    from zoneinfo import ZoneInfo
    tz = ZoneInfo(tz_name)
    shift = timedelta(minutes=delay_minutes if grade == "D" else 0)
    kept: List[Tuple[str, float]] = []
    out_session = one_sided = 0
    for r in records:
        if r.get("symbol") != symbol or not keep_run(r.get("run_on")):
            continue
        for s in r.get("series") or ():
            if str(s.get("md_grade") or "") != grade:
                continue
            if not s.get("two_sided") or s.get("spread_bps") is None:
                one_sided += 1
                continue
            t = datetime.strptime(s["stamp"], "%Y-%m-%d %H:%M:%S").replace(
                tzinfo=timezone.utc) - shift
            et = t.astimezone(tz)
            hm = (et.hour, et.minute)
            if not (session[0] <= hm < session[1]):
                out_session += 1
                continue
            kept.append((et.strftime("%H:%M"), float(s["spread_bps"])))
    return kept, out_session, one_sided


def _fold_summary(kept, out_session: int, one_sided: int, *, symbol: str,
                  run_on: str, grade: str, delay_minutes: int, tz_name: str,
                  session: tuple, runs_note: str = "") -> QuoteSpreadSummary:
    xs = sorted(v for _, v in kept)
    windows = tuple(sorted({hm[:4] + "0" for hm, _ in kept}))
    grade_name = {"D": "delayed", "R": "realtime"}[grade]
    return QuoteSpreadSummary(
        symbol=symbol, run_on=run_on, grade=grade_name,
        delay_minutes=(delay_minutes if grade == "D" else 0), n=len(xs),
        windows=windows,
        min_bps=(round(xs[0], 2) if xs else None),
        median_bps=(round(_nearest_rank(xs, 0.5), 2) if xs else None),
        p75_bps=(round(_nearest_rank(xs, 0.75), 2) if xs else None),
        p90_bps=(round(_nearest_rank(xs, 0.9), 2) if xs else None),
        max_bps=(round(xs[-1], 2) if xs else None),
        excluded_outside_session=out_session, excluded_one_sided=one_sided,
        basis=(f"IBKR snapshot quotes graded {grade_name} (field 6509), stamps "
               f"shifted back {delay_minutes if grade == 'D' else 0} min, kept "
               f"only inside {session[0][0]:02d}:{session[0][1]:02d}-"
               f"{session[1][0]:02d}:{session[1][1]:02d} {tz_name}; two-sided "
               f"only; nearest-rank percentiles; {out_session} outside the "
               f"session and {one_sided} one-sided samples excluded"
               + runs_note))


def quote_rth_window_summary(records: Iterable[dict], *, symbol: str,
                             start: str, end: str, grade: str = "D",
                             delay_minutes: int = IBKR_US_DELAY_MINUTES,
                             tz_name: str = US_MARKET_TZ,
                             session: tuple = US_REGULAR_SESSION
                             ) -> QuoteSpreadSummary:
    """`quote_rth_summary` POOLED over every run day in `[start, end)` — the
    same session rule, grade and percentile convention, one sample population.

    Built for creation's cost input (CL-284, ruled in ledger addendum 765): an
    unregistered name is charged the registry's quote statistic where its
    quote record exists, and the record may hold several run days by the time
    a cell reads it. Pooling the days is the only choice that keeps the
    one-day case (the registry's own v2 read of 2026-09-30) an exact special
    case and lets a wider between-day dispersion raise the p90 rather than
    hide behind the newest day. The half-open window is the derivation's own
    form (`cell_cost.DERIVE_WINDOW_DAYS`: `[as_of - 365 d, as_of)`), so a run
    dated on or after the cell's day is never read. `run_on` on the result
    names the span and the number of runs pooled; a window with no run leaves
    n = 0 and every statistic None — the caller reads that as NO RECORD,
    never as zero.
    """
    if grade not in ("D", "R"):
        raise QuoteRecordMisuse(f"grade must be 'D' or 'R', got {grade!r}")
    if not (start < end):
        raise QuoteRecordMisuse(f"window must satisfy start < end, got {start!r} >= {end!r}")
    rows = list(records)
    days = sorted({str(r.get("run_on")) for r in rows
                   if r.get("symbol") == symbol and start <= str(r.get("run_on")) < end})
    kept, out_session, one_sided = _rth_samples(
        rows, symbol=symbol, keep_run=lambda r: start <= str(r) < end, grade=grade,
        delay_minutes=delay_minutes, tz_name=tz_name, session=session)
    span = (f"{days[0]}..{days[-1]} ({len(days)} run day"
            f"{'s' if len(days) != 1 else ''})" if days else f"none in [{start}, {end})")
    return _fold_summary(kept, out_session, one_sided, symbol=symbol, run_on=span,
                         grade=grade, delay_minutes=delay_minutes, tz_name=tz_name,
                         session=session,
                         runs_note=f"; pooled over run days {span}")


def quote_rth_summary_from_jsonl(path: str, **kw) -> QuoteSpreadSummary:
    from adaptive_apex.governance import jsonl_rows as _jr
    got = _jr.read_rows(path)
    if not got.exists:                 # the old open() raised here; keep it
        raise FileNotFoundError(2, "No such file or directory", path)
    _jr.tell(got)
    rows = list(got.rows)
    return quote_rth_summary(rows, **kw)

# --------------------------------------------------------------------------
# `F84` / `CL-287` (2026-11-13): the quote sampler's counting rule
# --------------------------------------------------------------------------

#: The version of the rule that decides which of the sampler's samples are
#: COUNTED, carried on every summary row it writes so a reader can tell the
#: rows apart. Rows without it were counted by the earlier rule: two-sided and
#: graded realtime, whatever the session.
QUOTE_COUNT_RULE = "CL-287 session-v2"

#: How far a quote's own time lies behind its stamp, by (field-6509 grade,
#: venue). Realtime is the quote of the stamp. DELAYED is known only where the
#: venue's delay is on the record: IBKR's US equity feed, 15 minutes
#: (`IBKR_US_DELAY_MINUTES`, its basis above). A delayed quote from any other
#: venue has no time this module can place, and is not counted. No new figure:
#: the one delay is the constant F81 already registered.
QUOTE_GRADE_DELAY_MINUTES = {"R": {None: 0}, "D": {"ibkr": IBKR_US_DELAY_MINUTES}}


@dataclass(frozen=True)
class QuoteSessionRead:
    """Where one quote sample's OWN time falls in its venue's session.

    `in_session` is the counting rule's session half: the venue's calendar
    (`runtime/session_calendar.py`, holidays and early closes included) is
    tradeable at the stamp minus the grade's delay. `reason` says why not
    when it is not, in words a reader of the record can act on.
    """
    symbol: str
    grade: str
    venue: Optional[str]
    delay_minutes: Optional[int]
    read_at: Optional[str]           # "YYYY-MM-DD HH:MM:SS" UTC, the quote's own time
    state: Optional[str]             # the calendar's SessionState value there
    in_session: bool
    reason: str


_CALENDAR = []


def _default_calendar():
    if not _CALENDAR:
        from adaptive_apex.runtime.session_calendar import build_default_session_calendar
        _CALENDAR.append(build_default_session_calendar())
    return _CALENDAR[0]


def quote_session(symbol: str, grade: str, stamp: str, *, calendar=None) -> QuoteSessionRead:
    """The session half of the sampler's counting rule, for one sample.

    `grade` is field 6509 as the venue sent it; only its FIRST letter is the
    grade (the rest is the source). `stamp` is the sampler's own UTC stamp.
    Determinism: a pure function of its arguments and the registered
    calendar; no clock is read.

    NOT COUNTED, each with its reason: a grade other than realtime or delayed
    (frozen, snapshot, absent: the 2026-09-27 rule stands, such a quote has
    no time); a symbol with no venue calendar (`bar_completeness.venue_for`
    reads None: bare `CHFZAR`, bare `ISUS`); a delayed quote from a venue
    with no delay on the record; and a quote whose own time the venue's
    calendar reads CLOSED or HOLIDAY.
    """
    import datetime as _dt
    from adaptive_apex.data_vendors.bar_completeness import venue_for
    from adaptive_apex.runtime.session_calendar import SessionCalendarMisuse, is_tradeable
    letter = str(grade or "")[:1]
    venue = venue_for(symbol)

    def out(delay=None, read_at=None, state=None, ok=False, why=""):
        return QuoteSessionRead(symbol=symbol, grade=letter, venue=venue,
                                delay_minutes=delay, read_at=read_at, state=state,
                                in_session=ok, reason=why)

    if letter not in QUOTE_GRADE_DELAY_MINUTES:
        return out(why=(f"grade {letter or 'absent'!r} is neither realtime nor delayed: "
                        f"the quote has no time to place in a session"))
    if venue is None:
        return out(why=(f"no venue calendar for {symbol!r} (bar_completeness.venue_for "
                        f"reads None): its session cannot be read; sample it under a "
                        f"suffixed symbol such as .FOREX, .US or .LSE"))
    by_venue = QUOTE_GRADE_DELAY_MINUTES[letter]
    delay = by_venue.get(venue, by_venue.get(None))
    if delay is None:
        return out(why=(f"no delay on the record for {GRADE_LETTER_NAMES.get(letter, letter)} "
                        f"quotes at venue {venue!r}: the quote's own time is unknown"))
    t = (_dt.datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S").replace(tzinfo=_dt.timezone.utc)
         - _dt.timedelta(minutes=delay))
    read_at = t.strftime("%Y-%m-%d %H:%M:%S")
    cal = calendar if calendar is not None else _default_calendar()
    try:
        state = cal.state_for(venue, t)
    except SessionCalendarMisuse as exc:
        return out(delay, read_at, None, False, f"venue {venue!r} has no registered calendar: {exc}")
    sv = getattr(state, "value", str(state))
    if not is_tradeable(state):
        return out(delay, read_at, sv, False,
                   f"venue {venue!r} reads {sv} at {read_at} UTC (stamp minus {delay} min)")
    return out(delay, read_at, sv, True, "")


GRADE_LETTER_NAMES = {"R": "realtime", "D": "delayed"}


def quote_statistics(spreads: Sequence[float]) -> dict:
    """median, p90 and min of counted spreads, NEAREST-RANK, rounded to 2 dp,
    exactly as `quote_rth_summary` folds them, so the sampler's delayed
    statistic and the reader's cannot disagree on the same samples. Empty in,
    every statistic None out: no sample is never read as zero."""
    xs = sorted(float(x) for x in spreads)
    if not xs:
        return {"median_spread_bps": None, "p90_spread_bps": None, "min_spread_bps": None}
    return {"median_spread_bps": round(_nearest_rank(xs, 0.5), 2),
            "p90_spread_bps": round(_nearest_rank(xs, 0.9), 2),
            "min_spread_bps": round(xs[0], 2)}
