"""Portfolio risk throttles derived from ONE number, L — research record, read by nothing.

Hussain, 2026-10-09: *"all i need me is how much of a hit im willing to take
on my capital. everything else has to be adjusted as per research and evidence
availability"*. This script derives every throttle from L, the maximum loss
he will take on a venue bankroll, and break-tests the derivation against
today's Micro 2% book ceiling and three textbook alternatives. It is a
seeded Monte Carlo on books planted from the estate's own passes, costs and
cached prices. It decides nothing. It writes only under
artifacts/portfolio_risk_2026-10-09/.

PROVENANCE OF EVERY INPUT (R1)
* Cells: data/loop_state/bg_passes.jsonl, de-duplicated on (instrument, family)
  — 23 rows, 14 cells. Per-cell gross capture, trips per year, Sharpe and dev
  length: artifacts/cost_wiring_2026-10-08/rejudge.json "recorded" rows (D,
  another session's measurement, reused). Five cells are registry-ABSENT
  (unpriceable, not viable — no silent zero) and are excluded.
* Instrument returns: data/cache/*_daily.csv weekday closes, aligned on common
  dates, DEMEANED (so the only drift is the planted edge). Window 2016-10-03
  to 2026-10-08 (D). Out-of-sample attack: thresholds measured on the first
  half, tested on the second.
* Cost: build_default_registry().resolve as of 2026-10-09, buy + sell-to-close,
  at the size actually deployed; GBP/USD 1.32123 (EODHD close 2026-10-08).
* Backtest inflation 1.45x and the null share of passes 26.7%: the prior
  break-test (scratchpad capital_formulation_breaktest.md §3, D). The null
  share is unknown, so it is swept.
* Confidence 95% (delta = 0.05): REUSED, the estate's ruled level (R-CL-16,
  PSR 0.95), not chosen here.
* Horizon H = 1 year for the volatility budget: chosen a priori (E); swept.
* T-R6 ramp steps (0.25, 0.5, 1.0): t2_live_gate.RAMP_STEPS (ruled, 149). The
  step SCHEDULE here (every 126 trading days with no dial crossed) is E.
* Tier-2 fractions (1/2 -> 0.5x, 3/4 -> 0.25x, 0 at the limit) and the
  Grossman-Zhou melt: testing/risk_switches.py and dynamic_envelope.py
  (ruled, 151) — reused, keyed to L instead of the provisional 0.30.

DETERMINISM: SEED fixed; no clock read; dates are constants.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from datetime import date
from pathlib import Path

import numpy as np

REPO = Path(r'C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod')
sys.path.insert(0, str(REPO))

from adaptive_apex.execution.cost_registry import (  # noqa: E402
    CostRegistryMisuse, CostScheduleAbsent, build_default_registry)
from adaptive_apex.testing.t2_live_gate import RAMP_STEPS  # noqa: E402
from adaptive_apex.research.outlier_policy import (  # noqa: E402
    load_policy, scan_with_policy)

SEED = 20261009
AS_OF = date(2026, 10, 9)
BANKROLL = 10_000.0                       # GBP per venue, ruled 2026-10-09
GBPUSD = 1.32123
MICRO = 0.02                              # addendum 160
PROVISIONAL_DD = 0.30                     # t2_live_run's stand-in for R-CL-16
DELTA = 0.05                              # the ruled 95%, reused
INFLATION = 1.45                          # prior break-test, D
HAIRCUT, MIN_E2C, MIN_NET = 0.5, 2.0, 25.0  # R-ECON-1 (addendum 619)
LS = (0.10, 0.25, 0.30)
QS = (0.27, 0.5, 0.8, 1.0)                # null share of passes, swept
P_PATHS = int(sys.argv[sys.argv.index("--paths") + 1]) if "--paths" in sys.argv else 2000
OUT_NAME = "mc_portfolio_risk.json" if "--paths" not in sys.argv else "determinism_check.json"
T_DAYS = 756                              # three years of weekdays
BLOCK = 20                                # stationary-bootstrap mean block
OUT = Path(r"C:/Users/info/AppData/Local/Temp/claude/C--dev-AdaptiveApex-Adaptive-Apex-OneClick-Prod/582abba6-91f0-4a33-a6ea-c3918e726fc0/scratchpad") / "risk_L30"
WIN = ("2016-10-03", "2026-10-08")
SPLIT = "2021-10-01"

IBKR_SYMS = ["AMD.US", "CHFSGD.FOREX", "CHFZAR.FOREX", "MXNZAR.FOREX",
             "AIQUY.US", "ATEYY.US", "CHRW.US"]
KRAKEN_SYMS = ["BTC-USD", "XRP-USD"]
CACHE = {"BTC-USD": "BTC-USD_CC", "XRP-USD": "XRP-USD_CC"}
#: MXNZAR's cached close is a vendor SCALE error (~1000x low and quantised to
#: one significant digit before 2025-05-02); its returns are rebuilt from the
#: USD legs. Costs still resolve on the registered MXNZAR.FOREX schedule.
TRIANGULATE = {"MXNZAR.FOREX": ("USDZAR.FOREX", "USDMXN.FOREX")}


# ------------------------------------------------------------------ inputs
def input_digest():
    """sha1 of every input file read, so a reader can tell a code change from
    a data change: data/cache is LIVE (loops refetch it), and two runs an hour
    apart differed in the third decimal because USDZAR was rewritten between
    them (found by this script's own determinism check)."""
    names = [cache_file(s) for s in IBKR_SYMS + KRAKEN_SYMS if s not in TRIANGULATE]
    names += [cache_file(x) for legs in TRIANGULATE.values() for x in legs]
    names += [REPO / "data/loop_state/bg_passes.jsonl",
              REPO / "artifacts/cost_wiring_2026-10-08/rejudge.json",
              REPO / "config/outlier_policy.yaml"]
    return {str(n.relative_to(REPO)).replace("\\", "/"): hashlib.sha1(n.read_bytes()).hexdigest()
            for n in names}


def cache_file(sym):
    stem = CACHE.get(sym, sym.replace(".", "_"))
    return REPO / "data" / "cache" / f"{stem}_daily.csv"


_POLICY = load_policy(str(REPO))
_EXCLUDED = {}
_SERIES = {}


def load_series(sym):
    """Cached closes with invalid prints EXCLUDED by the estate's ONE rule
    (config/outlier_policy.yaml, neighbour_deviation; Barndorff-Nielsen et al.
    2009, grade A) — found needed by this script's own smoke run: MXNZAR's
    2025-05-01 close is 0.0009 between 0.94-ish neighbours."""
    if sym in _SERIES:
        return _SERIES[sym]
    if sym in TRIANGULATE:
        num, den = (load_series(x) for x in TRIANGULATE[sym])
        out = {d: num[d] / den[d] for d in set(num) & set(den)}
        _EXCLUDED[sym] = {"excluded": [], "unjudged_edge": None,
                          "note": "rebuilt from USD legs " + "/".join(TRIANGULATE[sym])
                          + " (vendor x1000 scale error before 2025-05-02, one-digit "
                          "quantisation; scratchpad splice_seam_research.md row 31)"}
        _SERIES[sym] = out
        return out
    raw = []
    with cache_file(sym).open(encoding="utf-8") as fh:
        for row in csv.reader(fh):
            if not row or row[0] == "date":
                continue
            try:
                v = float(row[1])
            except (ValueError, IndexError):
                continue
            if v > 0:
                raw.append((row[0][:10], v))
    raw.sort()
    scan = scan_with_policy([v for _, v in raw], _POLICY)
    bad = set(scan.indices)
    _EXCLUDED[sym] = {"excluded": [raw[i][0] for i in sorted(bad)],
                      "unjudged_edge": scan.unjudged_edge}
    out = {d: v for i, (d, v) in enumerate(raw) if i not in bad}
    _SERIES[sym] = out
    return out


def worst_day(series):
    """Worst one-day loss over the cleaned history, skipping the first
    half-window bars (the rule cannot judge an edge; CHRW's first 1997 print
    is 13.43 against 3.39 the next day)."""
    hw = int(_POLICY["data_errors"]["rule"]["half_window"])
    ds = sorted(series)[hw:]
    r = [series[ds[i]] / series[ds[i - 1]] - 1.0 for i in range(1, len(ds))]
    j = int(np.argmin(r))
    return -min(r), ds[j + 1], ds[0]


def aligned_returns(syms, lo, hi):
    ser = [load_series(s) for s in syms]
    common = sorted(set.intersection(*[set(s) for s in ser]))
    common = [d for d in common if lo <= d <= hi
              and date.fromisoformat(d).weekday() < 5]
    px = np.array([[s[d] for s in ser] for d in common])
    r = px[1:] / px[:-1] - 1.0
    return r, common[1:]


def stress_corr(r, frac=0.05):
    ew = r.mean(axis=1)
    cut = np.quantile(ew, frac)
    s = r[ew <= cut]
    c_all = np.corrcoef(r.T)
    c_st = np.corrcoef(s.T)
    return c_all, c_st, int(len(s))


def rt_bps(reg, sym, venue, size_gbp, price):
    try:
        tot = 0.0
        for side in ("BUY", "SELL_TO_CLOSE"):
            tot += reg.resolve(instrument_id=sym, venue_id=venue,
                               account_class="retail_spot", side=side,
                               size_usd=size_gbp * GBPUSD, as_of_timestamp=AS_OF,
                               share_price_usd=price).total_bps
        return tot
    except (CostScheduleAbsent, CostRegistryMisuse):
        return None


def last_close(sym):
    s = load_series(sym)
    d = max(k for k in s if k <= str(AS_OF))
    return s[d]


def econ(gross, cost):
    return cost is not None and cost > 0 and (gross / cost) * HAIRCUT >= MIN_E2C \
        and (gross - cost) * HAIRCUT >= MIN_NET


def load_cells():
    passes = [json.loads(l) for l in (REPO / "data/loop_state/bg_passes.jsonl")
              .read_text(encoding="utf-8").splitlines() if l.strip()]
    rj = json.loads((REPO / "artifacts/cost_wiring_2026-10-08/rejudge.json")
                    .read_text(encoding="utf-8"))
    rec = {(r["sym"], r["family"]): r for r in rj["rows"] if r["label"] == "recorded"}
    keys = []
    for p in passes:
        k = (p["instrument"], p["family"])
        if k not in keys:
            keys.append(k)
    return [(k, rec.get(k)) for k in keys], len(passes)


GRID = np.geomspace(5.0, 20_000.0, 48)


def build_cells(reg, inst_vol_d):
    raw, n_rows = load_cells()
    cells, excluded = [], []
    for (sym, fam), r in raw:
        if sym == "MXNZAR.FOREX":
            excluded.append({"sym": sym, "family": fam, "why": "VOID, addendum 665"})
            continue
        if r is None or sym not in IBKR_SYMS:
            excluded.append({"sym": sym, "family": fam,
                             "why": "registry ABSENT or no recorded row"})
            continue
        px = last_close(sym) if sym.endswith(".US") else None
        costs = [rt_bps(reg, sym, "ibkr", a, px) for a in GRID]
        if any(c is None for c in costs):
            excluded.append({"sym": sym, "family": fam, "why": "registry ABSENT"})
            continue
        trips = r["trips_per_year"]
        sr_t = r["gross_sr_dev"] / math.sqrt(trips)
        sig_trade = r["capture_bps"] / sr_t / 1e4
        hold = (sig_trade / inst_vol_d[sym]) ** 2
        hold = float(min(max(hold, 1.0), 0.8 * 252.0 / trips))
        cells.append({"sym": sym, "family": fam, "venue": "ibkr",
                      "mu_bt_bps": r["capture_bps"], "trips": trips,
                      "hold_days": hold, "costs": costs, "price": px})
    return cells, excluded, n_rows


def kraken_cells(reg):
    """PLANTED: nothing crypto passed (0 of 14). Two hypothetical cells at a
    backtest capture that just clears R-ECON-1 at 160 bps (700 bps, E), 5 trips
    a year, 10-day holds (E) — to show what L does on Kraken."""
    out = []
    for sym in KRAKEN_SYMS:
        costs = [rt_bps(reg, sym, "kraken", a, None) for a in GRID]
        out.append({"sym": sym, "family": "planted", "venue": "kraken",
                    "mu_bt_bps": 700.0, "trips": 5.0, "hold_days": 10.0,
                    "costs": costs, "price": None})
    return out


def cost_at(cell, notional_gbp):
    a = np.clip(notional_gbp, GRID[0], GRID[-1])
    return np.interp(np.log(a), np.log(GRID), np.array(cell["costs"]))


# --------------------------------------------------------------- analytics
def bm_mdd_quantile(h_years, q=1 - DELTA, n=40_000, seed=SEED):
    """Quantile of the max drawdown of a ZERO-drift Brownian motion over h
    years, in units of sigma*sqrt(1yr). Magdon-Ismail et al. 2004 give the
    distribution as a series; simulated here (daily steps)."""
    rng = np.random.default_rng(seed)
    steps = int(round(252 * h_years))
    z = rng.standard_normal((n, steps)) / math.sqrt(252)
    x = np.cumsum(z, axis=1)
    x = np.concatenate([np.zeros((n, 1)), x], axis=1)
    mdd = (np.maximum.accumulate(x, axis=1) - x).max(axis=1)
    return float(np.quantile(mdd, q)), float(mdd.mean())


def kelly_fraction_for(L, delta=DELTA):
    """Thorp 2006 eq. 7.13 / Busseti-Ryu-Boyd 2016 eq. 6: at c x Kelly,
    P(wealth ever <= (1-L) x start) = (1-L)^(2/c - 1). Largest c with that <= delta."""
    lam = math.log(delta) / math.log(1.0 - L)
    return 2.0 / (1.0 + lam)


def erc(cov, iters=2000):
    n = cov.shape[0]
    w = np.ones(n) / n
    for _ in range(iters):
        rc = w * (cov @ w)
        w = w * np.sqrt(rc.mean() / np.maximum(rc, 1e-18))
        w = w / w.sum()
    return w


def proposed_weights(cells, L, sig_b, inst_vol_a, corr, gaps, *, rho_one=False,
                     occupancy=False):
    """The L-derived sizing at full multiplier: ERC on the all-open stress
    covariance, scaled to the book vol budget, clipped by the one-day gap
    budget (sum w*g <= L) and gross <= 1; strategies uneconomic AT THEIR
    DEPLOYED SIZE (ruling C) dropped and the rest re-solved to a fixed point."""
    alive = list(range(len(cells)))
    insts = sorted({c["sym"] for c in cells})
    for _ in range(len(cells) + 1):
        if not alive:
            return np.zeros(len(cells)), {"binding": "nothing economic"}
        idx = [insts.index(cells[i]["sym"]) for i in alive]
        vol = np.array([inst_vol_a[cells[i]["sym"]] for i in alive])
        R = np.ones((len(alive), len(alive))) if rho_one else \
            np.array([[1.0 if a == b else max(0.0, corr[a][b]) for b in idx] for a in idx])
        cov = np.outer(vol, vol) * R
        b = erc(cov)
        w = b * sig_b / math.sqrt(b @ cov @ b)
        if occupancy:
            occ = np.array([min(1.0, cells[i]["trips"] * cells[i]["hold_days"] / 252)
                            for i in alive])
            w = w / np.sqrt(np.maximum(occ, 0.05))
        binding = "vol budget"
        g = np.array([gaps[cells[i]["sym"]] for i in alive])
        if (w * g).sum() > L:
            w = w * L / (w * g).sum()
            binding = "gap budget"
        if w.sum() > 1.0:
            w = w / w.sum()
            binding = "gross <= 1 (no leverage)"
        ok = [econ(cells[i]["mu_bt_bps"], float(cost_at(cells[i], w[k] * BANKROLL)))
              for k, i in enumerate(alive)]
        if all(ok):
            full = np.zeros(len(cells))
            full[alive] = w
            return full, {"binding": binding}
        # drop the ONE strategy furthest from economic at its size, re-solve
        ratio = [cells[i]["mu_bt_bps"] / max(float(cost_at(cells[i], w[k] * BANKROLL)), 1e-9)
                 for k, i in enumerate(alive)]
        worst = min((k for k in range(len(alive)) if not ok[k]), key=lambda k: ratio[k])
        alive = [i for k, i in enumerate(alive) if k != worst]
    return np.zeros(len(cells)), {"binding": "no fixed point"}


def micro_weights(cells, per_strategy, step=1.0):
    """Today: Micro 2% of equity, book-level (split) or per strategy, at a
    T-R6 step; uneconomic-at-deployed-size cells dropped and re-split."""
    alive = list(range(len(cells)))
    while alive:
        each = (MICRO * step) if per_strategy else (MICRO * step / len(alive))
        ok = [econ(cells[i]["mu_bt_bps"], float(cost_at(cells[i], each * BANKROLL)))
              for i in alive]
        if all(ok):
            w = np.zeros(len(cells))
            w[alive] = each
            return w
        if per_strategy:
            alive = [i for k, i in enumerate(alive) if ok[k]]
            w = np.zeros(len(cells))
            w[alive] = each
            return w
        ratio = [cells[i]["mu_bt_bps"] / float(cost_at(cells[i], each * BANKROLL))
                 for i in alive]
        worst = min((k for k in range(len(alive)) if not ok[k]), key=lambda k: ratio[k])
        alive = [i for k, i in enumerate(alive) if k != worst]
    return np.zeros(len(cells))


# -------------------------------------------------------------- simulation
def boot_index(rng, n_hist, P, T):
    idx = np.empty((P, T), dtype=np.int64)
    idx[:, 0] = rng.integers(0, n_hist, P)
    jump = rng.random((P, T)) < 1.0 / BLOCK
    fresh = rng.integers(0, n_hist, (P, T))
    for t in range(1, T):
        nxt = (idx[:, t - 1] + 1) % n_hist
        idx[:, t] = np.where(jump[:, t], fresh[:, t], nxt)
    return idx


def _erf(x):
    """Abramowitz & Stegun 7.1.26 (|error| < 1.5e-7), vectorised."""
    sgn = np.sign(x)
    a = np.abs(x)
    t = 1.0 / (1.0 + 0.3275911 * a)
    y = 1.0 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t
               - 0.284496736) * t + 0.254829592) * t * np.exp(-a * a)
    return sgn * y


