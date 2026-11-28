"""Joint signal replay, V2: the cost-corrected re-run of scripts/mc_joint_signal_replay.py.

WHY A V2 (2026-10-09). Commit 23ee23d (ledger addendum 677, research/
R-COST-CORRECTIONS.md) registered measurement CORRECTIONS: rows that restate a
mis-measured version's past valid range with the corrected version's terms,
recorded 2026-10-09, and resolved by any lookup whose `known_by` has reached
that date. It found that the original script, run before those rows existed,
priced CHFZAR and CHFSGD history on the REFUTED v1 spreads (CHFZAR 20.37 bp,
CHFSGD 11.51 bp: Corwin-Schultz on daily bars) while its SIZING
(`prt.rt_bps`, as of today) already read v2, so one run held two versions of
one instrument. This copy is otherwise the original line for line: same seed,
same cells, same bootstrap paths, same L grid. Its only behavioural difference
is the registry it calls, which now carries the corrections. `known_by` stays
2026-10-09, passed explicitly on every lookup, so the restated rows (CHFZAR@1c,
CHFSGD@1c) answer for the history; each cost grid records which schedule
version it resolved, the point-in-time v1 figure beside it for comparison, and
REFUSES to run if CHFZAR or CHFSGD did not resolve a correction row. The
original's artifacts are left untouched (append-only).

--- the original docstring follows, its false claim corrected in place ---

Joint signal replay: the estate's REAL passing signals, traded together under
the ratified L-derived risk framework, on a £10,000 IBKR bankroll — research
record, read by nothing.

Hussain, 2026-10-09: *"run the replay now as I need to see how much im gaining
against the losing table to see if i can take more or less risk"*.

What this does, and nothing more:
  1. Rebuilds each passing cell's ACTUAL daily position from its own rule
     (`run_specifications.SINGLE[family]` at the loop's pre-registered
     candidate `GRIDS[family][1]`, the one `judge_survivor` scored), on the
     cached daily closes (refresh=False — no vendor fetch).
  2. Fills every leg at the NEXT bar's open (the decision is taken on bar i's
     close; the fill is bar i+1's open, adjusted on the OHLCV cache's own
     basis) — the delay half of yesterday's config D
     (scripts/mc_judge_fill_cost_configs.py). The EMA cache defect named there
     (`_ema` keyed on (id(s), n)) is neutralised by clearing the cache before
     every cell.
  3. Splits each cell's history at the FIRST-READ holdout boundary
     (`holdout.boundary_for_dated` on the series as it stood on the earliest
     pass row's run_on — addendum 642's verdict of record).
  4. Sizes the book with the ratified framework (addendum 665, dated notes):
     the throttle code is IMPORTED from scripts/mc_portfolio_risk_thresholds.py
     (`proposed_weights`, `erc`, `econ`, `tier2`, `kelly_fraction_for`,
     `bm_mdd_quantile`, `worst_day`, `stress_corr`, `aligned_returns`,
     `rt_bps`), not re-implemented.
  5. Charges registry costs leg by leg (`build_default_registry().resolve`) at
     the notional actually deployed, at the trade day's GBP/USD and the trade
     day's unadjusted share price.
  6. Replays the joint book over the common holdout, and resamples the JOINT
     daily vector with a stationary bootstrap (Politis & Romano 1994), block
     length by the Politis-White (2004; Patton-Politis-White 2009) rule.

It decides nothing. It writes only under artifacts/joint_replay_2026-10-09_v2/.

PROVENANCE OF EVERY INPUT (R1)
* Cells: data/loop_state/bg_passes.jsonl (D). MXNZAR excluded: VOID,
  addendum 665.
* Rule and parameters: run_specifications.GRIDS[family][1] — the candidate
  the loop and the judge use (loop_background.judge_survivor:
  `next(v for v in variants if v[0] == candidate)`).
* Prices: data/cache/<SYM>_daily.csv (adjusted closes, the series the judge
  read) and <SYM>_ohlcv.csv (open, close, adjusted_close) — D, cached.
* Holdout boundary: holdout.boundary_for_dated, §46.9 (A, ruled).
* Economic floor inputs (capture per trip, trips/yr): artifacts/
  cost_wiring_2026-10-08/rejudge.json "recorded" rows — the same source the
  ratified break-test used (D, reused).
* Costs: execution/cost_registry.build_default_registry() (registered,
  interim/UNMEASURED by evidence grade). Every schedule used starts on or
  after 2026-09-11, so every historical trade is priced as of the EARLIEST
  registered effective date of its instrument, KNOWN BY 2026-10-09.
  CORRECTED: the original declared "there is one version per instrument".
  That was FALSE. CHFZAR carries v1 (2026-09-11 to 09-29) and v2 (from
  09-29); CHFSGD carries v1 (2026-09-11 to 10-01) and the synthetic v2 (from
  10-01). "As of the earliest" therefore resolved the refuted v1 in the
  original while sizing resolved v2. Under the registry of addendum 677 the
  same lookup, known by 2026-10-09, resolves the restated row (CHFZAR@1c:
  v2's 1.309 bp quoted spread; CHFSGD@1c: v2's synthetic 0.5522 bp leg sum and
  doubled commission) over v1's range, so P&L and sizing read the same terms.
  The four US equities have one version each and no correction: unchanged.
* GBP/USD: data/cache/GBPUSD_FOREX_daily.csv, dated, forward-filled.
* Backtest inflation 1.45x: the prior break-test (capital_formulation_
  breaktest.md §3, D), applied to the gross mean of each stream.
* Confidence 95% (delta 0.05): the estate's ruled level, reused.
* Bootstrap: 5,000 paths, 3 and 5 years: Hussain's brief (the counts are his).
* Breaker semantics (flatten at the close, no entries next day) and the
  cut-at-the-close timing: CHOSEN A PRIORI (E) — the ratified text names the
  breaker's size, not its action.

DETERMINISM: SEED fixed; no wall clock read in any decision; dates are
constants; every input file's sha1 is recorded at the END of the run (the
cache is live; a re-run that differs should be read against that digest).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import run_specifications as rs  # noqa: E402
import mc_portfolio_risk_thresholds as prt  # noqa: E402  (the ratified throttles)
from adaptive_apex.data_vendors.market_data import get_bars, get_daily_ohlcv  # noqa: E402
from adaptive_apex.runtime.regime_estimator import filtered_labels  # noqa: E402
from adaptive_apex.research.holdout import boundary_for_dated  # noqa: E402
from adaptive_apex.execution.cost_registry import build_default_registry  # noqa: E402

SEED = 20261009
FETCHED_ON = "2026-10-08"              # cache date; refresh=False everywhere
KNOWN_BY = date(2026, 10, 9)
BANKROLL = prt.BANKROLL                # £10,000, ruled 2026-10-09
INFLATION = prt.INFLATION              # 1.45
LS = (0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50)
OUT = REPO / "artifacts" / "joint_replay_2026-10-09_v2"
#: Instruments whose history must resolve a CORRECTION row (addendum 677).
MUST_RESOLVE_CORRECTION = ("CHFZAR.FOREX", "CHFSGD.FOREX")

#: (instrument, family as the pass row names it). The five economic cells and
#: the two the floor is expected to drop. MXNZAR is VOID (addendum 665).
CELLS = [("AMD.US", "breakout"), ("AMD.US", "ma_cross"), ("CHRW.US", "rsi_reversion"),
         ("AIQUY.US", "divergence"), ("CHFZAR.FOREX", "stretch_reversion"),
         ("CHFSGD.FOREX", "stretch_reversion"), ("ATEYY.US", "macd")]
INSTS = sorted({s for s, _ in CELLS})
SHIFT_SYM = "CHFZAR.FOREX"

_READ = set()


def sha1(p: Path) -> str:
    return hashlib.sha1(p.read_bytes()).hexdigest()


def universe():
    """Copied from scripts/counterfactual_cost_rejudge.py `_universe` (verbatim
    logic) so this script does not import the loop's sandboxed worker."""
    u = yaml.safe_load((REPO / "config" / "instrument_universe.yaml").read_text(encoding="utf-8"))
    _READ.add(REPO / "config" / "instrument_universe.yaml")
    for extra in ("instrument_universe_synced.yaml", "instrument_universe_discovered.yaml"):
        from adaptive_apex.prospecting.universe_files import machine_path as _mp   # R-CL244-5: under data/
        p = _mp(extra, REPO)
        if p.exists():
            _READ.add(p)
            d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            for cls, specs in d.items():
                have = {s["symbol"] for s in u.get(cls, [])}
                for s in specs or []:
                    if s.get("symbol") not in have:
                        u.setdefault(cls, []).append(s)
    return {s["symbol"]: s for specs in u.values() for s in specs}


