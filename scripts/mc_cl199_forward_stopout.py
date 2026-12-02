r"""CL-199 — the forward stop-out's repair, per leg: six candidate rules on
fresh worlds, against a criterion written first. Research record; read by
nothing; decides nothing; wires nothing.

    py -3.14 scripts/mc_cl199_forward_stopout.py --part W_ORIG_F 61009201
    py -3.14 scripts/mc_cl199_forward_stopout.py --summarise
    py -3.14 scripts/mc_cl199_forward_stopout.py --determinism

Writes only under artifacts/cl199_forward_stopout_2026-10-09/.

WHY IT EXISTS. CL-199: `forward_judge` asks R-CL-16 of a leg on the leg's
OWN forward path, the calculator refuses once that path's mean is not
positive, and a refusal never breaches — so the channel cannot retire the
dead edge it exists for. The peer break-test of CL-172 option (c)
(`scripts/mc_cl172_frozen_stop.py`) measures the FROZEN LOSS limit on the
book. This one covers what that one does not, per leg: R-CL-16's ruled TIME
leg (never read by the judge), the refusal routed to the estate's
size-controlled edge check (R4 clause (c): a refusal explains the absence of
a limit, never that the leg is safe), Bailey & López de Prado's implied
time-under-water boundary, and one candidate — the anytime-valid test of the
ALLOCATION CLAIM. The criterion is `criterion.md` beside the artefacts; its
sha1 is asserted before any world is built.

NOTHING IS RE-IMPLEMENTED THAT CAN BE IMPORTED: the worlds are the peer's
`build_world` and `setup`; development statistics, costs and the edge
check's arithmetic are `mc_cl172_retire_option`'s; the limits are the ruled
`drawdown_limit.calculate` with `monte_carlo.path_risk` (psl.fit's seeds).
The one new arithmetic, `block_test_days`, is pinned to the imported
`tr14_days` by invariant T (anytime form, zero claim) before it is used.

DETERMINISM: seeds are arguments; no clock reaches a result.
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
import mc_cl172_frozen_stop as fs  # noqa: E402  (the peer's worlds, imported unchanged)
import adaptive_apex.research.forward_edge_check as fe  # noqa: E402
from adaptive_apex.research.deflated_sharpe import _norm_ppf  # noqa: E402
from adaptive_apex.research.drawdown_limit import (  # noqa: E402
    DRAWDOWN_CONFIDENCE, MAX_HORIZON_BARS, calculate)
from adaptive_apex.research.monte_carlo import path_risk  # noqa: E402
from adaptive_apex.testing.dynamic_envelope import MIN_FORWARD_OBS  # noqa: E402
from adaptive_apex.testing.stopout_distance import RESAMPLER_MIN_PERIODS  # noqa: E402

OUT = REPO / "artifacts" / "cl199_forward_stopout_2026-10-09"
CRITERION = OUT / "criterion.md"
CRITERION_SHA1 = "c7f1f3c6998bf6d0b5dfd45dfd2f594d9f8abac3"
SEEDS = (61009201, 61009202)
WORLDS = ("W_ORIG_F", "W_6M", "W_GRAD", "W_WEAK", "W_REGIME", "W_FAT")
SIZE_WORLDS = ("W_ORIG_F", "W_6M", "W_GRAD", "W_FAT")
YEAR, H = fs.YEAR, fs.H
CHECK_EVERY = cl.CHECK_EVERY
PATHS = 400
ARMS = ("REFUSE_EDGE", "FROZEN_LOSS", "FROZEN_TIME", "FROZEN_PAIR", "ITUW", "AV_CLAIM")
PLANTS = ("H_REFUSE_HOLD", "N_AV_CLAIM_FIXED_N")

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet,
#: twin and plant on the same path.
R24 = {
    "red": ["H: REFUSE_EDGE with a refusal read as a hold (the as-built judge) must FAIL power P",
            "N: AV_CLAIM with a fixed-n half-width re-asked every block must retire MORE real legs than "
            "the anytime-valid AV_CLAIM in every size world",
            "L: R-CL-16 limits fitted on the worlds' source half must DIFFER from the development limits"],
    "green": ["REFUSE_EDGE and AV_CLAIM, anytime-valid on the same legs, are the healthy twins of H and N",
              "invariant T: the explicit-claim block test equals the imported tr14_days at claim 0",
              "invariant D: a 40-path part run twice is byte-identical"],
    "same_path": "every arm and plant reads the same worlds, legs, floors and check days in one run_part",
    "seeds": {"fixed": [61009201, 61009202], "fresh": "--part WORLD SEED with any new seed"},
}
SIZE_MAX = 0.05       # criterion S: 1 - 0.95, the drawdown limit's confidence (Bailey & López de Prado's 95%, adopted; CL-106)
POWER_MIN = 0.40      # criterion P: the peer's H1 floor, adopted unchanged
Z = _norm_ppf(1.0 - DRAWDOWN_CONFIDENCE)


def check_criterion():
    # F74 / CL-508 (session A6, 2026-11-18): the registered sha1 is of the committed (LF) bytes. A worktree,
    # a release export or a close's clean checkout goes through autocrlf, so a raw-byte hash refused there
    # ("changed after registration") while the file was unchanged. The text is hashed with CRLF read as LF.
    got = hashlib.sha1(CRITERION.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    if got != CRITERION_SHA1:
        raise SystemExit(f"criterion.md changed after registration: {got} != {CRITERION_SHA1}")
    return got


# ------------------------------------------------- development quantities

def dev_limits(raw):
    """Per cell, the ruled R-CL-16 object on the DEVELOPMENT returns —
    `calculate` worse-of with `path_risk`'s p95 at psl.fit's own seeds
    (31 + j, 300 paths), so `binding` equals psl.fit's `own` exactly.
    None where the calculator refuses."""
    out = []
    for j in range(raw.shape[1]):
        col = list(raw[:, j])
        try:
            lim = calculate(col, bootstrap_p95=path_risk(col, seed=31 + j, paths=300).maxdd_p95)
        except Exception:                                  # noqa: BLE001
            out.append(None)
            continue
        out.append({"binding": float(lim.binding_loss), "source": lim.binding_source,
                    "closed_form": float(lim.closed_form_loss), "t_star": int(lim.bars_to_loss),
                    "tuw_limit": float(lim.time_under_water_limit_bars), "mu": float(lim.mean),
                    "sd": float(lim.innovation_sd), "phi": float(lim.autocorrelation),
                    "dev_mean": float(np.mean(raw[:, j]))})
    return out


def quantile_line(mu, sd, phi, horizon=MAX_HORIZON_BARS):
    """Q(t), t = 1..horizon: `drawdown_limit.quantile_loss_path`'s own
    recursions (mean iterated, stationary AR(1) variance summed), kept as
    the whole line rather than its minimum."""
    var_x = sd ** 2 / (1.0 - phi * phi)
    q = np.empty(horizon)
    exp_step, cum_mean, pps, wsum = mu, 0.0, 0.0, 0.0
    for t in range(1, horizon + 1):
        exp_step = (1.0 - phi) * mu + phi * exp_step
        cum_mean += exp_step
        if t > 1:
            pps = phi * (pps + 1.0)
            wsum += pps
        q[t - 1] = cum_mean + Z * math.sqrt(var_x * (t + 2.0 * wsum))
    return q


# ------------------------------------------------------------- the arms

def floor_day(Mj):
    """First CHECK day at which the leg meets the ruled floors (30
    informative, 100 steps), per path; inf if never."""
    P, Hh = Mj.shape
    ninf = np.cumsum(Mj, axis=1)
    out = np.full(P, np.inf)
    for t in range(RESAMPLER_MIN_PERIODS - 1, Hh, CHECK_EVERY):
        hit = np.isinf(out) & (ninf[:, t] >= MIN_FORWARD_OBS)
        out[hit] = t
    return out


def at_check(day, floor):
    """The first check day at or after both `day` and the floor."""
    d = np.maximum(day, floor)
    fin = np.isfinite(d)
    first = RESAMPLER_MIN_PERIODS - 1
    k = np.ceil((d[fin] - first) / CHECK_EVERY)
    out = np.full(d.shape, np.inf)
    out[fin] = first + np.maximum(k, 0) * CHECK_EVERY
    out[out >= H] = np.inf
    return out


def block_test_days(Rj, *, block, dev_rho, priced, claim=0.0, anytime=True):
    """First bar at which the forward net mean's upper bound falls below
    `claim` (per bar): `forward_edge_check.edge_state`'s rule as
    `cl.tr14_days` vectorises it — blocks, Lo inflation, RHO_CAP, the
    MIN_BLOCKS floor — with the claim made explicit. `anytime=False` is
    plant N: a fixed-n one-sided bound re-asked at every block."""
    P = Rj.shape[0]
    out = np.full(P, np.inf)
    if not priced or block is None:
        return out
    x = Rj - claim
    nb = x.shape[1] // block
    if nb < fe.MIN_BLOCKS:
        return out
    bm = x[:, :nb * block].reshape(P, nb, block).mean(axis=2)
    rho = max(0.0, dev_rho) if dev_rho is not None else 0.0
    if rho > fe.RHO_CAP:
        return out
    infl = (1 + rho) / (1 - rho)
    k = np.arange(1, nb + 1, dtype=float)
    cs, cs2 = np.cumsum(bm, axis=1), np.cumsum(bm * bm, axis=1)
    m = cs / k
    with np.errstate(invalid="ignore", divide="ignore"):
        var = (cs2 - k * m * m) / (k - 1) * infl
        if anytime:
            r = 1.0 / fe.RHO_TUNE_N
            inner = (2.0 * (k * r + 1.0)) / (k * k * r)
            hw = np.sqrt(np.maximum(var, 0) * inner * np.log(np.sqrt(k * r + 1.0) / fe.ALPHA))
        else:
            hw = -_norm_ppf(fe.ALPHA) * np.sqrt(np.maximum(var, 0) / k)
    hit = (m + hw < 0) & (k >= fe.MIN_BLOCKS)
    any_ = hit.any(axis=1)
    first = np.argmax(hit, axis=1)
    out[any_] = (first[any_] + 1) * block - 1
    return out


def refuse_edge_days(Rj, floor, *, absent_day, hold=False):
    """R4 clause (c): at a check where the forward mean is not positive (the
    calculator's refusal), retire iff the edge rule has read ABSENT by
    then. `hold=True` is plant H — the as-built judge, refusal = hold."""
    P, Hh = Rj.shape
    out = np.full(P, np.inf)
    if hold:
        return out
    cm = np.cumsum(np.expm1(Rj), axis=1) / np.arange(1, Hh + 1)
    for t in range(RESAMPLER_MIN_PERIODS - 1, Hh, CHECK_EVERY):
        hit = np.isinf(out) & (floor <= t) & (absent_day <= t) & (cm[:, t] <= 0)
        out[hit] = t
    return out


def underwater(Rj):
    """(drawdown fraction, bars under water, log return since peak) per bar,
    the peak floored at the start (`stopout_days`' own arithmetic)."""
    P, Hh = Rj.shape
    le = np.cumsum(Rj, axis=1)
    lpk = np.maximum.accumulate(np.maximum(le, 0.0), axis=1)
    since = le - lpk                                   # <= 0
    dd = 1.0 - np.exp(since)
    uw = np.zeros((P, Hh), dtype=np.int32)
    run = np.zeros(P, dtype=np.int32)
    for t in range(Hh):
        run = np.where(since[:, t] < 0, run + 1, 0)
        uw[:, t] = run
    return dd, uw, since


def frozen_days(dd, uw, since, floor, lim, q):
    """FROZEN_LOSS, FROZEN_TIME and ITUW first-check days for one leg."""
    P, Hh = dd.shape
    out = {a: np.full(P, np.inf) for a in ("FROZEN_LOSS", "FROZEN_TIME", "ITUW")}
    if lim is None:
        return out
    for t in range(RESAMPLER_MIN_PERIODS - 1, Hh, CHECK_EVERY):
        ok = floor <= t
        u = uw[:, t]
        conds = {
            "FROZEN_LOSS": dd[:, t] > lim["binding"],
            "FROZEN_TIME": (u > lim["tuw_limit"]) & (dd[:, t] > 0),
            "ITUW": (u > 0) & (since[:, t] < q[np.clip(u - 1, 0, len(q) - 1)]),
        }
        for a, c in conds.items():
            hit = np.isinf(out[a]) & ok & c
            out[a][hit] = t
    return out


# ------------------------------------------------------------- one part

_SETUP = {}


def _setup():
    if not _SETUP:
        names, dates, X, M, fit_sl, src_sl = fs.setup("W_ORIG_F")
        _SETUP.update(names=names, dates=dates, X=X, M=M, fit_sl=fit_sl, src_sl=src_sl)
    return _SETUP


def run_part(world, seed, *, paths=PATHS, write=True):
    t0 = time.time()
    check_criterion()
    S = _setup()
    names, X, M, fit_sl, src_sl = S["names"], S["X"], S["M"], S["fit_sl"], S["src_sl"]
    Xf, Xs, Mf, Ms = X[fit_sl], X[src_sl], M[fit_sl], M[src_sl]
    raw_fit = psl.RAW[fit_sl]
    psl.RAW_FIT = raw_fit
    dev = cl.dev_stats(Mf, raw_fit)
    rng = np.random.default_rng(seed)
    F = psl.fit(Xf, rng)
    lims = dev_limits(raw_fit)
    costs, _ = cl.all_in_costs(names, F["w"])
    priced = [c["all_in_rt_bps"] for c in costs if c["all_in_rt_bps"] is not None]
    proxy = float(statistics.median(priced))
    rt = np.array([c["all_in_rt_bps"] if c["all_in_rt_bps"] is not None else proxy for c in costs])
    cost_bar = rt / 1e4 * np.array([d["tpb"] for d in dev])
    is_priced = [c["all_in_rt_bps"] is not None for c in costs]
    wrng = np.random.default_rng([seed, fs.WORLDS.index(world)])
    R, Mw, types, death = cl._retry(fs.build_world, world, Xs, Ms, F, cost_bar, wrng, paths=paths)
    n = len(names)
    days = {a: np.full((paths, n), np.inf) for a in ARMS + PLANTS}
    inv_T = []
    for j in range(n):
        Rj, Mj = R[:, :, j], Mw[:, :, j]
        floor = floor_day(Mj)
        kw = dict(block=dev[j]["block"], dev_rho=dev[j]["dev_rho"], priced=is_priced[j])
        absent = block_test_days(Rj, **kw)
        if j < 3:   # invariant T: the explicit-claim form equals the imported tr14_days at claim 0
            inv_T.append(bool(np.array_equal(absent, cl.tr14_days(Rj, **kw))))
        days["REFUSE_EDGE"][:, j] = refuse_edge_days(Rj, floor, absent_day=absent)
        days["H_REFUSE_HOLD"][:, j] = refuse_edge_days(Rj, floor, absent_day=absent, hold=True)
        lim = lims[j]
        if lim is not None:
            dd, uw, since = underwater(Rj)
            q = quantile_line(lim["mu"], lim["sd"], lim["phi"])
            for a, d in frozen_days(dd, uw, since, floor, lim, q).items():
                days[a][:, j] = d
            claim = lim["dev_mean"]
            days["AV_CLAIM"][:, j] = at_check(block_test_days(Rj, claim=claim, **kw), floor)
            days["N_AV_CLAIM_FIXED_N"][:, j] = at_check(
                block_test_days(Rj, claim=claim, anytime=False, **kw), floor)
    days["FROZEN_PAIR"] = np.minimum(days["FROZEN_LOSS"], days["FROZEN_TIME"])
    # plant L: limits fitted on the worlds' SOURCE half must differ from the
    # development limits, or a leak from the future would be invisible
    src_lim = fs.own_limits(psl.RAW[src_sl])
    dev_b = np.array([np.nan if l is None else l["binding"] for l in lims])
    both = np.isfinite(src_lim) & np.isfinite(dev_b)
    plant_L = {"red": bool(both.any() and np.any(np.abs(src_lim[both] - dev_b[both]) > 1e-9)),
               "dev": [None if not np.isfinite(x) else float(x) for x in dev_b],
               "source_half": [None if not np.isfinite(x) else float(x) for x in src_lim]}
    res = {a: summarise(days[a], types, death) for a in days}
    out = {"world": world, "seed": seed, "paths": paths, "cells": names,
           "fit_rows": [S["dates"][fit_sl][0], S["dates"][fit_sl][-1]],
           "source_rows": [S["dates"][src_sl][0], S["dates"][src_sl][-1]],
           "dev_limits": lims, "priced": is_priced, "invariant_T": inv_T, "plant_L": plant_L,
           "arms": res, "elapsed_s": round(time.time() - t0, 1), "criterion_sha1": CRITERION_SHA1}
    if write:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"part_{world}_{seed}_{paths}.json").write_text(
            json.dumps(out, indent=1, sort_keys=True), encoding="utf-8")
    return out


def summarise(day, types, death):
    res = {}
    for ty in ("REAL", "NULL", "BROKEN", "DEAD0"):
        mask = types == ty
        k = int(mask.sum())
        if not k:
            res[ty] = {"n": 0}
            continue
        s, dth = day[mask], death[mask]
        row = {"n": k, **{f"acted_by_{y}y": int(np.sum(s < y * YEAR)) for y in (1, 2, 3, 5)}}
        if ty in ("BROKEN", "DEAD0"):
            caught = np.isfinite(s) & (s >= dth) & (s < H)
            row["caught"] = int(caught.sum())
            row["acted_before_death"] = int(np.sum(s < dth))
            row["delay_days_caught"] = sorted(int(x) for x in (s - dth)[caught])
        res[ty] = row
    return res


# ----------------------------------------------------------- the verdict

def _parts():
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(OUT.glob("part_*_400.json"))]