def tier2(frac):
    m = np.ones_like(frac)
    m = np.where(frac >= 0.5, 0.5, m)
    m = np.where(frac >= 0.75, 0.25, m)
    return np.where(frac >= 1.0, 0.0, m)


def simulate(cells, inst_cols, R, idx, real, *, weights_fn, L, mode,
             strat_stop=None, evidence_cut=False, ramp=False, seed,
             continuous_cut=False, shock=None):
    """mode: 'proposed' (GZ melt + tier2 on L + hard stop at L),
    'micro' (tier2 on the provisional 0.30, no L stop),
    'voltarget' (no melt, no stop), 'gz' (melt + stop on L), 'fixed' (nothing).
    weights_fn(step) -> w per strategy (fraction of CURRENT equity)."""
    rng = np.random.default_rng(seed)
    P, T = idx.shape
    S = len(cells)
    col = np.array([inst_cols[c["sym"]] for c in cells])
    hold = np.array([c["hold_days"] for c in cells])
    flat = np.maximum(252.0 / np.array([c["trips"] for c in cells]) - hold, 1.0)
    p_exit, p_enter = 1.0 / hold, 1.0 / flat
    mu_true = np.array([c["mu_bt_bps"] for c in cells]) / INFLATION / 1e4
    edge_d = real * (mu_true / hold)[None, :]
    E = np.full(P, BANKROLL)
    peak = E.copy()
    maxdd = np.zeros(P)
    hit = {k: np.zeros(P, bool) for k in ("half", "threeq", "stop")}
    halted = np.zeros(P, bool)
    retired = np.zeros((P, S), bool)
    inpos = rng.random((P, S)) < 0.0
    notional = np.zeros((P, S))
    m_applied = np.ones(P)
    strat_pnl = np.zeros((P, S))
    tr_pnl = np.zeros((P, S))
    tr_not = np.zeros((P, S))
    n_tr = np.zeros((P, S))
    s1 = np.zeros((P, S))
    s2 = np.zeros((P, S))
    ecut = np.ones((P, S))
    step_i = np.zeros(P, dtype=np.int64)
    dial = np.zeros(P, bool)
    step_day = np.full(P, -1)
    w_steps = [weights_fn(s) for s in (RAMP_STEPS if ramp else (1.0,))]
    w_steps = np.array(w_steps)                     # (n_steps, S)
    loss_budget = None
    if strat_stop is not None:
        w_full = w_steps[-1]
        tot = w_full.sum()
        share = (w_full / tot) if tot > 0 else np.zeros(S)
        loss_budget = strat_stop * L * BANKROLL * share
    exposure_days = np.zeros((P, S))
    gross_sum = np.zeros(P)
    cost_paid = np.zeros(P)
    traded = np.zeros((P, S), bool)
    lim = L if mode in ("proposed", "gz") else PROVISIONAL_DD
    for t in range(T):
        r = R[idx[:, t]][:, col]
        if shock is not None and t == shock[0]:
            # every instrument takes its own worst cached day x mult, at once
            r = np.broadcast_to(shock[1][col], r.shape).copy()
        pnl_s = np.where(inpos, notional * (r + edge_d), 0.0)
        pnl = pnl_s.sum(axis=1)
        E = E + pnl
        strat_pnl += pnl_s
        tr_pnl += pnl_s
        peak = np.maximum(peak, E)
        dd = 1.0 - E / peak
        maxdd = np.maximum(maxdd, dd)
        exposure_days += inpos
        gross_sum += np.where(E > 0, notional.sum(axis=1) / np.maximum(E, 1e-9), 0)
        frac = dd / lim
        if mode in ("proposed", "gz", "micro"):
            hit["half"] |= frac >= 0.5
            hit["threeq"] |= frac >= 0.75
            dial |= frac >= 0.5
        if mode in ("proposed", "gz"):
            stop_now = (dd >= L) & ~halted
            hit["stop"] |= stop_now
            halted |= stop_now
            gz = np.maximum(0.0, 1.0 - dd / L)
            m = np.minimum(gz, tier2(frac)) if mode == "proposed" else gz
        elif mode == "micro":
            m = tier2(frac)
        else:
            m = np.ones(P)
        m = np.where(halted, 0.0, m)
        # de-risk open positions when the multiplier falls (pay to cut)
        if mode in ("proposed", "gz", "micro"):
            # open positions are cut only on a DISCRETE step (Tier-2's 0.5 /
            # 0.25 / 0, or a 0.1 band for continuous GZ) — continuous daily
            # cuts pay the flat minimum on every sliver (found by the smoke
            # run: the melt alone stopped 38% of all-null books at L=10%).
            # `continuous_cut=True` reproduces the defect for the record.
            band = 1e-12 if continuous_cut else 0.1
            m_open = tier2(frac) if (mode == "proposed" and not continuous_cut) else m
            m_open = np.where(halted, 0.0, m_open)
            cutting = (m_open < m_applied - band) | ((m_open == 0) & (m_applied > 0))
            m = np.where(cutting, np.minimum(m, m_open), m)
            if cutting.any():
                ratio = np.where(m_applied > 0, m_open / np.maximum(m_applied, 1e-12), 0.0)
                for s in range(S):
                    cut_amt = notional[:, s] * (1 - ratio) * cutting * inpos[:, s]
                    c = cost_at(cells[s], np.maximum(cut_amt, 1.0)) / 2e4 * cut_amt
                    E -= c
                    cost_paid += c
                    notional[:, s] -= cut_amt
                m_applied = np.where(cutting, m_open, m_applied)
        # exits
        ex = inpos & (rng.random((P, S)) < p_exit[None, :])
        ex |= inpos & halted[:, None]
        if loss_budget is not None:
            breach = (strat_pnl <= -loss_budget[None, :]) & ~retired & (loss_budget[None, :] > 0)
            retired |= breach
            ex |= inpos & retired
        for s in range(S):
            e = ex[:, s]
            if e.any():
                c = cost_at(cells[s], np.maximum(notional[e, s], 1.0)) / 2e4 * notional[e, s]
                E[e] -= c
                cost_paid[e] += c
                strat_pnl[e, s] -= c
                tr_pnl[e, s] -= c
                ret = np.where(tr_not[e, s] > 0, tr_pnl[e, s] / np.maximum(tr_not[e, s], 1e-9), 0)
                n_tr[e, s] += 1
                s1[e, s] += ret
                s2[e, s] += ret * ret
        inpos &= ~ex
        notional = np.where(inpos, notional, 0.0)
        # evidence: per TRADE (F1), P(mu>0) under a flat prior, normal approx
        if evidence_cut:
            n = n_tr
            mean = np.where(n > 0, s1 / np.maximum(n, 1), 0)
            var = np.where(n > 1, (s2 - n * mean ** 2) / np.maximum(n - 1, 1), 1)
            tstat = np.where((n >= 3) & (var > 0), mean / np.sqrt(np.maximum(var, 1e-12) / np.maximum(n, 1)), 0.0)
            pz = 0.5 * (1 + _erf(tstat / math.sqrt(2)))
            ecut = np.where(n >= 3, np.minimum(1.0, 2 * pz), 1.0)
        # ramp (T-R6): step every 126 days with no dial crossed since last step
        if ramp and t > 0 and t % 126 == 0:
            up = (~dial) & (step_i < len(RAMP_STEPS) - 1)
            step_i = np.where(up, step_i + 1, step_i)
            step_day = np.where(up & (step_i == len(RAMP_STEPS) - 1) & (step_day < 0), t, step_day)
            dial[:] = False
        # entries
        w_now = w_steps[np.minimum(step_i, len(w_steps) - 1)]   # (P, S)
        en = (~inpos) & (~retired) & (~halted[:, None]) & (w_now > 0) & \
            (rng.random((P, S)) < p_enter[None, :])
        for s in range(S):
            e = en[:, s]
            if e.any():
                n_amt = w_now[e, s] * ecut[e, s] * m[e] * np.maximum(E[e], 0)
                c = cost_at(cells[s], np.maximum(n_amt, 1.0)) / 2e4 * n_amt
                E[e] -= c
                cost_paid[e] += c
                strat_pnl[e, s] -= c
                notional[e, s] = n_amt
                tr_pnl[e, s] = -c
                tr_not[e, s] = n_amt
                traded[e, s] |= n_amt > 0
        inpos |= en & (notional > 0)
        m_applied = np.where(en.any(axis=1) & ~halted, np.maximum(m_applied, m_open if mode in ("proposed", "gz", "micro") else m), m_applied)
    yrs = T / 252
    cagr = np.sign(E) * (np.abs(E) / BANKROLL) ** (1 / yrs) - 1
    realm = real.astype(bool)
    real_n = realm.sum()
    false_kill = float((retired & realm).sum() / real_n) if real_n else None
    null_kill = float((retired & ~realm).sum() / max((~realm).sum(), 1))
    cap_null = float((exposure_days * ~realm).sum() / max(exposure_days.sum(), 1))
    return {
        "P_maxdd_gt_L": float((maxdd > L + 1e-9).mean()),
        "P_maxdd_gt_1.25L": float((maxdd > 1.25 * L).mean()),
        "maxdd_p95": float(np.quantile(maxdd, 0.95)),
        "overshoot_median_when_gt_L": (float(np.median(maxdd[maxdd > L] - L))
                                       if (maxdd > L).any() else None),
        "P_hit_half_limit": float(hit["half"].mean()),
        "P_hit_threequarter_limit": float(hit["threeq"].mean()),
        "P_hard_stop": float(hit["stop"].mean()),
        "cagr_median": float(np.median(cagr)),
        "cagr_mean": float(np.mean(cagr)),
        "P_loss_after_3y": float((E < BANKROLL).mean()),
        "terminal_median_gbp": float(np.median(E)),
        "avg_gross_fraction": float(gross_sum.mean() / T),
        "cost_paid_median_gbp": float(np.median(cost_paid)),
        "false_kill_real": false_kill,
        "kill_null": null_kill,
        "exposure_share_on_null": cap_null,
        "evidence_cut_real_below_half": (float(((ecut < 0.5) & realm).sum() / real_n)
                                         if real_n else None),
        "evidence_cut_null_below_half": float(((ecut < 0.5) & ~realm).sum()
                                              / max((~realm).sum(), 1)),
        "strategies_traded_share": float(traded.mean()),
        "days_to_full_ramp_median": (float(np.median(np.where(step_day >= 0, step_day, np.inf)))
                                     if ramp else 0.0),
        "P_full_ramp_within_3y": float((step_day >= 0).mean()) if ramp else 1.0,
    }


