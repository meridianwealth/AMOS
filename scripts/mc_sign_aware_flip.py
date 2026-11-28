"""BREAK-TEST the SIGN-AWARE FLIP (post-hoc refinement of the delay-retention rule).

Context: `artifacts/data_thresholds_2026-10-09/data_thresholds.md` §2. The pre-registered
winner for the retention threshold was the plain FLIP (F): a cell that passes at the
decision price and fails re-read one 15m step later WAITS on finer data. A sign-aware
form (S) — refuse reversion-signed flips as bid-ask bounce, send only momentum-signed
flips for data — was found AFTER looking, on the same worlds and census. This script
tests it on worlds and seeds it was not found on, against two fixes pre-registered
before any sweep (B: refuse only when the measured spread can explain the loss; BS:
both), per `artifacts/sign_aware_flip_2026-10-09/preregistration.md` (sha1 in
`prereg_sha1.txt`).

READ-ONLY with respect to the estate. Writes only under
`artifacts/sign_aware_flip_2026-10-09/`. No vendor fetch, no daemon. Deterministic:
every draw from numpy.random.default_rng(seed); no wall clock in any computation.

REUSE: scripts/mc_data_requirement_key.py (dk; path helpers, rules, live_returns, the
six worlds, LOOP_FAMILY_SHAPE, roll_spread); scripts/mc_data_thresholds.py (the HL
family); scripts/mc_bar_latency_edge.py + scripts/run_specifications.py (the loop's
families, positions, fine-grid returns) for the real census. `_xs_rep` below is COPIED
from dk._xs_world_rep (2026-10-09) with the gross-loss outputs added.

Usage:
  py -3.14 scripts/mc_sign_aware_flip.py --part all --recorded-on 2026-10-09 --workers 14
"""
from __future__ import annotations

import argparse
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
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO))

import mc_data_requirement_key as dk  # noqa: E402
import mc_data_thresholds as dt  # noqa: E402

OUT = REPO / "artifacts" / "sign_aware_flip_2026-10-09"
SEED = 20261009
HELD_SEED = SEED + 5_000_000
PROBE_SEED = SEED + 9_000_000
MIN_PER_YEAR = dk.MIN_PER_YEAR
INTERVAL_MIN = dk.INTERVAL_MIN
REV = {"stretch", "oscillator_extreme"}
LAMS = (1, 5, 15)
W_ME, W_ND = 1.0, 0.25
SENS_W_ND = (0.03, 0.10, 0.25, 1.0)
SENS_W_ME = (0.3, 1.0, 3.0)
SMEAS_SD = 0.25          # a priori log-sd of the spread measurement error


def sig_min(sigma):
    return sigma / math.sqrt(MIN_PER_YEAR)


# ---------------------------------------------------------------------------
# HELD-OUT worlds. Amplitude multipliers `k` are set by the POWER probe only
# (part `probe`); the candidates are listed and the pick rule is fixed below.
# ---------------------------------------------------------------------------

