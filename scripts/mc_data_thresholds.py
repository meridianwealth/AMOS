"""DERIVE the three data-requirement thresholds Hussain asked "are they researched?" about.

MILESTONE_LEDGER.md addendum 665, dated notes on the data-requirement KEY and
shape-family-map-2: data requirements are set PER CELL from the fields read,
the instrument's measured noise share at that bar size, how fast the edge acts
(delay retention one 15m step later, or a declared horizon) and whether we can
execute that fast. Three lines were proposed as grade E (a priori):

  T1  noise share rho = s^2/(2 var_bar) > 10%      -> a MEASURED spread required
  T2  delay retention (gross edge one 15m step later
      / gross edge at the decision price) < 0.70    -> finer data required
  T3  declared horizon < 60 minutes                 -> sub-15m data + measured latency

This script DERIVES each from a loss that was pre-registered BEFORE any sweep ran:
`artifacts/data_thresholds_2026-10-09/preregistration.md` (sha1 in
`prereg_sha1.txt`, carried into every artefact). No line is tuned to make a test
pass; world amplitudes are tuned for POWER only and the tuning is stated.

READ-ONLY with respect to the estate. Writes only under
`artifacts/data_thresholds_2026-10-09/`. No vendor fetch, no daemon. Deterministic:
every draw from numpy.random.default_rng(SEED + offset); no wall clock in any
computation (`--recorded-on` stamps the artefacts).

REUSE (imported, not copied, unless stated):
  scripts/mc_data_requirement_key.py  (2026-10-09) the six planted worlds, the
      1-minute path helpers, Roll estimators, the cross-sectional world rep
      (`_xs_world_rep`, used unchanged), the loop-family shape map. The
      single-world rep is COPIED as `_single_rep_ext` below (attributed) and
      extended with more truths and delays; its first draws are identical, which
      is checked (`--part reprocheck`).
  scripts/mc_bar_latency_edge.py      (2026-10-08) the loop's own families,
      cost resolution as the loop does it, positions and fine-grid fills.

PARTS
  t1      MC: noise-share line vs a mis-charged spread (exact 4-point-per-bar grid)
  t2t3    MC: retention line and declared-horizon line (1-minute grid; dk worlds
          + a trend half-life family)
  census  real: retention census on cached 15m series, stratified, extended from 6
          instruments to ~220
  analyse sweeps, bands, leave-one-world-out, alternatives, sensitivity, the
          14 passes and the 16x5 table

Usage:
  py -3.14 scripts/mc_data_thresholds.py --part all --recorded-on 2026-10-09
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

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO))

import mc_data_requirement_key as dk  # noqa: E402  (worlds, helpers; 2026-10-09)

OUT = REPO / "artifacts" / "data_thresholds_2026-10-09"
CACHE = REPO / "data" / "cache"
SEED = 20261009
MIN_PER_YEAR = dk.MIN_PER_YEAR
T_PASS = dk.T_PASS            # proxy pass test t > 1.96 (not the KC4 judge)
INTERVAL_MIN = dk.INTERVAL_MIN

# ---- pre-registered loss and choice rule (preregistration.md) --------------
W_ME = 1.0
W_ND_T1 = 0.10
W_ND_T2 = 0.25
SENS_W_ND = (0.03, 0.10, 0.30, 1.0)
SENS_W_ME = (0.3, 1.0, 3.0)
BAND_REL = 0.05
BOOT = 200

RHO_GRID = [0.0] + [round(x, 3) for x in np.r_[np.arange(0.01, 0.10, 0.01),
                                                np.arange(0.10, 0.401, 0.025)]] + [1.01]
RET_GRID = [round(x, 2) for x in np.arange(0.30, 1.001, 0.05)]
HOR_GRID = [5, 10, 15, 20, 30, 40, 45, 60, 75, 90, 120, 150, 180, 240]
M_LO, M_HI = 0.25, 4.0      # charged/true spread, log-uniform (a priori)


def sha1_file(p: Path) -> str:
    h = hashlib.sha1()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def prereg_sha() -> str:
    return sha1_file(OUT / "preregistration.md")


def tstat(x):
    return dk.tstat(x)


# ===========================================================================
# PART T1 — noise share line (exact sampling at 4 points per bar)
# ===========================================================================

T1_SPREADS = (0.0002, 0.0005, 0.0010, 0.0020, 0.0040, 0.0080)
T1_SIGMAS = (0.10, 0.60)
T1_IVS = ("15m", "1h", "4h", "1d")
T1_NBARS = (2000, 16000)
T1_RULES = (("stretch", "none"), ("stretch", "real"), ("trend", "none"), ("trend", "real"))
#: power tuning (once, before any line was swept; stated): the trend drift's
#: per-bar sd is A_TREND x sigma_bar with half-life 20 bars; the reversion
#: deviation's sd is B_REV x sigma_bar with half-life 5 bars. Probe (sigma 60%,
#: spread 5 bps, 12 reps): (0.06, 0.6) truth passes 0-10% (no power);
#: (0.15, 1.5) 25-33% at 2,000 bars and 92-100% at 16,000; (0.3, 3.0) 83-100%.
#: (0.15, 1.5) chosen: MARGINAL edges are where a mis-charged spread decides.
A_TREND = 0.15
B_REV = 1.5
OFFS = (0, 1, 5, 15)        # minutes after each bar close: close, lam=1, lam=5, +15


def _t1_job(args):
    rule, edge, sigma, s, iv, nbar, rep = args
    key = f"t1|{rule}|{edge}|{sigma}|{s}|{iv}|{nbar}"
    rng = np.random.default_rng(SEED + 7 * rep + int(hashlib.sha1(key.encode()).hexdigest()[:7], 16))
    B = INTERVAL_MIN[iv]
    sig_min = sigma / math.sqrt(MIN_PER_YEAR)
    sig_bar = sig_min * math.sqrt(B)
    # time points: for every bar i, close t_i=(i+1)B and t_i+1, t_i+5, t_i+15
    # (for B=15 the +15 point IS the next close: reuse it)
    offs = [o for o in OFFS if o < B]
    tp = (np.arange(1, nbar + 1)[:, None] * B + np.array(offs)[None, :]).ravel()
    tp = np.r_[0, tp]
    dt = np.diff(tp).astype(float)
    # drift (trend real): AR(1) per bar, constant per minute inside the bar
    mu = np.zeros(len(dt))
    if rule == "trend" and edge == "real":
        phi = math.exp(-math.log(2) / 20.0)
        z = rng.standard_normal(nbar + 1) * A_TREND * sig_bar * math.sqrt(1 - phi * phi)
        from scipy.signal import lfilter
        m_bar = lfilter([1.0], [1.0, -phi], z) / B      # per-minute drift in bar k
        bar_of = np.minimum((tp[1:] - 1) // B, nbar)    # minute (t-1) lies in bar floor((t-1)/B)
        mu = m_bar[bar_of] * dt
    w = np.r_[0.0, np.cumsum(rng.standard_normal(len(dt)) * sig_min * np.sqrt(dt) + mu)]
    if rule == "stretch" and edge == "real":
        from scipy.signal import lfilter
        phi = math.exp(-math.log(2) / 5.0)
        dev_b = lfilter([1.0], [1.0, -phi],
                        rng.standard_normal(nbar + 2) * B_REV * sig_bar * math.sqrt(1 - phi * phi))
        # deviation evolves continuously: linear between bar closes
        pos_in = tp / B
        k = np.floor(pos_in).astype(int)
        fr = pos_in - k
        dev = dev_b[np.minimum(k, nbar + 1)] * (1 - fr) + dev_b[np.minimum(k + 1, nbar + 1)] * fr
        w = w + dev
    p = w                                   # efficient (mid) log price at tp
    q = p + (s / 2.0) * rng.choice((-1.0, 1.0), size=len(p))   # last-trade prints
    no = len(offs)
    idx_close = 1 + np.arange(nbar) * no            # index of close of bar i in tp
    def at(off):
        if off in offs:
            return idx_close + offs.index(off)
        return idx_close + no                       # next close (B == off)
    i1, i5, i15 = at(1), at(5), at(15)
    i15 = np.minimum(i15, len(p) - 1)
    closes, mids = q[idx_close], p[idx_close]
    n_rule = 20 if rule == "stretch" else 20
    pos = dk.rule_positions(closes, rule, n_rule)
    pos_mid = dk.rule_positions(mids, rule, n_rule)
    # bar verdict judged at the first observable print (+15m), cost charged later
    q15 = q[i15]
    g = pos[:-1] * np.diff(q15)
    ch = np.abs(np.diff(np.r_[0.0, pos]))[:-1]
    # truths: rule on mids, executed lam later at ask/bid, marked to mid
    def truth(ix):
        pp = p[ix]
        chm = np.abs(np.diff(np.r_[0.0, pos_mid]))[:-1]
        return pos_mid[:-1] * np.diff(pp) - (s / 2.0) * chm
    tr1, tr5, tr15 = truth(i1), truth(i5), truth(np.minimum(i15, len(p) - 1))
    half = nbar // 2
    rho15_true = (s * s / 2.0) / (sigma ** 2 * 15 / MIN_PER_YEAR + s * s / 2.0)
    rho15_hat = float(np.clip(rho15_true + rng.normal(0, 0.008), 0.0, 0.999))
    kk = rho15_hat / (1 - rho15_hat) * 15.0 / B
    rhoB_hat = kk / (1 + kk)
    kk_t = rho15_true / (1 - rho15_true) * 15.0 / B
    m = math.exp(rng.uniform(math.log(M_LO), math.log(M_HI)))
    # the estate's OLD convention (no U1): filled at the decision close
    g0 = pos[:-1] * np.diff(closes)
    return {"rule": rule, "edge": edge, "sigma": sigma, "s": s, "iv": iv, "nbar": nbar, "rep": rep,
            "n": int(len(g)), "Sg": float(g.sum()), "Sg2": float((g * g).sum()), "Sch": float(ch.sum()),
            "Sgch": float((g * ch).sum()),
            "close": {"n": int(len(g0)), "Sg": float(g0.sum()), "Sg2": float((g0 * g0).sum()),
                      "Sch": float(ch.sum()), "Sgch": float((g0 * ch).sum())},
            "truth1": bool(tstat(tr1) > T_PASS), "truth5": bool(tstat(tr5) > T_PASS),
            "truth15": bool(tstat(tr15) > T_PASS),
            "rho15_true": rho15_true, "rhoB_true": kk_t / (1 + kk_t), "rhoB_hat": rhoB_hat,
            "rho_own": dk.roll_rho(closes[:half]), "s_roll": dk.roll_spread(closes[:half]),
            "m": m}


def t_at_charge(c, cost_per_change):
    """Exact t-stat of r = g - k*ch from stored sums."""
    n = c["n"]
    if n < 10:
        return 0.0
    k = cost_per_change
    mean = (c["Sg"] - k * c["Sch"]) / n
    e2 = (c["Sg2"] - 2 * k * c["Sgch"] + k * k * c["Sch"]) / n
    var = (e2 - mean * mean) * n / (n - 1)
    if var <= 0:
        return 0.0
    return mean / math.sqrt(var) * math.sqrt(n)


def part_t1(workers, reps):
    jobs = [(r, e, sg, s, iv, nb, rep) for (r, e) in T1_RULES for sg in T1_SIGMAS for s in T1_SPREADS
            for iv in T1_IVS for nb in T1_NBARS for rep in range(reps)]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_t1_job, jobs, chunksize=8))
    return rows


# ===========================================================================
# PART T2/T3 — 1-minute grid worlds
# ===========================================================================

LAMS = (1, 5, 15, 30, 60)
DELAYS = (15, 30, 60)
HL_LIST = (5, 10, 20, 40, 60, 120, 240, 480, 1440)


def hl_world(h):
    """Trend whose drift has half-life h minutes. drift_sd scaled from
    dk's D_fast_trend (h=20) as 1/sqrt(h) so the information over one
    half-life is the same at every h (power tuning inherited, stated)."""
    sig_min = 0.60 / math.sqrt(MIN_PER_YEAR)
    return {"kind": "single", "shape": "trend", "rule": "trend", "n": 4, "years": 1,
            "sigma": 0.60, "spread": 0.0030, "fee": 0.0, "half_life_min": h,
            "drift_sd": 0.20 * sig_min * math.sqrt(20.0 / h),
            "intervals": ("15m", "1h", "4h"), "declared_horizon_min": h,
            "about": f"trend, drift AR(1) half-life {h} min; sigma 60%, spread 30 bps"}


WORLDS2 = dict(dk.WORLDS)
for _h in HL_LIST:
    WORLDS2[f"HL_{_h}"] = hl_world(_h)


def _single_rep_ext(args):
    """COPIED from scripts/mc_data_requirement_key.py `_single_world_rep`
    (2026-10-09) and extended: truths at lam in LAMS, print-delayed gross at
    d in DELAYS (retention curve and the g=60 judge), and the interpolated
    alternative. The draw ORDER is unchanged, so for dk's own worlds the
    path, prints and bar verdict equal dk's (checked in --part reprocheck)."""
    world, iv, rep = args
    W = WORLDS2[world]
    hw = dk.hash_world(world, iv)
    rng = np.random.default_rng(SEED + 1000 * rep + hw)
    B = INTERVAL_MIN[iv]
    n = W["years"] * MIN_PER_YEAR
    n -= n % B
    if W.get("ou_daily"):
        from scipy.signal import lfilter
        e = rng.standard_normal(n) * W["sigma"] / math.sqrt(MIN_PER_YEAR)
        phi = 1.0 - (1.0 / W["ou_daily"]) / 1440.0
        dev = lfilter([1.0], [1.0, -phi], rng.standard_normal(n) * W["ou_sd"] / math.sqrt(1440))
        p = np.r_[0.0, np.cumsum(e)] + np.r_[0.0, dev]
    else:
        mu = dk.ar_drift(rng, n, W["half_life_min"], W["drift_sd"]) if W.get("half_life_min") else None
        p = dk.efficient_path(rng, n, W["sigma"], mu)
    s = W["spread"]
    q = dk.prints(rng, p, s)
    nbar = n // B
    idx = np.arange(1, nbar + 1) * B
    closes, mids = q[idx], p[idx]
    pos = dk.rule_positions(closes, W["rule"], W["n"])
    pos_mid = dk.rule_positions(mids, W["rule"], W["n"])
    fee = W["fee"]
    bar = dk.bar_backtest(closes, pos, fee + s / 2.0)
    ch = np.abs(np.diff(np.r_[0.0, pos]))[:-1]
    gross0 = np.diff(closes) * pos[:-1]
    out = {"world": world, "iv": iv, "rep": rep, "bar_pass": bool(dk.verdict(bar)),
           "bar_t": tstat(bar), "declared_horizon_min": W.get("declared_horizon_min"),
           "gross0_mean": float(gross0.mean())}
    for lam in LAMS:
        lr = dk.live_returns(p, s, pos_mid, B, lam, fee, nbar)
        out[f"truth{lam}"] = bool(dk.verdict(lr))
    nb1 = nbar - 1
    for d in DELAYS:
        a = idx[:nb1] + d
        b = idx[:nb1] + B + d
        ok = b < len(q)
        dd = np.zeros(nb1)
        dd[ok] = pos[:nb1][ok] * (q[b[ok]] - q[a[ok]])
        out[f"R{d}"] = float(dd.mean() / gross0.mean()) if gross0.mean() > 0 else None
        net = dd - (fee + s / 2.0) * ch
        out[f"d{d}_pass"] = bool(dk.verdict(net))
        out[f"d{d}_t"] = tstat(net)
        if d == 15:
            # X: gross interpolated to lam = 1 from the d0 and +15 reads
            x = (14.0 / 15.0) * gross0 + (1.0 / 15.0) * dd - (fee + s / 2.0) * ch
            out["interp1_pass"] = bool(dk.verdict(x))
    out["retention"] = out["R15"]
    out["d15_pass_"] = out["d15_pass"]
    out["tick_pass"] = None
    return out


