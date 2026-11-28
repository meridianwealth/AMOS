"""BREAK-TEST: what should a strategy's DATA REQUIREMENT be keyed on?

CL-39 sub-ruling 5 and its qualification (MILESTONE_LEDGER.md addendum 665):
Hussain chose (b), a revised shape map (`shape-family-map-2`) covering all 16
loop families, and asked in the same breath whether keying the data
requirement by SHAPE is right at all:

    "for momentum on a higher timeframe i think bar level data would be
     enough but its for the top gainers id need the tick level data"

READ-ONLY with respect to the estate. Writes only under
`artifacts/data_requirement_key_2026-10-09/`. No vendor fetch: cached data
only. Deterministic: every draw from `numpy.random.default_rng(SEED + k)`; no
wall clock in any computation (`--recorded-on` stamps the artefact).

THREE CANDIDATE KEYS, compared on the same cells
================================================
K1 shape-only            the requirement is a function of the shape alone
                         (momentum shapes: bars; reversion shapes: quotes)
K2 shape x interval      the shape plus a per-shape bar-size floor
K3 measured properties   a function of quantities measured on the cell:
                         pre-spawn  - the fields the rule reads, the sign of
                                      the bounce bias (shape gives this), and
                                      the noise share rho = s^2 / (2 var_bar),
                                      Roll-estimated from the cell's own closes
                         post-run   - delay retention R: gross Sharpe with the
                                      fill one cache step (15m) later, over
                                      gross Sharpe at the decision close
                         -> ACCEPT (bars stand) / REJUDGE (verdict at the
                            delayed fill, no new data) / REQUIRE (quotes or
                            ticks needed: rho fails for a reversion-signed rule)

THRESHOLDS ARE NOT TUNED HERE. rho <= 0.10 and R >= 0.70 are the pre-registered
E-grade lines of the 2026-10-08 research note (scratchpad
data_req_research.md, U2 and U4). World amplitudes ARE tuned, for power only,
and the tuning is stated in each world's docstring line.

PARTS
=====
real   R1 noise share rho and stale share, by instrument class x interval,
          from the cached 15m closes (Roll 1984, A) and the daily cache
       R2 "top gainers" on the real crypto 15m panel: a causal cross-sectional
          rank at each decision time, held one interval, filled at the
          decision close (the loop's convention) vs one 15m step and one
          interval later; plus the HINDSIGHT version (rank by the same day's
          own move: the H37 opportunity list's definition) as a plant
       R3 knowability: for each UTC day's top-3 gainers, the share of the
          day's move still ahead at the first moment a causal 1h-ranking
          could have seen it, +0 / +15m / +1h
mc     planted worlds on a 1-minute grid (efficient price + iid bid-ask
       bounce, Roll's model): slow trend, fast trend (same shape), fast
       cross-sectional bursts (top gainers), bounce-only reversion on a wide
       spread, and a true daily reversion on the same wide spread. Each cell:
       the bar verdict (estate convention: fill at the decision close, last
       trade prices, fee only) against the LIVE verdict (fill lambda minutes
       later at the ask/bid). Each key's decision is scored.
census the 14 passes and the 16 families x 5 intervals under each key, from
       artefacts already on disk (A_passes_shadow.json, bar_latency_real.json)
       and Part R1.

Usage:  py -3.14 scripts/mc_data_requirement_key.py --part all --recorded-on 2026-10-09
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "artifacts" / "data_requirement_key_2026-10-09"
CACHE = REPO / "data" / "cache"
SEED = 20261009

RHO_LINE = 0.10        # E, pre-registered 2026-10-08 (U2)
RETENTION_LINE = 0.70  # E, pre-registered 2026-10-08 (U4)
T_PASS = 1.96          # proxy pass test (not the G1/KC4 judge), as 2026-10-08

INTERVAL_MIN = {"15m": 15, "1h": 60, "4h": 240, "8h": 480, "1d": 1440}

# ---------------------------------------------------------------------------
# shared helpers
# ---------------------------------------------------------------------------


def load_close(path: Path):
    ts, v = [], []
    with open(path) as h:
        h.readline()
        for line in h:
            a, _, b = line.strip().partition(",")
            if not b:
                continue
            try:
                x = float(b)
            except ValueError:
                continue
            if x > 0 and math.isfinite(x):
                ts.append(a)
                v.append(x)
    return ts, np.array(v)


def to_minutes(ts):
    """'YYYY-MM-DD HH:MM' -> minutes since epoch (UTC), vectorised."""
    arr = np.array(ts, dtype="datetime64[m]")
    return arr.astype(np.int64)


def roll_rho(logp):
    """Bounce share of a bar's return variance: -2 cov(r_t, r_t-1) / var(r_t).

    Roll (1984): cov = -s^2/4, bounce variance per return s^2/2, so the share
    is -2cov/var. Negative covariance from TRUE reversal is indistinguishable
    here — the estimator is an upper bound on the bounce share for a series
    with real reversal and reads 0 for one with real momentum. Stated."""
    r = np.diff(logp)
    r = r[np.isfinite(r)]
    if len(r) < 50:
        return None
    r = r - r.mean()
    v = float(np.mean(r * r))
    if v <= 0:
        return None
    c = float(np.mean(r[1:] * r[:-1]))
    return max(0.0, -2.0 * c / v)


def roll_spread(closes):
    """Roll (1984): s = 2 sqrt(-cov) on consecutive returns; 0 when cov >= 0."""
    r = np.diff(np.asarray(closes, float))
    r = r[np.isfinite(r)]
    if len(r) < 50:
        return 0.0
    r = r - r.mean()
    c = float(np.mean(r[1:] * r[:-1]))
    return 2.0 * math.sqrt(-c) if c < 0 else 0.0


def tstat(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) < 10:
        return 0.0
    sd = x.std(ddof=1)
    return 0.0 if sd == 0 else float(x.mean() / sd * math.sqrt(len(x)))


def sharpe_ann(x, per_year):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) < 10 or x.std(ddof=1) == 0:
        return 0.0
    return float(x.mean() / x.std(ddof=1) * math.sqrt(per_year))


# ---------------------------------------------------------------------------
# PART R1 — noise share and staleness by class x interval (real caches)
# ---------------------------------------------------------------------------

MAJORS = {"BTC", "ETH", "SOL", "XRP", "ADA", "DOGE", "LTC", "BCH", "DOT",
          "AVAX", "LINK", "TRX", "ATOM", "XLM"}


def _class_of(fname: str):
    b = os.path.basename(fname)
    if b.endswith("-USD_CC_15m.csv"):
        return "crypto_major" if b.split("-")[0] in MAJORS else "crypto_alt"
    if b.endswith("_FOREX_15m.csv"):
        return "fx"
    if b.endswith("_US_15m.csv"):
        return "us_equity"
    return None


def _r1_job(path):
    cls = _class_of(path)
    ts, v = load_close(Path(path))
    if len(v) < 5000:
        return None
    m = to_minutes(ts)
    keep = m >= m[-1] - 730 * 1440
    m, lp = m[keep], np.log(v[keep])
    if len(lp) < 2000:
        return None
    out = {"path": os.path.basename(path), "class": cls}
    r15 = np.diff(lp)
    out["stale_share_15m"] = float(np.mean(r15 == 0.0))
    gap_ok = np.diff(m) <= 15
    for iv, k in INTERVAL_MIN.items():
        if iv == "1d":
            continue
        # clock-aligned resample: the last close in each k-minute bucket
        bucket = m // k
        last = np.r_[bucket[1:] != bucket[:-1], True]
        bl, bb = lp[last], bucket[last]
        # only consecutive buckets count (no overnight / weekend jump)
        r = np.diff(bl)
        cons = np.diff(bb) == 1
        r = np.where(cons, r, np.nan)
        rr = r[np.isfinite(r)]
        if len(rr) < 200:
            out[f"rho_{iv}"] = None
            continue
        rho = roll_rho(np.r_[0, np.cumsum(rr)])
        # Roll's identity is for CONSECUTIVE returns: recompute on pairs
        a, b = r[1:], r[:-1]
        ok = np.isfinite(a) & np.isfinite(b)
        if ok.sum() > 200:
            aa, bb2 = a[ok] - np.nanmean(r), b[ok] - np.nanmean(r)
            var = float(np.nanvar(r))
            rho = max(0.0, -2.0 * float(np.mean(aa * bb2)) / var) if var > 0 else None
        out[f"rho_{iv}"] = rho
    del gap_ok
    # daily: the daily cache for the same symbol
    stem = os.path.basename(path).replace("_15m.csv", "")
    dpath = CACHE / f"{stem}_daily.csv"
    if dpath.exists():
        dts, dv = load_close(dpath)
        if len(dv) > 600:
            dm = to_minutes(dts)
            keep = dm >= dm[-1] - 1460 * 1440
            out["rho_1d"] = roll_rho(np.log(dv[keep]))
    return out


def part_r1(workers):
    files = []
    for pat in ("*-USD_CC_15m.csv", "*_FOREX_15m.csv"):
        files += sorted(glob.glob(str(CACHE / pat)))
    us = sorted(glob.glob(str(CACHE / "*_US_15m.csv")))
    files += us[:: max(1, len(us) // 80)]  # every k-th US name, ~80, by name order
    with ProcessPoolExecutor(workers) as ex:
        rows = [r for r in ex.map(_r1_job, files, chunksize=4) if r]
    summ = {}
    for cls in ("crypto_major", "crypto_alt", "fx", "us_equity"):
        rs = [r for r in rows if r["class"] == cls]
        d = {"n": len(rs),
             "stale_share_15m_median": float(np.median([r["stale_share_15m"] for r in rs])) if rs else None}
        for iv in INTERVAL_MIN:
            xs = [r.get(f"rho_{iv}") for r in rs if r.get(f"rho_{iv}") is not None]
            if xs:
                d[f"rho_{iv}"] = {"median": float(np.median(xs)),
                                  "p75": float(np.percentile(xs, 75)),
                                  "share_over_line": float(np.mean(np.array(xs) > RHO_LINE)),
                                  "n": len(xs)}
        summ[cls] = d
    # Roll's covariance is independent of the interval, so the bounce
    # variance b = s^2/2 is a constant and rho at bar B follows from rho at
    # 15m: k = rho15/(1-rho15) = b/var15, rho_B = k(15/B) / (1 + k(15/B)).
    # Measured at 15m (n ~ 70,000, se ~ 0.008) and SCALED, rather than
    # estimated at 1d (n ~ 1,000, se ~ 0.06, contaminated by true reversal).
    for cls, d in summ.items():
        r15 = [r.get("rho_15m") for r in rows if r["class"] == cls and r.get("rho_15m") is not None]
        if not r15:
            continue
        sc = {}
        for iv, mins in INTERVAL_MIN.items():
            vals = []
            for x in r15:
                k = x / (1 - x) if x < 1 else 1e9
                k *= 15.0 / mins
                vals.append(k / (1 + k))
            sc[iv] = {"median": float(np.median(vals)), "p75": float(np.percentile(vals, 75)),
                      "share_over_line": float(np.mean(np.array(vals) > RHO_LINE))}
        d["rho_scaled_from_15m"] = sc
        d["rho_se_approx"] = {iv: round(2.0 / math.sqrt(max(1, 730 * 1440 / m)), 4)
                              for iv, m in INTERVAL_MIN.items()}
    return {"rows": rows, "summary": summ,
            "note": ("rho = -2cov/var on consecutive clock-aligned returns, last 730 days of the 15m "
                     "cache (1d: last 4 years of the daily cache). An UPPER bound on the bounce share where "
                     "true reversal exists; 0 where true momentum dominates. US equities: every k-th of "
                     "the 431 cached names by name order, ~80, a deterministic sample.")}


# ---------------------------------------------------------------------------
# PART R2/R3 — top gainers on the real crypto 15m panel
# ---------------------------------------------------------------------------


def load_crypto_panel(days=365):
    files = sorted(glob.glob(str(CACHE / "*-USD_CC_15m.csv")))
    series = {}
    end = None
    for f in files:
        ts, v = load_close(Path(f))
        if len(v) < 1000:
            continue
        m = to_minutes(ts)
        series[os.path.basename(f).split("_CC")[0]] = (m, np.log(v))
        end = m[-1] if end is None else max(end, m[-1])
    start = end - days * 1440
    start -= start % 15
    grid = np.arange(start, end + 1, 15)
    names, cols = [], []
    for n, (m, lp) in series.items():
        if m[0] > start or m[-1] < end - 3 * 1440:
            continue
        idx = np.searchsorted(m, grid)
        hit = (idx < len(m)) & (m[np.minimum(idx, len(m) - 1)] == grid)
        col = np.full(len(grid), np.nan)
        col[hit] = lp[idx[hit]]
        if np.isfinite(col).mean() < 0.95:
            continue
        names.append(n)
        cols.append(col)
    P = np.vstack(cols).T  # time x instrument, log close; label = bar OPEN (+15m = its close)
    return grid, names, P


def part_r2(days=365, top_k=5):
    grid, names, P = load_crypto_panel(days)
    T, U = P.shape
    res = {"universe": U, "bars_15m": T, "first": str(np.datetime64(int(grid[0]), "m")),
           "last": str(np.datetime64(int(grid[-1]), "m")), "top_k": top_k, "cells": []}
    # stale: a 15m bar whose close equals the previous close
    dP = np.diff(P, axis=0)
    res["stale_share_15m_median"] = float(np.nanmedian(np.nanmean(dP == 0, axis=0)))
    for L_h, H_h in ((1, 1), (4, 4), (24, 24), (1, 4), (4, 24)):
        Ls, Hs = L_h * 4, H_h * 4
        dec = np.arange(Ls, T - Hs - 8, Hs)  # rebalance every H, on the 15m clock
        rows = {d: [] for d in (0, 1, 4)}  # fill delay in 15m steps
        bench = {d: [] for d in (0, 1, 4)}
        for t in dec:
            past = P[t] - P[t - Ls]
            ok = np.isfinite(past)
            if ok.sum() < 20:
                continue
            order = np.argsort(np.where(ok, past, -np.inf))[::-1][:top_k]
            for d in rows:
                e, x = t + d, t + d + Hs
                if x >= T:
                    continue
                fwd = P[x, order] - P[e, order]
                allf = P[x] - P[e]
                if np.isfinite(fwd).sum() >= top_k - 1 and np.isfinite(allf).sum() > 20:
                    rows[d].append(float(np.nanmean(fwd)))
                    bench[d].append(float(np.nanmean(allf)))
        cell = {"lookback_h": L_h, "hold_h": H_h, "n_rebalances": len(rows[0])}
        g0 = np.array(rows[0]) - np.array(bench[0])
        for d in rows:
            g = np.array(rows[d])
            ex = g - np.array(bench[d])
            cell[f"delay_{d * 15}m"] = {
                "gross_bps_mean": float(g.mean() * 1e4),
                "excess_vs_universe_bps_mean": float(ex.mean() * 1e4),
                "excess_t": tstat(ex),
                "retention_vs_close_fill": (float(ex.mean() / g0.mean()) if abs(g0.mean()) > 1e-9 else None)}
        res["cells"].append(cell)
    # HINDSIGHT plant: rank by the SAME UTC day's own move (H37's definition),
    # "bought" at the previous day's close. Must look like a fortune: that is
    # what outcome-selection does, and why the cue door refuses it structurally.
    day = (grid // 1440)
    last_of_day = np.r_[day[1:] != day[:-1], True]
    D = P[last_of_day]
    dr = np.diff(D, axis=0)
    hs = []
    for i in range(len(dr)):
        ok = np.isfinite(dr[i])
        if ok.sum() < 20:
            continue
        top = np.sort(dr[i][ok])[::-1][:3]
        hs.append(float(top.mean() - np.nanmean(dr[i])))
    res["hindsight_daily_top3"] = {"days": len(hs), "excess_bps_mean": float(np.mean(hs) * 1e4),
                                    "excess_t": tstat(hs),
                                    "verdict": "RED as required: outcome-selected, not a signal"}
    # causal daily version: yesterday's top 3, held today
    cz = []
    for i in range(1, len(dr)):
        ok = np.isfinite(dr[i - 1]) & np.isfinite(dr[i])
        if ok.sum() < 20:
            continue
        idx = np.where(ok)[0]
        top = idx[np.argsort(dr[i - 1][idx])[::-1][:3]]
        cz.append(float(dr[i][top].mean() - dr[i][idx].mean()))
    res["causal_daily_top3_next_day"] = {"days": len(cz), "excess_bps_mean": float(np.mean(cz) * 1e4),
                                          "excess_t": tstat(cz)}
    # R3 — knowability: of each day's top-3 gainers, how much of the day's
    # move is still ahead when a causal trailing-1h rank first puts it in the
    # top 5, at +0, +15m, +1h.
    ahead = {0: [], 1: [], 4: []}
    first_hour_share = []
    day_starts = np.r_[0, np.where(last_of_day)[0][:-1] + 1]
    day_ends = np.where(last_of_day)[0]
    for i in range(1, len(day_ends)):
        s0, s1 = day_ends[i - 1], day_ends[i]
        if s1 - s0 < 90:
            continue
        mv = P[s1] - P[s0]
        ok = np.isfinite(mv)
        if ok.sum() < 20:
            continue
        idx = np.where(ok)[0]
        tops = idx[np.argsort(mv[idx])[::-1][:3]]
        for j in tops:
            tot = mv[j]
            if not (tot > 0):
                continue
            path = P[s0:s1 + 1, j]
            if not np.all(np.isfinite(path)):
                continue
            # the largest single-hour share of the day's move
            hr = path[4::4] - path[:-4:4] if len(path) > 8 else np.array([tot])
            first_hour_share.append(float(np.nanmax(hr) / tot))
            seen = None
            for t in range(max(s0 + 4, 4), s1):
                tr = P[t] - P[t - 4]
                okk = np.isfinite(tr)
                if okk.sum() < 20:
                    continue
                rank = np.sum(tr[okk] > tr[j])
                if np.isfinite(tr[j]) and rank < 5:
                    seen = t
                    break
            for d in ahead:
                if seen is None or seen + d > s1:
                    ahead[d].append(0.0)
                else:
                    ahead[d].append(float((P[s1, j] - P[seen + d, j]) / tot))
    res["knowability"] = {
        "events": len(ahead[0]),
        "share_of_day_move_still_ahead_median": {f"+{d * 15}m": float(np.median(v)) for d, v in ahead.items()},
        "share_of_day_move_still_ahead_mean": {f"+{d * 15}m": float(np.mean(v)) for d, v in ahead.items()},
        "largest_single_hour_share_of_day_move_median": float(np.median(first_hour_share)),
        "note": ("detection = the first 15m close at which the instrument's trailing-1h return ranks in the "
                 "universe's top 5 (causal); 'ahead' = (day close - price at detection+delay) / day move; "
                 "0 when never detected that day. Closes only, so the price at detection is a last trade "
                 "and the bounce is not removed.")}
    return res


# ---------------------------------------------------------------------------
# PART MC — planted worlds on a 1-minute grid
# ---------------------------------------------------------------------------

MIN_PER_YEAR = 525_600


def efficient_path(rng, n, sigma_ann, mu=None):
    e = rng.standard_normal(n) * sigma_ann / math.sqrt(MIN_PER_YEAR)
    if mu is not None:
        e = e + mu
    return np.r_[0.0, np.cumsum(e)]


def ar_drift(rng, n, half_life_min, sd_per_min):
    phi = math.exp(-math.log(2) / half_life_min)
    z = rng.standard_normal(n) * sd_per_min * math.sqrt(1 - phi * phi)
    return lfilter([1.0], [1.0, -phi], z)


def prints(rng, p, s):
    """Last-trade price: efficient log price +/- half the spread (Roll)."""
    return p + (s / 2.0) * rng.choice((-1.0, 1.0), size=len(p))


def rule_positions(closes, rule, n):
    """Long/flat positions decided on each bar close (bar i reads closes[..i])."""
    T = len(closes)
    pos = np.zeros(T)
    if rule == "trend":
        past = np.full(T, np.nan)
        past[n:] = closes[n:] - closes[:-n]
        pos = (past > 0).astype(float)
    elif rule == "stretch":
        c = closes
        cs = np.r_[0, np.cumsum(c)]
        cs2 = np.r_[0, np.cumsum(c * c)]
        held = 0.0
        for i in range(n, T):
            m = (cs[i + 1] - cs[i + 1 - n]) / n
            v = (cs2[i + 1] - cs2[i + 1 - n]) / n - m * m
            sd = math.sqrt(v) if v > 0 else 0.0
            if held == 0.0 and c[i] < m - 2.0 * sd:
                held = 1.0
            elif held == 1.0 and c[i] >= m:
                held = 0.0
            pos[i] = held
    return pos


def bar_backtest(closes, pos, fee):
    """The estate's convention: decide on close i, earn close i -> i+1, fee on change."""
    r = np.diff(closes) * pos[:-1]
    ch = np.abs(np.diff(np.r_[0.0, pos]))[:-1]
    return r - fee * ch