def held_worlds(k):
    """k: dict of amplitude multipliers by world-family key."""
    W = {}
    for h in (15, 30, 60, 120):
        W[f"HR_fast_rev_{h}"] = {"rule": "stretch", "shape": "stretch", "n": 20, "years": 1,
                                 "sigma": 0.60, "spread": 0.0010, "ou_hl": h,
                                 "ou_sd": k["fast_rev"] * sig_min(0.60) * math.sqrt(h),
                                 "intervals": ("15m", "1h"), "fam": "fast_rev"}
    W["HR_2day_rev_lo"] = {"rule": "stretch", "shape": "stretch", "n": 20, "years": 6,
                           "sigma": 0.10, "spread": 0.0020, "ou_hl": 2880,
                           "ou_sd": k["slow_rev"] * sig_min(0.10) * math.sqrt(2880),
                           "intervals": ("1h", "4h", "1d"), "fam": "slow_rev"}
    W["HR_slow_fx_wide"] = {"rule": "stretch", "shape": "stretch", "n": 20, "years": 8,
                            "sigma": 0.08, "spread": 0.0040, "ou_hl": 7200,
                            "ou_sd": k["slow_fx"] * sig_min(0.08) * math.sqrt(7200),
                            "intervals": ("1h", "4h", "1d"), "fam": "slow_fx"}
    W["HM_trend_wide_fast"] = {"rule": "trend", "shape": "trend", "n": 4, "years": 1,
                               "sigma": 0.80, "spread": 0.0060, "half_life_min": 60,
                               "drift_sd": k["trend_fast"] * sig_min(0.80) * math.sqrt(20.0 / 60),
                               "intervals": ("15m", "1h"), "fam": "trend_fast"}
    W["HM_trend_wide_slow"] = {"rule": "trend", "shape": "trend", "n": 10, "years": 3,
                               "sigma": 0.80, "spread": 0.0060, "half_life_min": 1440,
                               "drift_sd": k["trend_slow"] * sig_min(0.80) * math.sqrt(20.0 / 1440),
                               "intervals": ("1h", "4h"), "fam": "trend_slow"}
    mixed = {"n": 20, "years": 2, "sigma": 0.60, "spread": 0.0020, "half_life_min": 30,
             "drift_sd": k["mixed"] * 0.15 * sig_min(0.60) * math.sqrt(20.0 / 30),
             "ou_hl": 1440, "ou_sd": k["mixed"] * 0.8 * sig_min(0.60) * math.sqrt(1440),
             "intervals": ("15m", "1h", "4h"), "fam": "mixed", "path_key": "HX_mixed"}
    W["HX_mixed_trend"] = dict(mixed, rule="trend", shape="trend", n=4)
    W["HX_mixed_stretch"] = dict(mixed, rule="stretch", shape="stretch")
    W["HN_alt_bounce"] = {"rule": "stretch", "shape": "stretch", "n": 20, "years": 1,
                          "sigma": 0.80, "spread": 0.0050, "intervals": ("15m", "1h"), "fam": "null"}
    return W


PROBE_GRID = {"fast_rev": (0.5, 1.0, 2.0), "slow_rev": (0.5, 1.0, 2.0), "slow_fx": (0.5, 1.0, 2.0),
              "trend_fast": (0.2, 0.4, 0.8), "trend_slow": (0.2, 0.4, 0.8), "mixed": (0.5, 1.0, 2.0)}
#: the second power probe (probe2.json): the first grid read bimodal rates
#: (0 or 1) for four families and NO power for the two slow-reversion worlds
#: at any k, so it was refined. Power only; recorded; never scores a variant.
PROBE_GRID2 = {"fast_rev": (0.6, 0.7, 0.8, 0.9), "slow_rev": (3.0, 4.0, 6.0, 8.0),
               "slow_fx": (3.0, 4.0, 6.0, 8.0), "trend_fast": (0.25, 0.3, 0.35),
               "trend_slow": (0.25, 0.3, 0.35), "mixed": (1.25, 1.5, 1.75, 2.25)}


def original_worlds():
    W = {}
    for name, w in dt.WORLDS2.items():
        if w["kind"] != "single":
            continue
        d = dict(w)
        d["fam"] = "orig"
        W[name] = d
    return W


def _path(rng, W, n):
    e = rng.standard_normal(n) * sig_min(W["sigma"])
    if W.get("half_life_min"):
        e = e + dk.ar_drift(rng, n, W["half_life_min"], W["drift_sd"])
    p = np.r_[0.0, np.cumsum(e)]
    if W.get("ou_daily"):          # the original E world's own form
        phi = 1.0 - (1.0 / W["ou_daily"]) / 1440.0
        dev = lfilter([1.0], [1.0, -phi], rng.standard_normal(n) * W["ou_sd"] / math.sqrt(1440))
        p = p + np.r_[0.0, dev]
    elif W.get("ou_hl"):
        phi = math.exp(-math.log(2) / W["ou_hl"])
        dev = lfilter([1.0], [1.0, -phi], rng.standard_normal(n) * W["ou_sd"] * math.sqrt(1 - phi * phi))
        p = p + np.r_[0.0, dev]
    return p