def cache_path(sym, kind):
    return REPO / "data" / "cache" / f"{sym.replace('.', '_')}_{kind}.csv"


# ------------------------------------------------------------------ streams
def first_read_rows():
    rows = [json.loads(l) for l in (REPO / "data/loop_state/bg_passes.jsonl")
            .read_text(encoding="utf-8").splitlines() if l.strip()]
    _READ.add(REPO / "data/loop_state/bg_passes.jsonl")
    out = {}
    for r in rows:
        k = (r["instrument"], r["family"])
        if k not in out or r["run_on"] < out[k]["run_on"]:
            out[k] = r
    return out


def boundary(series, family, upto):
    """The judge's own split, on the series as it stood on `upto` (bars dated
    <= upto). Returns (dev_n, first holdout date, n dated rows)."""
    s = [x for x in series if x[0] <= upto]
    labels = filtered_labels([{"ts": d, "close": p} for d, p in s])
    dated = [(s[i][0], 0.0) for i in range(rs.WARMUP, len(s)) if s[i][0] in labels]
    b = boundary_for_dated(dated)
    return b.index, dated[b.index][0], len(dated), len(s)


def positions(series, family):
    """Bar-close decisions, walked exactly as single_returns walks them."""
    rs._ema.__defaults__[0].clear()           # EMA cache defect: clear per cell
    fn, cand = rs.SINGLE[family], rs.GRIDS[family][1]
    pos, out = 0, np.zeros(len(series), dtype=np.int8)
    for i in range(rs.WARMUP, len(series)):
        pos = fn(series, i, cand, pos)
        out[i] = 1 if pos else 0
    rs._ema.__defaults__[0].clear()
    return out, cand


def build_stream(sym, family, spec, shift=0):
    """Per-bar unit stream on the instrument's own calendar.
    u_i: return on £1 of committed notional on bar i, fills at bar i's OPEN
         for decisions taken at bar i-1's close.
    en_i / ex_i: a BUY / SELL_TO_CLOSE leg filled at bar i's open.
    b_i: in position after bar i's open fill."""
    series = get_bars(spec, interval="1d", fetched_on=FETCHED_ON, refresh=False)
    ohl = get_daily_ohlcv(spec, fetched_on=FETCHED_ON, refresh=False)
    _READ.add(cache_path(sym, "daily"))
    _READ.add(cache_path(sym, "ohlcv"))
    series = [(d[:10], float(v)) for d, v in series]
    if shift:
        # value dated k moves to the previous bar's date (the cross is dated one
        # bar LATE against its own USD legs: splice_seam fx_date_alignment.json)
        series = [(series[k - shift][0], series[k][1]) for k in range(shift, len(series))]
        dmap = [r[0] for r in ohl]
        ohl = [(dmap[k - shift],) + tuple(ohl[k][1:]) for k in range(shift, len(ohl))]
    o_by = {}
    for r in ohl:
        d, op, hi, lo, cl, adj = r[0][:10], r[1], r[2], r[3], r[4], r[5]
        if cl > 0 and op > 0 and adj > 0:
            o_by[d] = (op * adj / cl, adj, op, cl)       # adjusted open, adj close, raw open, raw close
    pos, cand = positions(series, family)
    n = len(series)
    dates = [d for d, _ in series]
    c = np.array([v for _, v in series])
    u = np.zeros(n); en = np.zeros(n, np.int8); ex = np.zeros(n, np.int8)
    b = np.zeros(n, np.int8); px = np.zeros(n); fallback = 0; bad_gap = 0
    for i in range(2, n):
        a_, b_ = pos[i - 2], pos[i - 1]
        b[i] = b_
        rt = c[i] / c[i - 1]
        cur, prev = o_by.get(dates[i]), o_by.get(dates[i - 1])
        if cur and prev:
            ron = cur[0] / prev[1]
            if abs(math.log(ron)) > 0.5:
                ron, bad_gap = 1.0, bad_gap + 1
            px[i] = cur[2]
        else:
            ron = 1.0                              # past the OHLCV cache: fill at the close
            px[i] = c[i - 1]
            if a_ != b_:
                fallback += 1
        rin = rt / ron
        if a_ and b_:
            u[i] = rt - 1
        elif b_ and not a_:
            u[i] = rin - 1
            en[i] = 1
        elif a_ and not b_:
            u[i] = ron - 1
            ex[i] = 1
    # instrument's own daily return (drift arm)
    r_inst = np.zeros(n)
    r_inst[1:] = c[1:] / c[:-1] - 1
    return {"sym": sym, "family": family, "dates": dates, "u": u, "en": en, "ex": ex,
            "b": b, "px": px, "pos": pos, "r_inst": r_inst, "candidate": cand,
            "series": series, "fill_fallback_legs": fallback, "gap_guarded": bad_gap,
            "ohlcv_last": max(o_by) if o_by else None}


def check_fx_dating(sym, spec):
    """Does the daily close dated d equal the last 15m close ON d, or on the
    bar before? (The direct test of the one-bar date offset.)"""
    daily = get_bars(spec, interval="1d", fetched_on=FETCHED_ON, refresh=False)
    fine = get_bars(spec, interval="15m", fetched_on=FETCHED_ON, refresh=False)
    _READ.add(cache_path(sym, "15m"))
    last = {}
    for t, v in fine:
        last[t[:10]] = v
    ds = sorted(last)
    prev_of = {ds[k]: ds[k - 1] for k in range(1, len(ds))}
    same = before = n = 0
    for d, v in daily:
        d = d[:10]
        if d in last and d in prev_of:
            n += 1
            same += abs(last[d] / v - 1) < 1e-3
            before += abs(last[prev_of[d]] / v - 1) < 1e-3
    return {"compared_days": n, "match_same_date": same, "match_previous_date": before}


