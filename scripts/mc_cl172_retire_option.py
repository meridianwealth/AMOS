r"""CL-172 — the per-strategy ladder: re-key, retire, or leave? Option (2)
relies on the FORWARD stage catching dead edges; this measures whether it
does. Research record; read by nothing; decides nothing; wires nothing.

    py -3.14 scripts/mc_cl172_retire_option.py [--paths 500]

Writes only under artifacts/cl172_2026-10-09/.

THE GAP THIS CLOSES (before CL-172 goes to Hussain). Addendum 671 measured
the ladder (addendum 151) and L-derived per-strategy limits, but option (2)
— retire the per-strategy ladder in favour of the book ladder plus the
forward stage — leans on two forward channels whose DETECTION POWER for a
dead edge was never measured against them:
  * R-CL-16's stop-out as a RETIREMENT trigger, as built in
    `testing/forward_judge.judge_one` via `testing/stopout_distance.
    stopout_for_leg`: the limit is RE-FITTED on the leg's own forward
    equity path every cycle; measured only above 30 informative steps and
    100 steps; `drawdown_limit.calculate` REFUSES a non-positive mean.
  * T-R14's fresh-data edge check, as built in `research/forward_edge_check.
    edge_state`: block means of 3x the rule's median hold, >= 10 blocks,
    Robbins' anytime-valid bound, ABSENT iff upper bound < break-even (the
    all-in round trip at the deployed size x trades per bar — CL-65
    decision 3, ratified 2026-10-09), lag-1 inflation capped at rho 0.5.

THE OPTIONS, all on the SAME paths (paired):
  NOTHING  no throttle of any kind (reference for growth)
  NONE     the ratified book ladder only (1/2 at 15%, 1/4 at 22.5%, 0 at L=30%)
  A_R0     (a) today's ladder, keyed to each strategy's own R-CL-16 limit, + book
  B_R1     (b) ladder re-keyed to L/N, + book
  B_R2     (b) ladder re-keyed to L/sqrt(N_eff), + book
  B_R3     (b) ladder re-keyed to Euler-CED, + book
  E_FROZEN R-CL-16's DEV limit as a pure retirement (no rungs), + book — what
           the stop-out alone would catch if it were not re-fitted forward
  C        no per-strategy ladder, NO book ladder; retire on the forward
           stop-out (as built) OR T-R14 ABSENT (as built)
  D        C + the book ladder
  D_PRICED D with T-R14 able to price every cell (five of eleven have no
           registry schedule today and read UNDECIDED for ever) — a
           counterfactual, labelled
  ORACLE   T-R14 whose fresh window starts AT THE DEATH — HINDSIGHT, a bound
           on what any window choice could give, never an option

DATA AND WORLDS: exactly addendum 671's (`scripts/mc_per_strategy_limits.py`,
imported, not re-implemented): the 11 passed daily cells net of the loop's
default cost, aligned on common weekdays, DEMEANED; budgets, weights, dev
holding periods, trade rates and dev lag-1 fitted on the FIRST half
(2004-10-08..2015-09-01); worlds from the SECOND half only, stationary block
bootstrap of whole rows (mean block 17). Seeds 20261009 and 20261010 (671's).
Horizon FIVE years (671: three); 3-year figures are reported beside.

PLANTED TYPES (per strategy, a priori): REAL net Sharpe +0.5 throughout;
NULL 0; BROKEN +0.5 for one year then -0.5 (671's dead edge that bleeds);
DEAD0 +0.5 for one year, then its GROSS edge is zero, so it pays its own
all-in cost (registry, at the deployed size; the median of the six priced
cells for the five unpriced — stated) — the commonest way an edge dies.
The planted series is read as NET OF ALL-IN COST, so T-R14's comparison
(gross mean + hw < all-in x trades per bar) is exactly (net mean + hw < 0).
Mixes: 27% and 50% non-real, the non-real split equally three ways.

R24 plants (each must go RED):
  --plant-lookahead  T-R14 told the death date (the ORACLE window) must
                     catch more than the built check — invariant O
  --plant-iid        the closed-form re-implementation must agree with
                     `drawdown_limit.calculate` on sampled prefixes; a
                     perturbed z must disagree — invariant V
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import time
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_per_strategy_limits as psl  # noqa: E402  (addendum 671's harness)
from adaptive_apex.research import forward_edge_check as fe  # noqa: E402
from adaptive_apex.research.drawdown_limit import (  # noqa: E402
    calculate, DrawdownLimitMisuse, MAX_HORIZON_BARS, _norm_ppf)
from adaptive_apex.testing.stopout_distance import (  # noqa: E402
    stopout_for_leg, RESAMPLER_MIN_PERIODS)
from adaptive_apex.testing.dynamic_envelope import MIN_FORWARD_OBS  # noqa: E402
from adaptive_apex.testing.cost_dial import resolve_cost_dial, CostDial  # noqa: E402

OUT = REPO / "artifacts" / "cl172_2026-10-09"
SEEDS = (20261009, 20261010)
L = psl.L
YEAR = 252
H = 5 * YEAR
DEATH = YEAR
VENUE_GBP = 10_000.0          # ruling C, addendum 665: GBP 10,000 a venue
ON = "2026-10-09"
CHECK_EVERY = 10              # stop-out cadence in bars (the tester is hourly; stated)
Z = _norm_ppf(1.0 - 0.95)


def _retry(fn, *a, **k):
    """The tree is shared with other sessions whose jobs spike the machine's
    commit charge; a failed small allocation is waited out, never skipped."""
    for i in range(60):
        try:
            return fn(*a, **k)
        except MemoryError:
            time.sleep(20)
    return fn(*a, **k)


# ------------------------------------------------------------------ inputs

def held_masks(names, dates):
    """The rule's position HELD over each common date (rs.single_returns'
    own accumulation: bar i's return is earned by the position at i-1)."""
    import scripts.run_specifications as rs
    out = []
    for n in names:
        inst, fam = n.split("|")
        p = REPO / "data" / "cache" / f"{inst.replace('.', '_')}_daily.csv"
        ser = [(a, float(b)) for a, b in (l.split(",")[:2] for l in
               p.read_text(encoding="utf-8").splitlines()[1:]) if b and float(b) > 0]
        fn, params = rs.SINGLE[fam], rs.GRIDS[fam][1]
        pos, seq = 0, {}
        for i in range(rs.WARMUP, len(ser)):
            pos = fn(ser, i, params, pos)
            seq[i] = pos
        held = {ser[i][0]: int(bool(seq.get(i - 1, 0))) for i in range(rs.WARMUP, len(ser))}
        out.append([held.get(d, 0) for d in dates])
    return np.array(out, dtype=np.int8).T


