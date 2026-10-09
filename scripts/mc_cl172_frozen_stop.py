r"""CL-172 option (c) — the frozen own-limit stop with no rungs — its OWN
pre-registered break-test, on FRESH seeds and held-out worlds. Research
record; read by nothing; decides nothing; wires nothing.

    py -3.14 scripts/mc_cl172_frozen_stop.py --part W_ORIG_F 61009001   # one part
    py -3.14 scripts/mc_cl172_frozen_stop.py --summarise                # verdict
    py -3.14 scripts/mc_cl172_frozen_stop.py --determinism              # invariant D

Writes only under artifacts/cl172_frozen_stop_2026-10-09/.

WHY IT EXISTS. The first CL-172 break-test (`scripts/mc_cl172_retire_option.py`,
artifacts `artifacts/cl172_2026-10-09/`) found E_FROZEN — R-CL-16's development
limit frozen at creation, as a pure retirement with no rungs — AFTER looking at
eight alternatives on the same worlds. A rule found that way owes its own test
before it is offered. The criterion was written FIRST, in
`artifacts/cl172_frozen_stop_2026-10-09/criterion.md`, and its sha1 is
asserted below before any world is built (`CRITERION_SHA1`).

NOTHING IS RE-IMPLEMENTED THAT CAN BE IMPORTED. Addendum 671's harness
(`scripts/mc_per_strategy_limits.py`: `load_matrix`, `fit`, `stationary_rows`)
and the first CL-172 run's channels (`scripts/mc_cl172_retire_option.py`:
`held_masks`, `dev_stats`, `all_in_costs`, `stopout_days` — the forward
stop-out AS BUILT, calling the ruled `stopout_for_leg` — and `tr14_days`) are
imported. The one new loop, `run_book2`, combines a per-strategy ladder with a
forward retirement (the imported `run_book` takes one or the other); it is
pinned to `run_book` by invariant Q, with a moved-rung plant that must read RED.

Seeds 61009001 and 61009002, chosen a priori and never used by addendum 671 or
the first CL-172 run (20261009 / 20261010). The world SOURCE rows are the same
second half (2015-09-02..2026-10-08) the first run used — there is no other
data — so freshness comes from the seeds, the eight world constructions, and
W_SWAP, which bootstraps from the FIRST half with every fitted quantity taken
from the second.
"""
from __future__ import annotations

import argparse
import hashlib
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
import mc_cl172_retire_option as cl  # noqa: E402  (the first CL-172 run's channels)
from adaptive_apex.research.drawdown_limit import calculate  # noqa: E402
from adaptive_apex.research.monte_carlo import path_risk  # noqa: E402
from adaptive_apex.testing.stopout_distance import RESAMPLER_MIN_PERIODS  # noqa: E402
from adaptive_apex.testing.dynamic_envelope import MIN_FORWARD_OBS  # noqa: E402

OUT = REPO / "artifacts" / "cl172_frozen_stop_2026-10-09"
CRITERION = OUT / "criterion.md"
CRITERION_SHA1 = "746520949c1871a64615cb667607a610caa6ebfe"
SEEDS = (61009001, 61009002)
WORLDS = ("W_ORIG_F", "W_6M", "W_2Y", "W_GRAD", "W_WEAK", "W_REGIME", "W_FAT", "W_SWAP")
H1_WORLDS = ("W_ORIG_F", "W_6M", "W_2Y", "W_GRAD", "W_FAT", "W_SWAP")
YEAR = 252
H = 5 * YEAR
L_BOOK = psl.L
VENUE_GBP = 10_000.0
NONREAL = 0.27
PATHS = 400
WEAK = 0.08            # the brief's weak edge (attributed to CL-65); a priori
WEAK_BLEED = -0.25     # a weak edge dying into a modest bleed; a priori
CELLS_NO_LIMIT = ("AMD.US|ma_cross", "ATEYY.US|macd")


def check_criterion():
    got = hashlib.sha1(CRITERION.read_bytes()).hexdigest()
    if got != CRITERION_SHA1:
        raise SystemExit(f"criterion.md changed after registration: {got} != {CRITERION_SHA1}")
    return got