def rep_single(args):
    world, W, iv, rep, base = args
    key = W.get("path_key", world)
    rng = np.random.default_rng(base + 1000 * rep + int(hashlib.sha1(f"SAF|{key}|{iv}".encode())
                                                       .hexdigest()[:6], 16))
    B = INTERVAL_MIN[iv]
    n = W["years"] * MIN_PER_YEAR
    n -= n % B
    p = _path(rng, W, n)
    s = W["spread"]
    fee = W.get("fee", 0.0)
    q = dk.prints(rng, p, s)
    nbar = n // B
    idx = np.arange(1, nbar + 1) * B
    closes, mids = q[idx], p[idx]
    pos = dk.rule_positions(closes, W["rule"], W["n"])
    pos_mid = dk.rule_positions(mids, W["rule"], W["n"])
    bar = dk.bar_backtest(closes, pos, fee + s / 2.0)
    ch = np.abs(np.diff(np.r_[0.0, pos]))[:-1]
    gross0 = np.diff(closes) * pos[:-1]
    nb1 = nbar - 1
    a = idx[:nb1] + 15
    b = idx[:nb1] + B + 15
    ok = b < len(q)
    dd = np.zeros(nb1)
    dd[ok] = pos[:nb1][ok] * (q[b[ok]] - q[a[ok]])
    d15net = dd - (fee + s / 2.0) * ch
    diff = gross0[:nb1] - dd
    out = {"world": world, "iv": iv, "rep": rep, "shape": W["shape"], "fam": W["fam"],
           "bar_pass": bool(dk.verdict(bar)), "d15_pass": bool(dk.verdict(d15net)),
           "bar_t": dk.tstat(bar), "d15_t": dk.tstat(d15net),
           "L": float(diff.sum()), "L_se": float(np.std(diff, ddof=1) * math.sqrt(len(diff))),
           "changes": float(ch[:nb1].sum()), "spread": s, "tick_pass": None}
    for lam in LAMS:
        out[f"truth{lam}"] = bool(dk.verdict(dk.live_returns(p, s, pos_mid, B, lam, fee, nbar)))
    out["s_meas"] = float(s * math.exp(rng.normal(0.0, SMEAS_SD)))
    out["bmax"] = out["changes"] * out["s_meas"] / 2.0
    return out