def _xs_rep(args):
    r = dk._xs_world_rep(args)          # used unchanged (2026-10-09)
    world = args[0]
    r["truth1"] = r["edge_pass"]
    r["truth15"] = r["edge15_pass"]
    r["R15"] = r["retention"]
    r["interp1_pass"] = None
    r["declared_horizon_min"] = dk.WORLDS[world].get("declared_horizon_min")
    return r


def part_t2t3(workers, reps, reps_hl):
    single = []
    for w, W in WORLDS2.items():
        if W["kind"] != "single":
            continue
        rr = reps_hl if w.startswith("HL_") else reps
        for iv in W["intervals"]:
            for r in range(rr):
                single.append((w, iv, r))
    xs = [(w, iv, r) for w, W in dk.WORLDS.items() if W["kind"] == "xs"
          for iv in W["intervals"] for r in range(reps)]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(_single_rep_ext, single, chunksize=1))
    with ProcessPoolExecutor(min(workers, 24)) as ex:
        rows += list(ex.map(_xs_rep, xs, chunksize=1))
    return rows


# ===========================================================================
# PART CENSUS — real retention on cached 15m series
# ===========================================================================

CENSUS_DAYS = 730
PASS_SYMBOLS = ("AMD.US", "CHFSGD.FOREX", "CHFZAR.FOREX", "ABBN.SW", "009150.KO", "AIQUY.US",
                "ATEYY.US", "CHRW.US", "DPLM.LSE", "MCK.US", "PSO.US", "MXNZAR.FOREX")