def live_returns(p, s, pos, B, lam, fee, nbar):
    """Decision at the close of bar i (minute (i+1)B), executed lam minutes
    later at the ask (buy) / bid (sell); marked to the efficient price.
    Returns per-bar P&L aligned with bar_backtest's indexing."""
    out = np.zeros(nbar - 1)
    held = 0.0
    for i in range(nbar - 1):
        k0 = (i + 1) * B + lam            # execution minute of bar i's decision
        k1 = (i + 2) * B + lam
        if k1 >= len(p):
            break
        tgt = pos[i]
        cost = 0.0
        if tgt != held:
            cost = s / 2.0 + fee
            held = tgt
        out[i] = held * (p[k1] - p[k0]) - cost
    return out


def verdict(x):
    return tstat(x) > T_PASS


def _single_world_rep(args):
    world, iv, rep = args
    rng = np.random.default_rng(SEED + 1000 * rep + hash_world(world, iv))
    W = WORLDS[world]
    B = INTERVAL_MIN[iv]
    n = W["years"] * MIN_PER_YEAR
    n -= n % B
    if W.get("ou_daily"):
        # a random-walk level plus a mean-reverting deviation (daily horizon)
        e = rng.standard_normal(n) * W["sigma"] / math.sqrt(MIN_PER_YEAR)
        phi = 1.0 - (1.0 / W["ou_daily"]) / 1440.0
        dev = lfilter([1.0], [1.0, -phi], rng.standard_normal(n) * W["ou_sd"] / math.sqrt(1440))
        p = np.r_[0.0, np.cumsum(e)] + np.r_[0.0, dev]
    else:
        mu = ar_drift(rng, n, W["half_life_min"], W["drift_sd"]) if W.get("half_life_min") else None
        p = efficient_path(rng, n, W["sigma"], mu)
    s = W["spread"]
    q = prints(rng, p, s)
    nbar = n // B
    idx = np.arange(1, nbar + 1) * B          # the minute each bar closes
    closes = q[idx]
    mids = p[idx]
    pos = rule_positions(closes, W["rule"], W["n"])        # the rule as the estate runs it
    pos_mid = rule_positions(mids, W["rule"], W["n"])      # the rule on quotes (mid)
    bar = bar_backtest(closes, pos, W["fee"] + s / 2.0)
    live_same = live_returns(p, s, pos, B, 1, W["fee"], nbar)
    live_mid = live_returns(p, s, pos_mid, B, 1, W["fee"], nbar)
    live_mid15 = live_returns(p, s, pos_mid, B, 15, W["fee"], nbar)
    # the delay K3 can measure on the estate's own 15m cache: one 15m step
    # later, at a LAST-TRADE print
    d15 = np.zeros(nbar - 1)
    for i in range(nbar - 1):
        a, b = (i + 1) * B + 15, (i + 2) * B + 15
        if b >= len(q):
            break
        d15[i] = pos[i] * (q[b] - q[a])
    ch = np.abs(np.diff(np.r_[0.0, pos]))[:-1]
    gross0 = np.diff(closes) * pos[:-1]
    retention = float(d15.mean() / gross0.mean()) if gross0.mean() > 0 else None
    dev_half = closes[: max(60, len(closes) // 2)]          # dev half only: pre-spawn
    rho_hat = roll_rho(dev_half)
    s_hat = roll_spread(dev_half)
    d15 = d15 - (W["fee"] + s / 2.0) * ch                   # U1: next print, book spread
    rho_true = (s * s / 2.0) / ((W["sigma"] ** 2) * B / MIN_PER_YEAR + (s * s / 2.0))
    return {"world": world, "iv": iv, "rep": rep,
            "bar_pass": verdict(bar), "live_same_pass": verdict(live_same),
            "edge_pass": verdict(live_mid), "edge15_pass": verdict(live_mid15),
            "d15_pass": verdict(d15), "tick_pass": None,
            "bar_t": tstat(bar), "live_same_t": tstat(live_same), "edge_t": tstat(live_mid),
            "d15_t": tstat(d15), "retention": retention, "rho_hat": rho_hat,
            "rho_true": rho_true, "s_hat": s_hat}


def _xs_world_rep(args):
    world, iv, rep = args
    rng = np.random.default_rng(SEED + 1000 * rep + hash_world(world, iv))
    W = WORLDS[world]
    B = INTERVAL_MIN[iv]
    U = W["U"]
    n = int(W["days"] * 1440)
    n -= n % B
    sig = W["sigma"] / math.sqrt(MIN_PER_YEAR)
    spreads = rng.uniform(W["spread_lo"], W["spread_hi"], U)
    P = np.empty((n + 1, U))
    Q = np.empty((n + 1, U))
    prof = burst_profile(W)
    for u in range(U):
        drift = np.zeros(n + len(prof))
        k = rng.poisson(W["burst_rate_per_day"] * W["days"])
        starts = rng.integers(0, n, k)
        J = rng.lognormal(math.log(W["burst_size"]), 0.5, k)
        for st, j in zip(starts, J):
            drift[st:st + len(prof)] += j * prof
        e = rng.standard_normal(n) * sig + drift[:n]
        P[:, u] = np.r_[0.0, np.cumsum(e)]
        Q[:, u] = P[:, u] + (spreads[u] / 2.0) * rng.choice((-1.0, 1.0), size=n + 1)
    nbar = n // B
    idx = np.arange(1, nbar + 1) * B
    C = Q[idx]
    M = P[idx]
    K, Z = W["top_k"], W["z_bar"]
    half = nbar // 2
    sd_c = np.std(np.diff(C[:half], axis=0), axis=0)
    sd_m = np.std(np.diff(M[:half], axis=0), axis=0)
    s_hat = np.array([roll_spread(C[:half, u]) for u in range(U)])

    def picks(X, sd, i):
        z = (X[i] - X[i - 1]) / sd
        cand = np.where(z > Z)[0]
        if len(cand) == 0:
            return cand
        return cand[np.argsort(z[cand])[::-1][:K]]

    bar, live_same, live_mid, d15, d15net, hindsight = [], [], [], [], [], []
    bar_gross = []
    live_mid15 = []
    for i in range(1, nbar - 1):
        top = picks(C, sd_c, i)
        topm = picks(M, sd_m, i)
        a1, b1 = idx[i] + 1, idx[i + 1] + 1
        a15, b15 = idx[i] + 15, idx[i + 1] + 15
        if b15 >= len(P):
            break
        if len(top):
            bar_gross.append(float(np.mean(C[i + 1, top] - C[i, top])))
            bar.append(float(np.mean(C[i + 1, top] - C[i, top] - spreads[top])))
            live_same.append(float(np.mean(P[b1, top] - P[a1, top] - spreads[top])))
            d15.append(float(np.mean(Q[b15, top] - Q[a15, top])))
            d15net.append(float(np.mean(Q[b15, top] - Q[a15, top] - spreads[top])))
        else:
            for L in (bar, live_same, d15, d15net, bar_gross):
                L.append(0.0)
        live_mid.append(float(np.mean(P[b1, topm] - P[a1, topm] - spreads[topm])) if len(topm) else 0.0)
        live_mid15.append(float(np.mean(P[b15, topm] - P[a15, topm] - spreads[topm])) if len(topm) else 0.0)
        fut = C[i + 1] - C[i]
        htop = np.argsort(fut)[::-1][:K]
        hindsight.append(float(np.mean(fut[htop])))
    bar, live_same, live_mid, d15, d15net = map(np.array, (bar, live_same, live_mid, d15, d15net))
    retention = None
    if len(bar):
        gb = np.array(bar_gross)
        retention = float(np.mean(d15) / gb.mean()) if gb.mean() > 0 else None
    rho_hat = float(np.median([roll_rho(C[:half, u]) or 0.0 for u in range(U)]))
    # the TICK BOT: watches every minute (quotes), buys when the trailing
    # 15-minute mid move is > z_tick sd, 1 minute later at the ask, holds
    # hold_min, sells at the bid. Independent of the bar clock.
    ev = []
    sd15 = sig * math.sqrt(15)
    H = W["tick_hold_min"]
    for u in range(U):
        z15 = (P[15:, u] - P[:-15, u]) / sd15
        trig = np.where(z15 > W["z_tick"])[0] + 15
        nxt = -1
        for m in trig:
            if m <= nxt:
                continue
            a, b = m + 1, m + 1 + H
            if b >= len(P):
                break
            ev.append(float(P[b, u] - P[a, u] - spreads[u]))
            nxt = b
    return {"world": world, "iv": iv, "rep": rep,
            "bar_pass": verdict(bar), "live_same_pass": verdict(live_same),
            "edge_pass": verdict(live_mid), "edge15_pass": verdict(np.array(live_mid15)),
            "d15_pass": verdict(d15net),
            "tick_pass": verdict(np.array(ev)), "tick_events": len(ev),
            "tick_mean_bps": float(np.mean(ev) * 1e4) if ev else None,
            "bar_t": tstat(bar), "live_same_t": tstat(live_same), "edge_t": tstat(live_mid),
            "d15_t": tstat(d15net), "retention": retention, "rho_hat": rho_hat,
            "s_hat": float(np.median(s_hat)),
            "hindsight_pass": verdict(np.array(hindsight)), "hindsight_t": tstat(hindsight)}


def burst_profile(W):
    """Per-minute drift of one burst, scaled so phase 1 sums to 1 (x J).
    Phase 1: the jump (minutes 0..p1); phase 2: continuation summing to
    kappa; phase 3: partial give-back summing to -giveback."""
    p1, p2, p3 = W["phase_min"]
    a = np.full(p1, 1.0 / p1)
    b = np.full(p2, W["kappa"] / p2)
    c = np.full(p3, -W["giveback"] / p3)
    return np.r_[a, b, c]


def hash_world(world, iv):
    return int(hashlib.sha1(f"{world}|{iv}".encode()).hexdigest()[:6], 16)


#: The worlds. Amplitudes are TUNED FOR POWER ONLY (so a designed edge passes
#: often enough to be scored), never against a key; the key thresholds are
#: the pre-registered 0.10 and 0.70.
WORLDS = {
    # the same SHAPE (trend) at two speeds — Hussain's own contrast
    "A_slow_trend": {"kind": "single", "shape": "trend", "rule": "trend", "n": 20,
                     "years": 10, "sigma": 0.60, "spread": 0.0030, "fee": 0.0,
                     "half_life_min": 20 * 1440, "drift_sd": 2.00 / MIN_PER_YEAR,
                     "intervals": ("1d", "4h", "1h"), "declared_horizon_min": 20 * 1440,
                     "about": "drift AR(1), half-life 20 days; crypto-like sigma 60%, spread 30 bps"},
    "D_fast_trend": {"kind": "single", "shape": "trend", "rule": "trend", "n": 4,
                     "years": 1, "sigma": 0.60, "spread": 0.0030, "fee": 0.0,
                     "half_life_min": 20, "drift_sd": 0.60 / math.sqrt(MIN_PER_YEAR) * 0.20,
                     "intervals": ("1d", "1h", "15m"), "declared_horizon_min": 20,
                     "about": "drift AR(1), half-life 20 MINUTES; same rule, same sigma and spread"},
    # top gainers: cross-sectional, bursts, wide alt spreads
    "B_top_gainers": {"kind": "xs", "shape": "cross_sectional", "U": 40, "days": 120,
                      "sigma": 0.80, "spread_lo": 0.0020, "spread_hi": 0.0150, "top_k": 3,
                      "z_bar": 2.5, "z_tick": 4.0, "tick_hold_min": 120,
                      "burst_rate_per_day": 0.2, "burst_size": 0.06,
                      "phase_min": (30, 120, 360), "kappa": 0.35, "giveback": 0.25,
                      "intervals": ("1d", "4h", "1h", "15m"), "declared_horizon_min": 150,
                      "about": ("40 alts, sigma 80%, spreads 20-150 bps; bursts 0.2/day/coin of ~6% in 30 min, "
                                "+35% of it over the next 2h, -25% over the following 6h")},
    # top gainers whose move is FAST: the jump in 5 minutes, the continuation
    # in the next 20, the give-back over the following hour
    "B2_fast_gainers": {"kind": "xs", "shape": "cross_sectional", "U": 40, "days": 120,
                        "sigma": 0.80, "spread_lo": 0.0020, "spread_hi": 0.0150, "top_k": 3,
                        "z_bar": 2.5, "z_tick": 4.0, "tick_hold_min": 20,
                        "burst_rate_per_day": 0.2, "burst_size": 0.06,
                        "phase_min": (5, 20, 60), "kappa": 0.35, "giveback": 0.25,
                        "intervals": ("1d", "4h", "1h", "15m"), "declared_horizon_min": 25,
                        "about": ("as B_top_gainers, but the jump takes 5 min, the +35% continuation 20 min and "
                                  "the -25% give-back 60 min: the whole tradable move lives inside one 15m bar")},
    # reversion: bounce only (no edge) on a wide-spread FX-like series
    "C_bounce_reversion": {"kind": "single", "shape": "stretch", "rule": "stretch", "n": 20,
                           "years": 1, "sigma": 0.10, "spread": 0.0020, "fee": 0.0,
                           "intervals": ("1d", "4h", "1h", "15m"),
                           "about": "NO edge: sigma 10% (an FX cross), spread 20 bps; any pass is bounce"},
    # reversion: a true daily OU deviation on the same spread
    "E_true_daily_reversion": {"kind": "single", "shape": "stretch", "rule": "stretch", "n": 20,
                               "years": 6, "sigma": 0.10, "spread": 0.0020, "fee": 0.0,
                               "ou_daily": 3.0, "ou_sd": 0.0070,
                               "intervals": ("1d", "4h"), "declared_horizon_min": 3 * 1440,
                               "about": "a real mean-reverting deviation, half-life ~2 days, on the same spread"},
}

# ---- the three keys ---------------------------------------------------------

MOMENTUM_SHAPES = {"trend", "cross_sectional", "breakout", "ma_cross"}
REVERSION_SHAPES = {"stretch", "oscillator_extreme"}


def key1_shape_only(shape, iv, cell):
    return "REQUIRE" if shape in REVERSION_SHAPES else "ACCEPT"


K2_FLOOR = {"trend": "1h", "ma_cross": "1h", "breakout": "1h",
            "cross_sectional": "4h", "stretch": "4h", "oscillator_extreme": "4h"}
ORDER = ["15m", "1h", "4h", "8h", "1d"]


def key2_shape_interval(shape, iv, cell):
    return "ACCEPT" if ORDER.index(iv) >= ORDER.index(K2_FLOOR[shape]) else "REQUIRE"


def key3_measured(shape, iv, cell):
    """Measured on the cell. Post-run: a passing verdict whose gross edge does
    not survive one 15m cache step (retention < 0.70) lives inside the cache
    grain, and only finer data can judge it -> REQUIRE. Otherwise the verdict
    is read at the first observable print net of the book spread (U1).
    rho is NOT a verdict gate here: with the spread charged, the bounce's
    manufactured profit is cancelled (Conrad-Gultekin-Kaul 1997). rho > 0.10
    flags that the instrument's spread must be MEASURED (a quote sample), not
    a class interim; that flag is counted separately."""
    if cell["bar_pass"]:
        r = cell["retention"]
        if r is None or r < RETENTION_LINE:
            return "REQUIRE"
    return "REJUDGE"


#: K4's declared-horizon line: a hypothesis whose stated reaction time is under
#: four cache steps (60 min) cannot be judged on the 15m cache: one step of
#: delay costs >= 25% of the edge by the d/H rule (E, chosen a priori).
DECLARED_LINE_MIN = 60


def key4_measured_plus_declared(shape, iv, cell):
    """K3, plus the hypothesis's DECLARED reaction horizon read before spawn."""
    h = cell.get("declared_horizon_min")
    if h is not None and h < DECLARED_LINE_MIN:
        return "REQUIRE"
    return key3_measured(shape, iv, cell)


KEYS = {"K1_shape_only": key1_shape_only, "K2_shape_x_interval": key2_shape_interval,
        "K3_measured": key3_measured, "K4_measured_plus_declared": key4_measured_plus_declared}


def score_key(cells, shape, keyfn, u1=False, truth_key="edge_pass"):
    """Score a key against a truth.

    truth  = the rule run on QUOTES (mid) at the same bar clock, executed
             lambda minutes later at the ask/bid (edge_pass: 1 min; edge15_pass:
             15 min, the estate's own cache grain). A key's ACCEPT is judged on
             the bar verdict (fill at the decision close, last trades, book
             spread charged) unless u1, when it is judged at the first
             observable print (+15m) net of the spread; K3/K4 always are.
    false_pass        the key's verdict passes and there is no edge
    missed_edge       the key's verdict fails and there is an edge
    needless_require  the key asks for new data where the verdict it already
                      had equals the truth
    missed_tick_edge  (top gainers only) an edge a minute-by-minute bot takes
                      and the key neither finds nor asks data for
    """
    tally = {"false_pass": 0, "missed_edge": 0, "needless_require": 0, "require": 0,
             "rejudge": 0, "correct": 0, "n": 0, "missed_tick_edge": 0, "spread_flag": 0}
    judged_late = u1 or keyfn in (key3_measured, key4_measured_plus_declared)
    for c in cells:
        d = keyfn(shape, c["iv"], c)
        tally["n"] += 1
        if (c["rho_hat"] or 0.0) > RHO_LINE:
            tally["spread_flag"] += 1
        truth = c[truth_key]
        if d == "REQUIRE":
            tally["require"] += 1
            vb = c["d15_pass"] if judged_late else c["bar_pass"]
            if vb == truth and not (c.get("tick_pass") and not vb):
                tally["needless_require"] += 1
            else:
                tally["correct"] += 1
            continue
        eff = c["d15_pass"] if (judged_late or d == "REJUDGE") else c["bar_pass"]
        if d == "REJUDGE":
            tally["rejudge"] += 1
        if eff and not truth:
            tally["false_pass"] += 1
        elif (not eff) and truth:
            tally["missed_edge"] += 1
        else:
            tally["correct"] += 1
    # a tick-level edge is MISSED when, in a rep of a top-gainers world, no
    # interval cell either finds an edge (verdict passes on a true edge) or
    # asks for the finer data that would reach it
    by_rep = {}
    for c in cells:
        if c.get("tick_pass") is None:
            continue
        d = keyfn(shape, c["iv"], c)
        eff = c["d15_pass"] if (judged_late or d == "REJUDGE") else c["bar_pass"]
        hit = d == "REQUIRE" or (eff and c[truth_key])
        k = c["rep"]
        by_rep.setdefault(k, [False, False])
        by_rep[k][0] |= bool(c["tick_pass"])
        by_rep[k][1] |= hit
    tally["missed_tick_edge"] = sum(1 for t, h in by_rep.values() if t and not h)
    tally["tick_world_reps"] = sum(1 for t, h in by_rep.values() if t)
    return tally


def part_mc(workers, reps):
    jobs = []
    for w, W in WORLDS.items():
        for iv in W["intervals"]:
            for r in range(reps):
                jobs.append((w, iv, r))
    single = [j for j in jobs if WORLDS[j[0]]["kind"] == "single"]
    xs = [j for j in jobs if WORLDS[j[0]]["kind"] == "xs"]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_single_world_rep, single, chunksize=1))
    with ProcessPoolExecutor(min(workers, 24)) as ex:   # ~150 MB a process
        rows += list(ex.map(_xs_world_rep, xs, chunksize=1))
    for r in rows:
        r["declared_horizon_min"] = WORLDS[r["world"]].get("declared_horizon_min")
    out = {"reps": reps, "worlds": {}, "keys": {}, "keys_truth15": {}}
    for w, W in WORLDS.items():
        out["worlds"][w] = {"about": W["about"], "shape": W["shape"], "cells": {}}
        for iv in W["intervals"]:
            cs = [r for r in rows if r["world"] == w and r["iv"] == iv]
            ret = [c["retention"] for c in cs if c["retention"] is not None]
            e = {"bar_pass": float(np.mean([c["bar_pass"] for c in cs])),
                 "live_same_rule_pass": float(np.mean([c["live_same_pass"] for c in cs])),
                 "edge_pass_quotes_1min": float(np.mean([c["edge_pass"] for c in cs])),
                 "edge_pass_quotes_15min": float(np.mean([c["edge15_pass"] for c in cs])),
                 "d15_net_pass": float(np.mean([c["d15_pass"] for c in cs])),
                 "bar_verdict_right": float(np.mean([c["bar_pass"] == c["edge_pass"] for c in cs])),
                 "retention_median": float(np.median(ret)) if ret else None,
                 "rho_hat_median": float(np.median([c["rho_hat"] or 0 for c in cs])),
                 "bar_t_median": float(np.median([c["bar_t"] for c in cs])),
                 "edge_t_median": float(np.median([c["edge_t"] for c in cs])),
                 "d15_t_median": float(np.median([c["d15_t"] for c in cs]))}
            if W["kind"] == "xs":
                e["hindsight_pass"] = float(np.mean([c["hindsight_pass"] for c in cs]))
                e["tick_bot_pass"] = float(np.mean([c["tick_pass"] for c in cs]))
                e["tick_bot_mean_bps"] = float(np.median([c["tick_mean_bps"] or 0 for c in cs]))
                e["tick_bot_events_median"] = float(np.median([c["tick_events"] for c in cs]))
            for kn, kf in KEYS.items():
                e[kn] = score_key(cs, W["shape"], kf)
                if kn in ("K1_shape_only", "K2_shape_x_interval"):
                    e[kn + "+U1"] = score_key(cs, W["shape"], kf, u1=True)
            out["worlds"][w]["cells"][iv] = e
    for truth_key, dest in (("edge_pass", "keys"), ("edge15_pass", "keys_truth15")):
        for kn, kf in KEYS.items():
            for u1 in (False, True):
                if u1 and kn not in ("K1_shape_only", "K2_shape_x_interval"):
                    continue
                tot = {"false_pass": 0, "missed_edge": 0, "needless_require": 0, "require": 0,
                       "rejudge": 0, "correct": 0, "n": 0, "missed_tick_edge": 0, "spread_flag": 0,
                       "tick_world_reps": 0}
                for w, W in WORLDS.items():
                    cs = [r for r in rows if r["world"] == w]
                    t = score_key(cs, W["shape"], kf, u1=u1, truth_key=truth_key)
                    for k in tot:
                        tot[k] += t[k]
                out[dest][kn + ("+U1" if u1 else "")] = tot
    # plants
    out["plants"] = {
        "hindsight_top_gainers": {f"{w}@{iv}": out["worlds"][w]["cells"][iv]["hindsight_pass"]
                                  for w in ("B_top_gainers", "B2_fast_gainers")
                                  for iv in WORLDS[w]["intervals"]},
        "expect": "hindsight pass rate near 1.0 in every interval (RED as required)",
    }
    return out, rows