# ------------------------------------------------------------ the limits

def own_limits(raw):
    """R-CL-16's binding limit per column, exactly as `psl.fit` computes
    `own` (worse-of with path_risk's p95, 300 paths, seed 31 + j); NaN where
    the calculator refuses."""
    out = []
    for j in range(raw.shape[1]):
        col = list(raw[:, j])
        try:
            out.append(calculate(col, bootstrap_p95=path_risk(col, seed=31 + j, paths=300).maxdd_p95).binding_loss)
        except Exception:                                  # noqa: BLE001
            out.append(float("nan"))
    return np.array(out)


def honest_limits(raw, sharpe):
    """Limits on the development record a TRUE `sharpe` edge would leave:
    the dev returns demeaned, plus that edge (prediction P1)."""
    sd = raw.std(axis=0, ddof=1)
    return own_limits(raw - raw.mean(axis=0) + sharpe * sd / math.sqrt(YEAR))


# --------------------------------------------------------------- the book

def run_book2(R, w, *, budgets=None, rungs=True, shadow=False, retire=None,
              book_ladder=True, L=L_BOOK, death=None, rung_half=0.5):
    """`cl.run_book`'s loop with a per-strategy ladder AND a forward retirement
    together (the imported loop takes one or the other). Invariant Q pins it
    to `cl.run_book` on the cases both cover. Returns a dict of arrays."""
    P, Hh, n = R.shape
    mult = np.ones((P, n))
    stopped = np.zeros((P, n), bool)
    stop_day = np.full((P, n), np.inf)
    s_eq, s_pk = np.zeros((P, n)), np.zeros((P, n))
    sh_eq, sh_pk = np.zeros((P, n)), np.zeros((P, n))
    le, lpk, maxdd = np.zeros(P), np.zeros(P), np.zeros(P)
    bmult, alive = np.ones(P), np.ones(P, bool)
    total = np.zeros(P)
    after = np.zeros((P, n))
    forgone = np.zeros((P, n))
    death = np.full((P, n), float(cl.DEATH)) if death is None else death
    for t in range(Hh):
        contrib = R[:, t, :] * w
        eff = mult if retire is None else np.minimum(mult, (t <= retire).astype(float))
        bm = (bmult * alive)[:, None]
        g = contrib * eff * bm
        after += np.where(t >= death, g, 0.0)
        forgone += contrib * (1.0 - eff) * bm
        s_eq += contrib * eff
        s_pk = np.maximum(s_pk, s_eq)
        sh_eq += contrib
        sh_pk = np.maximum(sh_pk, sh_eq)
        day = g.sum(axis=1)
        total += day
        le += day
        lpk = np.maximum(lpk, le)
        bdd = 1 - np.exp(le - lpk)
        maxdd = np.maximum(maxdd, bdd)
        if budgets is not None:
            dd = (sh_pk - sh_eq) if shadow else (s_pk - s_eq)
            fin = np.isfinite(budgets)
            f = np.where(fin, dd / np.where(fin, budgets, 1.0), 0.0)
            if rungs:
                m = np.where(f >= 1, 0.0, np.where(f >= 0.75, 0.25, np.where(f >= rung_half, 0.5, 1.0)))
            else:
                m = np.where(f >= 1, 0.0, 1.0)
            m = np.where(stopped, 0.0, m)
            newly = (m == 0.0) & ~stopped
            stop_day[newly] = t
            stopped |= newly
            mult = m
        if book_ladder:
            nb = np.where(bdd >= L, 0.0, np.where(bdd >= 0.75 * L, 0.25, np.where(bdd >= 0.5 * L, 0.5, 1.0)))
            bmult = nb
            alive &= nb > 0
    acted = stop_day if retire is None else np.minimum(stop_day, np.where(np.isfinite(retire), retire, np.inf))
    return {"acted": acted, "ladder_stop": stop_day, "after": after, "forgone": forgone,
            "ann": total / (Hh / YEAR), "total": total, "maxdd": maxdd}