def census_symbols():
    files = sorted(os.path.basename(f) for f in glob.glob(str(CACHE / "*_15m.csv")))
    syms = [f[:-len("_15m.csv")] for f in files]

    def to_sym(stem):
        a, _, b = stem.rpartition("_")
        return f"{a}.{b}"
    cc = [s for s in syms if s.endswith("_CC")]
    majors = [s for s in cc if s.split("-")[0] in dk.MAJORS]
    alts = [s for s in cc if s not in majors]
    fx = [s for s in syms if s.endswith("_FOREX")]
    us = [s for s in syms if s.endswith("_US")]
    other = [s for s in syms if not (s.endswith("_CC") or s.endswith("_FOREX") or s.endswith("_US"))]
    pick = list(majors) + alts[::5] + fx[::3] + us[::8] + other[::2]
    out = sorted({to_sym(s) for s in pick} | set(PASS_SYMBOLS))
    return out


def _census_job(args):
    sym, cost, fams = args
    import mc_bar_latency_edge as mbl     # 2026-10-08: positions, fine_returns
    import run_specifications as rs
    path = mbl.cache_file(sym, "15m")
    if not path.exists():
        return {"symbol": sym, "absent": path.name}
    fine = mbl.load_close(path)
    if len(fine) < 5000:
        return {"symbol": sym, "short": len(fine)}
    mins = np.array([mbl._minutes(t) for t, _ in fine], dtype=np.int64)
    keep = mins >= mins[-1] - CENSUS_DAYS * 1440
    fine = [x for x, k in zip(fine, keep) if k]
    mins = mins[keep]
    logf = np.log(np.array([v for _, v in fine]))
    rows = []
    for iv, bm in INTERVAL_MIN.items():
        bucket = mins // bm
        last = np.r_[np.nonzero(np.diff(bucket))[0], len(bucket) - 1]
        end_idx = last.astype(np.int64)
        bars = [fine[i] for i in end_idx]
        if len(bars) < rs.WARMUP + 100:
            continue
        start_j = int(end_idx[rs.WARMUP]) + 1
        per_year = (len(logf) - start_j) / ((mins[-1] - mins[start_j - 1]) / (365.25 * 1440))
        for fam in fams:
            params = rs.GRIDS[fam][1]
            p = mbl.positions(bars, fam, params)
            flips = int(np.abs(np.diff(p[rs.WARMUP:].astype(int))).sum())
            res = {"symbol": sym, "interval": iv, "family": fam, "bars": len(bars), "flips": flips,
                   "cost_rt": cost}
            for k in (0, 1, 2, 4):
                xg = mbl.fine_returns(logf, end_idx, p, 0.0, start_j, lag_fine=k)
                xn = mbl.fine_returns(logf, end_idx, p, cost, start_j, lag_fine=k)
                res[f"g{k}_mean"] = float(xg.mean())
                res[f"g{k}_sr"] = mbl.sharpe(xg, per_year)
                res[f"n{k}_t"] = tstat(xn)
                res[f"n{k}_sr"] = mbl.sharpe(xn, per_year)
            rows.append(res)
    return {"symbol": sym, "rows": rows}