# ------------------------------------------------------------------- costs
class CostGrid:
    """Per-leg bps on a (log size_usd, log price) grid from the registry,
    bilinear in logs. Resolved as of the instrument's earliest schedule."""

    def __init__(self, reg, sym, pmin, pmax):
        self.sym = sym
        sch = [s for s in reg._schedules if s.instrument_id == sym and s.venue == "ibkr"]
        self.as_of = min(s.effective_from for s in sch)
        self.versions = sorted({(str(s.effective_from), str(s.effective_to)) for s in sch})
        self.per_share = sym.endswith(".US")
        kw = dict(instrument_id=sym, venue_id="ibkr", account_class="retail_spot",
                  side="BUY", size_usd=1000.0, as_of_timestamp=self.as_of,
                  share_price_usd=pmin if self.per_share else None)
        probe = reg.resolve(known_by=KNOWN_BY, **kw)
        pit = reg.resolve(known_by=self.as_of, **kw)   # point-in-time: what the original priced
        self.resolved = {"schedule": f"{probe.schedule_id}@{probe.schedule_version}",
                         "corrects": [f"{i}@{v}" for i, v in probe.corrects],
                         "spread_bps": probe.spread_cost.bps,
                         "buy_total_bps_at_usd1000": probe.total_bps,
                         "point_in_time_schedule": f"{pit.schedule_id}@{pit.schedule_version}",
                         "point_in_time_spread_bps": pit.spread_cost.bps,
                         "point_in_time_buy_total_bps_at_usd1000": pit.total_bps}
        if sym in MUST_RESOLVE_CORRECTION and not probe.corrects:
            raise SystemExit(f"{sym}: history resolved {self.resolved['schedule']}, "
                             "not a correction row; the v2 premise does not hold")
        self.ls = np.linspace(math.log(5.0), math.log(60_000.0), 160)
        self.lp = (np.linspace(math.log(pmin * 0.8), math.log(pmax * 1.25), 60)
                   if self.per_share else np.array([0.0, 1.0]))
        self.tab = {}
        for side in ("BUY", "SELL_TO_CLOSE"):
            t = np.zeros((len(self.ls), len(self.lp)))
            for i, a in enumerate(self.ls):
                for j, p in enumerate(self.lp):
                    t[i, j] = self.direct(reg, side, math.exp(a), math.exp(p))
            self.tab[side] = t

    def direct(self, reg, side, size_usd, price):
        return reg.resolve(instrument_id=self.sym, venue_id="ibkr", account_class="retail_spot",
                           side=side, size_usd=size_usd, as_of_timestamp=self.as_of,
                           known_by=KNOWN_BY,
                           share_price_usd=price if self.per_share else None).total_bps

    def bps(self, side, size_usd, price):
        t = self.tab[side]
        x = np.clip(np.log(np.maximum(size_usd, 1e-9)), self.ls[0], self.ls[-1])
        fx = (x - self.ls[0]) / (self.ls[1] - self.ls[0])
        i0 = np.clip(np.floor(fx).astype(int), 0, len(self.ls) - 2)
        wx = fx - i0
        if self.per_share:
            y = np.clip(np.log(np.maximum(price, 1e-9)), self.lp[0], self.lp[-1])
            fy = (y - self.lp[0]) / (self.lp[1] - self.lp[0])
            j0 = np.clip(np.floor(fy).astype(int), 0, len(self.lp) - 2)
            wy = fy - j0
        else:
            j0, wy = np.zeros_like(i0), np.zeros_like(wx)
        return ((1 - wx) * (1 - wy) * t[i0, j0] + wx * (1 - wy) * t[i0 + 1, j0]
                + (1 - wx) * wy * t[i0, j0 + 1] + wx * wy * t[i0 + 1, j0 + 1])


def load_gbpusd():
    p = REPO / "data" / "cache" / "GBPUSD_FOREX_daily.csv"
    _READ.add(p)
    out = {}
    with p.open(encoding="utf-8") as fh:
        for row in csv.reader(fh):
            if row and row[0] != "date":
                try:
                    out[row[0][:10]] = float(row[1])
                except ValueError:
                    pass
    return out


# ----------------------------------------------------------- block length
def politis_white(x):
    """Politis & White (2004) automatic block length for the STATIONARY
    bootstrap, with the Patton, Politis & White (2009) correction
    (D_SB = 2 g(0)^2). Flat-top lag window; c = 2, K_N = max(5, sqrt(log10 n))."""
    x = np.asarray(x, float)
    n = len(x)
    x = x - x.mean()
    kn = max(5, int(math.ceil(math.sqrt(math.log10(n)))))
    mmax = int(math.ceil(math.sqrt(n))) + kn
    bmax = int(math.ceil(min(3 * math.sqrt(n), n / 3)))
    var = (x @ x) / n
    acov = np.array([(x[:n - k] @ x[k:]) / n for k in range(mmax + 1)])
    rho = acov / var
    th = 2.0 * math.sqrt(math.log10(n) / n)
    mhat = None
    for m in range(1, mmax - kn + 1):
        if np.all(np.abs(rho[m + 1:m + 1 + kn]) < th):
            mhat = m
            break
    if mhat is None:
        mhat = mmax
    M = min(2 * mhat, mmax)
    ks = np.arange(-M, M + 1)
    z = np.abs(ks) / M
    lam = np.where(z <= 0.5, 1.0, np.where(z <= 1.0, 2 * (1 - z), 0.0))
    R = acov[np.abs(ks)]
    G = float(np.sum(lam * np.abs(ks) * R))
    g0 = float(np.sum(lam * R))
    D = 2 * g0 * g0
    if D <= 0 or G == 0:
        return 1.0, {"mhat": mhat, "M": M}
    b = (2 * G * G / D) ** (1 / 3) * n ** (1 / 3)
    return float(min(max(b, 1.0), bmax)), {"mhat": mhat, "M": M, "bmax": bmax}


def boot_index(rng, n_hist, P, T, block):
    """Stationary bootstrap (Politis & Romano 1994), circular — the same
    construction as mc_portfolio_risk_thresholds.boot_index, with the mean
    block length as an argument rather than a module constant."""
    idx = np.empty((P, T), dtype=np.int64)
    idx[:, 0] = rng.integers(0, n_hist, P)
    jump = rng.random((P, T)) < 1.0 / block
    fresh = rng.integers(0, n_hist, (P, T))
    for t in range(1, T):
        nxt = (idx[:, t - 1] + 1) % n_hist
        idx[:, t] = np.where(jump[:, t], fresh[:, t], nxt)
    return idx