def check_Q(R, w, budgets, retire):
    """Invariant Q: `run_book2` equals `cl.run_book` where both apply, and a
    rung moved to 0.6 disagrees (the plant)."""
    out = {}
    for name, kw, kw2 in (("ladder", dict(budgets=budgets), dict(budgets=budgets)),
                          ("frozen", dict(budgets=budgets, rungs=False), dict(budgets=budgets, rungs=False)),
                          ("retire", dict(retire=retire), dict(retire=retire)),
                          ("plant_rung_0.6", dict(budgets=budgets), dict(budgets=budgets, rung_half=0.6))):
        a = cl.run_book(R, w, **kw)
        b = run_book2(R, w, **kw2)
        same = (np.array_equal(np.where(np.isfinite(a[0]), a[0], -1), np.where(np.isfinite(b["acted"]), b["acted"], -1))
                and np.allclose(a[3], b["ann"], atol=1e-12) and np.allclose(a[4], b["maxdd"], atol=1e-12)
                and np.allclose(a[2], b["after"], atol=1e-12))
        out[name] = bool(same)
    out["holds"] = out["ladder"] and out["frozen"] and out["retire"]
    out["plant_red"] = not out["plant_rung_0.6"]
    return out


# ------------------------------------------------------ forward channels

def frozen_fj_days(Rj, Mj, limit):
    """(c) evaluated as `forward_judge` would after an F1 fix that freezes the
    limit: the leg's own equity (`stopout_days`' arithmetic: peak floored at
    the start), checked every `cl.CHECK_EVERY` bars once the ruled floors are
    met (30 informative, 100 steps); breach iff dd_now > limit (room < 0)."""
    P, Hh = Rj.shape
    out = np.full(P, np.inf)
    if not np.isfinite(limit):
        return out
    eq = np.exp(np.cumsum(Rj, axis=1))
    peak = np.maximum.accumulate(np.maximum(eq, 1.0), axis=1)
    dd = 1 - eq / peak
    ninf = np.cumsum(Mj, axis=1)
    for t in range(RESAMPLER_MIN_PERIODS - 1, Hh, cl.CHECK_EVERY):
        hit = np.isinf(out) & (ninf[:, t] >= MIN_FORWARD_OBS) & (dd[:, t] > limit)
        out[hit] = t
    return out


def refuse_as_breach_days(Rj, Mj):
    """The OTHER F1 repair (diagnostic): the as-built check sequence, with a
    refusal on a non-positive forward mean read as a breach."""
    P, Hh = Rj.shape
    out = np.full(P, np.inf)
    simple = np.expm1(Rj)
    cm = np.cumsum(simple, axis=1) / np.arange(1, Hh + 1)
    eq = np.exp(np.cumsum(Rj, axis=1))
    dd = 1 - eq / np.maximum.accumulate(np.maximum(eq, 1.0), axis=1)
    ninf = np.cumsum(Mj, axis=1)
    for t in range(RESAMPLER_MIN_PERIODS - 1, Hh, cl.CHECK_EVERY):
        hit = np.isinf(out) & (ninf[:, t] >= MIN_FORWARD_OBS) & (dd[:, t] > 0) & (cm[:, t] <= 0)
        out[hit] = t
    return out


# ------------------------------------------------------------- the worlds

def markov_path(rng, n, p_leave_a, p_leave_b, start_a_prob):
    """Two-state chain; True = state A. Deterministic under `rng`."""
    s = np.empty(n, bool)
    s[0] = rng.random() < start_a_prob
    u = rng.random(n)
    for t in range(1, n):
        s[t] = (u[t] >= p_leave_a) if s[t - 1] else (u[t] < p_leave_b)
    return s