def part_census(workers, run_on):
    import mc_bar_latency_edge as mbl
    syms = census_symbols()
    costs, fams = mbl.loop_costs(syms, run_on)
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(_census_job, [(s, costs[s][0], fams) for s in syms], chunksize=1))
    rows = [r for blk in res for r in blk.get("rows", [])]
    skipped = [{k: v for k, v in blk.items() if k != "rows"} for blk in res if "rows" not in blk]
    return {"symbols": syms, "costs": {s: list(costs[s]) for s in syms}, "rows": rows,
            "skipped": skipped, "days": CENSUS_DAYS}


# ===========================================================================
# ANALYSIS helpers
# ===========================================================================


def band_and_choice(grid, cost_fn, fp_fn, boot_cost_fn):
    costs = [cost_fn(x) for x in grid]
    i0 = int(np.argmin(costs))
    cmin = costs[i0]
    se = boot_cost_fn(grid[i0])
    tol = max(BAND_REL * cmin, se)
    band = [x for x, c in zip(grid, costs) if c <= cmin + tol]
    fps = {x: fp_fn(x) for x in band}
    chosen = min(band, key=lambda x: (fps[x], grid.index(x)))
    return {"grid": grid, "cost": costs, "argmin": grid[i0], "cost_min": cmin, "boot_se": se,
            "band": band, "band_share_of_range": len(band) / len(grid), "chosen": chosen,
            "pinned": len(band) / len(grid) <= 0.5}


def boot_se(rows, group_key, cost_of_rows, seed):
    rng = np.random.default_rng(seed)
    groups = {}
    for r in rows:
        groups.setdefault(group_key(r), []).append(r)
    keys = sorted(groups)
    vals = []
    for _ in range(BOOT):
        pick = rng.integers(0, len(keys), len(keys))
        rr = [r for k in pick for r in groups[keys[k]]]
        vals.append(cost_of_rows(rr))
    return float(np.std(vals, ddof=1))


# ---- T1 scoring ------------------------------------------------------------


def t1_decide(r, line, stat="rhoB_hat", sign_only=False):
    if sign_only and r["rule"] != "stretch":
        return False
    return r[stat] > line


T1_JUDGE = {"mode": "plus15"}   # "plus15" (U1, ratified) or "close" (old convention)


def t1_verdict(r, m=None, charge=None):
    s = r["s"]
    k = (charge if charge is not None else (m if m is not None else r["m"]) * s) / 2.0
    src = r["close"] if T1_JUDGE["mode"] == "close" else r
    return t_at_charge(src, k) > T_PASS


def t1_consequence(rows):
    """How often does replacing the charged spread by the true one CHANGE the
    verdict, by noise-share band, and is the changed verdict then right?"""
    bands = [0, 0.01, 0.02, 0.05, 0.10, 0.20, 0.40, 1.01]
    out = {}
    for lo, hi in zip(bands[:-1], bands[1:]):
        rr = [r for r in rows if lo <= r["rhoB_hat"] < hi]
        ch = [r for r in rr if t1_verdict(r) != t1_verdict(r, m=1.0)]
        out[f"[{lo},{hi})"] = {"n": len(rr), "verdict_changed": len(ch),
                               "changed_and_now_right": sum(1 for r in ch if t1_verdict(r, m=1.0) == r["truth1"]),
                               "changed_and_now_wrong": sum(1 for r in ch if t1_verdict(r, m=1.0) != r["truth1"]),
                               "false_pass_no_t1": sum(1 for r in rr if t1_verdict(r) and not r["truth1"]),
                               "false_pass_with_t1": sum(1 for r in rr if t1_verdict(r, m=1.0) and not r["truth1"])}
    return out


def t1_tally(rows, demand_fn, truth="truth1", w_me=W_ME, w_nd=W_ND_T1, faithful=False, verdict_fn=None):
    fp = me = nd = dem = 0
    for r in rows:
        tr = r[truth]
        v_no = verdict_fn(r) if verdict_fn else t1_verdict(r)
        if demand_fn(r):
            dem += 1
            if v_no == tr:
                nd += 1
            if faithful:
                v1 = t1_verdict(r, m=1.0)
                fp += int(v1 and not tr)
                me += int((not v1) and tr)
            continue
        fp += int(v_no and not tr)
        me += int((not v_no) and tr)
    return {"FP": fp, "ME": me, "ND": nd, "demands": dem, "n": len(rows),
            "cost": fp + w_me * me + w_nd * nd}


