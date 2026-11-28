"""BREAK-TEST: does a bar-close fill let a latency-sensitive shape pass the judge?

READ-ONLY with respect to the estate. Writes only under
`artifacts/data_requirements_2026-10-08/`. Deterministic: every random draw
comes from `numpy.random.default_rng(SEED + offset)`; no wall clock is read in
any computation (the run stamp in the artefact is the `--recorded-on` argument).

THE FILL CONVENTION UNDER TEST (read from the code, not assumed)
================================================================
`scripts/run_specifications.py::single_returns`:

    for i in range(WARMUP, len(s)):
        pos = fn(s, i, params, pos)          # rule reads s[..i], i.e. close i
        seq[i] = pos
    ...
    held = positions[t].get(i - 1, 0)
    r = math.log(s[i][1] / s[i - 1][1]) if held else 0.0
    if positions[t].get(i, 0) != held:
        r -= cost / 2

So a position DECIDED on close i is held over close i -> close i+1: the signal
is filled AT THE SAME CLOSE IT WAS COMPUTED FROM (zero latency). The creation
loop calls exactly this function (`scripts/loop_background.py`, the cell walk:
`net = rs.single_returns({sym: series}, family, candidate, cost)`), and its own
comment records it: "decide at i-1, earn at i".

PARTS
=====
real  : the loop's own families (EFFECTS, GRID candidate) on cached series,
        net returns with the fill delayed by k fine (15m) steps or d bars, and
        next-open fills on daily ohlcv. Costs resolved the way the loop does.
mc    : planted-truth Monte Carlo on a 1-minute grid: fast alpha, slow alpha,
        bid-ask bounce; a shuffle plant (must read nominal) and a look-ahead
        plant (must go RED under the delay-aware gate).

Usage:  py -3.14 scripts/mc_bar_latency_edge.py --part all --recorded-on 2026-10-08
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO))

import run_specifications as rs  # noqa: E402

OUT = REPO / "artifacts" / "data_requirements_2026-10-08"
CACHE = REPO / "data" / "cache"
SEED = 20261008

#: The loop's families, copied by NAME from loop_background.EFFECTS (read at
#: run time below; this tuple is only the fallback if the import fails).
FAMILIES = ("ts_momentum", "stretch_reversion", "seasonality", "rsi_reversion",
            "breakout", "ma_cross", "ma_crossover", "stoch_rsi",
            "bollinger_squeeze", "macd", "hull_ma", "log_corridor", "vcp",
            "divergence", "dead_cat", "martingale_dca")

BAR_MIN = {"15m": 15, "1h": 60, "4h": 240, "8h": 480, "1d": 1440}
INTRADAY_SYMBOLS = ("BTC-USD.CC", "ETH-USD.CC", "SOL-USD.CC",
                    "CHFZAR.FOREX", "MXNZAR.FOREX", "AMD.US")
#: Fine window for the intraday part: the last 730 calendar days of the 15m
#: cache. CHOSEN A PRIORI: long enough that a 1d bar resampled from it has
#: 730 bars (> WARMUP 252), short enough that 16 families x 15m bars run.
FINE_DAYS = 730


# --------------------------------------------------------------------- io
def load_close(path: Path):
    out = []
    with path.open(encoding="utf-8") as fh:
        next(fh)
        for line in fh:
            parts = line.rstrip("\n").split(",")
            if len(parts) < 2 or not parts[1]:
                continue
            try:
                v = float(parts[1])
            except ValueError:
                continue
            if v > 0:
                out.append((parts[0], v))
    return out


def load_ohlcv(path: Path):
    out = {}
    with path.open(encoding="utf-8") as fh:
        head = next(fh).strip().split(",")
        ix = {k: i for i, k in enumerate(head)}
        for line in fh:
            p = line.strip().split(",")
            try:
                o, c, a = (float(p[ix["open"]]), float(p[ix["close"]]),
                           float(p[ix["adjusted_close"]]))
            except (ValueError, IndexError):
                continue
            if o > 0 and c > 0 and a > 0:
                out[p[0]] = (o * a / c, a)      # adjusted open, adjusted close
    return out


def cache_file(sym: str, iv: str) -> Path:
    return CACHE / f"{sym.replace('.', '_')}_{iv}.csv"


def _minutes(ts: str) -> int:
    fmt = "%Y-%m-%d %H:%M" if " " in ts else "%Y-%m-%d"
    return int(datetime.strptime(ts, fmt).timestamp() // 60)


# ------------------------------------------------------------------ costs
def loop_costs(symbols, run_on: str):
    """Resolve each symbol's round-trip cost EXACTLY as the creation loop's
    cell preparation does: the published per-instrument block if one
    resolves, else CLASS_COST[class], else DEFAULT_COST."""
    import yaml
    import loop_background as lb
    from adaptive_apex.prospecting.cost_coverage import resolve_block_for_symbol
    uni = yaml.safe_load((REPO / "config" / "instrument_universe.yaml")
                         .read_text(encoding="utf-8"))
    cls_of, via = {}, {}
    for cls, rows in (uni or {}).items():
        if isinstance(rows, list):
            for r in rows:
                if isinstance(r, dict) and r.get("symbol"):
                    cls_of[r["symbol"]] = cls
                    via[r["symbol"]] = r.get("trade_via")
    blocks = lb.cost_blocks_for(run_on)
    out = {}
    for s in symbols:
        blk = resolve_block_for_symbol(blocks, symbol=s,
                                       trade_via=via.get(s)).block
        if blk is not None and blk.get("round_trip") is not None:
            out[s] = (float(blk["round_trip"]), "block:" + str(blk["source"]))
        else:
            c = cls_of.get(s)
            if c is None and s.endswith(".FOREX"):
                c = "forex"     # the loop's `cls` for a forex row; this
                # symbol sits in a machine-merged file, not the hand yaml
            if c is None and s.endswith(".CC"):
                c = "crypto"
            out[s] = (lb.CLASS_COST.get(c, lb.DEFAULT_COST),
                      f"class_interim:{c}")
    fams = tuple(f for _, f in lb.EFFECTS)
    return out, fams


# ------------------------------------------------------------ positions
def positions(series, family, params):
    rs._ema.__defaults__[0].clear()     # _ema caches by id(series)
    fn = rs.SINGLE[family]
    p = np.zeros(len(series), dtype=np.int8)
    pos = 0
    for i in range(rs.WARMUP, len(series)):
        pos = fn(series, i, params, pos)
        p[i] = 1 if pos else 0
    return p


def fine_returns(logf, end_idx, p, cost, start_j, lag_fine=None, lag_bars=None):
    """Strategy log returns on the fine grid. Bar b's position becomes
    effective at fine step end_idx[b] + lag_fine, or at end_idx[b + lag_bars].
    pos[j] is held over fine step j -> j+1; cost/2 per position change."""
    nb = len(end_idx)
    if lag_bars is not None:
        eff = np.full(nb, np.iinfo(np.int64).max, dtype=np.int64)
        if lag_bars < nb:
            eff[:nb - lag_bars] = end_idx[lag_bars:]
    else:
        eff = end_idx + lag_fine
    F = len(logf)
    j = np.arange(start_j - 1, F - 1)
    b = np.searchsorted(eff, j, side="right") - 1
    pos = np.where(b >= 0, p[np.clip(b, 0, nb - 1)], 0).astype(float)
    r = np.diff(logf)[start_j - 1:]
    strat = pos * r
    turns = np.abs(np.diff(pos))
    strat = strat[1:] - turns * cost / 2
    return strat


def sharpe(x, per_year):
    if len(x) < 3:
        return None
    sd = float(np.std(x, ddof=1))
    if sd == 0:
        return 0.0
    return float(np.mean(x) / sd * math.sqrt(per_year))


# ------------------------------------------------------------- part real
def _intraday_job(args):
    sym, cost, fams = args
    path = cache_file(sym, "15m")
    if not path.exists():
        return {"symbol": sym, "absent": str(path.name)}
    fine = load_close(path)
    mins = np.array([_minutes(t) for t, _ in fine], dtype=np.int64)
    keep = mins >= mins[-1] - FINE_DAYS * 1440
    fine = [x for x, k in zip(fine, keep) if k]
    mins = mins[keep]
    logf = np.log(np.array([v for _, v in fine]))
    years = (mins[-1] - mins[0]) / (365.25 * 1440)
    rows = []
    for iv, bm in BAR_MIN.items():
        bucket = mins // bm
        last = np.r_[np.nonzero(np.diff(bucket))[0], len(bucket) - 1]
        end_idx = last.astype(np.int64)
        bars = [fine[i] for i in end_idx]
        if len(bars) < rs.WARMUP + 100:
            rows.append({"symbol": sym, "interval": iv, "skipped":
                         f"{len(bars)} bars < WARMUP+100"})
            continue
        start_j = int(end_idx[rs.WARMUP]) + 1
        per_year = (len(logf) - start_j) / ((mins[-1] - mins[start_j - 1])
                                            / (365.25 * 1440))
        for fam in fams:
            params = rs.GRIDS[fam][1]
            p = positions(bars, fam, params)
            flips = int(np.abs(np.diff(p[rs.WARMUP:].astype(int))).sum())
            res = {"symbol": sym, "interval": iv, "family": fam,
                   "bars": len(bars), "flips": flips, "cost_rt": cost}
            for tag, c in (("net", cost), ("gross", 0.0)):
                variants = {
                    "d0": fine_returns(logf, end_idx, p, c, start_j, lag_fine=0),
                    "k15m": fine_returns(logf, end_idx, p, c, start_j,
                                         lag_fine=1),
                    "d1": fine_returns(logf, end_idx, p, c, start_j,
                                       lag_bars=1),
                    "d2": fine_returns(logf, end_idx, p, c, start_j,
                                       lag_bars=2)}
                for k, x in variants.items():
                    res[f"{tag}_{k}_sharpe"] = sharpe(x, per_year)
                    res[f"{tag}_{k}_annret"] = float(np.mean(x) * per_year)
            if iv == "1h" and fam == fams[0]:
                # equivalence check against the estate's own function
                ref = rs.single_returns({sym: bars}, fam, params, cost)
                mine = fine_returns(logf, end_idx, p, cost, start_j, lag_fine=0)
                res["equiv_check"] = {"single_returns_sum": float(sum(ref)),
                                      "fine_d0_sum": float(mine.sum())}
            rows.append(res)
    return {"symbol": sym, "rows": rows}


def _daily_job(args):
    sym, fam, cost = args
    s = load_close(cache_file(sym, "daily"))
    params = rs.GRIDS[fam][1]
    p = positions(s, fam, params)
    logc = np.log(np.array([v for _, v in s]))
    end_idx = np.arange(len(s), dtype=np.int64)
    start_j = rs.WARMUP + 1
    ref = rs.single_returns({sym: s}, fam, params, cost)
    out = {"symbol": sym, "family": fam, "cost_rt": cost, "bars": len(s),
           "first": s[0][0], "last": s[-1][0]}
    for d in (0, 1, 2):
        x = fine_returns(logc, end_idx, p, cost, start_j, lag_bars=d) \
            if d else fine_returns(logc, end_idx, p, cost, start_j, lag_fine=0)
        out[f"d{d}_sharpe"] = sharpe(x, 252)
        out[f"d{d}_annret"] = float(np.mean(x) * 252)
    out["single_returns_sharpe"] = sharpe(np.array(ref), 252)
    oh = cache_file(sym, "ohlcv")
    if oh.exists():
        o = load_ohlcv(oh)
        idx = [i for i in range(rs.WARMUP, len(s) - 1)
               if s[i][0] in o and s[i + 1][0] in o]
        if len(idx) > 200:
            same, nxt, prevp = [], [], 0
            for i in idx:
                pi, pim = int(p[i]), int(p[i - 1])
                c_i = o[s[i][0]][1]
                o_n, c_n = o[s[i + 1][0]]
                # close fill (d0) on the ohlcv's own adjusted closes
                same.append(pi * math.log(c_n / c_i)
                            - (cost / 2 if pi != pim else 0.0))
                # next-open fill: the gap still belongs to the OLD position
                nxt.append(pim * math.log(o_n / c_i) + pi * math.log(c_n / o_n)
                           - (cost / 2 if pi != pim else 0.0))
            out["ohlcv_d0_sharpe"] = sharpe(np.array(same), 252)
            out["next_open_sharpe"] = sharpe(np.array(nxt), 252)
            out["ohlcv_days"] = len(idx)
    return out


def part_real(run_on, workers):
    syms = sorted(set(INTRADAY_SYMBOLS))
    passes = [json.loads(l) for l in
              (REPO / "data" / "loop_state" / "bg_passes.jsonl")
              .read_text(encoding="utf-8").splitlines() if l.strip()]
    every_cell = sorted({(r["family"], r["instrument"]) for r in passes
                         if r.get("final_pass")})
    # F118 / CL-468, a section 46.3 repair (artifacts/f118_stale_gates_repair_prediction_2026-11-04.md):
    # the question here is what a fill delay does to a timing rule, so the leg reads the families GRIDS
    # carries and names the rest. A hold (`buy_and_hold`, route hold-premium) has no timing to delay.
    cells = [c for c in every_cell if c[0] in rs.GRIDS]
    skipped = sorted(set(every_cell) - set(cells))
    intervals = sorted({str(r.get("interval")) for r in passes})
    costs, fams = loop_costs(sorted(set(syms) | {i for _, i in cells}), run_on)
    with ProcessPoolExecutor(max_workers=workers) as ex:
        intra = list(ex.map(_intraday_job,
                            [(s, costs[s][0], fams) for s in syms]))
        daily = list(ex.map(_daily_job,
                            [(i, f, costs[i][0]) for f, i in cells]))
    rows = [r for blk in intra for r in blk.get("rows", [])
            if "family" in r]
    summ = {}
    for iv in BAR_MIN:
        for tag in ("net", "gross"):
            rr = [r for r in rows if r["interval"] == iv]
            pos0 = [r for r in rr if (r[f"{tag}_d0_sharpe"] or 0) > 0]
            summ[f"{iv}_{tag}"] = {
                "cells": len(rr),
                "positive_d0": len(pos0),
                "positive_d0_not_k15m": sum(
                    1 for r in pos0 if (r[f"{tag}_k15m_sharpe"] or 0) <= 0),
                "positive_d0_not_d1": sum(
                    1 for r in pos0 if (r[f"{tag}_d1_sharpe"] or 0) <= 0),
                "median_dSharpe_k15m": _med([r[f"{tag}_k15m_sharpe"]
                                             - r[f"{tag}_d0_sharpe"]
                                             for r in rr]),
                "median_dSharpe_d1": _med([r[f"{tag}_d1_sharpe"]
                                           - r[f"{tag}_d0_sharpe"]
                                           for r in rr]),
                "median_dSharpe_d2": _med([r[f"{tag}_d2_sharpe"]
                                           - r[f"{tag}_d0_sharpe"]
                                           for r in rr]),
                "mean_dSharpe_d1": _mean([r[f"{tag}_d1_sharpe"]
                                          - r[f"{tag}_d0_sharpe"]
                                          for r in rr]),
                "traded_cells": sum(1 for r in rr if r["flips"] >= 20),
                "median_dSharpe_d1_traded": _med(
                    [r[f"{tag}_d1_sharpe"] - r[f"{tag}_d0_sharpe"]
                     for r in rr if r["flips"] >= 20]),
                "median_dSharpe_k15m_traded": _med(
                    [r[f"{tag}_k15m_sharpe"] - r[f"{tag}_d0_sharpe"]
                     for r in rr if r["flips"] >= 20]),
            }
    fam_summ = {}
    for fam in fams:
        for iv in BAR_MIN:
            rr = [r for r in rows if r["interval"] == iv and r["family"] == fam]
            if rr:
                fam_summ[f"{fam}@{iv}"] = {
                    "gross_d0": _med([r["gross_d0_sharpe"] for r in rr]),
                    "gross_k15m": _med([r["gross_k15m_sharpe"] for r in rr]),
                    "gross_d1": _med([r["gross_d1_sharpe"] for r in rr]),
                    "net_d0": _med([r["net_d0_sharpe"] for r in rr]),
                    "net_d1": _med([r["net_d1_sharpe"] for r in rr])}
    surv = [d for d in daily if (d["d1_sharpe"] or 0) > 0]
    return {"intervals_in_passes": intervals, "costs": costs,
            "families": list(fams), "intraday_rows": rows,
            "intraday_summary": summ, "family_interval_medians": fam_summ,
            "absent": [b for b in intra if "absent" in b],
            "passing_cells": daily,
            "skipped_not_timing": skipped,
            "passing_cells_summary": {
                "cells": len(daily),
                "d1_sharpe_positive": len(surv),
                "d1_retains_half": sum(
                    1 for d in daily if d["d0_sharpe"] and d["d1_sharpe"]
                    and d["d1_sharpe"] >= 0.5 * d["d0_sharpe"]),
                "next_open_positive": sum(
                    1 for d in daily if (d.get("next_open_sharpe") or 0) > 0),
                "with_ohlcv": sum(1 for d in daily if "next_open_sharpe" in d)}}


def _mean(xs):
    xs = [x for x in xs if x is not None and not math.isnan(x)]
    return float(np.mean(xs)) if xs else None


def _med(xs):
    xs = [x for x in xs if x is not None and not math.isnan(x)]
    return float(np.median(xs)) if xs else None


# --------------------------------------------------------------- part mc
SIG_MIN = 5e-4          # 5 bps per minute (a priori, crypto-like: ~1.9%/day)
COST_MC = 4e-4          # 4 bps round trip (the loop's forex class interim)
LIVE_LAT = 1            # live signal-to-fill latency, minutes (A PRIORI)
N_BARS = 1000           # evaluated bars per path
T_PASS = 1.96           # one-sided t on net bar returns (proxy for the judge)
BARS_GRID = (15, 60, 240, 480, 1440)
HL_GRID = (0.5, 2, 8, 30, 120, 480, 2880)    # alpha half-life, minutes
KAPPA = 1.0             # cumulative drift per unit news shock, in SIG_MIN


def _ar1(e, phi):
    from scipy.signal import lfilter
    return lfilter([1.0], [1.0, -phi], e)


def alpha_path(rng, m, h, n_bars):
    """1-minute returns with a drift mu_t = phi mu_{t-1} + q e_t; the return
    over minute t+1 is mu_t + noise. mu_t is the observable signal."""
    T = (n_bars + 3) * m + 64
    phi = 2.0 ** (-1.0 / h)
    q = KAPPA * SIG_MIN * (1 - phi)          # total future drift of a shock
    mu = _ar1(q * rng.standard_normal(T), phi)
    r = np.empty(T)
    r[0] = SIG_MIN * rng.standard_normal()
    r[1:] = mu[:-1] + SIG_MIN * rng.standard_normal(T - 1)
    return mu, r


def bar_strategy(mu, r, m, lag, cost, n_bars, signal=None):
    """Position decided at each bar close from the signal, effective `lag`
    minutes later; net return per bar (cost/2 per change)."""
    T = len(r)
    ends = np.arange(m - 1, m * (n_bars + 2), m)          # minute of close
    sig = (mu[ends] > 0).astype(float) if signal is None else signal
    eff = ends + lag
    j = np.arange(ends[0], ends[n_bars] + m)
    b = np.searchsorted(eff, j, side="right") - 1
    pos = np.where(b >= 0, sig[np.clip(b, 0, len(sig) - 1)], 0.0)
    rr = r[j + 1] if j[-1] + 1 < T else np.r_[r[j[:-1] + 1], 0.0]
    strat = pos * rr
    strat[1:] -= np.abs(np.diff(pos)) * cost / 2
    per_bar = strat[: n_bars * m].reshape(n_bars, m).sum(axis=1)
    return per_bar


def tstat(x):
    sd = np.std(x, ddof=1)
    return 0.0 if sd == 0 else float(np.mean(x) / sd * math.sqrt(len(x)))


def _mc_alpha_cell(args):
    m, h, seeds = args
    rng = np.random.default_rng(SEED + int(m * 10007 + h * 131))
    res = {"bar_min": m, "half_life_min": h, "seeds": seeds}
    pass_d0 = pass_k15 = pass_d1 = 0
    live_means = []
    for s in range(seeds):
        mu, r = alpha_path(rng, m, h, N_BARS)
        d0 = bar_strategy(mu, r, m, 0, COST_MC, N_BARS)
        live = bar_strategy(mu, r, m, LIVE_LAT, COST_MC, N_BARS)
        k15 = bar_strategy(mu, r, m, 15, COST_MC, N_BARS)
        d1 = bar_strategy(mu, r, m, m, COST_MC, N_BARS)
        pass_d0 += tstat(d0) > T_PASS
        pass_k15 += tstat(k15) > T_PASS
        pass_d1 += tstat(d1) > T_PASS
        live_means.append(float(np.mean(live)))
    # TRUTH: extra live-only paths so the sign of the live edge is resolved
    for s in range(3 * seeds):
        mu, r = alpha_path(rng, m, h, N_BARS)
        live_means.append(float(np.mean(
            bar_strategy(mu, r, m, LIVE_LAT, COST_MC, N_BARS))))
    seeds_truth = len(live_means)
    live_mean = float(np.mean(live_means))
    live_se = float(np.std(live_means, ddof=1) / math.sqrt(seeds_truth))
    res.update({"pass_rate_barclose": pass_d0 / seeds,
                "pass_rate_fill_plus15m": pass_k15 / seeds,
                "pass_rate_fill_plus1bar": pass_d1 / seeds,
                "live_mean_net_per_bar_bps": live_mean * 1e4,
                "live_se_bps": live_se * 1e4,
                "truth_live_edge_positive": live_mean - 2 * live_se > 0,
                "truth_live_edge_nonpositive": live_mean + 2 * live_se <= 0})
    return res


def _mc_bounce_cell(args):
    m, spread, seeds = args
    rng = np.random.default_rng(SEED + 7 + int(m * 31 + spread * 1e6))
    nb = N_BARS + rs.WARMUP + 2
    out = {"bar_min": m, "spread_bps": spread * 1e4, "seeds": seeds}
    fams = {"reversal_1bar": None,
            "rsi_reversion": rs.GRIDS["rsi_reversion"][1],
            "stretch_reversion": rs.GRIDS["stretch_reversion"][1]}
    for fam, params in fams.items():
        p0 = p1 = pa = 0
        for s in range(seeds):
            mid = np.cumsum(SIG_MIN * math.sqrt(m) * rng.standard_normal(nb + 1))
            bounce = (spread / 2) * rng.choice((-1.0, 1.0), nb + 1)
            obs = mid + bounce                       # log observed close
            if params is None:
                sig = np.r_[0, (np.diff(obs) < 0).astype(float)]
            else:
                ser = [(str(i), float(math.exp(v))) for i, v in enumerate(obs)]
                sig = positions(ser, fam, params).astype(float)
            # d0: fill at the observed close the signal was computed from
            rb = np.diff(obs)
            sel = slice(rs.WARMUP, rs.WARMUP + N_BARS)
            held0 = sig[:-1]
            net0 = held0 * rb - np.r_[0, np.abs(np.diff(held0))] * COST_MC / 2
            # +1 sub-print: the next observed price carries an independent
            # bounce; model it as filling at close+1 bar's first print, i.e.
            # signal shifted one bar (fill at the next observed close).
            held1 = np.r_[0, sig[:-2]]
            net1 = held1 * rb - np.r_[0, np.abs(np.diff(held1))] * COST_MC / 2
            # all-in: the spread itself charged as cost (a block that
            # carries a spread term), still filled at the bounced close
            neta = held0 * rb - np.r_[0, np.abs(np.diff(held0))] * (
                COST_MC + spread) / 2
            p0 += tstat(net0[sel]) > T_PASS
            p1 += tstat(net1[sel]) > T_PASS
            pa += tstat(neta[sel]) > T_PASS
        out[fam] = {"pass_rate_barclose": p0 / seeds,
                    "pass_rate_fill_next_print": p1 / seeds,
                    "pass_rate_barclose_spread_charged": pa / seeds}
    return out


def _plants(seeds):
    rng = np.random.default_rng(SEED + 99)
    m, h = 60, 480
    shuf_pass, la_d0, la_d1, null_pass = 0, 0, 0, 0
    for s in range(seeds):
        mu, r = alpha_path(rng, m, h, N_BARS)
        # SHUFFLE: planted slow alpha, bar returns permuted against signals
        d0 = bar_strategy(mu, r, m, 0, 0.0, N_BARS)
        sig_bars = (mu[np.arange(m - 1, m * (N_BARS + 2), m)] > 0)[:N_BARS]
        bar_r = r[: (N_BARS) * m + m].reshape(-1, m)[1:N_BARS + 1].sum(axis=1)
        # FIRST RUN (recorded): the un-demeaned permutation read 0.05 against
        # nominal 0.025 and FAILED the plant -- a long/flat book times
        # permuted returns still earns frac_long x the path's realised drift,
        # which a permutation preserves. The timing null is the permutation
        # of DEMEANED returns (Masters' timing test), so that is the plant.
        perm = rng.permutation(bar_r - bar_r.mean())
        shuf_pass += tstat(sig_bars * perm) > T_PASS
        # NULL: no alpha at all
        z = SIG_MIN * rng.standard_normal(len(r))
        null_pass += tstat(bar_strategy(np.zeros_like(z), z, m, 0, 0.0, N_BARS,
                                         signal=(np.r_[0, np.diff(
                                             np.cumsum(z)[m - 1::m])] > 0)
                                         .astype(float))) > T_PASS
        # LOOK-AHEAD: position at close b = sign of the NEXT bar's return
        ends = np.arange(m - 1, m * (N_BARS + 2), m)
        csum = np.r_[0.0, np.cumsum(z)]
        nxt = csum[np.minimum(ends + m + 1, len(csum) - 1)] - csum[ends + 1]
        la = (nxt > 0).astype(float)
        la_d0 += tstat(bar_strategy(None, z, m, 0, COST_MC, N_BARS,
                                    signal=la)) > T_PASS
        la_d1 += tstat(bar_strategy(None, z, m, m, COST_MC, N_BARS,
                                    signal=la)) > T_PASS
    nominal = 1 - 0.5 * (1 + math.erf(T_PASS / math.sqrt(2)))
    se = math.sqrt(nominal * (1 - nominal) / seeds)
    return {
        "seeds": seeds, "nominal_rate": nominal,
        "shuffle_pass_rate": shuf_pass / seeds,
        "shuffle_reads_nominal": abs(shuf_pass / seeds - nominal) <= 3 * se,
        "null_pass_rate": null_pass / seeds,
        "null_reads_nominal": abs(null_pass / seeds - nominal) <= 3 * se,
        "lookahead_pass_barclose": la_d0 / seeds,
        "lookahead_pass_delayed_1bar": la_d1 / seeds,
        "lookahead_RED": (la_d0 / seeds > 0.9) and (la_d1 / seeds <= 0.10),
    }


def part_mc(workers, seeds):
    with ProcessPoolExecutor(max_workers=workers) as ex:
        alpha = list(ex.map(_mc_alpha_cell,
                            [(m, h, seeds) for m in BARS_GRID for h in HL_GRID]))
        bounce = list(ex.map(_mc_bounce_cell,
                             [(m, sp, max(seeds // 2, 20)) for m in BARS_GRID
                              for sp in (10e-4, 30e-4, 60e-4)]))
    plants = _plants(max(seeds * 4, 400))
    # false pass: bar-close backtest passes while live edge is NOT positive
    fp = {}
    for a in alpha:
        key = f"m{a['bar_min']}_h{a['half_life_min']}"
        fp[key] = {
            "live_edge": ("POS" if a["truth_live_edge_positive"] else
                          "NONPOS" if a["truth_live_edge_nonpositive"] else
                          "UNRESOLVED"),
            "barclose": a["pass_rate_barclose"],
            "plus15m": a["pass_rate_fill_plus15m"],
            "plus1bar": a["pass_rate_fill_plus1bar"]}
    return {"params": {"SIG_MIN": SIG_MIN, "COST_MC": COST_MC,
                       "LIVE_LAT_min": LIVE_LAT, "N_BARS": N_BARS,
                       "T_PASS": T_PASS, "KAPPA": KAPPA, "SEED": SEED},
            "alpha_cells": alpha, "grid": fp, "bounce_cells": bounce,
            "plants": plants}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=("real", "mc", "all"), default="all")
    ap.add_argument("--recorded-on", required=True)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--seeds", type=int, default=100)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.part in ("real", "all"):
        real = part_real(a.recorded_on, a.workers)
        real["recorded_on"] = a.recorded_on
        (OUT / "bar_latency_real.json").write_text(
            json.dumps(real, indent=1, default=str), encoding="utf-8")
        print(json.dumps({"intervals_in_passes": real["intervals_in_passes"],
                          "costs": real["costs"],
                          "intraday_summary": real["intraday_summary"],
                          "passing": real["passing_cells_summary"]},
                         indent=1, default=str))
    if a.part in ("mc", "all"):
        mc = part_mc(a.workers, a.seeds)
        mc["recorded_on"] = a.recorded_on
        (OUT / "bar_latency_mc.json").write_text(
            json.dumps(mc, indent=1, default=str), encoding="utf-8")
        print(json.dumps({"grid": mc["grid"], "plants": mc["plants"],
                          "bounce": mc["bounce_cells"]}, indent=1,
                         default=str))
        if not mc["plants"]["lookahead_RED"]:
            print("PLANT FAILURE: look-ahead did not go RED")
            return 2
        if not mc["plants"]["shuffle_reads_nominal"]:
            print("PLANT FAILURE: shuffle did not read nominal")
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