def build_world(world, Xs, Ms, F, cost_bar, rng, *, paths):
    """(R, M, types, death) for one world. Planted per-bar mean in Sharpe
    units of each cell's DEVELOPMENT vol, as addendum 671 (e1 = sig / 252)."""
    n = Xs.shape[1]
    e1 = F["sig"] / YEAR
    R = np.empty((paths, H, n))
    M = np.empty((paths, H, n), dtype=np.int8)
    types = np.empty((paths, n), dtype=object)
    death = np.full((paths, n), np.inf)
    t = np.arange(H)
    d_day = {"W_6M": 126, "W_2Y": 504}.get(world, YEAR)
    for p in range(paths):
        u1, u2 = rng.random(n), rng.random(n)
        ty = np.where(u1 < NONREAL, np.where(u2 < 1 / 3, "NULL", np.where(u2 < 2 / 3, "BROKEN", "DEAD0")), "REAL")
        idx = psl.stationary_rows(rng, len(Xs), H)
        noise = Xs[idx].copy()
        if world == "W_FAT":
            hi = markov_path(rng, H, 1 / 40, (1 / 40) * 0.15 / 0.85, 0.15)
            lo_scale = math.sqrt((1 - 0.15 * 4.0) / 0.85)
            noise *= np.where(hi, 2.0, lo_scale)[:, None]
        good = markov_path(rng, H, 1 / 378, 1 / 189, 2 / 3) if world == "W_REGIME" else None
        mu = np.zeros((H, n))
        for j in range(n):
            if world == "W_REGIME":
                live = np.where(good, 0.9, -0.6) * e1[j]
            elif world == "W_WEAK":
                live = np.full(H, WEAK * e1[j])
            else:
                live = np.full(H, 0.5 * e1[j])
            if ty[j] == "REAL":
                mu[:, j] = live
            elif ty[j] in ("BROKEN", "DEAD0"):
                post = (WEAK_BLEED * e1[j] if world == "W_WEAK" else -0.5 * e1[j]) if ty[j] == "BROKEN" else -cost_bar[j]
                if world == "W_GRAD":
                    u = np.clip((t - 126) / (630 - 126), 0.0, 1.0)
                    mu[:, j] = live * (1 - u) + post * u
                    death[p, j] = float(np.argmax(mu[:, j] <= 0))
                else:
                    mu[:, j] = np.where(t < d_day, live, post)
                    death[p, j] = float(d_day)
        R[p] = noise + mu
        M[p] = Ms[idx]
        types[p] = ty
    return R, M, types, death


# ------------------------------------------------------------- one part

def setup(world):
    """Names, the matrices, and the (fit-half, source-half) split per world."""
    names, dates, X = psl.load_matrix()
    M = cl.held_masks(names, dates)
    half = len(X) // 2
    if world == "W_SWAP":
        fit_sl, src_sl = slice(half, None), slice(None, half)
    else:
        fit_sl, src_sl = slice(None, half), slice(half, None)
    return names, dates, X, M, fit_sl, src_sl


def summarise(name, res, types, death, *, none_ann, w, names):
    acted = res["acted"]
    out = {"option": name}
    for ty in ("REAL", "NULL", "BROKEN", "DEAD0"):
        mk = types == ty
        k = int(mk.sum())
        if not k:
            continue
        s = acted[mk]
        row = {"n": k, "acted_by_H": float(np.mean(s < H)),
               "forgone_gbp_mean": float(res["forgone"][mk].mean() * VENUE_GBP)}
        if ty in ("BROKEN", "DEAD0"):
            dd_ = death[mk]
            caught = (s >= dd_) & (s < H)
            row["caught"] = float(np.mean(caught))
            row["caught_3y_after_death"] = float(np.mean(caught & (s - dd_ < 3 * YEAR)))
            row["acted_before_death"] = float(np.mean(s < dd_))
            row["median_delay_days"] = float(np.median((s - dd_)[caught])) if caught.any() else None
            row["gbp_lost_after_death_mean"] = float(-res["after"][mk].mean() * VENUE_GBP)
        out[ty] = row
    out["book"] = {"p_dd_gt_L": float(np.mean(res["maxdd"] > L_BOOK)),
                   "p95_dd": float(np.quantile(res["maxdd"], 0.95)),
                   "median_annual_return": float(np.median(res["ann"])),
                   "mean_annual_return": float(np.mean(res["ann"])),
                   "growth_cost_vs_NONE_pts": float((np.median(none_ann) - np.median(res["ann"])) * 100),
                   "mean_total_gbp": float(res["total"].mean() * VENUE_GBP)}
    # per-cell: the two cells with no development limit (P3)
    out["cells"] = {}
    for c in CELLS_NO_LIMIT:
        if c in names:
            j = names.index(c)
            dmk = np.isin(types[:, j], ["BROKEN", "DEAD0"])
            s, d_ = acted[:, j][dmk], death[:, j][dmk]
            out["cells"][c] = {"dead_n": int(dmk.sum()),
                               "dead_caught": float(np.mean((s >= d_) & (s < H))) if dmk.any() else None,
                               "gbp_lost_after_death_mean": float(-res["after"][:, j][dmk].mean() * VENUE_GBP) if dmk.any() else None}
    return out