# ------------------------------------------------------------------ engine
def simulate(J, idx, w, L, *, breaker_gbp, cost_mult=1.0, gz_entries=False,
             ramp=False, dpy=252.0, fx_translate=False):
    """One engine for the replay (idx = the calendar, P = 1) and the bootstrap.

    Per strategy a COMMITTED notional (a sleeve) N is set at each real entry leg to
    w x m x equity (m = the Tier-2 step, ratified: 1, 1/2 at L/2, 1/4 at 3L/4,
    0 and halted at L) and held for the trade; the day's P&L is N x u. Costs
    are charged on real legs only, at N, at the day's GBP/USD and price. A
    step DOWN cuts open positions at the close (cost paid on the cut); a step
    up applies to the next entry (never daily trims). The hard stop closes
    everything and halts. The breaker: a day losing more than breaker_gbp
    flattens at the close and blocks entries for the next day (E, declared)."""
    P, T = idx.shape
    S = len(w)
    U, EN, EX, B, PX, FX = J["u"], J["en"], J["ex"], J["b"], J["px"], J["gbpusd"]
    if fx_translate:
        U = J["u_fx"]
    grids = J["grids"]
    E = np.full(P, BANKROLL)
    peak = E.copy()
    maxdd = np.zeros(P)
    maxdd_gbp = np.zeros(P)
    halted = np.zeros(P, bool)
    stop_hit = np.zeros(P, bool)
    N = np.zeros((P, S))
    ML = np.ones((P, S))          # the Tier-2 level each committed notional was set at
    block_next = np.zeros(P, bool)
    under = np.zeros(P)
    spell = np.zeros(P)
    longest = np.zeros(P)
    gross_sum = np.zeros(P)
    deployed_gbp = np.zeros(P)
    cost_paid = np.zeros(P)
    breaker_n = np.zeros(P)
    legs = np.zeros(P)
    spnl = np.zeros((P, S))
    curve = np.zeros((P, T)) if P == 1 else None
    ramp_steps = (0.25, 0.5, 1.0)
    step_i = np.zeros(P, dtype=np.int64)
    dial = np.zeros(P, bool)
    wv = np.asarray(w)[None, :]

    def leg_cost(side, amt, d):
        out = np.zeros_like(amt)
        for s in range(S):
            a = amt[:, s]
            if not np.any(a > 0):
                continue
            size_usd = np.maximum(a, 1.0) * FX[d]
            out[:, s] = grids[s].bps(side, size_usd, PX[d, s]) / 1e4 * a
        return out * cost_mult

    for t in range(T):
        d = idx[:, t]
        u, en, ex, bb = U[d], EN[d].astype(bool), EX[d].astype(bool), B[d].astype(bool)
        dd0 = 1.0 - E / peak
        m_now = prt.tier2(np.minimum(dd0 / L, 1.0))
        if gz_entries:
            m_now = np.minimum(m_now, np.maximum(0.0, 1.0 - dd0 / L))
        rstep = np.array(ramp_steps)[step_i] if ramp else 1.0
        allow = (~halted) & (~block_next)
        size = (wv * (m_now * rstep * np.maximum(E, 0.0))[:, None])
        enter = en & allow[:, None]
        N = np.where(enter, size, np.where(en, 0.0, N))     # a blocked entry stays flat
        ML = np.where(enter, np.maximum(m_now, 1e-12)[:, None], ML)
        c_in = leg_cost("BUY", np.where(enter, N, 0.0), d)
        pnl = (N * u).sum(axis=1)
        c_out = leg_cost("SELL_TO_CLOSE", np.where(ex, N * (1 + u), 0.0), d)
        legs += enter.sum(axis=1) + (ex & (N > 0)).sum(axis=1)
        # the SLEEVE persists after an exit (u is 0 while flat), so a block that
        # starts mid-trade is traded at the sleeve's size rather than dropped:
        # costs fall on real legs only, and the replay is unchanged by this.
        day = pnl - c_in.sum(axis=1) - c_out.sum(axis=1)
        spnl += N * u - c_in - c_out
        E = E + day
        cost_paid += c_in.sum(axis=1) + c_out.sum(axis=1)
        block_next[:] = False
        # breaker
        trip = (day < -breaker_gbp) & ~halted
        if trip.any():
            cut = np.where(trip[:, None] & bb, N, 0.0)
            cc = leg_cost("SELL_TO_CLOSE", cut, d).sum(axis=1)
            E -= cc
            cost_paid += cc
            N = np.where(trip[:, None], 0.0, N)
            block_next |= trip
            breaker_n += trip
        peak = np.maximum(peak, E)
        dd = 1.0 - E / peak
        maxdd = np.maximum(maxdd, dd)
        maxdd_gbp = np.maximum(maxdd_gbp, peak - E)
        # hard stop
        stop_now = (dd >= L) & ~halted
        if stop_now.any():
            cut = np.where(stop_now[:, None] & bb, N, 0.0)
            cc = leg_cost("SELL_TO_CLOSE", cut, d).sum(axis=1)
            E -= cc
            cost_paid += cc
            N = np.where(stop_now[:, None], 0.0, N)
            halted |= stop_now
            stop_hit |= stop_now
        # step cut (Tier-2), never a daily trim
        m_new = prt.tier2(np.minimum(dd / L, 1.0))
        dial |= dd / L >= 0.5
        down = (m_new[:, None] < ML - 1e-12) & ~halted[:, None]
        if down.any():
            ratio = np.where(down, m_new[:, None] / ML, 1.0)
            cut_all = N * (1 - ratio)
            cc = leg_cost("SELL_TO_CLOSE", np.where(bb, cut_all, 0.0), d).sum(axis=1)
            E -= cc
            cost_paid += cc
            N = N - cut_all
            ML = np.where(down, m_new[:, None], ML)
        if ramp and t > 0 and t % 126 == 0:
            up = (~dial) & (step_i < len(ramp_steps) - 1)
            step_i = np.where(up, step_i + 1, step_i)
            dial[:] = False
        uw = E < peak - 1e-9
        under += uw
        spell = np.where(uw, spell + 1, 0)
        longest = np.maximum(longest, spell)
        openN = np.where(bb, N, 0.0).sum(axis=1)
        gross_sum += np.where(E > 0, openN / np.maximum(E, 1e-9), 0.0)
        deployed_gbp += openN
        if curve is not None:
            curve[0, t] = E[0]
    yrs = T / dpy
    return {"E": E, "maxdd": maxdd, "maxdd_gbp": maxdd_gbp, "stop": stop_hit,
            "under_frac": under / T, "longest_uw_days": longest, "gross": gross_sum / T,
            "deployed_gbp": deployed_gbp / T, "cost": cost_paid, "breaker": breaker_n,
            "legs": legs, "years": yrs, "curve": curve, "spnl": spnl}


def summarise(res, L):
    E, yrs = res["E"], res["years"]
    gain_yr = (E - BANKROLL) / yrs
    cagr = np.sign(E) * (np.abs(E) / BANKROLL) ** (1 / yrs) - 1
    q = lambda a, p: float(np.quantile(a, p))  # noqa: E731
    mdd_med = float(np.median(res["maxdd"]))
    return {
        "L": L, "years": yrs, "paths": int(len(E)),
        "median_annual_gain_gbp": float(np.median(gain_yr)),
        "mean_annual_gain_gbp": float(np.mean(gain_yr)),
        "cagr_median": float(np.median(cagr)),
        "end_p05": q(E, .05), "end_p25": q(E, .25), "end_p50": q(E, .5),
        "end_p75": q(E, .75), "end_p95": q(E, .95), "end_mean": float(E.mean()),
        "P_end_below_10k": float((E < BANKROLL).mean()),
        "P_dd_gt_10": float((res["maxdd"] > .10).mean()),
        "P_dd_gt_20": float((res["maxdd"] > .20).mean()),
        "P_dd_gt_30": float((res["maxdd"] > .30).mean()),
        "P_dd_gt_L": float((res["maxdd"] > L + 1e-9).mean()),
        "P_hard_stop": float(res["stop"].mean()),
        "maxdd_median_frac": mdd_med, "maxdd_p95_frac": q(res["maxdd"], .95),
        "maxdd_median_gbp": float(np.median(res["maxdd_gbp"])),
        "maxdd_p95_gbp": q(res["maxdd_gbp"], .95),
        "time_under_water_median": float(np.median(res["under_frac"])),
        "longest_under_water_days_median": float(np.median(res["longest_uw_days"])),
        "longest_under_water_days_p95": q(res["longest_uw_days"], .95),
        "avg_gross_fraction_of_equity": float(res["gross"].mean()),
        "avg_deployed_gbp": float(res["deployed_gbp"].mean()),
        "cost_paid_median_gbp": float(np.median(res["cost"])),
        "breaker_trips_mean": float(res["breaker"].mean()),
        "legs_mean": float(res["legs"].mean()),
        "calmar_median_cagr_over_median_maxdd": (float(np.median(cagr)) / mdd_med) if mdd_med > 0 else None,
    }