def _rate(parts, world, arm, ty, key, denom="n"):
    num = sum(p["arms"][arm][ty][key] for p in parts if p["world"] == world and p["arms"][arm][ty]["n"])
    den = sum(p["arms"][arm][ty][denom] for p in parts if p["world"] == world and p["arms"][arm][ty]["n"])
    return (num / den) if den else None


def summarise_all():
    check_criterion()
    parts = _parts()
    seen = {(p["world"], p["seed"]) for p in parts}
    missing = [(w, s) for w in WORLDS for s in SEEDS if (w, s) not in seen]
    table = {}
    for w in WORLDS:
        table[w] = {}
        for a in ARMS + PLANTS:
            row = {"real_false_5y": _rate(parts, w, a, "REAL", "acted_by_5y"),
                   **{f"real_false_{y}y": _rate(parts, w, a, "REAL", f"acted_by_{y}y") for y in (1, 2, 3)},
                   "broken_caught": _rate(parts, w, a, "BROKEN", "caught"),
                   "dead0_caught": _rate(parts, w, a, "DEAD0", "caught"),
                   "broken_before_death": _rate(parts, w, a, "BROKEN", "acted_before_death"),
                   "null_acted_5y": _rate(parts, w, a, "NULL", "acted_by_5y")}
            delays = [d for p in parts if p["world"] == w for d in p["arms"][a]["BROKEN"].get("delay_days_caught", [])]
            row["broken_median_delay_days"] = float(statistics.median(delays)) if delays else None
            table[w][a] = row
    verdict = {}
    for a in ARMS:
        size = {w: table[w][a]["real_false_5y"] for w in SIZE_WORLDS}
        S_ok = all(v is not None and v <= SIZE_MAX for v in size.values())
        P_ok = (table["W_ORIG_F"][a]["broken_caught"] or 0.0) >= POWER_MIN
        verdict[a] = {"S": S_ok, "P": P_ok, "REPAIRS": S_ok and P_ok, "SIZE_SAFE": S_ok,
                      "size_by_world": size, "power_W_ORIG_F": table["W_ORIG_F"][a]["broken_caught"]}
    repair = [a for a in ARMS if verdict[a]["REPAIRS"]]
    safe = [a for a in ARMS if verdict[a]["SIZE_SAFE"]]
    key = lambda a: table["W_ORIG_F"][a]["broken_caught"] or 0.0  # noqa: E731
    if repair:
        rec = {"rule": 1, "default": max(repair, key=key)}
    elif safe:
        rec = {"rule": 2, "default": max(safe, key=key),
               "finding": "no arm both holds the ruled 5% false-retirement size and catches 40% of bleeding "
                          "dead edges; accepting a higher false-retirement rate is a ruling (CL-172)"}
    else:
        rec = {"rule": None, "default": None, "finding": "no arm is size-safe"}
    plants = {
        "H": {"red": not ((table["W_ORIG_F"]["H_REFUSE_HOLD"]["broken_caught"] or 0) >= POWER_MIN)},
        "N": {"red": all((table[w]["N_AV_CLAIM_FIXED_N"]["real_false_5y"] or 0)
                         > (table[w]["AV_CLAIM"]["real_false_5y"] or 0) for w in SIZE_WORLDS),
              "by_world": {w: [table[w]["N_AV_CLAIM_FIXED_N"]["real_false_5y"], table[w]["AV_CLAIM"]["real_false_5y"]]
                           for w in SIZE_WORLDS}},
        "L": {"red": bool(parts) and all(p["plant_L"]["red"] for p in parts)},
    }
    inv_T = all(all(p["invariant_T"]) for p in parts)
    preds = {
        "Q1": verdict["REFUSE_EDGE"]["S"] and not verdict["REFUSE_EDGE"]["P"],
        "Q2": not verdict["FROZEN_LOSS"]["S"] and (table["W_ORIG_F"]["FROZEN_LOSS"]["real_false_5y"] or 0) > SIZE_MAX,
        "Q3": all((table["W_ORIG_F"][a]["broken_caught"] or 0) >= (table["W_ORIG_F"]["FROZEN_LOSS"]["broken_caught"] or 0)
                  and (table["W_ORIG_F"][a]["real_false_5y"] or 0) >= (table["W_ORIG_F"]["FROZEN_LOSS"]["real_false_5y"] or 0)
                  for a in ("FROZEN_PAIR", "ITUW")),
        "Q4": not verdict["AV_CLAIM"]["S"],
    }
    plants_ran = sum(1 for k in plants if plants[k] is not None)
    out = {"criterion_sha1": CRITERION_SHA1, "parts": len(parts), "missing_parts": missing,
           "table": table, "verdict": verdict, "recommendation": rec, "plants": plants,
           "plants_ran": plants_ran, "plants_red": sum(1 for k in plants if plants[k]["red"]),
           "invariant_T": inv_T, "predictions_held": preds}
    (OUT / "result.json").write_text(json.dumps(out, indent=1, sort_keys=True), encoding="utf-8")
    print(f"parts {len(parts)} (missing {missing}); invariant T {inv_T}; plants RED "
          f"{out['plants_red']} of {plants_ran} that ran")
    for w in WORLDS:
        print(w)
        for a in ARMS + PLANTS:
            r = table[w][a]
            print(f"   {a:20s} REALfalse 1y {r['real_false_1y']} 5y {r['real_false_5y']} | BROKEN caught "
                  f"{r['broken_caught']} delay {r['broken_median_delay_days']} | DEAD0 {r['dead0_caught']}")
    print("verdict", json.dumps(verdict, default=str))
    print("recommendation", rec)
    print("predictions", preds)
    return out