# ---------------------------------------------------------------------------
# CENSUS — the 14 passes and 16 families x 5 intervals
# ---------------------------------------------------------------------------

LOOP_FAMILY_SHAPE = {
    # shape-family-map-1's six loop targets (reverse lookup) ...
    "ts_momentum": "trend", "stretch_reversion": "stretch", "seasonality": "calendar",
    "rsi_reversion": "oscillator_extreme", "breakout": "breakout", "ma_cross": "ma_cross",
    # ... and the ten widened families' shapes as loop_background.KU_HYPS
    # already declares them (a second owner; see the note)
    "ma_crossover": "ma_cross", "stoch_rsi": "oscillator_extreme",
    "bollinger_squeeze": "breakout", "macd": "ma_cross", "hull_ma": "ma_cross",
    "log_corridor": "stretch", "vcp": "breakout", "divergence": "stretch",
    "dead_cat": "stretch", "martingale_dca": "stretch",
}
TURNOVER = {"ts_momentum": 0.0176, "stretch_reversion": 0.0207, "seasonality": 0.0483,
            "rsi_reversion": 0.0125, "breakout": 0.0271, "ma_cross": 0.0221,
            "ma_crossover": 0.0054, "stoch_rsi": 0.0743, "bollinger_squeeze": 0.0153,
            "macd": 0.0827, "hull_ma": 0.1079, "log_corridor": 0.0024, "vcp": 0.0215,
            "divergence": 0.0334, "dead_cat": 0.0084, "martingale_dca": 0.6464}