def analyse_t1(rows):
    out = {"judge": T1_JUDGE["mode"], "n_cells": len(rows), "consequence_by_rho": t1_consequence(rows)}
    grp = lambda r: (r["rule"], r["edge"], r["sigma"], r["rep"])  # noqa: E731

    def cost_line(x, rr=rows, w_me=W_ME, w_nd=W_ND_T1, truth="truth1", faithful=False, sign_only=False):
        return t1_tally(rr, lambda r: t1_decide(r, x, sign_only=sign_only), truth, w_me, w_nd,
                        faithful)["cost"]
    res = band_and_choice(
        RHO_GRID, cost_line,
        lambda x: t1_tally(rows, lambda r: t1_decide(r, x))["FP"],
        lambda x: boot_se(rows, grp, lambda rr: cost_line(x, rr), SEED + 11))
    res["tallies"] = {str(x): t1_tally(rows, lambda r, x=x: t1_decide(r, x)) for x in RHO_GRID}
    out["primary"] = res
    # by rule sign and by world
    out["by_world_at_line"] = {}
    for x in (0.0, 0.05, 0.10, 0.20, res["chosen"], 1.01):
        d = {}
        for (rl, ed) in T1_RULES:
            for sg in T1_SIGMAS:
                rr = [r for r in rows if r["rule"] == rl and r["edge"] == ed and r["sigma"] == sg]
                d[f"{rl}|{ed}|{sg}"] = t1_tally(rr, lambda r: t1_decide(r, x))
        out["by_world_at_line"][str(x)] = d
    # sensitivity
    sens = {}
    for wn in SENS_W_ND:
        for wm in SENS_W_ME:
            cs = [cost_line(x, w_me=wm, w_nd=wn) for x in RHO_GRID]
            sens[f"w_nd={wn},w_me={wm}"] = RHO_GRID[int(np.argmin(cs))]
    out["sensitivity_argmin"] = sens
    for tr in ("truth5", "truth15"):
        cs = [cost_line(x, truth=tr) for x in RHO_GRID]
        out[f"argmin_{tr}"] = RHO_GRID[int(np.argmin(cs))]
    cs = [cost_line(x, faithful=True) for x in RHO_GRID]
    out["argmin_faithful_demanded_judged_at_true_spread"] = RHO_GRID[int(np.argmin(cs))]
    out["faithful_curve"] = cs
    # fixed m (the misestimate's distribution is a priori: condition on it)
    out["argmin_fixed_m"] = {}
    for mm in (0.25, 0.5, 1.0, 2.0, 4.0):
        cs = [t1_tally(rows, lambda r, x=x: t1_decide(r, x),
                       verdict_fn=lambda r, mm=mm: t1_verdict(r, m=mm))["cost"] for x in RHO_GRID]
        out["argmin_fixed_m"][str(mm)] = {"argmin": RHO_GRID[int(np.argmin(cs))], "curve": cs}
    # sample length
    out["argmin_by_nbar"] = {}
    for nb in T1_NBARS:
        rr = [r for r in rows if r["nbar"] == nb]
        cs = [cost_line(x, rr) for x in RHO_GRID]
        out["argmin_by_nbar"][str(nb)] = {"argmin": RHO_GRID[int(np.argmin(cs))], "curve": cs}
    # oracle rho vs estimated
    cs = [t1_tally(rows, lambda r, x=x: r["rhoB_true"] > x)["cost"] for x in RHO_GRID]
    out["argmin_oracle_rho"] = RHO_GRID[int(np.argmin(cs))]
    # alternatives
    alts = {}
    alts["never_demand"] = t1_tally(rows, lambda r: False)
    alts["always_demand"] = t1_tally(rows, lambda r: True)
    alts["C1_charge_max_m_s_roll"] = t1_tally(
        rows, lambda r: False, verdict_fn=lambda r: t1_verdict(r, charge=max(r["m"] * r["s"], r["s_roll"])))
    alts["C1r_roll_charge_reversion_only"] = t1_tally(
        rows, lambda r: False,
        verdict_fn=lambda r: t1_verdict(r, charge=(max(r["m"] * r["s"], r["s_roll"])
                                                   if r["rule"] == "stretch" else r["m"] * r["s"])))
    # C4: demand keyed on the VERDICT, not on rho: measure the spread for a cell
    # that passes (C4a) or is within one t of passing (C4b) at the charged spread
    def t_m(r):
        src = r["close"] if T1_JUDGE["mode"] == "close" else r
        return t_at_charge(src, r["m"] * r["s"] / 2.0)
    alts["C4a_demand_iff_passes_at_charged"] = t1_tally(rows, lambda r: t_m(r) > T_PASS)
    alts["C4b_demand_iff_t_within_1_of_pass"] = t1_tally(rows, lambda r: t_m(r) > T_PASS - 1.0)
    # FAITHFUL (a demanded cell is judged at +15m with the TRUE spread, so a
    # measured spread fixes only the spread part of an error, never the delay)
    out["faithful"] = {
        "never": t1_tally(rows, lambda r: False, faithful=True),
        "always": t1_tally(rows, lambda r: True, faithful=True),
        "line_0.10": t1_tally(rows, lambda r: t1_decide(r, 0.10), faithful=True),
        "line_0.02": t1_tally(rows, lambda r: t1_decide(r, 0.02), faithful=True),
        "C4a": t1_tally(rows, lambda r: t_m(r) > T_PASS, faithful=True),
        "C4b": t1_tally(rows, lambda r: t_m(r) > T_PASS - 1.0, faithful=True),
        "C4b_w_per_instrument": t1_tally(rows, lambda r: t_m(r) > T_PASS - 1.0, faithful=True,
                                         w_nd=W_ND_T1 / 80.0),
        "always_w_per_instrument": t1_tally(rows, lambda r: True, faithful=True, w_nd=W_ND_T1 / 80.0)}
    # POST HOC (found after looking, labelled): one quote sample serves every
    # cell of an instrument (16 families x 5 intervals), so a per-cell needless
    # weight of 0.1 overstates the cost ~80x
    cs = [cost_line(x, w_nd=W_ND_T1 / 80.0) for x in RHO_GRID]
    out["POSTHOC_per_instrument_weight_argmin"] = {"w_nd": W_ND_T1 / 80.0, "argmin": RHO_GRID[int(np.argmin(cs))],
                                                   "curve": cs,
                                                   "C4a": t1_tally(rows, lambda r: t_m(r) > T_PASS,
                                                                   w_nd=W_ND_T1 / 80.0),
                                                   "C4b": t1_tally(rows, lambda r: t_m(r) > T_PASS - 1.0,
                                                                   w_nd=W_ND_T1 / 80.0)}
    # sign-only line (bias sign from the ratified shape map)
    cs = [cost_line(x, sign_only=True) for x in RHO_GRID]
    alts["C3_line_on_false_pass_signed_shapes_only"] = {"argmin": RHO_GRID[int(np.argmin(cs))],
                                                         "cost_min": min(cs), "curve": cs}
    # C2: rho x n_changes (bounce-t statistic)
    stat = lambda r: r["rhoB_hat"] * r["Sch"]  # noqa: E731
    g2 = [0.0] + list(np.round(np.logspace(-2, 3, 21), 4)) + [1e9]
    cs = [t1_tally(rows, lambda r, x=x: stat(r) > x)["cost"] for x in g2]
    alts["C2_rho_x_changes"] = {"grid": g2, "curve": cs, "argmin": g2[int(np.argmin(cs))],
                                "cost_min": min(cs)}
    out["alternatives"] = alts
    # leave-one-world-out
    worlds = sorted({(r["rule"], r["edge"], r["sigma"]) for r in rows})
    lowo_line = lowo_c2 = 0.0
    picks = {}
    for wo in worlds:
        tr_ = [r for r in rows if (r["rule"], r["edge"], r["sigma"]) != wo]
        te_ = [r for r in rows if (r["rule"], r["edge"], r["sigma"]) == wo]
        x = RHO_GRID[int(np.argmin([cost_line(x, tr_) for x in RHO_GRID]))]
        y = g2[int(np.argmin([t1_tally(tr_, lambda r, y=y: stat(r) > y)["cost"] for y in g2]))]
        picks["|".join(map(str, wo))] = {"rho_line": x, "c2_line": y}
        lowo_line += cost_line(x, te_)
        lowo_c2 += t1_tally(te_, lambda r: stat(r) > y)["cost"]
    out["lowo"] = {"line_cost": lowo_line, "c2_cost": lowo_c2, "picks": picks}
    # the theory check: bounce t-stat ~ (c - m) sqrt(2 rho) sqrt(N/hold)
    return out