def dev_stats(Mf, RAWf):
    """Per cell, on the FIT half: completed runs, median hold, trades per
    bar, T-R14's block (BLOCK_MULT x median hold) and dev lag-1 of block
    means — `forward_edge_check.check`'s own arithmetic, reused."""
    rows = []
    dates = [str(i) for i in range(len(Mf))]
    for j in range(Mf.shape[1]):
        held = {d: int(Mf[i, j]) for i, d in enumerate(dates)}
        runs = fe.holding_lengths(held, dates)
        block = max(1, fe.BLOCK_MULT * int(round(statistics.median(runs)))) if runs else None
        rho = fe.lag1(fe.block_means(list(RAWf[:, j]), block)) if block else None
        rows.append({"trades": len(runs), "median_hold": (statistics.median(runs) if runs else None),
                     "trades_per_year": len(runs) / len(Mf) * YEAR, "tpb": len(runs) / len(Mf),
                     "block": block, "dev_rho": rho,
                     "held_share": float(Mf[:, j].mean())})
    return rows


def all_in_costs(names, w):
    gbp = [l.split(",")[:2] for l in (REPO / "data" / "cache" / "GBPUSD_FOREX_daily.csv")
           .read_text(encoding="utf-8").splitlines()[1:]]
    fx = [(a, float(b)) for a, b in gbp if b and a <= "2026-10-08"][-1]
    out = []
    for j, n in enumerate(names):
        inst = n.split("|")[0]
        p = REPO / "data" / "cache" / f"{inst.replace('.', '_')}_daily.csv"
        px = float(p.read_text(encoding="utf-8").splitlines()[-1].split(",")[1])
        notional = float(w[j]) * VENUE_GBP * fx[1]
        d = resolve_cost_dial(instrument=inst, on=ON, notional_usd=notional,
                              strategy_id=n, share_price_usd=px)
        if isinstance(d, CostDial):
            out.append({"cell": n, "notional_usd": round(notional, 1),
                        "all_in_rt_bps": round(d.at_notional["total_round_trip_bps"], 3),
                        "rate_dial_bps": round(d.dial_bps, 3), "venue": d.venue})
        else:
            out.append({"cell": n, "notional_usd": round(notional, 1),
                        "all_in_rt_bps": None, "absent": d.reason[:120]})
    return out, fx