def part_census(r1):
    A = json.load(open(REPO / "artifacts" / "cl39_data_gate_2026-10-09" / "A_passes_shadow.json"))
    L = json.load(open(REPO / "artifacts" / "data_requirements_2026-10-08" / "bar_latency_real.json"))
    voided = {("MXNZAR.FOREX", "stretch_reversion"), ("MXNZAR.FOREX", "stoch_rsi")}
    passes = []
    for c in A["cells"]:
        fam = c["family"]
        shape = LOOP_FAMILY_SHAPE[fam]
        sh = shape if shape in K2_FLOOR else "trend"
        ret = c.get("retention_next_open") or c.get("retention_d1")
        cell = {"rho_hat": c.get("rho_noise_share") or 0.0, "bar_pass": True, "retention": ret}
        row = {"instrument": c["instrument"], "family": fam, "shape": shape, "interval": "1d",
               "void": (c["instrument"], fam) in voided, "rho": c.get("rho_noise_share"),
               "retention": ret,
               "retention_basis": ("next open" if c.get("retention_next_open") else "one whole day later")}
        for kn, kf in KEYS.items():
            row[kn] = kf(sh, "1d", cell)
        passes.append(row)
    live = [p for p in passes if not p["void"]]
    pass_summary = {kn: {d: sum(1 for p in live if p[kn] == d) for d in ("ACCEPT", "REJUDGE", "REQUIRE")}
                    for kn in KEYS}
    # 16 x 5: expected delay loss d/H with d = one 15m cache step: hold H in
    # bars ~ 1/flips (mean bars between position changes)
    fam_rows = []
    for fam, f in TURNOVER.items():
        shape = LOOP_FAMILY_SHAPE[fam]
        sh = shape if shape in K2_FLOOR else "trend"
        r = {"family": fam, "shape": shape, "turnover_flips_per_bar": f,
             "bias_sign": ("toward pass (bounce manufactures reversion)" if shape in REVERSION_SHAPES
                           else ("none (calendar)" if shape == "calendar" else "against pass (bounce masks continuation)"))}
        for iv, mins in INTERVAL_MIN.items():
            H_min = mins / f
            r[f"{iv}_hold_hours"] = round(H_min / 60, 2)
            r[f"{iv}_expected_delay_loss"] = round(min(1.0, 15.0 / H_min), 4)
            r[f"{iv}_K1"] = key1_shape_only(sh, iv, {})
            r[f"{iv}_K2"] = key2_shape_interval(sh, iv, {})
        fam_rows.append(r)
    # measured retention on the 6-instrument real grid (2026-10-08 artefact)
    meas = {}
    for row in L["intraday_rows"]:
        g0, g15 = row.get("gross_d0_sharpe"), row.get("gross_k15m_sharpe")
        if g0 is None or g15 is None or g0 <= 0.3:
            continue
        k = f"{row['family']}@{row['interval']}"
        meas.setdefault(k, []).append(g15 / g0)
    meas_s = {k: {"n_cells_gross_sr_over_0.3": len(v), "retention_median": float(np.median(v)),
                  "share_below_line": float(np.mean(np.array(v) < RETENTION_LINE))}
              for k, v in sorted(meas.items())}
    return {"passes": passes, "pass_summary_non_void": pass_summary, "families": fam_rows,
            "measured_retention_6_instruments": meas_s,
            "r1_summary": r1["summary"] if r1 else None}