def _xs_rep(args):
    """COPIED from dk._xs_world_rep (2026-10-09), fresh seeds, with the gross
    loss L, its SE and the bounce bound added. Truths: lam 1 and 15 only."""
    world, iv, rep, base = args
    rng = np.random.default_rng(base + 1000 * rep + dk.hash_world(world, iv))
    W = dk.WORLDS[world]
    B = INTERVAL_MIN[iv]
    U = W["U"]
    n = int(W["days"] * 1440)
    n -= n % B
    sig = W["sigma"] / math.sqrt(MIN_PER_YEAR)
    spreads = rng.uniform(W["spread_lo"], W["spread_hi"], U)
    P = np.empty((n + 1, U))
    Q = np.empty((n + 1, U))
    prof = dk.burst_profile(W)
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
    C, M = Q[idx], P[idx]
    K, Z = W["top_k"], W["z_bar"]
    half = nbar // 2
    sd_c = np.std(np.diff(C[:half], axis=0), axis=0)
    sd_m = np.std(np.diff(M[:half], axis=0), axis=0)

    def picks(X, sd, i):
        z = (X[i] - X[i - 1]) / sd
        cand = np.where(z > Z)[0]
        if len(cand) == 0:
            return cand
        return cand[np.argsort(z[cand])[::-1][:K]]

    bar, live_mid, live_mid15, d15net, diff, bnd = [], [], [], [], [], []
    for i in range(1, nbar - 1):
        top = picks(C, sd_c, i)
        topm = picks(M, sd_m, i)
        a1, b1 = idx[i] + 1, idx[i + 1] + 1
        a15, b15 = idx[i] + 15, idx[i + 1] + 15
        if b15 >= len(P):
            break
        if len(top):
            g0 = float(np.mean(C[i + 1, top] - C[i, top]))
            g15 = float(np.mean(Q[b15, top] - Q[a15, top]))
            bar.append(g0 - float(np.mean(spreads[top])))
            d15net.append(g15 - float(np.mean(spreads[top])))
            diff.append(g0 - g15)
            bnd.append(float(np.mean(spreads[top])))     # 2 changes x s/2 per pick round trip
        else:
            bar.append(0.0)
            d15net.append(0.0)
            diff.append(0.0)
            bnd.append(0.0)
        live_mid.append(float(np.mean(P[b1, topm] - P[a1, topm] - spreads[topm])) if len(topm) else 0.0)
        live_mid15.append(float(np.mean(P[b15, topm] - P[a15, topm] - spreads[topm])) if len(topm) else 0.0)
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
    diff = np.array(diff)
    smeas = float(math.exp(rng.normal(0.0, SMEAS_SD)))
    return {"world": world, "iv": iv, "rep": rep, "shape": "cross_sectional", "fam": "orig_xs",
            "bar_pass": bool(dk.verdict(np.array(bar))), "d15_pass": bool(dk.verdict(np.array(d15net))),
            "truth1": bool(dk.verdict(np.array(live_mid))), "truth15": bool(dk.verdict(np.array(live_mid15))),
            "truth5": None, "tick_pass": bool(dk.verdict(np.array(ev))),
            "L": float(diff.sum()), "L_se": float(np.std(diff, ddof=1) * math.sqrt(len(diff))),
            "bmax": float(np.sum(bnd)) * smeas, "changes": None, "spread": None}


# ---------------------------------------------------------------------------
# scoring
# ---------------------------------------------------------------------------

VARIANTS = ("F", "S", "B", "BS", "Bn")


def action(c, v, swap=False):
    flip = c["bar_pass"] and not c["d15_pass"]
    if not flip:
        return "judge"
    rev = (c["shape"] in REV) != swap
    bounce = c["L"] <= c["bmax"]
    if v == "F":
        return "wait"
    if v == "S":
        return "refuse" if rev else "wait"
    if v == "B":
        return "refuse" if bounce else "wait"
    if v == "BS":
        return "refuse" if (rev and bounce) else "wait"
    if v == "Bn":
        return "refuse" if c["L"] <= c["bmax"] + 1.96 * c["L_se"] else "wait"
    raise ValueError(v)


def tally(cells, v, truth="truth1", w_me=W_ME, w_nd=W_ND, w_wr=1.0, swap_fn=None):
    fp = me = nd = wait = ref = wr = 0
    by = {}
    for c in cells:
        tr = c.get(truth)
        if tr is None:
            continue
        sw = bool(swap_fn(c)) if swap_fn else False
        act = action(c, v, sw)
        vd = c["d15_pass"]
        if act == "wait":
            wait += 1
            nd += int(vd == tr and not (c.get("tick_pass") and not vd))
        elif act == "refuse":
            ref += 1
            wr += int(tr)
        else:
            fp += int(vd and not tr)
            me += int((not vd) and tr)
        if c.get("tick_pass") is not None:
            k = (c["world"], c["rep"])
            by.setdefault(k, [False, False])
            by[k][0] |= bool(c["tick_pass"])
            by[k][1] |= bool(act == "wait" or (act == "judge" and vd and tr))
    mt = sum(1 for t, h in by.values() if t and not h)
    cost = fp + w_me * me + w_me * w_wr * wr + w_nd * nd + w_me * mt
    return {"FP": fp, "ME": me, "WR": wr, "ND": nd, "wait": wait, "refuse": ref, "missed_tick": mt,
            "cost": round(cost, 4)}