# ------------------------------------------------- the ruled limit, vectorised

def closed_form_vec(mu, var, phi, chunk=64):
    """`drawdown_limit.quantile_loss_path`, vectorised over rows; NaN where
    the ruled function refuses (mu <= 0, never below zero, still falling at
    the horizon). Checked against the ruled function by invariant V."""
    mu, var, phi = (np.asarray(x, dtype=float) for x in (mu, var, phi))
    t = np.arange(1, MAX_HORIZON_BARS + 1, dtype=float)
    out = np.full(len(mu), np.nan)
    ok = (mu > 0) & (var > 0)
    idx = np.where(ok)[0]
    for c in range(0, len(idx), chunk):
        ii = idx[c:c + chunk]
        ph = phi[ii][:, None]
        safe = np.where(np.abs(ph) < 1e-12, 1e-12, ph)
        pps = np.where(np.abs(ph) < 1e-12, 0.0, safe * (1 - safe ** (t - 1)) / (1 - safe))
        W = np.cumsum(pps, axis=1)
        q = mu[ii][:, None] * t + Z * np.sqrt(np.maximum(var[ii][:, None] * (t + 2 * W), 0))
        k = np.argmin(q, axis=1)
        qmin = q[np.arange(len(ii)), k]
        good = (qmin < 0) & (k < len(t) - 1)
        out[ii[good]] = -qmin[good]
    return out


def ar1_rows(pre):
    """`ar1_moments` per row of a 2-d array (n >= 100 by the caller)."""
    n = pre.shape[1]
    mu = pre.mean(axis=1)
    dev = pre - mu[:, None]
    var = (dev * dev).sum(axis=1) / (n - 1)
    cov1 = (dev[:, :-1] * dev[:, 1:]).sum(axis=1) / (n - 1)
    phi = np.clip(np.where(var > 0, cov1 / np.where(var > 0, var, 1), 0.0), -0.99, 0.99)
    return mu, var, phi


def ar1_prefix(r):
    """(mu, var, phi) of `ar1_moments` for one 1-d series."""
    n = len(r)
    mu = r.mean()
    dev = r - mu
    var = (dev * dev).sum() / (n - 1)
    if var <= 0:
        return mu, 0.0, 0.0
    cov1 = (dev[:-1] * dev[1:]).sum() / (n - 1)
    phi = max(-0.99, min(0.99, cov1 / var))
    return mu, var * (1 - phi * phi) / (1 - phi * phi), phi


def boot_p95(r, *, seed, paths=1000, block=17.0):
    rg = np.random.default_rng(seed)
    n = len(r)
    jump = rg.random((paths, n)) < 1.0 / block
    start = rg.integers(0, n, size=(paths, n))
    idx = np.empty((paths, n), dtype=np.int64)
    idx[:, 0] = start[:, 0]
    for i in range(1, n):
        idx[:, i] = np.where(jump[:, i], start[:, i], (idx[:, i - 1] + 1) % n)
    lr = r[idx]                     # path_risk reads its input as log returns (as the ruled leg passes it)
    eq = np.cumsum(lr, axis=1)
    pk = np.maximum.accumulate(np.maximum(eq, 0.0), axis=1)
    mdd = (1 - np.exp(eq - pk)).max(axis=1)
    return float(np.quantile(mdd, 0.95))