def _t1_close(rows):
    """The same sweep under the OLD fill convention (decision close), to show
    what U1 already removes."""
    T1_JUDGE["mode"] = "close"
    try:
        return analyse_t1(rows)
    finally:
        T1_JUDGE["mode"] = "plus15"


# ---- T2 scoring -------------------------------------------------------------


def t2_decide(c, line, mode="line"):
    if mode == "haircut":
        return False
    if mode == "flip":
        return bool(c["bar_pass"]) and not bool(c["d15_pass"])
    if not c["bar_pass"]:
        return False
    r = c.get("R15")
    return r is None or r < line


def t2_tally(cells, line, mode="line", truth="truth1", w_me=W_ME, w_nd=W_ND_T2, judge="d15_pass"):
    fp = me = nd = dem = 0
    by_rep = {}
    for c in cells:
        tr = c[truth]
        v = c[judge] if c.get(judge) is not None else c["d15_pass"]
        d = t2_decide(c, line, mode)
        if d:
            dem += 1
            if v == tr and not (c.get("tick_pass") and not v):
                nd += 1
        else:
            fp += int(v and not tr)
            me += int((not v) and tr)
        if c.get("tick_pass") is not None:
            k = (c["world"], c["rep"])
            by_rep.setdefault(k, [False, False])
            by_rep[k][0] |= bool(c["tick_pass"])
            by_rep[k][1] |= bool(d or (v and tr))
    mt = sum(1 for t, h in by_rep.values() if t and not h)
    return {"FP": fp, "ME": me, "ND": nd, "demands": dem, "n": len(cells), "missed_tick": mt,
            "cost": fp + w_me * me + w_nd * nd + w_me * mt}


def analyse_t2(rows):
    cells = [r for r in rows]
    out = {"n_cells": len(cells)}
    grp = lambda c: (c["world"], c["rep"])  # noqa: E731
    cost = lambda x, cc=cells, **kw: t2_tally(cc, x, **kw)["cost"]  # noqa: E731
    res = band_and_choice(RET_GRID, cost, lambda x: t2_tally(cells, x)["FP"],
                          lambda x: boot_se(cells, grp, lambda cc: cost(x, cc), SEED + 12))
    res["tallies"] = {str(x): t2_tally(cells, x) for x in RET_GRID}
    out["primary"] = res
    out["alternatives"] = {m: t2_tally(cells, 0.0, mode=m) for m in ("haircut", "flip")}
    xi = [c for c in cells if c.get("interp1_pass") is not None]
    out["alternatives"]["interp_to_lam1 (single worlds only)"] = t2_tally(xi, 0.0, mode="haircut",
                                                                          judge="interp1_pass")
    out["alternatives"]["haircut_same_cells_as_interp"] = t2_tally(xi, 0.0, mode="haircut")
    sens = {}
    for wn in SENS_W_ND:
        for wm in SENS_W_ME:
            cs = [cost(x, w_me=wm, w_nd=wn) for x in RET_GRID]
            sens[f"w_nd={wn},w_me={wm}"] = RET_GRID[int(np.argmin(cs))]
    out["sensitivity_argmin"] = sens
    for tr in ("truth15",):
        cs = [cost(x, truth=tr) for x in RET_GRID]
        out[f"argmin_{tr}"] = {"argmin": RET_GRID[int(np.argmin(cs))], "curve": cs,
                               "haircut": t2_tally(cells, 0, mode="haircut", truth=tr),
                               "flip": t2_tally(cells, 0, mode="flip", truth=tr)}
    single = [c for c in cells if "truth5" in c]
    for tr in ("truth5", "truth30", "truth60"):
        cs = [cost(x, cc=single, truth=tr) for x in RET_GRID]
        out[f"argmin_{tr}_single_worlds"] = {"argmin": RET_GRID[int(np.argmin(cs))], "curve": cs,
                                             "haircut": t2_tally(single, 0, mode="haircut", truth=tr),
                                             "flip": t2_tally(single, 0, mode="flip", truth=tr)}
    worlds = sorted({c["world"] for c in cells})
    lw = {"line": 0.0, "haircut": 0.0, "flip": 0.0, "picks": {}}
    for wo in worlds:
        tr_ = [c for c in cells if c["world"] != wo]
        te_ = [c for c in cells if c["world"] == wo]
        x = RET_GRID[int(np.argmin([cost(x, tr_) for x in RET_GRID]))]
        lw["picks"][wo] = x
        lw["line"] += cost(x, te_)
        lw["haircut"] += t2_tally(te_, 0, mode="haircut")["cost"]
        lw["flip"] += t2_tally(te_, 0, mode="flip")["cost"]
    out["lowo"] = lw
    out["by_world"] = {}
    for w in worlds:
        cc = [c for c in cells if c["world"] == w]
        out["by_world"][w] = {"line_0.70": t2_tally(cc, 0.70), f"line_{res['chosen']}": t2_tally(cc, res["chosen"]),
                              "haircut": t2_tally(cc, 0, mode="haircut"), "flip": t2_tally(cc, 0, mode="flip"),
                              "R15_median": _med([c.get("R15") for c in cc]),
                              "bar_pass": float(np.mean([c["bar_pass"] for c in cc])),
                              "truth1": float(np.mean([c["truth1"] for c in cc])),
                              "d15_pass": float(np.mean([c["d15_pass"] for c in cc]))}
    return out