def run_part(world, seed, *, paths=PATHS, write=True):
    t0 = time.time()
    check_criterion()
    names, dates, X, M, fit_sl, src_sl = setup(world)
    Xf, Xs, Mf, Ms = X[fit_sl], X[src_sl], M[fit_sl], M[src_sl]
    psl.RAW_FIT = psl.RAW[fit_sl]
    dev = cl.dev_stats(Mf, psl.RAW[fit_sl])
    rng = np.random.default_rng(seed)
    F = psl.fit(Xf, rng)
    own = np.asarray(F["own"], dtype=float)
    costs, fx = cl.all_in_costs(names, F["w"])
    priced = [c["all_in_rt_bps"] for c in costs if c["all_in_rt_bps"] is not None]
    proxy = float(statistics.median(priced))
    rt = np.array([c["all_in_rt_bps"] if c["all_in_rt_bps"] is not None else proxy for c in costs])
    cost_bar = rt / 1e4 * np.array([d["tpb"] for d in dev])
    is_priced = [c["all_in_rt_bps"] is not None for c in costs]
    wrng = np.random.default_rng([seed, WORLDS.index(world)])
    R, Mw, types, death = cl._retry(build_world, world, Xs, Ms, F, cost_bar, wrng, paths=paths)
    w = F["w"]
    B0 = own * w
    # forward channels, per leg, on the leg's own record
    st = {"checks": 0, "refused_mean": 0, "closed_form_exceeded": 0, "boot_screened": 0, "ruled_calls": 0, "breaches": 0,
          "screen_audit_n": 0, "screen_audit_max": 10, "screen_audit_disagree": 0}
    so = np.stack([cl._retry(cl.stopout_days, R[:, :, j], Mw[:, :, j], stats=st) for j in range(len(names))], axis=1)
    tr = np.stack([cl.tr14_days(R[:, :, j], block=dev[j]["block"], dev_rho=dev[j]["dev_rho"], priced=is_priced[j])
                   for j in range(len(names))], axis=1)
    fj = np.stack([frozen_fj_days(R[:, :, j], Mw[:, :, j], own[j]) for j in range(len(names))], axis=1)
    rf = np.stack([refuse_as_breach_days(R[:, :, j], Mw[:, :, j]) for j in range(len(names))], axis=1)
    fwd = np.minimum(so, tr)
    opts = {
        "NONE": dict(),
        "A": dict(budgets=B0, retire=fwd),
        "B": dict(retire=fwd),
        "C": dict(budgets=B0, rungs=False, retire=tr),
        "C_FJ": dict(retire=np.minimum(fj, tr)),
        "C_REFUSE": dict(retire=np.minimum(np.minimum(so, rf), tr)),
        "A_SHADOW": dict(budgets=B0, shadow=True, retire=tr),
        "C_NO_TR14": dict(budgets=B0, rungs=False),
    }
    extra = {}
    if world == "W_ORIG_F":
        q1, q2 = slice(None, len(Xf) // 2), slice(len(Xf) // 2, len(Xf))
        sub1, sub2 = own_limits(psl.RAW[fit_sl][q1]), own_limits(psl.RAW[fit_sl][q2])
        extra["sub_window_limits"] = {"first_quarter": sub1.tolist(), "second_quarter": sub2.tolist(), "dev": own.tolist()}
        opts.update({"B_L20": dict(retire=fwd, L=0.20), "C_L20": dict(budgets=B0, rungs=False, retire=tr, L=0.20),
                     "B_L40": dict(retire=fwd, L=0.40), "C_L40": dict(budgets=B0, rungs=False, retire=tr, L=0.40),
                     "C_SUB1": dict(budgets=sub1 * w, rungs=False, retire=tr),
                     "C_SUB2": dict(budgets=sub2 * w, rungs=False, retire=tr)})
        extra["Q"] = check_Q(R[:120], w, B0, fwd[:120])
    if world == "W_WEAK":
        hon = honest_limits(psl.RAW[fit_sl], WEAK)
        extra["honest_weak_limits"] = hon.tolist()
        opts["C_HONEST"] = dict(budgets=hon * w, rungs=False, retire=tr)
    raw = {k: cl._retry(run_book2, R, w, death=death, **v) for k, v in opts.items()}
    none_ann = raw["NONE"]["ann"]
    res = {k: summarise(k, v, types, death, none_ann=none_ann, w=w, names=names) for k, v in raw.items()}
    paired = {k: (raw[k]["total"] * VENUE_GBP).tolist() for k in ("A", "B", "C")}
    out = {"world": world, "seed": seed, "paths": paths, "cells": names,
           "fit_rows": [dates[fit_sl][0], dates[fit_sl][-1]], "source_rows": [dates[src_sl][0], dates[src_sl][-1]],
           "own_limit": [None if not np.isfinite(x) else float(x) for x in own], "w": w.tolist(),
           "costs": costs, "proxy_rt_bps": proxy, "stopout_stats": st, "options": res,
           "paired_total_gbp": paired, "extra": extra, "elapsed_s": round(time.time() - t0, 1),
           "criterion_sha1": CRITERION_SHA1}
    if write:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"part_{world}_{seed}_{paths}.json").write_text(
            json.dumps(out, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)), encoding="utf-8")
    return out