def stopout_days(Rj, Mj, *, stats):
    """First bar at which `stopout_for_leg` (as built) reads a BREACH on the
    leg's own forward equity, checked every CHECK_EVERY bars; inf if never.
    The ruled function is called for real wherever the vectorised closed
    form says the breach is possible; elsewhere it cannot breach (the
    binding limit is the WORSE of closed form and bootstrap)."""
    P, Hh = Rj.shape
    simple = np.expm1(Rj)
    eq = np.exp(np.cumsum(Rj, axis=1))
    peak = np.maximum.accumulate(np.maximum(eq, 1.0), axis=1)
    dd = 1 - eq / peak
    ninf = np.cumsum(Mj, axis=1)
    out = np.full(P, np.inf)
    for t in range(RESAMPLER_MIN_PERIODS - 1, Hh, CHECK_EVERY):
        live = np.isinf(out) & (ninf[:, t] >= MIN_FORWARD_OBS) & (dd[:, t] > 0)
        if not live.any():
            continue
        idx = np.where(live)[0]
        pre = simple[idx, :t + 1]
        mu = pre.mean(axis=1)
        pos = mu > 0
        stats["checks"] += len(idx)
        stats["refused_mean"] += int((~pos).sum())
        if not pos.any():
            continue
        ii = idx[pos]
        cf = _retry(lambda: closed_form_vec(*ar1_rows(simple[ii, :t + 1])))
        cand = ii[np.isfinite(cf) & (dd[ii, t] > cf)]
        stats["closed_form_exceeded"] += len(cand)
        for p in cand:
            # numpy pre-screen of the bootstrap half (1,000 stationary paths,
            # mean block 17 — path_risk's scheme): a breach needs dd_now above
            # the bootstrap p95 too; only survivors go to the ruled function
            if dd[p, t] <= _retry(boot_p95, simple[p, :t + 1], seed=p * 7919 + t):
                stats["boot_screened"] += 1
                if stats["screen_audit_n"] < stats["screen_audit_max"]:
                    # audit the screen against the ruled function itself
                    so = stopout_for_leg([1.0] + list(eq[p, :t + 1]))
                    stats["screen_audit_n"] += 1
                    breached = so["status"] == "measured" and so["room"] is not None and so["room"] < 0
                    stats["screen_audit_disagree"] += int(breached)
                continue
            # the real thing: equity path including the starting point
            e = [1.0] + list(eq[p, :t + 1])
            so = stopout_for_leg(e)
            stats["ruled_calls"] += 1
            if so["status"] == "measured" and so["room"] is not None and so["room"] < 0:
                out[p] = t
                stats["breaches"] += 1
    return out


# ---------------------------------------------------------------- T-R14

def tr14_days(Rj, *, block, dev_rho, priced, start=0):
    """First bar at which `edge_state` (as built) reads ABSENT on bars from
    `start`, asked at every completed block (anytime-valid); inf if never.
    R is net of all-in cost, so ABSENT <=> mean + hw < 0 (see docstring)."""
    P = Rj.shape[0]
    out = np.full(P, np.inf)
    if not priced or block is None:
        return out
    x = Rj[:, start:]
    nb = x.shape[1] // block
    if nb < fe.MIN_BLOCKS:
        return out
    bm = x[:, :nb * block].reshape(P, nb, block).mean(axis=2)
    rho = max(0.0, dev_rho) if dev_rho is not None else 0.0
    if rho > fe.RHO_CAP:
        return out                                   # ABSENT withheld
    infl = (1 + rho) / (1 - rho)
    k = np.arange(1, nb + 1, dtype=float)
    cs, cs2 = np.cumsum(bm, axis=1), np.cumsum(bm * bm, axis=1)
    m = cs / k
    with np.errstate(invalid="ignore", divide="ignore"):
        var = (cs2 - k * m * m) / (k - 1) * infl
        r = 1.0 / fe.RHO_TUNE_N
        inner = (2.0 * (k * r + 1.0)) / (k * k * r)
        hw = np.sqrt(np.maximum(var, 0) * inner * np.log(np.sqrt(k * r + 1.0) / fe.ALPHA))
    absent = (m + hw < 0) & (k >= fe.MIN_BLOCKS)
    any_ = absent.any(axis=1)
    first = np.argmax(absent, axis=1)
    out[any_] = start + (first[any_] + 1) * block - 1
    return out