def _med(xs):
    xs = [x for x in xs if x is not None and np.isfinite(x)]
    return float(np.median(xs)) if xs else None


# ---- T3 scoring -------------------------------------------------------------


def t3_tally(cells, hstar, truth, judge, w_me=W_ME, w_nd=W_ND_T2):
    fp = me = nd = dem = 0
    for c in cells:
        tr = c[truth]
        v = c[judge]
        if c["declared_horizon_min"] is not None and c["declared_horizon_min"] < hstar:
            dem += 1
            nd += int(v == tr)
        else:
            fp += int(v and not tr)
            me += int((not v) and tr)
    return {"FP": fp, "ME": me, "ND": nd, "demands": dem, "n": len(cells),
            "cost": fp + w_me * me + w_nd * nd}


def analyse_t3(rows):
    hl = [r for r in rows if r["world"].startswith("HL_")]
    out = {"n_cells": len(hl), "grid": HOR_GRID, "by_lam_g": {}}
    for g in (15, 60):
        judge = f"d{g}_pass"
        for lam in LAMS:
            tr = f"truth{lam}"
            cs = [t3_tally(hl, h, tr, judge)["cost"] for h in HOR_GRID]
            i0 = int(np.argmin(cs))
            tol = max(BAND_REL * cs[i0], boot_se(hl, lambda c: (c["world"], c["rep"]),
                                                  lambda cc: t3_tally(cc, HOR_GRID[i0], tr, judge)["cost"],
                                                  SEED + 13 + lam + g))
            band = [h for h, c in zip(HOR_GRID, cs) if c <= cs[i0] + tol]
            fps = {h: t3_tally(hl, h, tr, judge)["FP"] for h in band}
            out["by_lam_g"][f"g={g},lam={lam}"] = {
                "curve": cs, "argmin": HOR_GRID[i0], "band": band,
                "chosen": min(band, key=lambda h: (fps[h], HOR_GRID.index(h))),
                "never": t3_tally(hl, 0, tr, judge), "at_60": t3_tally(hl, 60, tr, judge)}
    # per half-life: does the cache verdict agree with truth? (the function itself)
    agree = {}
    for h in HL_LIST:
        for iv in ("15m", "1h", "4h"):
            cc = [c for c in hl if c["world"] == f"HL_{h}" and c["iv"] == iv]
            if not cc:
                continue
            d = {"n": len(cc), "bar_pass": float(np.mean([c["bar_pass"] for c in cc])),
                 "R15_med": _med([c["R15"] for c in cc]), "R30_med": _med([c["R30"] for c in cc]),
                 "R60_med": _med([c["R60"] for c in cc])}
            for lam in LAMS:
                d[f"truth{lam}"] = float(np.mean([c[f"truth{lam}"] for c in cc]))
            for g in (15, 60):
                d[f"d{g}_pass"] = float(np.mean([c[f"d{g}_pass"] for c in cc]))
                for lam in LAMS:
                    d[f"agree_g{g}_lam{lam}"] = float(np.mean([c[f"d{g}_pass"] == c[f"truth{lam}"] for c in cc]))
            agree[f"HL_{h}@{iv}"] = d
    out["agreement"] = agree
    return out


# ---- REAL ------------------------------------------------------------------


def analyse_real(census, r1):
    rows = census["rows"]
    out = {"n_rows": len(rows), "n_symbols": len({r["symbol"] for r in rows})}
    # retention distribution, mean-based, where the gross edge at d0 is real-ish
    ok = [r for r in rows if (r["g0_sr"] or 0) > 0.3 and r["g0_mean"] > 0]
    for r in ok:
        for k in (1, 2, 4):
            r[f"R{15 * k}"] = r[f"g{k}_mean"] / r["g0_mean"]
    out["cells_gross_sr_over_0.3"] = len(ok)
    out["share_below_line"] = {str(x): float(np.mean([r["R15"] < x for r in ok])) for x in RET_GRID}
    out["by_interval"] = {}
    for iv in INTERVAL_MIN:
        rr = [r for r in ok if r["interval"] == iv]
        if not rr:
            continue
        out["by_interval"][iv] = {"n": len(rr), "R15_median": _med([r["R15"] for r in rr]),
                                  "share_below": {str(x): float(np.mean([r["R15"] < x for r in rr]))
                                                  for x in (0.5, 0.6, 0.7, 0.8, 0.9)},
                                  "net_pass_d0": sum(1 for r in rr if r["n0_t"] > T_PASS),
                                  "net_pass_d0_fail_k1": sum(1 for r in rr if r["n0_t"] > T_PASS
                                                             and r["n1_t"] <= T_PASS)}
    # family x interval median R15 and share < 0.70 / chosen
    fi = {}
    for r in ok:
        fi.setdefault((r["family"], r["interval"]), []).append(r["R15"])
    out["family_interval"] = {f"{f}@{iv}": {"n": len(v), "R15_median": float(np.median(v)),
                                             "share_below_0.70": float(np.mean(np.array(v) < 0.70)),
                                             "share_below_0.50": float(np.mean(np.array(v) < 0.50))}
                              for (f, iv), v in sorted(fi.items())}
    # decay shape: among cells with 0.2 < R15 < 0.95, is R30 linear or exponential?
    dd = [r for r in ok if 0.2 < r["R15"] < 0.95]
    lin30 = [abs(r["R30"] - (1 - 2 * (1 - r["R15"]))) for r in dd]
    exp30 = [abs(r["R30"] - r["R15"] ** 2) for r in dd]
    lin60 = [abs(r["R60"] - (1 - 4 * (1 - r["R15"]))) for r in dd]
    exp60 = [abs(r["R60"] - r["R15"] ** 4) for r in dd]
    flat60 = [abs(r["R60"] - r["R15"]) for r in dd]
    out["decay_shape"] = {"n": len(dd), "median_R15": _med([r["R15"] for r in dd]),
                          "median_R30": _med([r["R30"] for r in dd]),
                          "median_R60": _med([r["R60"] for r in dd]),
                          "median_abs_err_R30": {"linear": _med(lin30), "exponential": _med(exp30)},
                          "median_abs_err_R60": {"linear": _med(lin60), "exponential": _med(exp60),
                                                 "flat(one-off loss)": _med(flat60)}}
    # the passes (1d bars from 15m, last 730 days: a different window from the pass)
    out["passes_plus15m_on_1d"] = {}
    passes = [json.loads(l) for l in (REPO / "data" / "loop_state" / "bg_passes.jsonl")
              .read_text(encoding="utf-8").splitlines() if l.strip()]
    cells = sorted({(r["instrument"], r["family"]) for r in passes if r.get("final_pass")})
    for inst, fam in cells:
        rr = [r for r in rows if r["symbol"] == inst and r["family"] == fam and r["interval"] == "1d"]
        if rr:
            r = rr[0]
            out["passes_plus15m_on_1d"][f"{inst}|{fam}"] = {
                "g0_sr": r["g0_sr"], "g1_sr": r["g1_sr"], "g4_sr": r["g4_sr"],
                "R15_mean": (r["g1_mean"] / r["g0_mean"]) if r["g0_mean"] > 0 else None,
                "R60_mean": (r["g4_mean"] / r["g0_mean"]) if r["g0_mean"] > 0 else None}
    # T1 volume on R1 rows (15m-scaled, as the ratified key measures it)
    vol = {}
    for x in RHO_GRID:
        d = {}
        for cls in ("crypto_major", "crypto_alt", "fx", "us_equity"):
            r15 = [r.get("rho_15m") for r in r1["rows"] if r["class"] == cls and r.get("rho_15m") is not None]
            for iv, mins in INTERVAL_MIN.items():
                vals = []
                for v in r15:
                    k = v / (1 - v) if v < 1 else 1e9
                    k *= 15.0 / mins
                    vals.append(k / (1 + k))
                d[f"{cls}@{iv}"] = float(np.mean(np.array(vals) > x))
        vol[str(x)] = d
    out["t1_share_flagged_by_class_interval"] = vol
    return out