# ----------------------------------------------------------- the verdict

def _pool(parts, world, opt, ty, key):
    vals, ns = [], []
    for p in parts:
        if p["world"] == world:
            r = p["options"][opt].get(ty)
            if r and r.get(key) is not None:
                vals.append(r[key] * r["n"])
                ns.append(r["n"])
    return sum(vals) / sum(ns) if ns else None


def _book(parts, world, opt, key):
    v = [p["options"][opt]["book"][key] for p in parts if p["world"] == world]
    return sum(v) / len(v) if v else None


def summarise_all():
    check_criterion()
    parts = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(OUT.glob(f"part_W_*_{PATHS}.json"))]
    have = {(p["world"], p["seed"]) for p in parts}
    missing = [(w_, s) for w_ in WORLDS for s in SEEDS if (w_, s) not in have]
    table = {}
    for wd in WORLDS:
        row = {}
        for opt in ("NONE", "A", "B", "C", "C_FJ", "C_REFUSE", "A_SHADOW", "C_NO_TR14", "B_L20", "C_L20", "B_L40",
                    "C_L40", "C_SUB1", "C_SUB2", "C_HONEST"):
            if not any(p["world"] == wd and opt in p["options"] for p in parts):
                continue
            row[opt] = {
                "broken_caught": _pool(parts, wd, opt, "BROKEN", "caught"),
                "broken_caught_3y": _pool(parts, wd, opt, "BROKEN", "caught_3y_after_death"),
                "broken_before_death": _pool(parts, wd, opt, "BROKEN", "acted_before_death"),
                "broken_acted_by_H": _pool(parts, wd, opt, "BROKEN", "acted_by_H"),
                "broken_gbp_lost": _pool(parts, wd, opt, "BROKEN", "gbp_lost_after_death_mean"),
                "dead0_caught": _pool(parts, wd, opt, "DEAD0", "caught"),
                "dead0_gbp_lost": _pool(parts, wd, opt, "DEAD0", "gbp_lost_after_death_mean"),
                "real_false": _pool(parts, wd, opt, "REAL", "acted_by_H"),
                "real_forgone_gbp": _pool(parts, wd, opt, "REAL", "forgone_gbp_mean"),
                "null_acted": _pool(parts, wd, opt, "NULL", "acted_by_H"),
                "p_dd_gt_L": _book(parts, wd, opt, "p_dd_gt_L"),
                "growth_cost_pts": _book(parts, wd, opt, "growth_cost_vs_NONE_pts"),
                "mean_total_gbp": _book(parts, wd, opt, "mean_total_gbp"),
                "median_delay_by_seed": [p["options"][opt]["BROKEN"].get("median_delay_days")
                                         for p in parts if p["world"] == wd and "BROKEN" in p["options"][opt]],
                "by_seed_broken_caught": [p["options"][opt]["BROKEN"]["caught"] for p in parts
                                          if p["world"] == wd and "BROKEN" in p["options"][opt]],
                "by_seed_real_false": [p["options"][opt]["REAL"]["acted_by_H"] for p in parts if p["world"] == wd],
                "cells_no_limit": {c: [p["options"][opt]["cells"].get(c) for p in parts if p["world"] == wd]
                                   for c in CELLS_NO_LIMIT},
            }
        # paired money C - B, and A - B
        diffs = {}
        for x in ("A", "C"):
            d = np.concatenate([np.array(p["paired_total_gbp"][x]) - np.array(p["paired_total_gbp"]["B"])
                                for p in parts if p["world"] == wd]) if any(p["world"] == wd for p in parts) else np.array([])
            diffs[x] = {"mean": float(d.mean()) if len(d) else None,
                        "se": float(d.std(ddof=1) / math.sqrt(len(d))) if len(d) > 1 else None, "n": int(len(d))}
        row["paired_vs_B"] = diffs
        table[wd] = row
    # the pre-registered tests
    T = {}
    h1 = {wd: (table[wd]["C"]["broken_caught"] >= max(2 * table[wd]["A"]["broken_caught"], 0.40))
          for wd in H1_WORLDS if "C" in table[wd]}
    T["H1"] = {"per_world": h1, "pass": sum(h1.values()) >= 5, "n_pass": sum(h1.values())}
    h2 = {wd: table[wd]["C"]["real_false"] <= 0.15 for wd in WORLDS if "C" in table[wd]}
    T["H2"] = {"per_world": h2, "pass": all(h2.values()), "n_fail": sum(not v for v in h2.values())}
    h3 = {wd: table[wd]["C"]["p_dd_gt_L"] <= table[wd]["B"]["p_dd_gt_L"] + 0.005 for wd in WORLDS if "C" in table[wd]}
    T["H3"] = {"per_world": h3, "pass": all(h3.values())}
    h4a = {wd: table[wd]["C"]["growth_cost_pts"] <= 0.50 for wd in WORLDS if "C" in table[wd]}
    h4b = {wd: table[wd]["C"]["growth_cost_pts"] <= table[wd]["A"]["growth_cost_pts"] + 0.10 for wd in WORLDS if "C" in table[wd]}
    T["H4"] = {"abs_per_world": h4a, "vs_A_per_world": h4b, "pass": all(h4a.values()) and sum(h4b.values()) >= 6}
    h5 = {wd: table[wd]["paired_vs_B"]["C"]["mean"] > -2 * table[wd]["paired_vs_B"]["C"]["se"] for wd in WORLDS if "C" in table[wd]}
    T["H5"] = {"per_world": h5, "pass": sum(h5.values()) >= 5, "n_pass": sum(h5.values())}
    fails = T["H1"]["n_pass"] < 4 or T["H2"]["n_fail"] >= 2 or not T["H3"]["pass"]
    allp = all(T[k]["pass"] for k in ("H1", "H2", "H3", "H4", "H5"))
    T["verdict"] = "HOLDS" if allp else ("FAILS" if fails else "HOLDS WITH A FIX OR QUALIFICATION")
    ident = {wd: (abs(table[wd]["C"]["broken_caught"] - table[wd]["C_FJ"]["broken_caught"]) <= 0.05
                  and abs(table[wd]["C"]["real_false"] - table[wd]["C_FJ"]["real_false"]) <= 0.02)
             for wd in WORLDS if "C" in table[wd]}
    T["identity_C_is_F1_fixed_by_freezing"] = {"per_world": ident, "holds": all(ident.values())}
    # predictions and plants
    weak = [p for p in parts if p["world"] == "W_WEAK"]
    hon = weak[0]["extra"]["honest_weak_limits"] if weak else None
    T["P1"] = {"honest_weak_limits": hon,
               "refused": (sum(1 for x in hon if x is None or (isinstance(x, float) and math.isnan(x))) if hon else None),
               "holds": (sum(1 for x in hon if x is None or (isinstance(x, float) and math.isnan(x))) >= 9) if hon else None}
    orig = table.get("W_ORIG_F", {}).get("C", {})
    T["P2"] = {"C_broken_acted_by_H": orig.get("broken_acted_by_H"), "first_run": [0.579, 0.610],
               "holds": (0.579 - 0.05 <= orig.get("broken_acted_by_H", -9) <= 0.610 + 0.05) if orig else None}
    lim0 = parts[0]["own_limit"] if parts else None
    T["P3"] = {"dev_limits": dict(zip(parts[0]["cells"], lim0)) if parts else None,
               "holds": all(lim0[parts[0]["cells"].index(c)] is None for c in CELLS_NO_LIMIT) if parts else None}
    q = [p["extra"]["Q"] for p in parts if "Q" in p["extra"]]
    T["Q"] = {"runs": q, "holds": all(x["holds"] for x in q), "plant_red": all(x["plant_red"] for x in q)}
    swap = [p for p in parts if p["world"] == "W_SWAP"]
    dev = [p for p in parts if p["world"] != "W_SWAP"]
    if swap and dev:
        a = np.array([np.nan if x is None else x for x in dev[0]["own_limit"]])
        b = np.array([np.nan if x is None else x for x in swap[0]["own_limit"]])
        T["K"] = {"dev_limits": dev[0]["own_limit"], "source_half_limits": swap[0]["own_limit"],
                  "plant_red": not np.allclose(np.nan_to_num(a), np.nan_to_num(b))}
    out = {"criterion_sha1": CRITERION_SHA1, "missing_parts": missing, "table": table, "tests": T}
    (OUT / "result.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(json.dumps(T, indent=1, default=str))
    return out


def determinism():
    a = run_part("W_6M", SEEDS[0], paths=24, write=False)
    b = run_part("W_6M", SEEDS[0], paths=24, write=False)
    for x in (a, b):
        x.pop("elapsed_s")
    same = json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)
    (OUT / "determinism.json").write_text(json.dumps({"invariant_D_identical": same, "paths": 24,
                                                      "world": "W_6M", "seed": SEEDS[0]}, indent=1), encoding="utf-8")
    print("D identical:", same)
    return same


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", nargs=2, metavar=("WORLD", "SEED"))
    ap.add_argument("--summarise", action="store_true")
    ap.add_argument("--determinism", action="store_true")
    a = ap.parse_args(argv)
    if a.part:
        world, seed = a.part[0], int(a.part[1])
        assert world in WORLDS and seed in SEEDS, (world, seed)
        out = run_part(world, seed)
        c, b_, a_ = out["options"]["C"], out["options"]["B"], out["options"]["A"]
        print(world, seed, "C caught", c["BROKEN"]["caught"], "A", a_["BROKEN"]["caught"], "B", b_["BROKEN"]["caught"],
              "| REAL false C", c["REAL"]["acted_by_H"], "A", a_["REAL"]["acted_by_H"], f"{out['elapsed_s']}s")
        return 0
    if a.determinism:
        return 0 if determinism() else 1
    if a.summarise:
        summarise_all()
        return 0
    ap.error("--part, --summarise or --determinism")


if __name__ == "__main__":
    raise SystemExit(main())