# --------------------------------------------------------------- the book

def run_book(R, w, *, budgets=None, rungs=True, retire=None, book_ladder=True):
    """psl.simulate's book loop, vectorised over paths, one option.
    Returns (stop_day[P,n], first_throttle[P,n], pnl_after_death[P,n],
    annual_return[P], maxdd[P])."""
    P, Hh, n = R.shape
    mult = np.ones((P, n))
    stopped = np.zeros((P, n), bool)
    stop_day = np.full((P, n), np.inf)
    thr_day = np.full((P, n), np.inf)
    s_eq, s_pk = np.zeros((P, n)), np.zeros((P, n))
    le, lpk, maxdd = np.zeros(P), np.zeros(P), np.zeros(P)
    bmult, alive = np.ones(P), np.ones(P, bool)
    total = np.zeros(P)
    after = np.zeros((P, n))
    for t in range(Hh):
        contrib = R[:, t, :] * w
        if retire is not None:
            mult = (t <= retire).astype(float)       # decided at the close of bar `retire`
        g = contrib * mult * (bmult * alive)[:, None]
        if t >= DEATH:
            after += g
        s_eq += contrib * mult
        s_pk = np.maximum(s_pk, s_eq)
        day = g.sum(axis=1)
        total += day
        le += day
        lpk = np.maximum(lpk, le)
        bdd = 1 - np.exp(le - lpk)
        maxdd = np.maximum(maxdd, bdd)
        if budgets is not None:
            f = np.where(np.isfinite(budgets), (s_pk - s_eq) / np.where(np.isfinite(budgets), budgets, 1.0), 0.0)
            if rungs:
                m = np.where(f >= 1, 0.0, np.where(f >= 0.75, 0.25, np.where(f >= 0.5, 0.5, 1.0)))
            else:
                m = np.where(f >= 1, 0.0, 1.0)
            m = np.where(stopped, 0.0, m)
            newly = (m == 0.0) & ~stopped
            stop_day[newly] = t
            stopped |= newly
            thr_day = np.where((m < 1.0) & np.isinf(thr_day), t, thr_day)
            mult = m
        if book_ladder:
            nb = np.where(bdd >= L, 0.0, np.where(bdd >= 0.75 * L, 0.25, np.where(bdd >= 0.5 * L, 0.5, 1.0)))
            bmult = nb
            alive &= nb > 0
    if retire is not None:
        stop_day = np.where(np.isfinite(retire), retire, np.inf)
    return stop_day, thr_day, after, total / (Hh / YEAR), maxdd


# ------------------------------------------------------------- the worlds

def worlds(Xt, Mt, F, dev, cost_bar, rng, *, paths, nonreal):
    n = Xt.shape[1]
    sig_d = F["sig"] / math.sqrt(YEAR)
    edge = 0.5 * sig_d / math.sqrt(YEAR)
    R = np.empty((paths, H, n))
    M = np.empty((paths, H, n), dtype=np.int8)
    types = np.empty((paths, n), dtype=object)
    for p in range(paths):
        u1, u2 = rng.random(n), rng.random(n)
        ty = np.where(u1 < nonreal, np.where(u2 < 1 / 3, "NULL", np.where(u2 < 2 / 3, "BROKEN", "DEAD0")), "REAL")
        idx = psl.stationary_rows(rng, len(Xt), H)
        r = Xt[idx].copy()
        for j in range(n):
            if ty[j] == "REAL":
                r[:, j] += edge[j]
            elif ty[j] == "BROKEN":
                r[:DEATH, j] += edge[j]
                r[DEATH:, j] -= edge[j]
            elif ty[j] == "DEAD0":
                r[:DEATH, j] += edge[j]
                r[DEATH:, j] -= cost_bar[j]
        R[p], M[p], types[p] = r, Mt[idx], ty
    return R, M, types