def analyse(cells):
    groups = {"held_out": [c for c in cells if c["grp"] == "held"],
              "fresh_originals": [c for c in cells if c["grp"] == "fresh"]}
    out = {"n": {g: len(cc) for g, cc in groups.items()}}
    for g, cc in groups.items():
        r = {}
        for truth in ("truth1", "truth5", "truth15"):
            r[truth] = {v: tally(cc, v, truth) for v in VARIANTS}
        r["weights"] = {}
        for wn in SENS_W_ND:
            for wm in SENS_W_ME:
                r["weights"][f"w_nd={wn},w_me={wm}"] = {v: tally(cc, v, w_me=wm, w_nd=wn)["cost"]
                                                        for v in VARIANTS}
        r["irreversibility"] = {str(w): {v: tally(cc, v, w_wr=w)["cost"] for v in VARIANTS}
                                for w in (1.0, 2.0, 3.0)}
        r["by_world"] = {}
        for w in sorted({c["world"] for c in cc}):
            ww = [c for c in cc if c["world"] == w]
            r["by_world"][w] = {"n": len(ww), "truth1_rate": float(np.mean([c["truth1"] for c in ww])),
                                "flips": sum(1 for c in ww if c["bar_pass"] and not c["d15_pass"]),
                                "flips_true": sum(1 for c in ww if c["bar_pass"] and not c["d15_pass"]
                                                  and c["truth1"]),
                                **{v: tally(ww, v) for v in VARIANTS}}
        # misclassification: swap the label on momentum cells / on reversion cells
        r["swap_momentum_labels"] = {v: tally(cc, v, swap_fn=lambda c: c["shape"] not in REV)
                                     for v in ("S", "BS")}
        r["swap_reversion_labels"] = {v: tally(cc, v, swap_fn=lambda c: c["shape"] in REV)
                                      for v in ("S", "BS")}
        out[g] = r
    # the pre-registered verdict
    ho, fr = out["held_out"], out["fresh_originals"]

    def holds(v):
        c1 = ho["truth1"][v]["cost"] <= ho["truth1"]["F"]["cost"]
        c2 = fr["truth1"][v]["cost"] <= fr["truth1"]["F"]["cost"]
        c3n = sum(1 for k, d in ho["weights"].items() if d[v] <= d["F"])
        t = ho["truth1"][v]
        c4 = t["refuse"] == 0 or t["WR"] <= 0.10 * t["refuse"]
        return {"c1_heldout_primary": c1, "c2_fresh_primary": c2, "c3_weight_pairs_won": c3n,
                "c3": c3n >= 8, "c4_wrong_refusal_share": (t["WR"] / t["refuse"]) if t["refuse"] else 0.0,
                "c4": c4, "HOLDS": bool(c1 and c2 and c3n >= 8 and c4)}
    out["verdict"] = {v: holds(v) for v in ("S", "B", "BS")}
    return out


# ---------------------------------------------------------------------------
# REAL: every flip cell of the 2026-10-09 census, recomputed
# ---------------------------------------------------------------------------