# --------------------------------------------------------------------- main
def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    digest_before = input_digest()
    reg = build_default_registry()
    log = []

    def say(s=""):
        print(s)
        log.append(s)

    syms = IBKR_SYMS + KRAKEN_SYMS
    R_all, days = aligned_returns(syms, *WIN)
    R_all = R_all - R_all.mean(axis=0)                  # demeaned: edge is planted
    say(f"aligned weekdays {days[0]}..{days[-1]}: {len(days)}")
    vol_d = {s: float(R_all[:, i].std()) for i, s in enumerate(syms)}
    vol_a = {s: v * math.sqrt(252) for s, v in vol_d.items()}
    gaps = {}
    for s in syms:
        g, d0, d1 = worst_day(load_series(s))
        gaps[s] = g
    ib = [syms.index(s) for s in IBKR_SYMS]
    c_all, c_st, n_st = stress_corr(R_all[:, ib])
    say(f"stress days (worst 5% of IBKR equal-weight): {n_st}")
    kr = [syms.index(s) for s in KRAKEN_SYMS]
    ck_all, ck_st, nk = stress_corr(R_all[:, kr])
    # out-of-sample split: thresholds from the first half
    first = np.array([d < SPLIT for d in days])
    vol_a_is = {s: float(R_all[first, i].std() * math.sqrt(252)) for i, s in enumerate(syms)}
    _, c_st_is, _ = stress_corr(R_all[first][:, ib])
    # few-points attack: correlation from the last 60 days only
    c_60 = np.corrcoef(R_all[-60:, ib].T)

    cells, excluded, n_rows = build_cells(reg, vol_d)
    kcells = kraken_cells(reg)
    say(f"pass rows {n_rows}; IBKR cells priced {len(cells)}; excluded {len(excluded)}")

    zq = {h: bm_mdd_quantile(h) for h in (0.5, 1.0, 2.0)}
    z1 = zq[1.0][0]
    say(f"zero-drift BM maxDD 95% quantile (sigma units): " +
        ", ".join(f"H={h}: {v[0]:.3f} (mean {v[1]:.3f})" for h, v in zq.items()))

    inst_cols = {s: i for i, s in enumerate(syms)}
    insts_ib = sorted({c["sym"] for c in cells})
    corr_by = {}
    for nm, C in (("stress", c_st), ("stress_is", c_st_is), ("last60", c_60), ("all", c_all)):
        corr_by[nm] = [[float(C[IBKR_SYMS.index(a)][IBKR_SYMS.index(b)]) for b in insts_ib]
                       for a in insts_ib]
    # DEFAULT: element-wise max(all-days, stress-conditioned), floored at 0 by
    # proposed_weights. The stress-conditioned estimate ALONE is biased low:
    # conditioning on extreme values of the average truncates the sample
    # (Boyer, Gibson & Loretan 1999; Forbes & Rigobon 2002) — measured here,
    # equity pairs read 0.22-0.37 on all days and -0.28..0.14 on stress days.
    # The max grants no diversification credit either estimate denies.
    def _mx(a, b):
        return [[max(x, y) for x, y in zip(ra, rb)] for ra, rb in zip(a, b)]
    corr_by["default"] = _mx(corr_by["all"], corr_by["stress"])
    c_all_is = np.corrcoef(R_all[first][:, ib].T)
    corr_by["default_is"] = _mx(
        [[float(c_all_is[IBKR_SYMS.index(a)][IBKR_SYMS.index(b)]) for b in insts_ib] for a in insts_ib],
        corr_by["stress_is"])

    # ---------------- the table of throttles as a function of L
    table = []
    for L in LS:
        sig_b = L / z1
        w, info = proposed_weights(cells, L, sig_b, vol_a, corr_by["default"], gaps)
        wk, infok = proposed_weights(kcells, L, sig_b, vol_a,
                                     [[1.0, float(ck_st[0][1])], [float(ck_st[1][0]), 1.0]], gaps)
        viable = [f"{c['sym']} {c['family']}" for c, x in zip(cells, w) if x > 0]
        row = {
            "L": L, "hard_stop_gbp": L * BANKROLL,
            "derisk_half_gbp": 0.5 * L * BANKROLL, "derisk_threeq_gbp": 0.75 * L * BANKROLL,
            "book_vol_budget_ann": sig_b, "book_vol_budget_gbp": sig_b * BANKROLL,
            "circuit_breaker_day_gbp": 5 * sig_b / math.sqrt(252) * BANKROLL,
            "kelly_cap_fraction": min(0.25, kelly_fraction_for(L)),
            "kelly_from_L_uncapped": kelly_fraction_for(L),
            "ibkr_gross_fraction": float(w.sum()), "ibkr_binding": info["binding"],
            "ibkr_viable_n": len(viable), "ibkr_viable": viable,
            "ibkr_per_strategy_gbp": {f"{c['sym']} {c['family']}": round(float(x * BANKROLL), 0)
                                      for c, x in zip(cells, w)},
            "ibkr_gap_loss_if_all_open_gbp": float(sum(x * gaps[c["sym"]] for c, x in zip(cells, w)) * BANKROLL),
            "per_strategy_loss_budget_gbp": {f"{c['sym']} {c['family']}":
                                             round(float(L * BANKROLL * x / w.sum()), 0) if w.sum() > 0 else 0
                                             for c, x in zip(cells, w)},
            "kraken_gross_fraction": float(wk.sum()), "kraken_binding": infok["binding"],
            "kraken_per_strategy_gbp": [round(float(x * BANKROLL), 0) for x in wk],
        }
        table.append(row)
        say(f"L={L:.0%}: stop £{L*BANKROLL:,.0f}; vol budget {sig_b:.2%}; Kelly cap "
            f"{row['kelly_cap_fraction']:.3f}; IBKR gross {w.sum():.1%} ({info['binding']}), "
            f"viable {len(viable)}/{len(cells)}; Kraken gross {wk.sum():.1%} ({infok['binding']})")

    # ---------------- Monte Carlo
    master = np.random.default_rng(SEED)
    idx = boot_index(master, len(R_all), P_PATHS, T_DAYS)
    second = np.where(~first)[0]
    idx_oos = second[boot_index(np.random.default_rng(SEED + 1), len(second), P_PATHS, T_DAYS)]
    S = len(cells)
    results = []

    def run(label, L, q, mode, wfn, *, ramp=False, strat_stop=None, evidence_cut=False,
            oos=False, cset=None, seed_off=0, continuous_cut=False, shock=None,
            idx_over=None):
        cs = cset if cset is not None else cells
        rr = np.random.default_rng(SEED + 7 + int(q * 100))
        real = (rr.random((P_PATHS, len(cs))) >= q).astype(float)
        ix = idx_over if idx_over is not None else (idx_oos if oos else idx)
        res = simulate(cs, inst_cols, R_all, ix, real, weights_fn=wfn,
                       L=L, mode=mode, ramp=ramp, strat_stop=strat_stop,
                       evidence_cut=evidence_cut, seed=SEED + 11 + seed_off,
                       continuous_cut=continuous_cut, shock=shock)
        res.update({"framework": label, "L": L, "null_share": q, "oos": oos})
        results.append(res)
        say(f"  {label:<34} L={L:.0%} q={q:.2f}{' OOS' if oos else ''}: "
            f"P(DD>L) {res['P_maxdd_gt_L']:.3f}  p95DD {res['maxdd_p95']:.3f}  "
            f"stop {res['P_hard_stop']:.3f}  CAGRmed {res['cagr_median']:+.2%}  "
            f"gross {res['avg_gross_fraction']:.1%}  falsekill {res['false_kill_real']}  "
            f"nullexp {res['exposure_share_on_null']:.2f}  cost£ {res['cost_paid_median_gbp']:.0f}")
        return res

    def prop(L, **kw):
        sig_b = L / z1
        corr = kw.pop("corr", corr_by["default"])
        va = kw.pop("vol", vol_a)
        w, _ = proposed_weights(cells, L, sig_b, va, corr, gaps, **kw)
        return lambda step: w * step

    for q in QS:
        say(f"\n=== null share of passes q={q}")
        for L in LS:
            run("today_micro_book+TR6", L, q, "micro",
                lambda step: micro_weights(cells, False, step), ramp=True)
            run("today_micro_per_strategy+TR6", L, q, "micro",
                lambda step: micro_weights(cells, True, step), ramp=True)
            run("proposed", L, q, "proposed", prop(L))
            run("proposed continuous-cut (defect)", L, q, "proposed", prop(L), continuous_cut=True)
            run("proposed+evidence_cut", L, q, "proposed", prop(L), evidence_cut=True)
            run("proposed+strat_stop_1x", L, q, "proposed", prop(L), strat_stop=1.0)
            run("proposed+strat_stop_2x", L, q, "proposed", prop(L), strat_stop=2.0)
            run("proposed+TR6", L, q, "proposed", prop(L), ramp=True)
            sig_b = L / z1
            wv, _ = proposed_weights(cells, 1.0, sig_b, vol_a, corr_by["default"], gaps)
            run("vol_target_only", L, q, "voltarget", lambda step, wv=wv: wv * step)
            eq = np.ones(S) / S
            run("grossman_zhou_only(gross 1)", L, q, "gz", lambda step, eq=eq: eq * step)
            run("fixed_fractional(1/N each)", L, q, "fixed", lambda step, eq=eq: eq * step)

    say("\n=== attacks (q=0.27 and q=1.0)")
    for q in (0.27, 1.0):
        for L in (0.02, 0.10, 0.20):
            run("proposed OOS (thresholds 2016-21, test 2021-26)", L, q, "proposed",
                prop(L, corr=corr_by["default_is"], vol=vol_a_is), oos=True)
            run("proposed corr=last60days", L, q, "proposed", prop(L, corr=corr_by["last60"]))
            run("proposed corr=all-days (no stress)", L, q, "proposed", prop(L, corr=corr_by["all"]))
            run("proposed corr=stress-conditioned (biased low)", L, q, "proposed",
                prop(L, corr=corr_by["stress"]))
            run("proposed rho=1 (no diversification)", L, q, "proposed", prop(L, rho_one=True))
            run("proposed occupancy-scaled", L, q, "proposed", prop(L, occupancy=True))
            for h in (0.5, 2.0):
                zz = zq[h][0]
                wh, _ = proposed_weights(cells, L, L / zz, vol_a, corr_by["default"], gaps)
                run(f"proposed H={h}y", L, q, "proposed", lambda step, wh=wh: wh * step)

    say("\n=== gap and crisis attacks")
    gvec = np.array([-gaps[s_] for s_ in syms])
    crisis = np.where([("2020-02-15" <= d <= "2020-05-15") or ("2022-01-01" <= d <= "2022-10-31")
                       for d in days])[0]
    idx_crisis = crisis[boot_index(np.random.default_rng(SEED + 3), len(crisis), P_PATHS, T_DAYS)]
    say(f"crisis bootstrap pool: {len(crisis)} days (2020-02-15..05-15, 2022-01..10)")
    for q in (0.27, 1.0):
        for L in LS:
            for mult in (1.0, 2.0):
                run(f"proposed + joint worst-day x{mult:g} on day 378", L, q, "proposed", prop(L),
                    shock=(378, gvec * mult))
            run("today_micro_per_strategy + joint worst-day x2", L, q, "micro",
                lambda step: micro_weights(cells, True, step), ramp=True, shock=(378, gvec * 2.0))
            run("proposed, crisis-only bootstrap (3y)", L, q, "proposed", prop(L), idx_over=idx_crisis)
            wv = proposed_weights(cells, 1.0, L / z1, vol_a, corr_by["default"], gaps)[0]
            run("vol_target_only, crisis-only bootstrap (3y)", L, q, "voltarget",
                lambda step, wv=wv: wv * step, idx_over=idx_crisis)

    say("\n=== Kraken (planted, every cell null: nothing crypto passed)")
    kcorr = [[1.0, float(ck_st[0][1])], [float(ck_st[1][0]), 1.0]]
    for L in LS:
        sig_b = L / z1
        wk, _ = proposed_weights(kcells, L, sig_b, vol_a, kcorr, gaps)
        run("kraken proposed", L, 1.0, "proposed", lambda step, wk=wk: wk * step, cset=kcells)
        run("kraken micro_book+TR6", L, 1.0, "micro",
            lambda step: micro_weights(kcells, False, step), ramp=True, cset=kcells)

    out = {
        "as_of": str(AS_OF), "seed": SEED, "paths": P_PATHS, "days": T_DAYS,
        "bankroll_gbp_per_venue": BANKROLL, "gbpusd": GBPUSD,
        "window": WIN, "split": SPLIT, "aligned_days": len(days),
        "instrument_vol_ann": vol_a, "instrument_vol_ann_first_half": vol_a_is,
        "worst_day_full_history": gaps,
        "stress_days": n_st, "corr_all": corr_by["all"], "corr_stress": corr_by["stress"],
        "corr_default": corr_by["default"],
        "corr_last60": corr_by["last60"], "corr_insts": insts_ib,
        "kraken_corr_all": float(ck_all[0][1]), "kraken_corr_stress": float(ck_st[0][1]),
        "bm_mdd_q95": {str(h): v[0] for h, v in zq.items()},
        "bm_mdd_mean": {str(h): v[1] for h, v in zq.items()},
        "cells": [{k: v for k, v in c.items() if k != "costs"} |
                  {"rt_bps_at_gbp": {str(int(a)): round(float(cost_at(c, a)), 1)
                                     for a in (25, 50, 100, 200, 500, 1000, 2500, 5000, 10000)}}
                  for c in cells + kcells],
        "excluded": excluded, "table": table, "results": results,
        "invalid_prints_excluded": _EXCLUDED,
        "input_sha1_at_start": digest_before,
        "inputs_changed_during_run": digest_before != input_digest(),
    }
    blob = json.dumps(out, indent=1, sort_keys=True, default=float)
    (OUT / OUT_NAME).write_text(blob, encoding="utf-8")
    if OUT_NAME == "mc_portfolio_risk.json":
        (OUT / "run.log").write_text("\n".join(log) + "\n", encoding="utf-8")
    print("sha1", hashlib.sha1(blob.encode()).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