# ===========================================================================


def input_digests():
    files = [REPO / "scripts" / "mc_data_requirement_key.py", REPO / "scripts" / "mc_bar_latency_edge.py",
             REPO / "scripts" / "run_specifications.py", REPO / "scripts" / "loop_background.py",
             REPO / "data" / "loop_state" / "bg_passes.jsonl",
             REPO / "artifacts" / "data_requirement_key_2026-10-09" / "r1_noise_share.json",
             REPO / "artifacts" / "cl39_data_gate_2026-10-09" / "A_passes_shadow.json",
             OUT / "preregistration.md"]
    return {str(p.relative_to(REPO)).replace("\\", "/"): sha1_file(p) for p in files if p.exists()}


def census_digests(syms):
    import mc_bar_latency_edge as mbl
    h = hashlib.sha1()
    for s in syms:
        p = mbl.cache_file(s, "15m")
        if p.exists():
            h.update(f"{s}:{sha1_file(p)}\n".encode())
    return h.hexdigest()


def dump(name, obj):
    blob = json.dumps(obj, indent=1, sort_keys=True, default=float)
    (OUT / name).write_text(blob, encoding="utf-8")
    return hashlib.sha1(blob.encode()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", default="all", choices=("all", "t1", "t2t3", "census", "analyse", "reprocheck"))
    ap.add_argument("--recorded-on", required=True)
    ap.add_argument("--reps-t1", type=int, default=25)
    ap.add_argument("--reps", type=int, default=60)
    ap.add_argument("--reps-hl", type=int, default=40)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 4))
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {"recorded_on": a.recorded_on, "seed": SEED, "prereg_sha1": prereg_sha()}
    if a.part == "reprocheck":
        bad = 0
        for w, iv in (("D_fast_trend", "15m"), ("C_bounce_reversion", "1h"), ("A_slow_trend", "1d")):
            x = dk._single_world_rep((w, iv, 0))
            y = _single_rep_ext((w, iv, 0))
            same = (x["bar_pass"] == y["bar_pass"] and abs(x["bar_t"] - y["bar_t"]) < 1e-9
                    and x["edge_pass"] == y["truth1"] and x["d15_pass"] == y["d15_pass"])
            print(w, iv, "IDENTICAL" if same else "DIFFERENT", x["bar_t"], y["bar_t"])
            bad += not same
        sys.exit(1 if bad else 0)
    if a.part in ("all", "t1"):
        rows = part_t1(a.workers, a.reps_t1)
        print("T1 rows", len(rows), dump(f"t1_rows{a.tag}.json", {"meta": meta, "rows": rows}))
    if a.part in ("all", "t2t3"):
        rows = part_t2t3(a.workers, a.reps, a.reps_hl)
        print("T2T3 rows", len(rows), dump(f"t2t3_rows{a.tag}.json", {"meta": meta, "rows": rows}))
    if a.part in ("all", "census"):
        cen = part_census(a.workers, a.recorded_on)
        cen["meta"] = dict(meta, cache_digest=census_digests(cen["symbols"]))
        print("CENSUS rows", len(cen["rows"]), dump(f"census_rows{a.tag}.json", cen))
    if a.part in ("all", "analyse"):
        t1 = json.loads((OUT / f"t1_rows{a.tag}.json").read_text(encoding="utf-8"))["rows"]
        t23 = json.loads((OUT / f"t2t3_rows{a.tag}.json").read_text(encoding="utf-8"))["rows"]
        cen = json.loads((OUT / f"census_rows{a.tag}.json").read_text(encoding="utf-8"))
        r1 = json.loads((REPO / "artifacts" / "data_requirement_key_2026-10-09" / "r1_noise_share.json")
                        .read_text(encoding="utf-8"))
        res = {"meta": dict(meta, inputs=input_digests(), census_cache_digest=cen["meta"]["cache_digest"]),
               "t1": analyse_t1(t1), "t1_close_judge": _t1_close(t1), "t2": analyse_t2(t23), "t3": analyse_t3(t23),
               "real": analyse_real(cen, r1)}
        print("ANALYSIS", dump(f"analysis{a.tag}.json", res))


if __name__ == "__main__":
    main()