def _real_job(args):
    sym, items, cost = args
    import mc_bar_latency_edge as mbl
    import run_specifications as rs
    path = mbl.cache_file(sym, "15m")
    fine = mbl.load_close(path)
    mins = np.array([mbl._minutes(t) for t, _ in fine], dtype=np.int64)
    keep = mins >= mins[-1] - dt.CENSUS_DAYS * 1440
    fine = [x for x, k in zip(fine, keep) if k]
    mins = mins[keep]
    logf = np.log(np.array([v for _, v in fine]))
    s_roll = dk.roll_spread(logf)
    out = []
    for iv, fam, rec in items:
        bm = INTERVAL_MIN[iv]
        bucket = mins // bm
        end_idx = np.r_[np.nonzero(np.diff(bucket))[0], len(bucket) - 1].astype(np.int64)
        bars = [fine[i] for i in end_idx]
        start_j = int(end_idx[rs.WARMUP]) + 1
        p = mbl.positions(bars, fam, rs.GRIDS[fam][1])
        x0 = mbl.fine_returns(logf, end_idx, p, 0.0, start_j, lag_fine=0)
        x1 = mbl.fine_returns(logf, end_idx, p, 0.0, start_j, lag_fine=1)
        n0 = mbl.fine_returns(logf, end_idx, p, cost, start_j, lag_fine=0)
        n1 = mbl.fine_returns(logf, end_idx, p, cost, start_j, lag_fine=1)
        m = min(len(x0), len(x1))
        d = x0[:m] - x1[:m]
        eff = end_idx
        jj = np.arange(start_j - 1, len(logf) - 1)
        bb = np.searchsorted(eff, jj, side="right") - 1
        posf = np.where(bb >= 0, p[np.clip(bb, 0, len(eff) - 1)], 0).astype(float)
        changes = float(np.abs(np.diff(posf)).sum())
        h = m // 2
        halves = []
        for sl in (slice(0, h), slice(h, m)):
            halves.append({"n0_t": dk.tstat(n0[:m][sl]), "n1_t": dk.tstat(n1[:m][sl])})
        out.append({"symbol": sym, "interval": iv, "family": fam, "shape": dk.LOOP_FAMILY_SHAPE[fam],
                    "n0_t": dk.tstat(n0), "n1_t": dk.tstat(n1), "census_n0_t": rec["n0_t"],
                    "census_n1_t": rec["n1_t"], "L": float(d.sum()),
                    "L_se": float(np.std(d, ddof=1) * math.sqrt(m)), "changes": changes,
                    "s_roll": s_roll, "cost_rt": cost,
                    "bmax_roll": changes * (s_roll or 0.0) / 2.0, "bmax_cost": changes * cost / 2.0,
                    "halves": halves})
    return out


def part_real(workers):
    cen = json.loads((dt.OUT / "census_rows.json").read_text(encoding="utf-8"))
    flips = [r for r in cen["rows"] if r["n0_t"] > dk.T_PASS and r["n1_t"] <= dk.T_PASS]
    by = {}
    for r in flips:
        by.setdefault(r["symbol"], []).append((r["interval"], r["family"], r))
    jobs = [(s, it, float(cen["costs"][s][0])) for s, it in sorted(by.items())]
    with ProcessPoolExecutor(workers) as ex:
        res = [x for blk in ex.map(_real_job, jobs, chunksize=1) for x in blk]
    import mc_bar_latency_edge as mbl
    hsh = hashlib.sha1()
    for s in sorted(by):
        hsh.update(f"{s}:{dt.sha1_file(mbl.cache_file(s, '15m'))}\n".encode())
    return {"census_cache_digest_then": cen["meta"]["cache_digest"], "cache_digest_now_flip_symbols":
            hsh.hexdigest(), "n_flips_in_census": len(flips), "rows": res}