# ---------------------------------------------------------------------------


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", default="all", choices=("all", "real", "mc", "census"))
    ap.add_argument("--recorded-on", required=True)
    ap.add_argument("--reps", type=int, default=60)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 4))
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    r1 = None
    if a.part in ("all", "real", "census"):
        p = OUT / "r1_noise_share.json"
        if a.part == "census" and p.exists():
            r1 = json.load(open(p))
        else:
            r1 = part_r1(a.workers)
            r1["recorded_on"] = a.recorded_on
            json.dump(r1, open(p, "w"), indent=1)
            print("R1", json.dumps(r1["summary"], indent=1))
    if a.part in ("all", "real"):
        r2 = part_r2()
        r2["recorded_on"] = a.recorded_on
        json.dump(r2, open(OUT / "r2_top_gainers_real.json", "w"), indent=1)
        print("R2", json.dumps({k: v for k, v in r2.items() if k != "cells"}, indent=1))
        for c in r2["cells"]:
            print(json.dumps(c))
    if a.part in ("all", "mc"):
        mc, rows = part_mc(a.workers, a.reps)
        mc["recorded_on"] = a.recorded_on
        mc["seed"] = SEED
        blob = json.dumps(mc, indent=1, sort_keys=True)
        mc["sha1"] = hashlib.sha1(blob.encode()).hexdigest()[:8]
        json.dump(mc, open(OUT / "mc_keys.json", "w"), indent=1, sort_keys=True)
        print("MC", json.dumps(mc, indent=1))
    if a.part in ("all", "census"):
        cen = part_census(r1)
        cen["recorded_on"] = a.recorded_on
        json.dump(cen, open(OUT / "census.json", "w"), indent=1)
        print("CENSUS pass summary", json.dumps(cen["pass_summary_non_void"], indent=1))
        for p in cen["passes"]:
            print(json.dumps(p))
        print(json.dumps(cen["measured_retention_6_instruments"], indent=1))


if __name__ == "__main__":
    main()
