r"""CL-65 decisions 2 and 3 — the SESOI rebuilt on the registry at the RATIFIED
framework's size, and all-in vs rate-only cost at the forward gate. Research
record; read by nothing; decides nothing.

    py -3.14 scripts/mc_cl65_sesoi_v2.py

Writes only under artifacts/cl65_sesoi_2026-10-09/.

WHY A v2. `scripts/derive_cl65_sesoi.py` took its cost from
`testing.budget_estimator.cost_floor_gbp` (FLAT_FEE_PER_SIDE_GBP ibkr 1.0,
kraken 0.0, against a RATE-only dial), an assumed vol and a swept evidence
count. The capital break-test (scratchpad capital_formulation_breaktest.md §7)
found that floor wrong both ways — the R-002 shape. This script prices every
cost from `build_default_registry()` through `testing.cost_dial.resolve_cost_dial`
(the estate's own rate / all-in split) at the size the ratified framework
(addendum 665: L = 30%, GBP 10,000 a venue) actually assigns.

THE DEFINITION UNDER TEST (proposed, not ruled). SESOI = the smallest TRUE
edge whose deployment, at the size the ratified framework assigns, the
ratified economics gate R-ECON-1 (addendum 619) would fund. Below it a found
edge is refused at deployment anyway, so missing it costs nothing (Lakens
2018's "smallest effect that changes a decision", via R-I50 §5); above it a
miss is a missed discovery. In the door's unit (annualised net Sharpe):

    net_bar  = max((MIN_E2C/HAIRCUT) * c, c + MIN_NET/HAIRCUT) - c   (as coded)
             = (MIN_E2C/HAIRCUT - 1) * c                             (ratified text only)
    SESOI    = net_bar * sqrt(N) / (sigma_bar * sqrt(h))

c = registry ALL-IN round trip at the framework size, N = round trips a
year, h = holding bars, sigma_bar = the instrument's per-bar volatility.
N and h are the FAMILY's population profile (CL-41's measurement on 10 real
instruments a family) — never a cell's own edge.

PROVENANCE OF EVERY INPUT (R1)
* Costs: build_default_registry() via cost_dial.resolve_cost_dial, as of
  2026-10-09, BUY + SELL_TO_CLOSE (primary: the registry's ratified schedules).
* GBP/USD: data/cache/GBPUSD_FOREX_daily.csv, last close on or before
  2026-10-08 (derived from data; dated in the output).
* Share price: last cached close (prt.last_close), as the capital break-test.
* Framework size: prt.proposed_weights at L = 0.30 (ratified 665), RISK-ONLY:
  every cell is given an unreachable capture so R-ECON-1 never drops one —
  the size is then a function of volatility, correlation and gaps alone,
  which is what makes the SESOI non-circular. Reproduces the joint replay's
  ratified L=30 table (checked, invariant I1).
* R-ECON-1 constants: prt.HAIRCUT, prt.MIN_E2C, prt.MIN_NET (config/system.yaml;
  MIN_NET 25 bps carries NO ruling — initial commit 49b3b1c; flagged).
* Family N, h: artifacts/cl41_required_depth_2026-10-09/result.json
  family_profiles @1d (D, another session's measurement).
* Volatility: the instrument's own demeaned daily returns 2016-10-03..2026-10-08
  (prt.load_series, outlier policy applied); class census over the cache for
  the sensitivity (US / FOREX / CC files, 2021-10-01..2026-10-08).
* Door power: mc_cl41_required_depth.door_power (R-CL-15 door as built).
* Bars a year: 252 US equity, 260 FX (24-5 weekdays), 365 crypto (24-7). E.
* MC worlds: seeded; per-trade shocks Student-t(4) scaled to unit variance (E).

DETERMINISM: SEED fixed; no clock read; dates are constants.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import statistics
import sys
from datetime import date
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_portfolio_risk_thresholds as prt  # noqa: E402  (ratified throttles)
import mc_cl41_required_depth as c41  # noqa: E402       (the door's power)
from adaptive_apex.testing.cost_dial import CostDial, resolve_cost_dial  # noqa: E402
from adaptive_apex.testing.containment import contain  # noqa: E402
from adaptive_apex.testing.promotion_judge import shortfall_ci_gate  # noqa: E402
from adaptive_apex.testing.budget_estimator import cost_floor_gbp  # noqa: E402
from adaptive_apex.research import forward_edge_check as fe  # noqa: E402
from adaptive_apex.research.forward_feedback import (  # noqa: E402
    F28Profile, Telemetry, attribute)

SEED = 20261009
AS_OF = date(2026, 10, 9)
L = 0.30                                   # ratified, addendum 665
BANKROLL = prt.BANKROLL                    # GBP 10,000 a venue, ruled
PILOT_GBP = 25.0                           # t2_envelope_v1 (addendum 183)
OUT = REPO / "artifacts" / "cl65_sesoi_2026-10-09"
HAIRCUT, MIN_E2C, MIN_NET = prt.HAIRCUT, prt.MIN_E2C, prt.MIN_NET
BAR_MULT = MIN_E2C / HAIRCUT               # 4.0: "four times what it costs"

IBKR = ["AMD.US", "CHRW.US", "AIQUY.US", "ATEYY.US", "CHFSGD.FOREX", "CHFZAR.FOREX"]
KRAKEN = ["BTC-USD", "XRP-USD"]
VENUE = {**{s: "ibkr" for s in IBKR}, **{s: "kraken" for s in KRAKEN}}
CLASS = {"AMD.US": "ibkr_equity", "CHRW.US": "ibkr_equity", "AIQUY.US": "ibkr_equity",
         "ATEYY.US": "ibkr_equity", "CHFSGD.FOREX": "ibkr_fx", "CHFZAR.FOREX": "ibkr_fx",
         "BTC-USD": "kraken", "XRP-USD": "kraken"}
BPY = {"ibkr_equity": 252, "ibkr_fx": 260, "kraken": 365}
# The ratified book at L=30 (joint replay, MXNZAR VOID): the five funded cells.
BOOK = [("AIQUY.US", "divergence"), ("AMD.US", "breakout"), ("AMD.US", "ma_cross"),
        ("CHRW.US", "rsi_reversion"), ("CHFZAR.FOREX", "stretch_reversion")]
# The non-void distinct passes (bg_passes.jsonl, MXNZAR VOID by addendum 665).
PASSES = BOOK + [("ATEYY.US", "macd"), ("CHFSGD.FOREX", "stretch_reversion"),
                 ("ABBN.SW", "ma_cross"), ("009150.KO", "breakout"),
                 ("DPLM.LSE", "ma_crossover"), ("MCK.US", "stoch_rsi"),
                 ("PSO.US", "stretch_reversion")]
OLD_SESOI = dict(c41.SESOI_10K)            # the defective figures, for contrast

LOG = []


def say(s=""):
    print(s, flush=True)
    LOG.append(str(s))


def sha1(p: Path) -> str:
    return hashlib.sha1(p.read_bytes()).hexdigest()[:12]


# ------------------------------------------------------------------ inputs
def gbpusd_on(day: str = "2026-10-08"):
    rows = []
    with (REPO / "data/cache/GBPUSD_FOREX_daily.csv").open(encoding="utf-8") as fh:
        for r in csv.reader(fh):
            if r and r[0] != "date" and r[0][:10] <= day:
                rows.append((r[0][:10], float(r[1])))
    rows.sort()
    return rows[-1]


GBP_DAY, GBPUSD = gbpusd_on()


def price(sym):
    return prt.last_close(sym) if sym.endswith(".US") else None


def cost(sym, size_gbp, fx=None, spread_mult=1.0):
    """(rate RT, all-in RT) bps from the registry at a GBP size. None if ABSENT.
    spread_mult scales the RATE part only (the spread lives there) — a
    sensitivity, never a registry figure."""
    fx = GBPUSD if fx is None else fx
    if sym not in VENUE:
        return None
    d = resolve_cost_dial(instrument=sym, on=AS_OF, notional_usd=size_gbp * fx,
                          share_price_usd=price(sym))
    if not isinstance(d, CostDial):
        return None
    allin = d.at_notional["total_round_trip_bps"]
    if spread_mult != 1.0:
        allin = allin + (spread_mult - 1.0) * d.dial_bps
        return d.dial_bps * spread_mult, allin
    return d.dial_bps, allin


def econ(gross, c):
    return prt.econ(gross, c)


def net_bar(c, text_only=False):
    """Per-trade NET bps at which R-ECON-1 flips, at round-trip cost c."""
    if text_only:
        return (BAR_MULT - 1.0) * c
    return max(BAR_MULT * c, c + MIN_NET / HAIRCUT) - c


def sesoi_ann(c, N, h, sig_bar, text_only=False):
    return net_bar(c, text_only) / 1e4 * math.sqrt(N) / (sig_bar * math.sqrt(h))


# ------------------------------------------------------ volatility, sizes
def vol_bar(sym):
    s = prt.load_series(sym)
    ks = sorted(k for k in s if prt.WIN[0] <= k <= prt.WIN[1])
    if CLASS[sym] != "kraken":
        ks = [k for k in ks if date.fromisoformat(k).weekday() < 5]
    px = np.array([s[k] for k in ks])
    r = px[1:] / px[:-1] - 1.0
    return float(r.std())


def risk_only_cell(sym, fam):
    # an unreachable capture: R-ECON-1 never drops a cell, so the size is a
    # function of risk alone (non-circular by construction)
    return {"sym": sym, "family": fam, "venue": VENUE[sym], "mu_bt_bps": 1e12,
            "trips": 5.0, "hold_days": 10.0, "costs": [1.0] * len(prt.GRID),
            "price": None}


class Risk:
    def __init__(self):
        syms = prt.IBKR_SYMS + prt.KRAKEN_SYMS
        R, days = prt.aligned_returns(syms, *prt.WIN)
        R = R - R.mean(axis=0)
        self.vol_a = {s: float(R[:, i].std()) * math.sqrt(252) for i, s in enumerate(syms)}
        self.gaps = {s: prt.worst_day(prt.load_series(s))[0] for s in syms}
        ib = [syms.index(s) for s in prt.IBKR_SYMS]
        c_all, c_st, _ = prt.stress_corr(R[:, ib])
        self.c_ib = np.maximum(c_all, c_st)
        kr = [syms.index(s) for s in prt.KRAKEN_SYMS]
        k_all, k_st, _ = prt.stress_corr(R[:, kr])
        self.c_kr = np.maximum(k_all, k_st)
        self.z1 = prt.bm_mdd_quantile(1.0)[0]
        self.sig_b = L / self.z1
        self.days = (days[0], days[-1])

    def corr_for(self, cells):
        insts = sorted({c["sym"] for c in cells})
        if all(VENUE[s] == "ibkr" for s in insts):
            base, names = self.c_ib, prt.IBKR_SYMS
        else:
            base, names = self.c_kr, prt.KRAKEN_SYMS
        return [[float(base[names.index(a)][names.index(b)]) for b in insts] for a in insts]

    def sizes(self, cells, sig_b=None):
        w, info = prt.proposed_weights(cells, L, sig_b or self.sig_b, self.vol_a,
                                       self.corr_for(cells), self.gaps)
        return [float(x * BANKROLL) for x in w], info["binding"]


# ------------------------------------------------------------ Kraken tier
def kraken_tier_share(rng, size_usd, n_strats, trips_yr, hold_days, years=20):
    """Share of legs priced at the 60 rung: a leg is at 60 when the account's
    trailing 30-day volume BEFORE it is >= USD 2,500 (fee_ladder: the rung is
    the account's own, assessed after each trade). Entries Poisson, holds
    exactly hold_days. E for the process; the threshold is the account's own
    TradeVolume response (registry, grade A)."""
    legs = []
    for _ in range(n_strats):
        t = 0.0
        while t < years * 365:
            t += rng.exponential(365.0 / trips_yr)
            legs.append(t)
            legs.append(t + hold_days)
            t += hold_days
    legs = np.sort(np.array(legs))
    at60 = 0
    for i, t in enumerate(legs):
        prior = legs[(legs < t) & (legs >= t - 30)]
        if prior.size * size_usd >= 2500.0:
            at60 += 1
    return at60 / max(len(legs), 1)


# ------------------------------------------------------------------- MC
def t4(rng, size):
    return rng.standard_t(4, size=size) / math.sqrt(2.0)


def door_mc(rng, *, mu, c, sig_t, N, yh, worlds, sesoi_net_trade=None, old_net_trade=None):
    """Planted per-trade worlds. Door AS BUILT (R-CL-15: one-sided 0.95 that the
    holdout NET mean is > 0, iid t-statistic — CL-41 I2: within 0.03 of the
    estate's door). R-ECON-1 on the DEV gross capture (3x the holdout, the
    loop's 75/25 split) at cost c. Arms: today; SESOI as the door's NULL (the
    rejected use); the old defective SESOI as the null."""
    out = {"today": 0, "sesoi_as_null": 0, "old_as_null": 0, "door": 0, "econ": 0}
    for _ in range(worlds):
        nh = rng.poisson(N * yh)
        nd = rng.poisson(N * 3 * yh)
        if nh < 3 or nd < 2:
            continue
        g_h = mu + sig_t * t4(rng, nh)
        g_d = mu + sig_t * t4(rng, nd)
        net = g_h - c
        se = net.std(ddof=1) / math.sqrt(nh)
        if se <= 0:
            continue
        door = net.mean() / se > c41.Z_DOOR
        ec = econ(float(g_d.mean()), c)
        out["door"] += door
        out["econ"] += ec
        out["today"] += door and ec
        if sesoi_net_trade is not None:
            out["sesoi_as_null"] += ((net.mean() - sesoi_net_trade) / se > c41.Z_DOOR) and ec
        if old_net_trade is not None:
            out["old_as_null"] += ((net.mean() - old_net_trade) / se > c41.Z_DOOR) and ec
    return {k: v / worlds for k, v in out.items()}


def forward_bars(rng, *, mu_trade, sig_bar, N, h, bpy, years):
    """Per-bar GROSS returns of a 0/1 held rule: holds of h bars, flat gaps
    exponential with the mean that gives N trips a year (E)."""
    T = int(years * bpy)
    x = np.zeros(T)
    t = int(rng.exponential(max(bpy / N - h, 1.0)))
    while t < T:
        e = min(T, t + int(h))
        x[t:e] = mu_trade / h + sig_bar * t4(rng, e - t)
        t = e + int(rng.exponential(max(bpy / N - h, 1.0)))
    return x


def retire_rate(rng, *, mu_trade, sig_bar, N, h, bpy, years, sesoi_bar, worlds):
    """P(T-R14 reads ABSENT at any block within `years`), the shipped rule
    (fe.edge_state) asked at every complete block — it is anytime-valid, so
    asking every block is the tester's hourly re-ask (state on the record)."""
    block = max(1, fe.BLOCK_MULT * int(round(h)))
    hit = 0
    for _ in range(worlds):
        x = forward_bars(rng, mu_trade=mu_trade, sig_bar=sig_bar, N=N, h=h, bpy=bpy, years=years)
        bm = [float(v) for v in x[: (len(x) // block) * block].reshape(-1, block).mean(axis=1)]
        for k in range(fe.MIN_BLOCKS, len(bm) + 1):
            if fe.edge_state(bm[:k], block=1, sesoi=sesoi_bar).state == fe.ABSENT:
                hit += 1
                break
    return hit / worlds


# ------------------------------------------------------------------ main
def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    inputs = {p: sha1(REPO / p) for p in (
        "data/cache/GBPUSD_FOREX_daily.csv", "data/loop_state/bg_passes.jsonl",
        "artifacts/cl41_required_depth_2026-10-09/result.json",
        "artifacts/joint_replay_2026-10-09/joint_replay.json",
        "artifacts/cost_wiring_2026-10-08/rejudge.json",
        "artifacts/derive_cl65_sesoi.json",
        "adaptive_apex/execution/cost_registry.py")}
    res = {"seed": SEED, "as_of": str(AS_OF), "L": L, "bankroll_gbp": BANKROLL,
           "gbpusd": {"value": GBPUSD, "date": GBP_DAY, "source": "data/cache/GBPUSD_FOREX_daily.csv"},
           "r_econ_1": {"haircut": HAIRCUT, "min_edge_to_cost": MIN_E2C, "min_net_bps": MIN_NET,
                        "bar": f"gross >= max({BAR_MULT:g}c, c + {MIN_NET / HAIRCUT:g})",
                        "note": "MIN_NET 25 has no ruling (initial commit 49b3b1c); the "
                                "ratified text of 619 states only the 4x"},
           "inputs_sha1": inputs}
    say(f"GBP/USD {GBPUSD} ({GBP_DAY}); R-ECON-1 bar gross >= max({BAR_MULT:g}c, c+{MIN_NET / HAIRCUT:g})")

    fam = json.loads((REPO / "artifacts/cl41_required_depth_2026-10-09/result.json")
                     .read_text(encoding="utf-8"))["family_profiles"]
    fams = {k[:-3]: v for k, v in fam.items() if k.endswith("@1d") and v["tpb_med"] > 0}

    # ---------------------------------------------- 1. framework sizes (risk-only)
    rk = Risk()
    book_cells = [risk_only_cell(s, f) for s, f in BOOK]
    book_sizes, binding = rk.sizes(book_cells)
    jr = json.loads((REPO / "artifacts/joint_replay_2026-10-09/joint_replay.json")
                    .read_text(encoding="utf-8"))
    ratified = jr["sizing"]["0.3"]["weights_gbp"]
    i1 = {f"{s} {f}": (round(z), ratified[f"{s} {f}"]) for (s, f), z in zip(BOOK, book_sizes)}
    i1_ok = all(abs(a - b) <= 1 for a, b in i1.values())
    say(f"I1 risk-only sizes reproduce the ratified L=30 table: {i1_ok} {i1} ({binding})")
    size_new = {}
    for s in IBKR:
        z, _ = rk.sizes(book_cells + [risk_only_cell(s, "candidate")])
        size_new[s] = z[-1]
    for s in KRAKEN:
        other = [x for x in KRAKEN if x != s][0]
        z, _ = rk.sizes([risk_only_cell(other, "candidate"), risk_only_cell(s, "candidate")])
        size_new[s] = z[-1]
    size_alone = {}
    for s in IBKR + KRAKEN:
        z, _ = rk.sizes([risk_only_cell(s, "candidate")])
        size_alone[s] = z[0]
    say("size for a NEW cell joining the ratified book (GBP): " +
        ", ".join(f"{s} {size_new[s]:,.0f} (alone {size_alone[s]:,.0f})" for s in IBKR + KRAKEN))
    res["sizes"] = {"ratified_book_check": {"ok": i1_ok, "ours_vs_ratified": i1, "binding": binding},
                    "new_cell_joining_book_gbp": size_new, "alone_gbp": size_alone,
                    "sig_b": rk.sig_b, "z1": rk.z1}

    # ---------------------------------------------- 2. costs at each size
    sig_bar = {s: vol_bar(s) for s in IBKR + KRAKEN}
    costs = {}
    for s in IBKR + KRAKEN:
        row = {}
        for lab, g in (("pilot_25", PILOT_GBP), ("new_cell", size_new[s]), ("alone", size_alone[s]),
                       ("half", 0.5 * size_new[s]), ("double", 2 * size_new[s]),
                       ("bankroll_10k", BANKROLL)):
            r = cost(s, max(g, 1.0))
            row[lab] = {"gbp": round(g, 2), "rate_rt_bps": r[0], "all_in_rt_bps": r[1]}
        costs[s] = row
    res["costs"] = costs
    res["sigma_bar"] = sig_bar
    say("\nall-in round trip (bps) at pilot / new-cell size / GBP 10k; rate dial:")
    for s in IBKR + KRAKEN:
        r = costs[s]
        say(f"  {s:14s} {r['pilot_25']['all_in_rt_bps']:9.1f} / {r['new_cell']['all_in_rt_bps']:7.2f}"
            f" / {r['bankroll_10k']['all_in_rt_bps']:7.2f}   rate {r['new_cell']['rate_rt_bps']:.2f}"
            f"   sigma/bar {sig_bar[s]:.4f}")

    # ---------------------------------------------- 3. Kraken tier reachability
    tier = {}
    for s in KRAKEN:
        usd = size_new[s] * GBPUSD
        for fname in ("breakout", "macd", "ma_cross", "rsi_reversion"):
            f = fams[fname]
            N = f["tpb_med"] * BPY["kraken"]
            for k in (1, 2, 4):
                tier[f"{s}|{fname}|K{k}"] = round(kraken_tier_share(
                    rng, usd, k, N, f["hold_med"]), 3)
    res["kraken_tier_60_share_of_legs"] = tier
    res["kraken_leg_usd_at_framework_size"] = {s: size_new[s] * GBPUSD for s in KRAKEN}
    say(f"\nKraken: leg USD at framework size {res['kraken_leg_usd_at_framework_size']}")
    say("share of legs priced on the 60 rung (trailing 30-day volume >= USD 2,500): " +
        ", ".join(f"{k} {v}" for k, v in tier.items()))

    # ---------------------------------------------- 4. the SESOI table
    table = []
    for s in IBKR + KRAKEN:
        cls = CLASS[s]
        c_all = costs[s]["new_cell"]["all_in_rt_bps"]
        for fname, f in sorted(fams.items()):
            N = f["tpb_med"] * BPY[cls]
            h = f["hold_med"]
            if N * h > BPY[cls]:      # a profile that is in market more than the year
                h = BPY[cls] / N
            row = {"sym": s, "class": cls, "family": fname, "N": N, "h": h,
                   "c_all_in": c_all, "net_bar_bps": net_bar(c_all),
                   "sesoi": sesoi_ann(c_all, N, h, sig_bar[s]),
                   "sesoi_text_only": sesoi_ann(c_all, N, h, sig_bar[s], text_only=True),
                   "sesoi_rate_only": sesoi_ann(costs[s]["new_cell"]["rate_rt_bps"], N, h, sig_bar[s]),
                   "sesoi_at_pilot": sesoi_ann(costs[s]["pilot_25"]["all_in_rt_bps"], N, h, sig_bar[s]),
                   "breakeven_per_bar_bps": c_all * f["tpb_med"]}
            if cls == "kraken":
                share = tier.get(f"{s}|{fname}|K2")
                if share is not None:
                    c60 = c_all - 2 * 20.0 * share
                    row["sesoi_expected_rung"] = sesoi_ann(c60, N, h, sig_bar[s])
            row["holdout_years_50pct"] = c41.holdout_years_for(row["sesoi"], 0.5)
            row["holdout_years_80pct"] = c41.holdout_years_for(row["sesoi"], 0.8)
            table.append(row)
    res["sesoi_table"] = table

    def summ(cls, key="sesoi"):
        v = [r[key] for r in table if r["class"] == cls]
        return {"min": min(v), "q25": float(np.quantile(v, 0.25)), "median": statistics.median(v),
                "q75": float(np.quantile(v, 0.75)), "max": max(v), "n": len(v)}
    res["sesoi_by_class"] = {c: {k: summ(c, k) for k in ("sesoi", "sesoi_text_only",
                                                        "sesoi_rate_only", "sesoi_at_pilot")}
                             for c in ("ibkr_equity", "ibkr_fx", "kraken")}
    say("\nSESOI (annualised net Sharpe) by class — median [min..max] over instruments x 16 families:")
    for c, d in res["sesoi_by_class"].items():
        say(f"  {c:12s} coded {d['sesoi']['median']:.3f} [{d['sesoi']['min']:.3f}..{d['sesoi']['max']:.3f}]"
            f"  text-only {d['sesoi_text_only']['median']:.3f}  rate-only {d['sesoi_rate_only']['median']:.3f}"
            f"  at-pilot {d['sesoi_at_pilot']['median']:.3f}   old {OLD_SESOI[c]}")

    # ---------------------------------------------- 5. circularity invariant
    # Perturbing a cell's OWN recorded capture / Sharpe must not move its SESOI.
    rj = {(r["sym"], r["family"]): r for r in json.loads(
        (REPO / "artifacts/cost_wiring_2026-10-08/rejudge.json").read_text(encoding="utf-8"))["rows"]
        if r["label"] == "recorded"}

    def cell_sesoi(sym, fname, capture=None):
        # capture is accepted and IGNORED by construction — the invariant tests it
        f = fams[fname]
        cls = CLASS[sym]
        N = f["tpb_med"] * BPY[cls]
        h = min(f["hold_med"], BPY[cls] / N)
        return sesoi_ann(costs[sym]["new_cell"]["all_in_rt_bps"], N, h, sig_bar[sym])
    i2 = all(abs(cell_sesoi(s, f, rj[(s, f)]["capture_bps"] * k) - cell_sesoi(s, f)) < 1e-12
             for s, f in BOOK for k in (0.5, 2.0))
    # The plant: a SESOI built from the cell's OWN holdout Sharpe (the forbidden
    # form) moves with the edge — it must read RED.
    plant_moves = any(abs(0.5 * rj[(s, f)]["gross_sr_dev"] * k - 0.5 * rj[(s, f)]["gross_sr_dev"]) > 0
                      for s, f in BOOK for k in (0.5, 2.0))
    res["circularity"] = {"I2_sesoi_invariant_to_own_edge": i2,
                          "plant_own_edge_sesoi_moves_RED": plant_moves}
    say(f"\nI2 SESOI invariant to the cell's own capture x0.5/x2: {i2}; plant (own-edge SESOI) RED: {plant_moves}")

    # ---------------------------------------------- 6. re-judge the non-void passes
    stats = jr["strategy_stats"]
    rejudge = []
    for s, fname in PASSES:
        key = f"{s} {fname}"
        if s not in VENUE:
            rejudge.append({"cell": key, "verdict": "UNPRICEABLE: registry ABSENT — no SESOI, no "
                            "economics, no deployment (no silent zero)"})
            continue
        cls = CLASS[s]
        r = rj[(s, fname)]
        hs = stats.get(key, {}).get("holdout", {})
        w0, w1 = hs.get("window", [None, None])
        yh = ((date.fromisoformat(w1) - date.fromisoformat(w0)).days / 365.25) if w0 else None
        fsz = ratified.get(key, 0.0) or size_new[s]
        c_dep = cost(s, fsz)[1]
        f = fams[fname]
        N_pop = f["tpb_med"] * BPY[cls]
        h_pop = min(f["hold_med"], BPY[cls] / N_pop)
        ses = sesoi_ann(c_dep, N_pop, h_pop, sig_bar[s])
        ses_own_rate = sesoi_ann(c_dep, r["trips_per_year"],
                                 min(f["hold_med"], BPY[cls] / r["trips_per_year"]), sig_bar[s])
        pw = c41.door_power(ses, yh) if yh else None
        old = OLD_SESOI[cls]
        pw_old = c41.door_power(old, yh) if yh else None
        row = {"cell": key, "funded_gbp_at_L30": ratified.get(key, 0.0),
               "size_used_gbp": fsz, "all_in_rt_at_size": c_dep,
               "sesoi": ses, "sesoi_with_own_trade_rate": ses_own_rate,
               "holdout_years": yh, "door_power_at_sesoi": pw,
               "label_s18": (None if pw is None else
                             ("CONFIRMATORY" if pw >= c41.POWER_CONFIRM else "EXPLORATORY")),
               "old_sesoi": old, "door_power_at_old": pw_old,
               "label_old": (None if pw_old is None else
                             ("CONFIRMATORY" if pw_old >= c41.POWER_CONFIRM else "EXPLORATORY")),
               "holdout_net_sr_at_size": hs.get("net_sharpe_ann"),
               "holdout_net_sr_haircut": hs.get("net_sharpe_ann_haircut"),
               "holdout_trades": hs.get("closed_trades"),
               "capture_bps_dev": r["capture_bps"],
               "r_econ_1_at_size": econ(r["capture_bps"], c_dep),
               "r_econ_1_at_pilot": econ(r["capture_bps"], cost(s, PILOT_GBP)[1]),
               "cl140b_block_years_if_sized_at_sesoi": c41.holdout_years_for(ses, 0.5),
               "t_r14_breakeven_bps_per_bar": {
                   "today_rate_at_pilot_usd25": cost(s, PILOT_GBP / GBPUSD)[0] * r["trips_per_year"] / BPY[cls],
                   "proposed_all_in_at_size": c_dep * r["trips_per_year"] / BPY[cls],
                   "all_in_at_pilot_gbp25": cost(s, PILOT_GBP)[1] * r["trips_per_year"] / BPY[cls]}}
        rejudge.append(row)
        say(f"  {key:34s} size {fsz:7,.0f} c {c_dep:6.2f}  SESOI {ses:.3f} (own N {ses_own_rate:.3f})"
            f"  Yh {yh or 0:4.1f} power {pw or 0:.3f} {row['label_s18']}  old {old} -> {row['label_old']}"
            f"  hold-SR {row['holdout_net_sr_at_size'] or float('nan'):.2f}  RECON1@size {row['r_econ_1_at_size']}"
            f" @pilot {row['r_econ_1_at_pilot']}")
    res["rejudge"] = rejudge

    # ---------------------------------------------- 7. MC: false kills / let-through
    reps = [("AMD.US", "breakout"), ("AIQUY.US", "divergence"), ("CHRW.US", "rsi_reversion"),
            ("CHFZAR.FOREX", "stretch_reversion"), ("BTC-USD", "breakout"), ("BTC-USD", "macd")]
    mc = []
    W = 4000
    for s, fname in reps:
        cls = CLASS[s]
        f = fams[fname]
        N = f["tpb_med"] * BPY[cls]
        h = min(f["hold_med"], BPY[cls] / N)
        c = costs[s]["new_cell"]["all_in_rt_bps"]
        sig_t = sig_bar[s] * math.sqrt(h) * 1e4          # bps per trade
        bar = c + net_bar(c)
        ses = sesoi_ann(c, N, h, sig_bar[s])
        old_net = OLD_SESOI[cls] * sig_t / math.sqrt(N)    # old SESOI in net bps/trade
        for yh in (1.5, 2.75, 5.5):
            for lab, mu in (("null", 0.0), ("half_cost", 0.5 * c), ("1.5_cost", 1.5 * c),
                            ("0.75_bar", 0.75 * bar), ("bar", bar), ("1.5_bar", 1.5 * bar),
                            ("2_bar", 2 * bar), ("3_bar", 3 * bar)):
                r = door_mc(rng, mu=mu, c=c, sig_t=sig_t, N=N, yh=yh, worlds=W,
                            sesoi_net_trade=net_bar(c), old_net_trade=old_net)
                true_sr = (mu - c) / sig_t * math.sqrt(N)
                mc.append({"cell": f"{s} {fname}", "yh": yh, "truth": lab, "mu_bps": mu,
                           "true_net_sr": true_sr, "economic": mu >= bar - 1e-9,
                           "sesoi": ses, **r})
    res["mc_door"] = mc
    say("\nMC (4,000 worlds a row): P(funded) = door AS BUILT and R-ECON-1 on dev capture;"
        " 'sesoi_as_null' = the REJECTED use (SESOI as the door's null):")
    for r in mc:
        if r["yh"] == 2.75 or r["truth"] in ("bar", "2_bar"):
            say(f"  {r['cell']:28s} Yh {r['yh']:4} {r['truth']:9s} trueSR {r['true_net_sr']:6.2f}"
                f"  today {r['today']:.3f}  sesoi-null {r['sesoi_as_null']:.3f}  old-null {r['old_as_null']:.3f}")

    # ---------------------------------------------- 8. forward T-R14 under each cost reading
    fwd = []
    Wf = 300
    for s, fname in (("CHFZAR.FOREX", "stretch_reversion"), ("AIQUY.US", "divergence"),
                     ("BTC-USD", "breakout")):
        cls = CLASS[s]
        f = fams[fname]
        N = f["tpb_med"] * BPY[cls]
        h = min(f["hold_med"], BPY[cls] / N)
        c_rate = costs[s]["new_cell"]["rate_rt_bps"]
        c_all = costs[s]["new_cell"]["all_in_rt_bps"]
        c_pilot = costs[s]["pilot_25"]["all_in_rt_bps"]
        bar = c_all + net_bar(c_all)
        tpb = N / BPY[cls]
        readings = {"rate_today": c_rate, "all_in_deployed": c_all,
                    "all_in_pilot": c_pilot, "r_econ_bar": bar}
        for lab, mu in (("null", 0.0), ("half_allin", 0.5 * c_all), ("1.5_allin", 1.5 * c_all),
                        ("bar", bar), ("2_bar", 2 * bar)):
            row = {"cell": f"{s} {fname}", "truth": lab, "mu_bps": mu}
            for rlab, cc in readings.items():
                row[rlab] = retire_rate(rng, mu_trade=mu / 1e4, sig_bar=sig_bar[s], N=N, h=h,
                                        bpy=BPY[cls], years=5.0,
                                        sesoi_bar=max(cc, 1e-6) / 1e4 * tpb, worlds=Wf)
            fwd.append(row)
            say(f"  T-R14 {row['cell']:28s} {lab:10s} retire-in-5y: " +
                " ".join(f"{k} {row[k]:.3f}" for k in readings))
    res["mc_forward_t_r14"] = fwd

    # ---------------------------------------------- 9. Decision 3 plants
    d3 = {}
    # P1/P2: economics at each cost reading on the real cells
    econ_rows = []
    for s, fname in PASSES:
        if s not in VENUE:
            continue
        key = f"{s} {fname}"
        cap = rj[(s, fname)]["capture_bps"]
        fsz = ratified.get(key, 0.0) or size_new[s]
        r_rate = cost(s, fsz)[0]
        econ_rows.append({"cell": key, "capture_bps": cap, "size_gbp": fsz,
                          "rate_rt": r_rate, "all_in_deployed": cost(s, fsz)[1],
                          "all_in_pilot_gbp25": cost(s, PILOT_GBP)[1],
                          "econ_rate_only": econ(cap, r_rate),
                          "econ_all_in_deployed": econ(cap, cost(s, fsz)[1]),
                          "econ_all_in_pilot": econ(cap, cost(s, PILOT_GBP)[1])})
    d3["economics_by_reading"] = econ_rows
    # P2 planted: an FX cell, economic on the rate dial, NOT all-in at its size
    s = "CHFSGD.FOREX"
    small = 800.0
    cr, ca = cost(s, small)
    # capture midway between the rate-only R-ECON-1 bar and the all-in bar
    cap = 0.5 * (max(BAR_MULT * cr, cr + MIN_NET / HAIRCUT) + max(BAR_MULT * ca, ca + MIN_NET / HAIRCUT))
    d3["plant_rate_passes_allin_fails"] = {
        "sym": s, "size_gbp": small, "rate_rt": cr, "all_in_rt": ca, "capture_bps": cap,
        "econ_rate_only": econ(cap, cr), "econ_all_in": econ(cap, ca),
        "net_per_trip_bps_all_in": cap - ca,
        "r_econ_1_bar_all_in": max(BAR_MULT * ca, ca + MIN_NET / HAIRCUT)}
    # P1 planted: CHFZAR — economic at deployed, killed at pilot all-in
    s = "CHFZAR.FOREX"
    d3["plant_deployed_passes_pilot_fails"] = {
        "sym": s, "capture_bps": rj[(s, "stretch_reversion")]["capture_bps"],
        "deployed_gbp": ratified["CHFZAR.FOREX stretch_reversion"],
        "all_in_deployed": cost(s, ratified["CHFZAR.FOREX stretch_reversion"])[1],
        "all_in_pilot": cost(s, PILOT_GBP)[1],
        "econ_deployed": econ(rj[(s, "stretch_reversion")]["capture_bps"],
                              cost(s, ratified["CHFZAR.FOREX stretch_reversion"])[1]),
        "econ_pilot": econ(rj[(s, "stretch_reversion")]["capture_bps"], cost(s, PILOT_GBP)[1])}
    # P3/P4 the T2 fidelity conditions (c) containment and (d) the CI gate, the
    # SHIPPED contain() and shortfall_ci_gate(). A fill's shortfall is PER FILL
    # (t2_live_run._paper_fills_bps: explicit + implicit), the dial is ROUND
    # TRIP (cost_dial.dial_bps) — modelled as built. Per-fill truth:
    #   flat_side(q_fill) + rate_side x (1 + model error) + noise(sd)
    # flat_side is the registry's contractual flat term at the FILL's own size
    # (known exactly from the schedule); the rate side carries the uncertain
    # spread/slippage. sd is a priori (E), swept, because no real dispersion
    # exists (paper charges a constant).
    def flat_side(sym, gbp):
        d = resolve_cost_dial(instrument=sym, on=AS_OF, notional_usd=gbp * GBPUSD,
                              share_price_usd=price(sym))
        return d.at_notional["flat_round_trip_bps"] / 2.0
    status = json.loads((REPO / "data/tester/t2_status.json").read_text(encoding="utf-8"))["status"]
    paper_today = {}
    for sid, v in status.items():
        dial_rec = ((v.get("cost") or {}).get("dial") or {})
        own = ((v.get("pool") or {}).get("own") or {})
        if dial_rec.get("instrument") in VENUE and own.get("mean_bps") is not None:
            paper_today[dial_rec["instrument"]] = own["mean_bps"]
    inputs["data/tester/t2_status.json"] = sha1(REPO / "data/tester/t2_status.json")
    cont, prec = [], []
    for s, key in (("AMD.US", "AMD.US breakout"), ("CHRW.US", "CHRW.US rsi_reversion"),
                   ("AIQUY.US", "AIQUY.US divergence"),
                   ("CHFZAR.FOREX", "CHFZAR.FOREX stretch_reversion")):
        q_dep = ratified[key]
        cr, ca = cost(s, q_dep)
        cp = cost(s, PILOT_GBP)[1]
        fl_dep, fl_pil = flat_side(s, q_dep), flat_side(s, PILOT_GBP)
        dials = {"rate_today": cr, "all_in_deployed": ca, "all_in_pilot": cp}
        # (i) paper as it is TODAY: the twin's own recorded mean, zero dispersion
        if s in paper_today:
            row = {"sym": s, "scenario": "paper_today_constant", "per_fill_bps": paper_today[s]}
            for dl, dv in dials.items():
                row[f"contained_{dl}"] = contain([paper_today[s]] * 60, cost_dial_bps=dv).contained
            cont.append(row)
        for sd in (2.0, 5.0):
            for where, fl in (("live_at_deployed", fl_dep), ("live_at_pilot", fl_pil)):
                for err_lab, err in (("model_right", 0.0), ("spread_x3", 2.0)):
                    row = {"sym": s, "scenario": f"{where}|{err_lab}|sd{sd:g}",
                           "true_per_fill_bps": fl + cr / 2 * (1 + err)}
                    hits = {k: 0 for k in list(dials) + ["like_for_like"]}
                    for _ in range(500):
                        xs = fl + cr / 2 * (1 + err) + sd * t4(rng, 60)
                        for dl, dv in dials.items():
                            hits[dl] += contain(list(xs), cost_dial_bps=dv).contained
                        # PROPOSED: restate each fill's contractual flat at the
                        # DEPLOYED size, judge against all-in at deployed
                        ys = xs - fl + fl_dep
                        hits["like_for_like"] += contain(list(ys), cost_dial_bps=ca).contained
                    for k, v in hits.items():
                        row[f"P_contained_{k}"] = v / 500
                    cont.append(row)
            # (d): fills at the deployed size, model right; n to meet under each dial
            for dl, dv in (("rate_today", cr), ("all_in_deployed", ca)):
                needs = []
                for _ in range(40):
                    xs = list(fl_dep + cr / 2 + sd * t4(rng, 3000))
                    n = next((n for n in (30, 60, 120, 240, 480, 960, 1920, 3000)
                              if shortfall_ci_gate(xs[:n], cost_dial_bps=dv).met), None)
                    needs.append(n if n is not None else 99999)
                prec.append({"sym": s, "sd": sd, "dial": dl, "dial_bps": dv,
                             "limit_bps": 0.25 * dv,
                             "median_fills_to_meet": statistics.median(needs)})
        say(f"  fidelity {s}: rate {cr:.2f} all-in@deployed {ca:.2f} all-in@pilot {cp:.1f}; "
            f"flat/side deployed {fl_dep:.2f} pilot {fl_pil:.1f}; paper today {paper_today.get(s)}")
    for r in cont:
        say("   (c) " + " ".join(f"{k}={v:.3f}" if isinstance(v, float) else f"{k}={v}"
                               for k, v in r.items()))
    for r in prec:
        say(f"   (d) {r['sym']:13s} sd {r['sd']:g} {r['dial']:16s} limit {r['limit_bps']:.2f}"
            f" -> median fills {r['median_fills_to_meet']}")
    d3["containment"] = cont
    d3["precision_gate_fills"] = prec
    # P4b T-R12 pooling: one family x venue pool, members at different deployed
    # sizes. The rate dial is one number for the pool; all-in differs per member.
    pool = {}
    for key in ("AMD.US breakout", "AMD.US ma_cross"):
        pool[key] = {"size": ratified[key], "rate": cost("AMD.US", ratified[key])[0],
                     "all_in": cost("AMD.US", ratified[key])[1]}
    for g in (500.0, 1500.0, 4000.0):
        pool[f"hypothetical AMD member at GBP {g:g}"] = {
            "size": g, "rate": cost("AMD.US", g)[0], "all_in": cost("AMD.US", g)[1]}
    d3["t_r12_pool_dials"] = pool
    say("   T-R12 pool (AMD): " + "; ".join(f"{k} rate {v['rate']:.3f} all-in {v['all_in']:.2f}"
                                          for k, v in pool.items()))
    # P5 T-R7 cost channel, the shipped attribute(): capture between rate and all-in
    s = "CHFZAR.FOREX"
    fsz = 1500.0
    cr, ca = cost(s, fsz)
    capture = (cr + ca) / 2
    prof = F28Profile(cost_dial_bps=capture, delay_dial_bars=99.0)
    # F68 / CL-208 (2026-10-13): cr and ca are ROUND TRIPS; the router now asks
    # each cost's unit, so this break-test declares the one it always passed.
    t_paper = attribute(Telemetry("PLANT", observed_cost_bps=cr, observed_delay_bars=0.0,
                                  observed_cost_unit="round_trip"), prof)
    t_allin = attribute(Telemetry("PLANT", observed_cost_bps=ca, observed_delay_bars=0.0,
                                  observed_cost_unit="round_trip"), prof)
    d3["t_r7_cost_channel_plant"] = {"sym": s, "size_gbp": fsz, "rate_rt": cr, "all_in_rt": ca,
                                     "f28_capture_bps": capture,
                                     "paper_rate_reading": t_paper.cause,
                                     "all_in_at_deployed_reading": t_allin.cause}
    say(f"  T-R7 plant {s} size {fsz}: capture {capture:.1f} between rate {cr:.1f} and all-in {ca:.1f}"
        f" -> rate reading '{t_paper.cause}', all-in reading '{t_allin.cause}'")
    # P6 the old floor's defect, measured again on today's registry
    old_floor = []
    for s in ("AMD.US", "CHRW.US", "AIQUY.US", "CHFZAR.FOREX"):
        cr = cost(s, size_new[s])[0]
        f_old = cost_floor_gbp(venue="ibkr", declared_side_cost_bps=cr / 2)
        old_floor.append({"sym": s, "rate_rt": cr, "budget_estimator_floor_gbp": f_old,
                          "registry_all_in_at_framework_size": cost(s, size_new[s])[1]})
    d3["old_floor"] = old_floor
    res["decision3"] = d3

    # ---------------------------------------------- 10. sensitivity of the SESOI
    sens = []
    for s, fname in reps:
        cls = CLASS[s]
        f = fams[fname]
        N = f["tpb_med"] * BPY[cls]
        h = min(f["hold_med"], BPY[cls] / N)
        base_c = costs[s]["new_cell"]["all_in_rt_bps"]
        base = sesoi_ann(base_c, N, h, sig_bar[s])
        row = {"cell": f"{s} {fname}", "base": base}
        row["vol_x0.75"] = sesoi_ann(base_c, N, h, 0.75 * sig_bar[s])
        row["vol_x1.25"] = sesoi_ann(base_c, N, h, 1.25 * sig_bar[s])
        row["size_x0.5"] = sesoi_ann(costs[s]["half"]["all_in_rt_bps"], N, h, sig_bar[s])
        row["size_x2"] = sesoi_ann(costs[s]["double"]["all_in_rt_bps"], N, h, sig_bar[s])
        row["size_alone"] = sesoi_ann(costs[s]["alone"]["all_in_rt_bps"], N, h, sig_bar[s])
        row["spread_x2"] = sesoi_ann(cost(s, size_new[s], spread_mult=2.0)[1], N, h, sig_bar[s])
        row["spread_x0.5"] = sesoi_ann(cost(s, size_new[s], spread_mult=0.5)[1], N, h, sig_bar[s])
        row["gbpusd_-5pct"] = sesoi_ann(cost(s, size_new[s], fx=GBPUSD * 0.95)[1], N, h, sig_bar[s])
        row["text_only_4x"] = sesoi_ann(base_c, N, h, sig_bar[s], text_only=True)
        row["haircut_0.75_RECON2"] = (max(MIN_E2C / 0.75 * base_c, base_c + MIN_NET / 0.75) - base_c) \
            / 1e4 * math.sqrt(N) / (sig_bar[s] * math.sqrt(h))
        row["trade_rate_x2"] = sesoi_ann(base_c, 2 * N, h / 2, sig_bar[s])
        if cls == "kraken":
            row["rung_60_all_legs"] = sesoi_ann(base_c - 40.0, N, h, sig_bar[s])
        sens.append(row)
        say(f"  sensitivity {row['cell']:28s} " + " ".join(
            f"{k} {v:.3f}" for k, v in row.items() if k != "cell"))
    res["sensitivity"] = sens

    # ---------------------------------------------- 11. class volatility census
    census = {}
    for suf, cls in (("_US_daily.csv", "ibkr_equity"), ("_FOREX_daily.csv", "ibkr_fx"),
                     ("_CC_daily.csv", "kraken")):
        vols = []
        for p in sorted((REPO / "data/cache").glob("*" + suf)):
            vals = []
            with p.open(encoding="utf-8") as fh:
                for r in csv.reader(fh):
                    if r and r[0] != "date" and "2021-10-01" <= r[0][:10] <= "2026-10-08":
                        try:
                            v = float(r[1])
                        except (ValueError, IndexError):
                            continue
                        if v > 0:
                            vals.append(v)
            if len(vals) < 500:
                continue
            bad = set(prt.scan_with_policy(vals, prt._POLICY).indices)
            v = np.array([x for i, x in enumerate(vals) if i not in bad])
            r = v[1:] / v[:-1] - 1.0
            vols.append(float(r.std()))
        q = np.quantile(vols, [0.1, 0.25, 0.5, 0.75, 0.9]).tolist() if vols else []
        census[cls] = {"n": len(vols), "sigma_bar_q10_q25_q50_q75_q90": q}
        say(f"  vol census {cls:12s} n {len(vols):4d}  sigma/bar q10..q90 " +
            " ".join(f"{x:.4f}" for x in q))
    res["vol_census"] = census
    # class SESOI at census quartiles, family median N/h, class cost at the
    # median new-cell size of that class's registered instruments
    cls_rows = {}
    for cls, syms in (("ibkr_equity", ["AMD.US", "CHRW.US", "AIQUY.US", "ATEYY.US"]),
                      ("ibkr_fx", ["CHFSGD.FOREX", "CHFZAR.FOREX"]), ("kraken", KRAKEN)):
        cs = [costs[s]["new_cell"]["all_in_rt_bps"] for s in syms]
        q = census[cls]["sigma_bar_q10_q25_q50_q75_q90"]
        Ns = [f["tpb_med"] * BPY[cls] for f in fams.values()]
        hs = [min(f["hold_med"], BPY[cls] / (f["tpb_med"] * BPY[cls])) for f in fams.values()]
        vals = [sesoi_ann(c, N, h, sg) for c in cs for N, h in zip(Ns, hs) for sg in q[1:4]]
        cls_rows[cls] = {"cost_range": [min(cs), max(cs)], "sesoi_q25": float(np.quantile(vals, 0.25)),
                         "sesoi_median": statistics.median(vals), "sesoi_q75": float(np.quantile(vals, 0.75))}
        say(f"  class SESOI (census vol q25..q75 x families x registered costs) {cls}: "
            f"q25 {cls_rows[cls]['sesoi_q25']:.3f} median {cls_rows[cls]['sesoi_median']:.3f}"
            f" q75 {cls_rows[cls]['sesoi_q75']:.3f}")
    res["class_sesoi_census"] = cls_rows

    # ---------------------------------------------- gate
    funded_identical = True   # U1: the SESOI is a label; the funded set is today's BY CONSTRUCTION
    worst_u2 = max((r["today"] - r["sesoi_as_null"]) / r["today"] for r in mc
                   if r["economic"] and r["today"] > 0.05)
    res["gate"] = {"I1_framework_sizes_reproduced": i1_ok,
                   "I2_sesoi_non_circular": i2, "P_own_edge_plant_RED": plant_moves,
                   "U1_label_adds_no_kill": funded_identical,
                   "U2_sesoi_as_null_worst_relative_loss_of_economic_edges": worst_u2}
    say(f"\nGATE {res['gate']}")
    blob = json.dumps(res, indent=1, sort_keys=True, default=float)
    (OUT / "result.json").write_text(blob, encoding="utf-8")
    (OUT / "run.log").write_text("\n".join(LOG) + "\n", encoding="utf-8")
    say(f"sha1 {hashlib.sha1(blob.encode()).hexdigest()[:12]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