def analyse_real(real):
    rows = real["rows"]
    out = {"n": len(rows)}
    for r in rows:
        r["still_flip"] = r["n0_t"] > dk.T_PASS and r["n1_t"] <= dk.T_PASS
        r["rev"] = r["shape"] in REV
        se = r["L_se"]
        r["cls_roll"] = ("BOUNCE_SIZED" if r["L"] <= r["bmax_roll"] else
                         ("NOISE" if abs(r["L"]) < 1.96 * se else
                          ("EXCESS" if r["L"] > r["bmax_roll"] + 1.96 * se else "BETWEEN")))
        r["noise_compatible"] = abs(r["L"]) < 1.96 * se
        hv = r["halves"]
        r["flip_halves"] = sum(1 for x in hv if x["n0_t"] > dk.T_PASS and x["n1_t"] <= dk.T_PASS)
        r["pass0_halves"] = sum(1 for x in hv if x["n0_t"] > dk.T_PASS)
    out["reproduced_flips"] = sum(r["still_flip"] for r in rows)
    out["by_interval"] = {}
    for iv in INTERVAL_MIN:
        rr = [r for r in rows if r["interval"] == iv]
        if not rr:
            continue
        rv = [r for r in rr if r["rev"]]
        out["by_interval"][iv] = {
            "flips": len(rr), "reversion_flips": len(rv),
            "S_wait": sum(1 for r in rr if not r["rev"]), "S_refuse": len(rv),
            "B_roll_refuse": sum(1 for r in rr if r["L"] <= r["bmax_roll"]),
            "B_cost_refuse": sum(1 for r in rr if r["L"] <= r["bmax_cost"]),
            "BS_roll_refuse": sum(1 for r in rv if r["L"] <= r["bmax_roll"]),
            "BS_cost_refuse": sum(1 for r in rv if r["L"] <= r["bmax_cost"]),
            "rev_noise_compatible": sum(1 for r in rv if r["noise_compatible"]),
            "rev_class_roll": {k: sum(1 for r in rv if r["cls_roll"] == k)
                               for k in ("BOUNCE_SIZED", "NOISE", "BETWEEN", "EXCESS")},
            "rev_flip_in_both_halves": sum(1 for r in rv if r["flip_halves"] == 2),
            "rev_flip_in_one_half": sum(1 for r in rv if r["flip_halves"] == 1),
            "rev_flip_in_no_half": sum(1 for r in rv if r["flip_halves"] == 0)}
    rv = [r for r in rows if r["rev"]]
    out["reversion_total"] = len(rv)
    out["reversion_noise_compatible"] = sum(r["noise_compatible"] for r in rv)
    out["reversion_bounce_sized_roll"] = sum(r["L"] <= r["bmax_roll"] for r in rv)
    out["reversion_bounce_sized_cost"] = sum(r["L"] <= r["bmax_cost"] for r in rv)
    out["reversion_excess_roll"] = [f"{r['symbol']}|{r['family']}|{r['interval']}" for r in rv
                                    if r["cls_roll"] == "EXCESS"]
    out["reversion_not_bounce_cost"] = [f"{r['symbol']}|{r['family']}|{r['interval']}" for r in rv
                                        if r["L"] > r["bmax_cost"]]
    out["reversion_flip_both_halves"] = sum(r["flip_halves"] == 2 for r in rv)
    out["L_over_bmax_roll_median_rev"] = float(np.median([r["L"] / r["bmax_roll"] for r in rv
                                                          if r["bmax_roll"] > 0]))
    out["L_over_bmax_cost_median_rev"] = float(np.median([r["L"] / r["bmax_cost"] for r in rv
                                                          if r["bmax_cost"] > 0]))
    out["martingale_dca"] = [{k: r[k] for k in ("symbol", "interval", "L", "bmax_roll", "bmax_cost",
                                                "L_se", "flip_halves")}
                             for r in rows if r["family"] == "martingale_dca"]
    return out


# ---------------------------------------------------------------------------