def summarise(name, stop, after, ann, maxdd, types, *, nothing_ann, none_ann):
    res = {"option": name}
    for ty in ("REAL", "NULL", "BROKEN", "DEAD0"):
        mask = types == ty
        k = int(mask.sum())
        s = stop[mask]
        row = {"n": k, "acted_by_3y": float(np.mean(s < 3 * YEAR)) if k else None,
               "acted_by_5y": float(np.mean(s < H)) if k else None}
        if ty in ("BROKEN", "DEAD0") and k:
            d = s[np.isfinite(s) & (s >= DEATH)] - DEATH
            row["acted_before_death"] = float(np.mean(s < DEATH))
            row["median_delay_days_among_acted"] = float(np.median(d)) if len(d) else None
            row["median_delay_days_all"] = (float(np.median(np.where(np.isfinite(s), s - DEATH, np.inf)))
                                            if np.mean(np.isfinite(s)) >= 0.5 else "never (fewer than half acted)")
            row["gbp_lost_after_death_mean"] = float(-after[mask].mean() * VENUE_GBP)
        res[ty] = row
    res["book"] = {"p_dd_gt_L": float(np.mean(maxdd > L)), "p95_dd": float(np.quantile(maxdd, 0.95)),
                   "median_annual_return": float(np.median(ann)),
                   "growth_cost_vs_NONE_pts": float((np.median(none_ann) - np.median(ann)) * 100),
                   "growth_cost_vs_NOTHING_pts": float((np.median(nothing_ann) - np.median(ann)) * 100)}
    return res