def determinism():
    a = run_part("W_ORIG_F", 7, paths=40, write=False)
    b = run_part("W_ORIG_F", 7, paths=40, write=False)
    a.pop("elapsed_s"); b.pop("elapsed_s")
    same = json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "determinism.json").write_text(json.dumps({"identical": same, "paths": 40, "seed": 7}), encoding="utf-8")
    print("determinism identical:", same)
    return same


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", nargs=2, metavar=("WORLD", "SEED"))
    ap.add_argument("--summarise", action="store_true")
    ap.add_argument("--determinism", action="store_true")
    ap.add_argument("--paths", type=int, default=PATHS)
    a = ap.parse_args(argv)
    if a.part:
        w, s = a.part[0], int(a.part[1])
        if w not in WORLDS:
            raise SystemExit(f"unknown world {w}")
        r = run_part(w, s, paths=a.paths)
        print(w, s, "elapsed", r["elapsed_s"], "T", r["invariant_T"])
        return 0
    if a.determinism:
        return 0 if determinism() else 1
    if a.summarise:
        summarise_all()
        return 0
    # ~~ap.print_help(); return 2~~
    # F74 / CL-508 (session A6, 2026-11-18): BARE is --determinism. The close runs a gate bare, and bare printed
    # its usage and exited 2, so every close read it NEEDS_ARGS. Of the modes, --summarise always returns 0 (no
    # verdict) and --part writes one world's record; --determinism is the one with a verdict (the same world
    # twice, byte-identical), measured 11.7 s on HEAD's code with the stores it reads.
    return 0 if determinism() else 1


if __name__ == "__main__":
    raise SystemExit(main())