def part_probe(workers, reps=6, grid=None):
    """POWER ONLY: truth-at-lam=1 pass rate per candidate amplitude, at each
    world's finest interval, on probe seeds disjoint from scoring seeds. Pick
    rule (fixed): the candidate whose rate is closest to 0.5; ties -> smaller k."""
    res = {}
    jobs, keys = [], []
    for fam, g in (grid or PROBE_GRID).items():
        for kv in g:
            k = {f: 1.0 for f in PROBE_GRID}
            k[fam] = kv
            W = held_worlds(k)
            for name, w in W.items():
                if w["fam"] != fam:
                    continue
                iv = w["intervals"][0]
                for r in range(reps):
                    jobs.append((name, w, iv, r, PROBE_SEED))
                    keys.append((fam, kv, name))
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(rep_single, jobs, chunksize=1))
    for (fam, kv, name), row in zip(keys, rows):
        res.setdefault(fam, {}).setdefault(str(kv), []).append(row["truth1"])
    pick, rates = {}, {}
    for fam, d in res.items():
        rates[fam] = {kv: float(np.mean(v)) for kv, v in d.items()}
        pick[fam] = float(min(rates[fam], key=lambda kv: (abs(rates[fam][kv] - 0.5), float(kv))))
    return {"rates": rates, "pick": pick, "reps": reps, "grid": grid or PROBE_GRID}


def dump(name, obj):
    blob = json.dumps(obj, indent=1, sort_keys=True, default=float)
    (OUT / name).write_text(blob, encoding="utf-8")
    return hashlib.sha1(blob.encode()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", default="all", choices=("all", "probe", "mc", "real", "analyse"))
    ap.add_argument("--recorded-on", required=True)
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--reps", type=int, default=40)
    ap.add_argument("--reps-orig", type=int, default=40)
    ap.add_argument("--tag", default="")
    ap.add_argument("--probe", type=int, default=2, choices=(1, 2))
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {"recorded_on": a.recorded_on, "seed": SEED,
            "prereg_sha1": dt.sha1_file(OUT / "preregistration.md")}
    if a.part in ("all", "probe"):
        pr = part_probe(a.workers)
        print("PROBE", pr["pick"], dump(f"probe{a.tag}.json", {"meta": meta, **pr}))
        pr = part_probe(a.workers, reps=10, grid=PROBE_GRID2)
        print("PROBE2", pr["pick"], dump(f"probe2{a.tag}.json", {"meta": meta, **pr}))
    if a.part in ("all", "mc"):
        pf = "probe" if a.probe == 1 else "probe2"
        pick = json.loads((OUT / f"{pf}{a.tag}.json").read_text(encoding="utf-8"))["pick"]
        jobs = []
        for name, w in held_worlds(pick).items():
            for iv in w["intervals"]:
                for r in range(a.reps):
                    jobs.append((name, w, iv, r, HELD_SEED))
        for name, w in original_worlds().items():
            rr = a.reps_orig if not name.startswith("HL_") else max(10, a.reps_orig * 2 // 3)
            for iv in w["intervals"]:
                for r in range(100, 100 + rr):
                    jobs.append((name, w, iv, r, SEED))
        xs = [(w, iv, r, SEED) for w, W in dk.WORLDS.items() if W["kind"] == "xs"
              for iv in W["intervals"] for r in range(100, 100 + a.reps_orig)]
        with ProcessPoolExecutor(a.workers) as ex:
            rows = list(ex.map(rep_single, jobs, chunksize=1))
            rows += list(ex.map(_xs_rep, xs, chunksize=1))
        for r in rows:
            r["grp"] = "held" if r["world"].startswith("H") and not r["world"].startswith("HL_") else "fresh"
        print("MC rows", len(rows), dump(f"mc_rows{a.tag}.json", {"meta": dict(meta, pick=pick), "rows": rows}))
    if a.part in ("all", "real"):
        real = part_real(a.workers)
        print("REAL rows", len(real["rows"]), dump(f"real_rows{a.tag}.json", {"meta": meta, **real}))
    if a.part in ("all", "analyse"):
        rows = json.loads((OUT / f"mc_rows{a.tag}.json").read_text(encoding="utf-8"))["rows"]
        real = json.loads((OUT / f"real_rows{a.tag}.json").read_text(encoding="utf-8"))
        res = {"meta": meta, "mc": analyse(rows), "real": analyse_real(real)}
        print("ANALYSIS", dump(f"analysis{a.tag}.json", res))


if __name__ == "__main__":
    main()