def check_V(rng, Xt, *, perturb=False):
    """Invariant V: the vectorised closed form equals the ruled function."""
    global Z
    z0 = Z
    if perturb:
        Z = z0 * 1.05
    bad, tried = 0, 0
    for _ in range(12):
        j = int(rng.integers(Xt.shape[1]))
        n = int(rng.integers(150, 1200))
        s = int(rng.integers(0, len(Xt) - n))
        r = np.expm1(Xt[s:s + n, j] + abs(Xt[:, j]).mean() * 0.05)
        mine = closed_form_vec(*ar1_rows(r[None, :]))[0]
        try:
            ruled = calculate(list(r)).closed_form_loss
        except DrawdownLimitMisuse:
            ruled = float("nan")
        tried += 1
        same = (np.isnan(mine) and np.isnan(ruled)) or (np.isfinite(mine) and np.isfinite(ruled)
                                                       and abs(mine - ruled) <= 1e-9 + 1e-7 * abs(ruled))
        bad += not same
    Z = z0
    return {"tried": tried, "disagree": bad}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=500)
    a = ap.parse_args(argv)
    t0 = time.time()
    names, dates, X = psl.load_matrix()
    M = held_masks(names, dates)
    half = len(X) // 2
    Xf, Xt, Mf, Mt = X[:half], X[half:], M[:half], M[half:]
    psl.RAW_FIT = psl.RAW[:half]
    dev = dev_stats(Mf, psl.RAW[:half])
    out = {"cells": names, "fit_rows": [dates[0], dates[half - 1]], "test_rows": [dates[half], dates[-1]],
           "horizon_years": H / YEAR, "death_day": DEATH, "check_every_bars": CHECK_EVERY,
           "seeds": list(SEEDS), "paths": a.paths, "dev": dict(zip(names, dev)), "runs": {}}
    print(f"{len(names)} cells; fit {dates[0]}..{dates[half-1]}, test {dates[half]}..{dates[-1]}")
    for nm, d in zip(names, dev):
        print(f"  {nm:34s} trades/yr {d['trades_per_year']:5.2f} median hold {d['median_hold']} "
              f"block {d['block']} dev rho {d['dev_rho'] if d['dev_rho'] is None else round(d['dev_rho'],3)} held {d['held_share']:.2f}")
    ok = True
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        F = psl.fit(Xf, rng)
        costs, fx = all_in_costs(names, F["w"])
        priced = [c["all_in_rt_bps"] for c in costs if c["all_in_rt_bps"] is not None]
        proxy = float(statistics.median(priced))
        rt = np.array([c["all_in_rt_bps"] if c["all_in_rt_bps"] is not None else proxy for c in costs])
        cost_bar = rt / 1e4 * np.array([d["tpb"] for d in dev])
        is_priced = [c["all_in_rt_bps"] is not None for c in costs]
        run = {"fit": {"w": F["w"].tolist(), "n_eff": F["n_eff"], "own_limit": [None if not np.isfinite(x) else float(x) for x in F["own"]],
                       "budgets": {k: [None if not np.isfinite(x) else float(x) for x in v] for k, v in F["budgets"].items()}},
               "costs": costs, "gbpusd": fx, "proxy_all_in_rt_bps_for_unpriced": proxy}
        print(f"seed {seed}: gross {F['w'].sum():.3f}, N_eff {F['n_eff']:.2f}; priced {sum(is_priced)}/11, proxy {proxy:.2f} bps")
        for nonreal in (0.27, 0.50):
            part = OUT / f"part_{seed}_{nonreal}_{a.paths}.json"
            if part.exists():
                run[f"mix_{nonreal}"] = json.loads(part.read_text(encoding="utf-8"))
                ok &= bool(run[f"mix_{nonreal}"]["O_plant_red"])
                print(f" mix {nonreal:.2f} loaded from {part.name}")
                continue
            wrng = np.random.default_rng([seed, int(nonreal * 100)])
            R, Mw, types = _retry(worlds, Xt, Mt, F, dev, cost_bar, wrng, paths=a.paths, nonreal=nonreal)
            # forward retirement channels, per strategy, on the leg's own record
            st = {"checks": 0, "refused_mean": 0, "closed_form_exceeded": 0, "boot_screened": 0, "ruled_calls": 0, "breaches": 0,
                  "screen_audit_n": 0, "screen_audit_max": 25, "screen_audit_disagree": 0}
            so = []
            for j in range(len(names)):
                so.append(_retry(stopout_days, R[:, :, j], Mw[:, :, j], stats=st))
                print(f"   stop-out {names[j]} done {time.time() - t0:.0f}s {st}", flush=True)
            so = np.stack(so, axis=1)
            tr = np.stack([tr14_days(R[:, :, j], block=dev[j]["block"], dev_rho=dev[j]["dev_rho"], priced=is_priced[j])
                           for j in range(len(names))], axis=1)
            trp = np.stack([tr14_days(R[:, :, j], block=dev[j]["block"], dev_rho=dev[j]["dev_rho"], priced=True)
                            for j in range(len(names))], axis=1)
            orc = np.stack([tr14_days(R[:, :, j], block=dev[j]["block"], dev_rho=dev[j]["dev_rho"], priced=True, start=DEATH)
                            for j in range(len(names))], axis=1)
            ret_c = np.minimum(so, tr)
            ret_cp = np.minimum(so, trp)
            w = F["w"]
            B = F["budgets"]
            opts = {
                "NOTHING": dict(book_ladder=False),
                "NONE": dict(),
                "A_R0": dict(budgets=B["R0"]),
                "B_R1": dict(budgets=B["R1"]),
                "B_R2": dict(budgets=B["R2"]),
                "B_R3": dict(budgets=B["R3"]),
                "E_FROZEN": dict(budgets=B["R0"], rungs=False),
                "C": dict(retire=ret_c, book_ladder=False),
                "D": dict(retire=ret_c),
                "D_PRICED": dict(retire=ret_cp),
                "ORACLE_D": dict(retire=np.minimum(so, orc)),
            }
            raw = {k: _retry(run_book, R, w, **v) for k, v in opts.items()}
            nothing_ann, none_ann = raw["NOTHING"][3], raw["NONE"][3]
            res = {k: summarise(k, v[0], v[2], v[3], v[4], types, nothing_ann=nothing_ann, none_ann=none_ann)
                   for k, v in raw.items()}
            # attribution inside C: which channel acted first, per dead type
            attrib = {}
            for ty in ("REAL", "BROKEN", "DEAD0", "NULL"):
                mk = types == ty
                attrib[ty] = {"stopout_by_5y": float(np.mean(so[mk] < H)), "tr14_by_5y": float(np.mean(tr[mk] < H)),
                              "tr14_priced_by_5y": float(np.mean(trp[mk] < H)), "oracle_by_5y": float(np.mean(orc[mk] < H)),
                              "stopout_by_5y_priced_cells": float(np.mean(so[mk & np.array(is_priced)[None, :]] < H))}
            # per cell: T-R14's evidence clock — blocks per year, earliest possible ABSENT
            clock = {nm: {"bars_per_block": dev[j]["block"],
                          "years_to_10_blocks": (fe.MIN_BLOCKS * dev[j]["block"] / YEAR) if dev[j]["block"] else None,
                          "priced": is_priced[j],
                          "tr14_dead_caught_5y": float(np.mean(tr[:, j][np.isin(types[:, j], ["BROKEN", "DEAD0"])] < H))
                          if np.isin(types[:, j], ["BROKEN", "DEAD0"]).any() else None,
                          "tr14_priced_dead_caught_5y": float(np.mean(trp[:, j][np.isin(types[:, j], ["BROKEN", "DEAD0"])] < H))
                          if np.isin(types[:, j], ["BROKEN", "DEAD0"]).any() else None}
                     for j, nm in enumerate(names)}
            key = f"mix_{nonreal}"
            run[key] = {"options": res, "channels": attrib, "stopout_stats": st, "tr14_clock": clock}
            # invariant O: the hindsight window catches at least as much as the built one
            dead = np.isin(types, ["BROKEN", "DEAD0"])
            O_red = float(np.mean(orc[dead] < H)) > float(np.mean(trp[dead] < H))
            run[key]["O_plant_red"] = bool(O_red)
            ok &= O_red
            print(f" mix {nonreal:.2f}  stop-out checks {st['checks']}, refused (mean<=0) {st['refused_mean']}, "
                  f"closed-form exceeded {st['closed_form_exceeded']}, breaches {st['breaches']}")
            for k, r in res.items():
                b, d0, re_, nu = r["BROKEN"], r["DEAD0"], r["REAL"], r["NULL"]
                print(f"  {k:9s} BROKEN 3y {b['acted_by_3y']:.3f} 5y {b['acted_by_5y']:.3f} med {b['median_delay_days_among_acted']} "
                      f"GBP {b['gbp_lost_after_death_mean']:7.1f} | DEAD0 5y {d0['acted_by_5y']:.3f} GBP {d0['gbp_lost_after_death_mean']:6.1f} "
                      f"| REAL false 5y {re_['acted_by_5y']:.3f} | NULL 5y {nu['acted_by_5y']:.3f} | book P>L {r['book']['p_dd_gt_L']:.3f} "
                      f"p95 {r['book']['p95_dd']:.3f} ret {r['book']['median_annual_return']:+.4f} cost {r['book']['growth_cost_vs_NONE_pts']:+.2f}")
            print("  channels:", json.dumps(attrib))
            OUT.mkdir(parents=True, exist_ok=True)
            part.write_text(json.dumps(run[key], indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)),
                            encoding="utf-8")
        out["runs"][str(seed)] = run
    # invariant V and its plant
    vr = np.random.default_rng(7)
    V = check_V(vr, Xt)
    Vp = check_V(np.random.default_rng(7), Xt, perturb=True)
    out["invariant_V"] = {"shipped": V, "plant_perturbed_z": Vp,
                          "holds": V["disagree"] == 0, "plant_red": Vp["disagree"] > 0}
    ok &= V["disagree"] == 0 and Vp["disagree"] > 0
    out["verdict"] = f"{'GREEN' if ok else 'RED'}: invariants O (per mix x seed) and V"
    out["elapsed_s"] = round(time.time() - t0, 1)
    print(out["verdict"], out["invariant_V"], f"{out['elapsed_s']}s")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "result.json").write_text(json.dumps(out, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)),
                                     encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