# --------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-paths", type=int, default=5000)
    ap.add_argument("--stage", choices=("streams", "all"), default="all")
    a = ap.parse_args()
    P_N = a.n_paths
    OUT.mkdir(parents=True, exist_ok=True)
    log = []

    def say(s=""):
        print(s, flush=True)
        log.append(str(s))

    uni = universe()
    reg = build_default_registry()
    fr = first_read_rows()
    rj = json.loads((REPO / "artifacts/cost_wiring_2026-10-08/rejudge.json").read_text(encoding="utf-8"))
    _READ.add(REPO / "artifacts/cost_wiring_2026-10-08/rejudge.json")
    rec = {(r["sym"], r["family"]): r for r in rj["rows"] if r["label"] == "recorded"}
    gbp = load_gbpusd()
    g_sorted = sorted(gbp)

    def fx_on(dates_):
        """GBP/USD dated, forward-filled; before the cache's first print
        (2002-05-06) the first print is used (declared; full-history arm only)."""
        out, gi, last = np.zeros(len(dates_)), 0, gbp[g_sorted[0]]
        for t, d in enumerate(dates_):
            while gi < len(g_sorted) and g_sorted[gi] <= d:
                last = gbp[g_sorted[gi]]
                gi += 1
            out[t] = last
        return out

    # ---------------- 1. streams
    streams, meta = {}, {}
    for sym, fam in CELLS:
        row = fr[(sym, fam)]
        st = build_stream(sym, fam, uni[sym])
        dev_n, h0, n_dated, n_bars = boundary(st["series"], fam, row["run_on"])
        # reproduction check against the recorded rejudge row's own split
        r = rec.get((sym, fam))
        repro = None
        if r:
            dn2, _, _, nb2 = boundary(st["series"], fam, r["data_date"])
            repro = {"recorded_dev_n": r["dev_n"], "ours": dn2, "recorded_bars": r["bars"],
                     "ours_bars": nb2, "match": dn2 == r["dev_n"]}
        st["holdout_start"] = h0
        streams[(sym, fam)] = st
        meta[f"{sym} {fam}"] = {"first_read_batch": row["batch_id"], "first_read_run_on": row["run_on"],
                                "candidate": st["candidate"], "dev_n": dev_n, "holdout_start": h0,
                                "dated_rows_at_first_read": n_dated, "bars_at_first_read": n_bars,
                                "split_reproduction": repro,
                                "fill_fallback_legs_after_ohlcv_end": st["fill_fallback_legs"],
                                "overnight_gaps_guarded": st["gap_guarded"],
                                "ohlcv_last_date": st["ohlcv_last"]}
        say(f"{sym:<14}{fam:<18} cand {st['candidate']}  first read {row['run_on']} "
            f"holdout from {h0}  split repro {repro}")
    shifted = build_stream(SHIFT_SYM, "stretch_reversion", uni[SHIFT_SYM], shift=1)
    dev_n_s, h0_s, _, _ = boundary(shifted["series"], "stretch_reversion",
                                   fr[(SHIFT_SYM, "stretch_reversion")]["run_on"])
    shifted["holdout_start"] = h0_s
    fxcheck = {s: check_fx_dating(s, uni[s]) for s in ("CHFZAR.FOREX", "CHFSGD.FOREX")}
    say(f"FX dating check (daily close vs last 15m close): {fxcheck}")

    # cost grids per instrument
    grids = {}
    for sym in INSTS:
        pr = [st["px"] for (s, _), st in streams.items() if s == sym]
        allp = np.concatenate(pr)
        allp = allp[allp > 0]
        grids[sym] = CostGrid(reg, sym, float(allp.min()), float(allp.max()))
        say(f"cost grid {sym}: schedule as of {grids[sym].as_of} versions {grids[sym].versions}"
            f" RESOLVED {grids[sym].resolved}")

    # ---------------- 2. framework sizing (imported throttles)
    R_all, days = prt.aligned_returns(INSTS, *prt.WIN)
    R_all = R_all - R_all.mean(axis=0)
    vol_a = {s: float(R_all[:, i].std() * math.sqrt(252)) for i, s in enumerate(INSTS)}
    gaps = {s: prt.worst_day(prt.load_series(s))[0] for s in INSTS}
    c_all, c_st, n_st = prt.stress_corr(R_all)
    z1 = prt.bm_mdd_quantile(1.0)[0]
    for s in INSTS:
        for kind in ("daily",):
            _READ.add(prt.cache_file(s))

    def build_cells(keys, cost_mult=1.0):
        out = []
        for (sym, fam) in keys:
            r = rec[(sym, fam)]
            px = prt.last_close(sym) if sym.endswith(".US") else None
            costs = [prt.rt_bps(reg, sym, "ibkr", g, px) * cost_mult for g in prt.GRID]
            out.append({"sym": sym, "family": fam, "venue": "ibkr", "mu_bt_bps": r["capture_bps"],
                        "trips": r["trips_per_year"], "costs": costs, "price": px})
        return out

    def corr_for(keys):
        cidx = [INSTS.index(s) for s in sorted({k[0] for k in keys})]
        names = sorted({k[0] for k in keys})
        return [[max(float(c_all[a][b]), float(c_st[a][b])) for b in cidx] for a in cidx], names

    def kelly_fstar(st, haircut=True):
        dev = np.array([d < st["holdout_start"] for d in st["dates"]])
        dev[:rs.WARMUP + 2] = False
        x = st["u"][dev]
        mu = x.mean() / (INFLATION if haircut else 1.0)
        return float(mu / x.var()) if x.var() > 0 else 0.0

    fstar = {k: kelly_fstar(streams[k]) for k in streams}

    def weights(L, keys, cost_mult=1.0, kelly=True):
        """prt.proposed_weights (ERC on max(all, stress) corr floored at 0,
        vol budget L/2.165, gap budget, gross <= 1, economic floor with
        re-split), then Kelly: w <= min(0.25, c(L)) x f*, f* from the dev
        window deflated by 1.45; a cell made uneconomic by the cap is dropped
        and the rest re-solved."""
        alive = list(keys)
        info = {}
        for _ in range(len(keys) + 1):
            cells = build_cells(alive, cost_mult)
            corr, names = corr_for(alive)
            # proposed_weights indexes corr by sorted instrument names
            w, info = prt.proposed_weights(cells, L, L / z1, vol_a, corr, gaps)
            kc = min(0.25, prt.kelly_fraction_for(L))
            capped = []
            if kelly:
                for k, key in enumerate(alive):
                    cap = kc * max(fstar[key], 0.0)
                    if w[k] > cap:
                        w[k] = cap
                        capped.append(f"{key[0]} {key[1]}")
            ok = [w[k] > 0 and prt.econ(c["mu_bt_bps"], float(prt.cost_at(c, w[k] * BANKROLL)))
                  for k, c in enumerate(cells)]
            if all(ok) or not capped:
                full = {key: float(w[k]) for k, key in enumerate(alive)}
                info = dict(info, kelly_cap_fraction=kc, kelly_capped=capped)
                return {k: full.get(k, 0.0) for k in keys}, info
            alive = [key for k, key in enumerate(alive) if ok[k]]
            if not alive:
                return {k: 0.0 for k in keys}, {"binding": "nothing economic"}
        return {k: 0.0 for k in keys}, {"binding": "no fixed point"}

    keys = list(streams)
    sizing = {}
    for L in LS:
        w, info = weights(L, keys)
        sizing[L] = (w, info)
        say(f"L={L:.0%}: gross-if-all-open {sum(w.values()):.1%} binding={info.get('binding')} "
            f"kelly_capped={info.get('kelly_capped')} funded={sum(v > 0 for v in w.values())} "
            + " ".join(f"{k[0].split('.')[0]}/{k[1][:6]}=£{v*BANKROLL:,.0f}" for k, v in w.items()))

    # ---------------- joint calendar
    def joint(stream_map, keys_, lo, hi, *, haircut=False, drift_free=False, drop_trade=None,
              drop_year=None):
        cal = sorted({d for k in keys_ for d in stream_map[k]["dates"] if lo <= d <= hi})
        if drop_year:
            cal = [d for d in cal if not d.startswith(drop_year)]
        pos_of = {d: i for i, d in enumerate(cal)}
        T, S = len(cal), len(keys_)
        J = {k: np.zeros((T, S)) for k in ("u", "px", "u_fx")}
        for k in ("en", "ex", "b"):
            J[k] = np.zeros((T, S), np.int8)
        fx = fx_on(cal)
        for s, key in enumerate(keys_):
            st = stream_map[key]
            idx = [i for i, d in enumerate(st["dates"]) if d in pos_of]
            u = st["u"].copy()
            if drop_trade is not None and drop_trade[0] == key:
                u[drop_trade[1]] = 0.0
            sel = np.array(idx)
            held = st["b"][sel].astype(bool)
            if haircut and held.any():
                delta = (1 - 1 / INFLATION) * u[sel].sum() / held.sum()
                u = u - delta * st["b"]
            if drift_free and held.any():
                mu_i = st["r_inst"][sel].mean()
                u = u - mu_i * st["b"]
            rows = [pos_of[st["dates"][i]] for i in idx]
            J["u"][rows, s] = u[sel]
            J["en"][rows, s] = st["en"][sel]
            J["ex"][rows, s] = st["ex"][sel]
            J["b"][rows, s] = st["b"][sel]
            J["px"][rows, s] = st["px"][sel]
            # carry the in-position flag and price over the other calendars' days
            have = np.zeros(T, bool)
            have[rows] = True
            if J["px"][0, s] <= 0:
                nz = J["px"][:, s][J["px"][:, s] > 0]
                J["px"][0, s] = nz[0] if len(nz) else 1.0
            for t in range(1, T):
                if not have[t]:
                    J["b"][t, s] = J["b"][t - 1, s]
                if J["px"][t, s] <= 0:
                    J["px"][t, s] = J["px"][t - 1, s]
            if key[0].endswith(".US"):
                fxr = np.ones(T)
                fxr[1:] = fx[:-1] / fx[1:]          # USD->GBP translation of the day
                J["u_fx"][:, s] = np.where(J["b"][:, s] | J["ex"][:, s],
                                           (1 + J["u"][:, s]) * fxr - 1, J["u"][:, s])
            else:
                J["u_fx"][:, s] = J["u"][:, s]
        J["gbpusd"] = fx
        J["keys"] = list(keys_)
        J["cal"] = cal
        J["grids"] = [grids[k[0]] for k in keys_]
        J["dpy"] = T / ((date.fromisoformat(cal[-1]) - date.fromisoformat(cal[0])).days / 365.25)
        return J

    END = "2026-10-08"
    common_h0 = max(streams[k]["holdout_start"] for k in keys)
    say(f"common holdout window: {common_h0}..{END}")
    full_lo = max(streams[k]["dates"][rs.WARMUP + 2] for k in keys)
    J_h = joint(streams, keys, common_h0, END)
    J_full = joint(streams, keys, full_lo, END)
    say(f"joint holdout days {len(J_h['cal'])} ({J_h['dpy']:.1f}/yr); full-history days "
        f"{len(J_full['cal'])} from {full_lo}")

    # ---------------- per-strategy stats (own calendar), at the L=30% size
    def strat_stats(st, lo, hi, notional_gbp):
        g = grids[st["sym"]]
        sel = [i for i, d in enumerate(st["dates"]) if lo <= d <= hi]
        dates = [st["dates"][i] for i in sel]
        fxv = fx_on(dates)
        u = st["u"][sel]
        en, ex, px = st["en"][sel], st["ex"][sel], st["px"][sel]
        size = np.full(len(sel), notional_gbp)
        cb = g.bps("BUY", size * fxv, px) / 1e4
        cs = g.bps("SELL_TO_CLOSE", size * fxv, px) / 1e4
        net = u - en * cb - ex * cs * (1 + u)
        trades, cur = [], None
        for k in range(len(sel)):
            if en[k]:
                cur = {"entry": dates[k], "g": 1 + u[k], "c": cb[k], "i": [sel[k]]}
            elif cur is not None:
                cur["g"] *= 1 + u[k]
                cur["i"].append(sel[k])
                if ex[k]:
                    cur["c"] += cs[k]
                    cur["exit"] = dates[k]
                    trades.append(cur)
                    cur = None
        open_trade = cur is not None
        tr = np.array([t["g"] - 1 - t["c"] for t in trades]) if trades else np.array([])
        dpy = len(sel) / ((date.fromisoformat(dates[-1]) - date.fromisoformat(dates[0])).days / 365.25)
        sd = net.std(ddof=1)
        return {"window": [dates[0], dates[-1]], "bars": len(sel), "closed_trades": len(trades),
                "open_trade_at_end": open_trade,
                "win_rate": float((tr > 0).mean()) if len(tr) else None,
                "avg_win": float(tr[tr > 0].mean()) if (tr > 0).any() else None,
                "avg_loss": float(tr[tr <= 0].mean()) if (tr <= 0).any() else None,
                "best_trade": float(tr.max()) if len(tr) else None,
                "worst_trade": float(tr.min()) if len(tr) else None,
                "net_sharpe_ann": float(net.mean() / sd * math.sqrt(dpy)) if sd > 0 else None,
                "net_mean_ann": float(net.mean() * dpy),
                "gross_mean_ann": float(u.mean() * dpy),
                # the pessimistic arm: the GROSS mean divided by 1.45, costs unchanged
                "net_sharpe_ann_haircut": (float((net.mean() - (1 - 1 / INFLATION) * u.mean())
                                                 / sd * math.sqrt(dpy)) if sd > 0 else None),
                "drift_share_of_gross": (float(st["r_inst"][sel].mean() * st["b"][sel].sum()
                                               / u.sum()) if u.sum() != 0 else None),
                "time_in_market": float(st["b"][sel].mean()),
                "cost_rt_bps_at_size": float(np.median(cb + cs) * 1e4),
                "notional_gbp_for_cost": notional_gbp,
                "instrument_buy_hold_ann": float(np.prod(1 + st["r_inst"][sel]) ** (dpy / len(sel)) - 1),
                "_trades": trades}

    w30 = sizing[0.30][0]
    stats = {}
    for k, st in streams.items():
        n_g = w30[k] * BANKROLL if w30[k] > 0 else 1000.0
        h = strat_stats(st, st["holdout_start"], END, n_g)
        f = strat_stats(st, st["dates"][rs.WARMUP + 2], END, n_g)
        stats[f"{k[0]} {k[1]}"] = {"holdout": {x: y for x, y in h.items() if x != "_trades"},
                                   "full_history": {x: y for x, y in f.items() if x != "_trades"}}
        st["_htrades"] = h["_trades"]
        hh = h
        say(f"{k[0]:<14}{k[1]:<18} HOLDOUT {hh['window'][0]}..: trades {hh['closed_trades']}"
            f" win {hh['win_rate'] if hh['win_rate'] is None else round(hh['win_rate'],2)}"
            f" avgW {hh['avg_win'] if hh['avg_win'] is None else round(hh['avg_win']*100,2)}%"
            f" avgL {hh['avg_loss'] if hh['avg_loss'] is None else round(hh['avg_loss']*100,2)}%"
            f" netSR {hh['net_sharpe_ann'] if hh['net_sharpe_ann'] is None else round(hh['net_sharpe_ann'],2)}"
            f" inMkt {hh['time_in_market']:.0%} B&H {hh['instrument_buy_hold_ann']:+.1%}/yr"
            f" | FULL netSR {f['net_sharpe_ann'] if f['net_sharpe_ann'] is None else round(f['net_sharpe_ann'],2)}")
    sh = strat_stats(shifted, shifted["holdout_start"], END,
                     w30[(SHIFT_SYM, "stretch_reversion")] * BANKROLL or 1000.0)
    stats["CHFZAR.FOREX stretch_reversion SHIFTED 1 bar"] = {"holdout": {x: y for x, y in sh.items() if x != "_trades"}}
    say(f"CHFZAR shifted: holdout from {h0_s} trades {sh['closed_trades']} netSR {sh['net_sharpe_ann']}")

    result = {"as_of": "2026-10-09", "seed": SEED, "paths": P_N, "fetched_on": FETCHED_ON,
              "cells": meta, "fx_dating_check": fxcheck, "vol_ann": vol_a, "worst_day": gaps,
              "stress_days": n_st, "bm_mdd_q95_1y": z1,
              "kelly_fstar_dev_deflated": {f"{k[0]} {k[1]}": v for k, v in fstar.items()},
              "sizing": {str(L): {"weights_gbp": {f"{k[0]} {k[1]}": round(v * BANKROLL, 0)
                                                  for k, v in w.items()},
                                  "gross_if_all_open": sum(w.values()), **{x: y for x, y in i.items()}}
                         for L, (w, i) in sizing.items()},
              "strategy_stats": stats, "common_holdout": [common_h0, END],
              "full_history_from": full_lo,
              "known_by": str(KNOWN_BY),
              "cost_resolved_for_history": {s: g.resolved for s, g in grids.items()}}
    if a.stage == "streams":
        (OUT / "streams_check.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
        return 0

    # ---------------- 3. replay + bootstrap
    def wvec(L, keys_=keys, cost_mult=1.0, kelly=True):
        if keys_ is keys and cost_mult == 1.0 and kelly:
            w = sizing[L][0]
        else:
            w = weights(L, keys_, cost_mult, kelly)[0]
        return np.array([w[k] for k in keys_])

    def breaker(L):
        return 5 * (L / z1) / math.sqrt(252) * BANKROLL

    def replay(J, L, w, **kw):
        idx = np.arange(len(J["cal"]))[None, :]
        r = simulate(J, idx, w, L, breaker_gbp=breaker(L), dpy=J["dpy"], **kw)
        s = summarise(r, L)
        s["end_gbp"] = float(r["E"][0])
        s["maxdd_frac"] = float(r["maxdd"][0])
        s["hard_stop_hit"] = bool(r["stop"][0])
        cv = r["curve"][0]
        cal = J["cal"]
        yearly = {}
        prev = BANKROLL
        for y in sorted({d[:4] for d in cal}):
            last = max(i for i, d in enumerate(cal) if d.startswith(y))
            yearly[y] = round(float(cv[last] - prev), 0)
            prev = cv[last]
        s["pnl_by_year_gbp"] = yearly
        s["pnl_by_strategy_gbp_before_cut_costs"] = {f"{k[0]} {k[1]}": round(float(v), 0)
                                                     for k, v in zip(J["keys"], r["spnl"][0])}
        return s

    blocks = {}
    for key in keys:
        st = streams[key]
        sel = [i for i, d in enumerate(st["dates"]) if d >= common_h0]
        blocks[f"{key[0]} {key[1]}"] = politis_white(st["u"][sel])[0]
    rep30 = simulate(J_h, np.arange(len(J_h["cal"]))[None, :], wvec(0.30), 0.30,
                     breaker_gbp=breaker(0.30), dpy=J_h["dpy"])
    book = np.diff(np.concatenate([[BANKROLL], rep30["curve"][0]]))
    b_book, b_info = politis_white(book)
    B_PW = b_book
    say(f"Politis-White block length: book(L=30 replay daily P&L) {b_book:.2f} {b_info}; "
        f"per strategy {json.dumps({k: round(v, 2) for k, v in blocks.items()})}")
    result["block_length"] = {"book_L30": b_book, "book_info": b_info, "per_strategy": blocks,
                              "used": B_PW}

    T3, T5 = int(round(J_h["dpy"] * 3)), int(round(J_h["dpy"] * 5))

    def boot(J, L, w, T, *, block=None, seed_off=0, P=None, **kw):
        P = P or P_N
        rng = np.random.default_rng(SEED + seed_off)
        idx = boot_index(rng, len(J["cal"]), P, T, block or B_PW)
        r = simulate(J, idx, w, L, breaker_gbp=breaker(L), dpy=J["dpy"], **kw)
        return summarise(r, L)

    J_hp = joint(streams, keys, common_h0, END, haircut=True)
    tables = {"replay_holdout": {}, "replay_full": {}, "replay_holdout_haircut": {},
              "boot3": {}, "boot5": {}, "boot3_haircut": {}, "boot5_haircut": {}}
    for L in LS:
        w = wvec(L)
        tables["replay_holdout"][str(L)] = replay(J_h, L, w)
        tables["replay_full"][str(L)] = replay(J_full, L, w)
        tables["replay_holdout_haircut"][str(L)] = replay(J_hp, L, w)
        tables["boot3"][str(L)] = boot(J_h, L, w, T3, seed_off=1)
        tables["boot5"][str(L)] = boot(J_h, L, w, T5, seed_off=2)
        tables["boot3_haircut"][str(L)] = boot(J_hp, L, w, T3, seed_off=1)
        tables["boot5_haircut"][str(L)] = boot(J_hp, L, w, T5, seed_off=2)
        b3, b5, rh = tables["boot3"][str(L)], tables["boot5"][str(L)], tables["replay_holdout"][str(L)]
        say(f"L={L:.0%} replay(holdout) end £{rh['end_gbp']:,.0f} maxDD {rh['maxdd_frac']:.1%} "
            f"| 3y med £/yr {b3['median_annual_gain_gbp']:,.0f} p05 end £{b3['end_p05']:,.0f} "
            f"P(<10k) {b3['P_end_below_10k']:.3f} p95DD £{b3['maxdd_p95_gbp']:,.0f} stop {b3['P_hard_stop']:.3f} "
            f"| 5y med £/yr {b5['median_annual_gain_gbp']:,.0f} p05 £{b5['end_p05']:,.0f} "
            f"| HAIRCUT 3y med £/yr {tables['boot3_haircut'][str(L)]['median_annual_gain_gbp']:,.0f}")
    for nm in ("boot3", "boot5", "boot3_haircut", "boot5_haircut"):
        for i in range(len(LS) - 1):
            lo, hi = tables[nm][str(LS[i])], tables[nm][str(LS[i + 1])]
            dg = hi["median_annual_gain_gbp"] - lo["median_annual_gain_gbp"]
            ddd = hi["maxdd_p95_gbp"] - lo["maxdd_p95_gbp"]
            lo["marginal_gain_per_extra_p95dd_gbp_to_next_L"] = (dg / ddd) if abs(ddd) > 1e-6 else None
    result["tables"] = tables

    # ---------------- 4. break tests (L = 30% unless stated; 3y, base pool)
    bt = {}
    w30v = wvec(0.30)
    for b in (1, 5, 20, 60, 120):
        bt[f"block_{b}"] = boot(J_h, 0.30, w30v, T3, block=b, seed_off=1)
    for key in keys:
        ks = [k for k in keys if k != key]
        wl = wvec(0.30, ks)
        Jl = joint(streams, ks, common_h0, END)
        bt[f"leave_out {key[0]} {key[1]}"] = {"boot3": boot(Jl, 0.30, wl, T3, seed_off=1),
                                               "replay": replay(Jl, 0.30, wl),
                                               "weights_gbp": dict(zip([f"{k[0]} {k[1]}" for k in ks],
                                                                       (wl * BANKROLL).round(0).tolist()))}
    sm = dict(streams)
    sm[(SHIFT_SYM, "stretch_reversion")] = shifted
    h0_shift = max(sm[k]["holdout_start"] for k in keys)
    J_sh = joint(sm, keys, h0_shift, END)
    bt["chfzar_shift_1bar"] = {L_: {"replay": replay(J_sh, L_, wvec(L_)),
                                    "boot3": boot(J_sh, L_, wvec(L_), T3, seed_off=1)}
                               for L_ in (0.10, 0.30, 0.50)}
    bt["cost_2x"] = {str(L_): {"replay": replay(J_h, L_, wvec(L_, cost_mult=2.0), cost_mult=2.0),
                               "boot3": boot(J_h, L_, wvec(L_, cost_mult=2.0), T3, seed_off=1, cost_mult=2.0),
                               "funded": int((wvec(L_, cost_mult=2.0) > 0).sum())}
                     for L_ in LS}
    J_df = joint(streams, keys, common_h0, END, drift_free=True)
    bt["drift_removed"] = {str(L_): {"replay": replay(J_df, L_, wvec(L_)),
                                     "boot3": boot(J_df, L_, wvec(L_), T3, seed_off=1)} for L_ in LS}
    bt["gz_melt_on_entries"] = boot(J_h, 0.30, w30v, T3, seed_off=1, gz_entries=True)
    bt["tr6_ramp"] = {str(L_): boot(J_h, L_, wvec(L_), T3, seed_off=1, ramp=True) for L_ in LS}
    bt["fx_translated_gbp"] = boot(J_h, 0.30, w30v, T3, seed_off=1, fx_translate=True)
    bt["no_kelly_cap"] = boot(J_h, 0.30, wvec(0.30, kelly=False), T3, seed_off=1)
    bt["full_history_pool"] = {str(L_): boot(J_full, L_, wvec(L_), T3, seed_off=1) for L_ in LS}
    # single best trade per strategy removed, one at a time (replay + boot), L=30
    best = {}
    for key in keys:
        trs = streams[key].get("_htrades") or []
        if not trs:
            continue
        top = max(trs, key=lambda t: t["g"] - 1 - t["c"])
        Jd = joint(streams, keys, common_h0, END, drop_trade=(key, top["i"]))
        best[f"{key[0]} {key[1]}"] = {"trade": [top["entry"], top.get("exit")],
                                      "trade_net": top["g"] - 1 - top["c"],
                                      "replay": replay(Jd, 0.30, w30v),
                                      "boot3": boot(Jd, 0.30, w30v, T3, seed_off=1)}
    bt["drop_best_trade"] = best
    years = sorted({d[:4] for d in J_h["cal"]})
    rep_years = tables["replay_holdout"]["0.3"]["pnl_by_year_gbp"]
    best_year = max(rep_years, key=lambda y: rep_years[y])
    Jy = joint(streams, keys, common_h0, END, drop_year=best_year)
    bt["drop_best_year"] = {"year": best_year, "years_in_pool": years,
                            "replay": replay(Jy, 0.30, w30v), "boot3": boot(Jy, 0.30, w30v, T3, seed_off=1)}
    # haircut + 2x cost together (the most pessimistic stack), every L
    bt["haircut_and_cost_2x"] = {str(L_): boot(J_hp, L_, wvec(L_, cost_mult=2.0), T3, seed_off=1,
                                               cost_mult=2.0) for L_ in LS}
    # cost-grid accuracy vs direct resolve on the replay's legs
    errs = []
    for key in keys:
        st = streams[key]
        g = grids[key[0]]
        for i in np.where((st["en"] == 1) & (np.array(st["dates"]) >= common_h0))[0][:40]:
            size = max(w30[key] * BANKROLL, 25.0) * 1.3
            dct = g.direct(reg, "BUY", size, float(st["px"][i]))
            itp = float(g.bps("BUY", np.array([size]), np.array([st["px"][i]]))[0])
            errs.append(abs(dct - itp))
    bt["cost_grid_max_abs_err_bps"] = max(errs) if errs else None
    result["break_tests"] = bt

    say(f"break tests done; cost grid max abs err {bt['cost_grid_max_abs_err_bps']}")
    digest = {str(p.relative_to(REPO)).replace("\\", "/"): sha1(p) for p in sorted(_READ)}
    digest["scripts/mc_portfolio_risk_thresholds.py"] = sha1(REPO / "scripts/mc_portfolio_risk_thresholds.py")
    digest["scripts/run_specifications.py"] = sha1(REPO / "scripts/run_specifications.py")
    digest["adaptive_apex/execution/cost_registry.py"] = sha1(
        REPO / "adaptive_apex/execution/cost_registry.py")
    result["input_sha1"] = digest
    blob = json.dumps(result, indent=1, sort_keys=True, default=float)
    name = "joint_replay.json" if P_N == 5000 else f"joint_replay_P{P_N}.json"
    (OUT / name).write_text(blob, encoding="utf-8")
    (OUT / ("run.log" if P_N == 5000 else f"run_P{P_N}.log")).write_text("\n".join(log) + "\n", encoding="utf-8")
    print("sha1", hashlib.sha1(blob.encode()).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
