r"""Break-test of the PROPOSED capital formulation (2026-10-09), adversarial.

    py -3.14 scripts/mc_capital_formulation_breaktest.py

RESEARCH RECORD ONLY. Nothing in the estate reads its output; it decides no
gate and moves no figure. Seeded and deterministic.

THE FORMULATION UNDER TEST (proposed, NOT adopted): a strategy's money is the
SMALLEST of five limits — (a) quarter-Kelly x t^2/(1+t^2) on the measured edge
(`testing/evidence_sizing.py`, CALLED), (b) its share of the book's risk
budget (`testing/dynamic_envelope.py`, CALLED), (c) 1% of daily dollar volume
(`testing/budget_estimator.CAPACITY_PARTICIPATION`, read), (d) the stage
ceiling (Micro 0.02 of account equity, `config/slot_envelope.yaml`, addendum
160; T-R6 ramp 25/50/100%, `testing/t2_live_gate.RAMP_STEPS`), (e) a
per-strategy cap (UNSET — Hussain's). It trades only if, at THAT size and
that venue's registry cost (`build_default_registry().resolve`), net edge > 0
and R-ECON-1 passes (`runtime/economics.TradeEconomicsGate` arithmetic:
gross/cost x 0.5 >= 2.0 AND (gross - cost) x 0.5 >= 25 bps). Viability = the
largest self-consistent size on a grid. Bankroll: GBP 10,000 PER VENUE
(Hussain, 2026-10-09, "per venue £10,000").

INPUTS, each named (R1):
  * the 14 distinct passing cells: `data/loop_state/bg_passes.jsonl` (23 rows,
    deduplicated on instrument x family);
  * their per-trade gross capture, trips/yr, gross annual Sharpe, dev-window
    bars and strategy vol: `artifacts/cost_wiring_2026-10-08/rejudge.json`
    (the 2026-10-08 re-judge's 'recorded' rows, grade D — another session's
    measurement on the cell's own data date, reused not re-run);
  * forward evidence: `data/tester/t2_status.json` (as_of 2026-10-09);
  * GBP/USD: 1.32123, EODHD daily close of 2026-10-08,
    `data/cache/GBPUSD_FOREX_daily.csv` (DATED; not 1.0, not 1.30);
  * share price: last close on or before 2026-10-09 in
    `data/cache/<sym>_daily.csv`;
  * ADV: median close x volume over the LAST 60 sessions of
    `data/cache/<sym>_ohlcv.csv` (and the whole-history median the T2 run uses,
    for comparison).

PER-TRADE MOMENTS (derived, stated): SR_trade = SR_ann / sqrt(trips/yr);
sigma_trade = capture / SR_trade; full Kelly = mu/sigma^2 = SR_ann/vol_ann;
backtest n = trips/yr x dev_years; t^2 = n x mu_net^2 / sigma^2. iid
approximation (grade D/E).
"""
from __future__ import annotations

import csv
import json
import math
import sys
from datetime import date
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution.cost_registry import (  # noqa: E402
    CostRegistryMisuse, CostScheduleAbsent, build_default_registry)
from adaptive_apex.testing.budget_estimator import (  # noqa: E402
    CAPACITY_PARTICIPATION, FLAT_FEE_PER_SIDE_GBP, cost_floor_gbp)
from adaptive_apex.testing.dynamic_envelope import (  # noqa: E402
    KELLY_FRACTION, MIN_FORWARD_OBS, es_budget_fraction)
from adaptive_apex.testing.evidence_sizing import (  # noqa: E402
    FULL_KELLY_CAP, _evidence_sizing, shrink_factor)
from adaptive_apex.testing.t2_live_gate import RAMP_STEPS  # noqa: E402

SEED = 20261009
AS_OF = date(2026, 10, 9)
BANKROLL_GBP = 10_000.0
GBPUSD = 1.32123
GBPUSD_SRC = "EODHD close 2026-10-08, data/cache/GBPUSD_FOREX_daily.csv"
MICRO = 0.02            # config/slot_envelope.yaml, addendum 160
HAIRCUT, MIN_E2C, MIN_NET = 0.5, 2.0, 25.0   # R-ECON-1, config/system.yaml
OUT = REPO / "artifacts" / "capital_basis_2026-10-09" / "breaktest"
GRID = np.unique(np.round(np.geomspace(5.0, BANKROLL_GBP, 400), 2))


# ----------------------------------------------------------------- helpers
def rt_bps(reg, sym, venue, size_usd, price=None, as_of=AS_OF):
    try:
        tot = 0.0
        for side in ("BUY", "SELL_TO_CLOSE"):
            tot += reg.resolve(instrument_id=sym, venue_id=venue,
                               account_class="retail_spot", side=side,
                               size_usd=size_usd, as_of_timestamp=as_of,
                               share_price_usd=price).total_bps
        return tot, None
    except (CostScheduleAbsent, CostRegistryMisuse) as exc:
        return None, f"{type(exc).__name__}: {str(exc)[:110]}"


def last_close(sym, on=AS_OF):
    p = REPO / "data" / "cache" / f"{sym.replace('.', '_')}_daily.csv"
    if not p.exists():
        return None, None
    last = None
    for line in p.read_text(encoding="utf-8").splitlines()[1:]:
        d, _, v = line.partition(",")
        if d[:10] <= str(on):
            try:
                last = (d[:10], float(v))
            except ValueError:
                pass
    return last if last else (None, None)


def close_on(sym, day):
    p = REPO / "data" / "cache" / f"{sym.replace('.', '_')}_daily.csv"
    for line in p.read_text(encoding="utf-8").splitlines()[1:]:
        d, _, v = line.partition(",")
        if d[:10] >= day:
            return d[:10], float(v)
    return None, None


def adv_usd(sym):
    p = REPO / "data" / "cache" / f"{sym.replace('.', '_')}_ohlcv.csv"
    if not p.exists():
        return None, None
    rows = list(csv.DictReader(p.open(encoding="utf-8")))
    dv = [float(r["close"]) * float(r["volume"]) for r in rows
          if r.get("volume") not in (None, "")]
    if not dv or max(dv) <= 0:
        return None, None
    recent = sorted(dv[-60:])
    whole = sorted(dv)
    return recent[len(recent) // 2], whole[len(whole) // 2]


def econ(gross, cost):
    """R-ECON-1 exactly as economics.py evaluates it (realistic gate)."""
    if cost is None or cost <= 0:
        return False
    return (gross / cost) * HAIRCUT >= MIN_E2C and (gross - cost) * HAIRCUT >= MIN_NET


def kelly_frac(mu_net_bps, sigma_bps, n):
    """(a) as evidence_sizing computes it from moments: 0.25 x shrink x
    min(mu/var, cap), capped at 1. Units: per-trade fractional returns."""
    if mu_net_bps <= 0:
        return 0.0
    mu, sd = mu_net_bps / 1e4, sigma_bps / 1e4
    t2 = n * mu * mu / (sd * sd)
    return min(1.0, KELLY_FRACTION * shrink_factor(t2) * min(mu / (sd * sd), FULL_KELLY_CAP))


# --------------------------------------------------------------- the cells
def load_cells():
    passes = [json.loads(l) for l in (REPO / "data/loop_state/bg_passes.jsonl")
              .read_text(encoding="utf-8").splitlines() if l.strip()]
    rj = json.loads((REPO / "artifacts/cost_wiring_2026-10-08/rejudge.json")
                    .read_text(encoding="utf-8"))
    rec = {(r["sym"], r["family"]): r for r in rj["rows"] if r["label"] == "recorded"}
    st = json.loads((REPO / "data/tester/t2_status.json").read_text(encoding="utf-8"))
    seen, cells = {}, []
    for p in passes:
        k = (p["instrument"], p["family"])
        seen.setdefault(k, []).append(p["strategy_id"])
    for (sym, fam), sids in seen.items():
        r = rec.get((sym, fam))
        if r is None:
            continue
        fwd = None
        for s in sids:
            ev = ((st["status"].get(s) or {}).get("budget") or {}).get("evidence")
            if ev:
                fwd = {"sid": s, **{k: ev.get(k) for k in (
                    "status", "n", "n_informative", "t_squared", "shrink",
                    "full_kelly", "mean")}}
        cells.append({"sym": sym, "family": fam, "sids": sids, "rec": r, "fwd": fwd,
                      "rows_in_passes": len(sids)})
    return cells, len(passes)


def per_cell(reg, cell, *, d_mode):
    """d_mode: 'book' (Micro 2% is the WHOLE venue book: GBP 200 shared),
    'per_strategy' (GBP 200 each), 'ramp25' (first T-R6 step of the Micro
    GBP 200 target = GBP 50), 'none' (stage ceiling lifted)."""
    r = cell["rec"]
    sym = cell["sym"]
    mu = r["capture_bps"]
    trips = r["trips_per_year"]
    sr_ann = r["gross_sr_dev"]
    vol = r["vol_ann_strategy"]
    years = r["dev_n"] / 252.0
    n_bt = trips * years
    sr_t = sr_ann / math.sqrt(trips)
    sigma = mu / sr_t
    _, px = last_close(sym)
    adv_recent, adv_whole = adv_usd(sym)
    is_fx = sym.endswith(".FOREX")
    c_cap = (CAPACITY_PARTICIPATION * adv_recent / GBPUSD) if (adv_recent and not is_fx) else None
    d_cap = {"book": MICRO * BANKROLL_GBP, "per_strategy": MICRO * BANKROLL_GBP,
             "ramp25": RAMP_STEPS[0] * MICRO * BANKROLL_GBP, "none": None}[d_mode]
    probe, why = rt_bps(reg, sym, "ibkr", 1000 * GBPUSD, px)
    out = {"sym": sym, "family": cell["family"], "venue": "ibkr",
           "mu_gross_bps": round(mu, 1), "trips_per_year": round(trips, 2),
           "sr_ann_gross": round(sr_ann, 3), "sr_trade": round(sr_t, 3),
           "sigma_trade_bps": round(sigma, 0), "backtest_trades": round(n_bt, 0),
           "price": px, "adv_recent_usd": adv_recent, "adv_wholehistory_usd": adv_whole,
           "d_mode": d_mode}
    if probe is None:
        out.update(viable=False, binding="registry ABSENT", reason=why)
        return out
    best = None
    first_econ = None
    for A in GRID:
        c, _ = rt_bps(reg, sym, "ibkr", A * GBPUSD, px)
        net = mu - c
        ok = net > 0 and econ(mu, c)
        if ok and first_econ is None:
            first_econ = (float(A), c)
        a = kelly_frac(net, sigma, n_bt) * BANKROLL_GBP
        limits = {"a_kelly_backtest": a, "c_capacity": c_cap, "d_stage": d_cap,
                  "e_cap": None, "bankroll": BANKROLL_GBP}
        L = min(v for v in limits.values() if v is not None)
        if ok and A <= L + 1e-9:
            binding = min((k for k, v in limits.items() if v is not None),
                          key=lambda k: limits[k])
            best = {"A": float(A), "cost_bps": c, "net_bps": net,
                    "limits_gbp": {k: (round(v, 0) if v is not None else None)
                                   for k, v in limits.items()}, "binding": binding}
    out["min_econ_size_gbp"] = first_econ[0] if first_econ else None
    out["cost_at_min_econ_bps"] = round(first_econ[1], 1) if first_econ else None
    for lab, A in (("at_50", 50.0), ("at_200", 200.0), ("at_2000", 2000.0), ("at_10000", 10000.0)):
        c, _ = rt_bps(reg, sym, "ibkr", A * GBPUSD, px)
        out[lab] = {"cost_bps": round(c, 1), "net_bps": round(mu - c, 1), "r_econ_1": econ(mu, c)}
    if best is None:
        # say WHY: economics never pass, or every passing size exceeds a limit
        out.update(viable=False, final_gbp=0.0,
                   binding=("R-ECON-1 never passes at any size <= bankroll"
                            if first_econ is None else
                            f"stage/limit below the smallest economic size "
                            f"GBP{first_econ[0]:,.0f}"))
    else:
        out.update(viable=True, final_gbp=round(best["A"], 0),
                   cost_bps=round(best["cost_bps"], 1), net_bps=round(best["net_bps"], 1),
                   limits_gbp=best["limits_gbp"], binding=best["binding"])
    return out


# ---------------------------------------------------------- part B: the MC
def part_b(rng):
    """Selection bias in (a) when fed from the SELECTING backtest, and what the
    forward-only arms do at the estate's real trade counts. Population a
    priori (grade E): pi0 swept; edge SR_ann ~ U(0.1, 0.6); vol_ann ~
    U(0.05, 0.45); trips/yr ~ U(0.6, 9.8) (the estate's measured range);
    dev years ~ U(12, 28) (the 14 cells: 18-28). SR_hat ~ N(SR, 1/sqrt(yrs)).
    Gate: pass rate pinned to the estate's 14 of 5,885 judged cells."""
    N = 400_000
    res = []
    for pi0 in (0.5, 0.9, 0.98):
        null = rng.random(N) < pi0
        sr = np.where(null, 0.0, rng.uniform(0.1, 0.6, N))
        vol = rng.uniform(0.05, 0.45, N)
        trips = rng.uniform(0.6, 9.8, N)
        yrs = rng.uniform(12, 28, N)
        sr_hat = sr + rng.standard_normal(N) / np.sqrt(yrs)
        t_hat = sr_hat * np.sqrt(yrs)
        z = np.quantile(t_hat, 1 - 14 / 5885)
        sel = t_hat > z
        k = sel.sum()
        s, v, tr, y, nl, sh = sr[sel], vol[sel], trips[sel], yrs[sel], null[sel], sr_hat[sel]
        true_kelly = s / v

        def size(srh, t2):
            f = KELLY_FRACTION * (t2 / (1 + t2)) * np.minimum(np.maximum(srh, 0) / v, FULL_KELLY_CAP)
            return np.minimum(f, 1.0)

        def score(f, label, sized_mask=None):
            if sized_mask is None:
                sized_mask = f > 0
            tot = f.sum()
            g = f * s * v - 0.5 * (f * v) ** 2          # true annual log-growth
            over = (f > 2 * true_kelly) & sized_mask
            return {"arm": label, "share_sized": float(sized_mask.mean()),
                    "capital_on_null": float(f[nl].sum() / tot) if tot > 0 else None,
                    "mean_f_null": float(f[nl].mean()) if nl.any() else None,
                    "mean_f_edge_over_true_quarter": float(
                        (f[~nl] / np.maximum(0.25 * true_kelly[~nl], 1e-9)).mean()) if (~nl).any() else None,
                    "neg_true_growth": float(((g < 0) & sized_mask).mean()),
                    "past_2x_kelly": float(over.mean()),
                    "mean_true_growth": float(g.mean())}

        arms = []
        arms.append(score(size(sh, y * sh ** 2), "backtest, selection sample (reused)"))
        h = 0.5 * sh
        arms.append(score(size(h, y * h ** 2), "backtest, R-ECON-1 haircut 0.5 on edge"))
        lb = np.maximum(sh - 1.645 / np.sqrt(y), 0)
        arms.append(score(size(lb, y * lb ** 2), "backtest, lower 95% bound edge"))
        for T in (1.0, 3.0):
            n_tr = rng.poisson(tr * T)
            srf = s + rng.standard_normal(k) / np.sqrt(T)
            f = size(srf, T * srf ** 2)
            m30 = n_tr >= 30
            arms.append(score(np.where(m30, f, 0.0), f"forward {T:g}y, 30-TRADE floor", m30))
            mb = n_tr >= 1      # 30 in-position BARS is reached within weeks of one trade
            arms.append(score(np.where(mb, f, 0.0), f"forward {T:g}y, 30-BAR floor (as wired)", mb))
        res.append({"pi0": pi0, "passes": int(k), "null_share_of_passes": float(nl.mean()),
                    "z_gate": float(z), "arms": arms})
    # years to the 30-TRADE floor at the estate's trade rates
    yrs_to_30 = {f"{t:g}/yr": round(30 / t, 1) for t in (0.6, 2.0, 5.2, 9.8)}
    return {"population": res, "years_to_30_trades": yrs_to_30}


# ------------------------------------------------------- part D: Kraken
def part_d(reg):
    out = {}
    for sym in ("BTC-USD", "XRP-USD"):
        c, why = rt_bps(reg, sym, "kraken", 200 * GBPUSD)
        c10, _ = rt_bps(reg, sym, "kraken", 10_000 * GBPUSD)
        need = None
        if c:
            # smallest gross per trade passing R-ECON-1 at this cost
            need = max(MIN_E2C / HAIRCUT * c, c + MIN_NET / HAIRCUT)
        out[sym] = {"rt_bps_at_200gbp": c, "rt_bps_at_10000gbp": c10,
                    "min_gross_capture_for_r_econ_1": need, "why": why,
                    "absent_before_2026_05_31": rt_bps(reg, sym, "kraken", 1000, None, date(2026, 5, 30))[1]}
    # the 60 bps rung (from_volume USD 2,500 trailing 30d) if it were reached
    out["rung_60"] = {"rt_bps": 120.0, "min_gross_capture": max(4 * 120.0, 120 + 50)}
    # how much book is needed to hold the USD 2,500 rung with one round trip
    out["gbp_per_round_trip_to_hit_2500_usd"] = round(2500 / GBPUSD / 2, 0)
    out["micro_book_gbp"] = MICRO * BANKROLL_GBP
    out["round_trips_in_30d_needed_at_micro_200gbp"] = math.ceil(2500 / (2 * 200 * GBPUSD))
    return out


# ------------------------------------------------------- part E: gaps
def part_e(reg, cells):
    out = {}
    # dates: no schedule before the effective dates
    out["dates"] = {
        "AMD.US@2026-09-21": rt_bps(reg, "AMD.US", "ibkr", 1000, 400.0, date(2026, 9, 21))[1],
        "CHFSGD.FOREX@2026-09-10": rt_bps(reg, "CHFSGD.FOREX", "ibkr", 1000, 1.5, date(2026, 9, 10))[1],
        "BTC-USD@2026-05-30": rt_bps(reg, "BTC-USD", "kraken", 1000, None, date(2026, 5, 30))[1]}
    # per-share at a historical price (today's schedule, the price the backtest traded at)
    d15, p15 = close_on("AMD.US", "2015-06-01")
    _, pnow = last_close("AMD.US")
    out["per_share_history"] = {
        "AMD_price_2015": p15, "AMD_price_now": pnow,
        "rt_bps_usd1321_at_2015_price": rt_bps(reg, "AMD.US", "ibkr", 1000 * GBPUSD, p15)[0],
        "rt_bps_usd1321_at_today_price": rt_bps(reg, "AMD.US", "ibkr", 1000 * GBPUSD, pnow)[0]}
    # impact: zero at any size?
    out["impact_at_usd_10m"] = {}
    for sym, px in (("AMD.US", pnow), ("CHFSGD.FOREX", 1.5)):
        e = reg.resolve(instrument_id=sym, venue_id="ibkr", account_class="retail_spot",
                        side="BUY", size_usd=1e7, as_of_timestamp=AS_OF, share_price_usd=px)
        out["impact_at_usd_10m"][sym] = e.market_impact.bps
    # budget_estimator's flat-fee floor vs the registry's own flat leg
    flo = {}
    for cell in cells:
        sym = cell["sym"]
        if sym in flo:
            continue
        _, px = last_close(sym)
        small, why = rt_bps(reg, sym, "ibkr", 25.0, px)
        big, _ = rt_bps(reg, sym, "ibkr", 1e7, px)
        if small is None:
            flo[sym] = {"registry": why}
            continue
        flat_rt_usd = (small - big) / 1e4 * 25.0      # what the minimum adds at USD 25
        rate_side = big / 2
        est = cost_floor_gbp(venue="ibkr", declared_side_cost_bps=max(rate_side, 1e-6))
        # registry floor on the estimator's own definition: flat per side == rate per side
        reg_floor_gbp = (flat_rt_usd / 2) / (rate_side / 1e4) / GBPUSD if rate_side > 0 else None
        flo[sym] = {"registry_flat_per_side_usd_at_usd25": round(flat_rt_usd / 2, 3),
                    "estimator_flat_per_side_usd": FLAT_FEE_PER_SIDE_GBP["ibkr"] * GBPUSD,
                    "rate_per_side_bps": round(rate_side, 3),
                    "estimator_floor_gbp": round(est, 0),
                    "registry_equivalent_floor_gbp": round(reg_floor_gbp, 0) if reg_floor_gbp else None}
    out["flat_fee_floor"] = flo
    # ADV basis divergence (whole-history median vs recent 60)
    out["adv"] = {c["sym"]: adv_usd(c["sym"]) for c in cells}
    # duplicate rows in the pass list
    out["pass_rows_per_cell"] = {f"{c['sym']}|{c['family']}": c["rows_in_passes"] for c in cells}
    # book-level ES budget with the forward history that exists (<30 obs -> 0)
    out["es_budget_fraction_at_22_obs"] = es_budget_fraction([0.001] * 22)
    out["es_budget_fraction_at_30_obs"] = es_budget_fraction([0.002, -0.001, 0.003] * 10)
    # evidence_sizing on ONE trade's worth of per-bar returns (AMD-like: 30 bars in position)
    rng = np.random.default_rng(SEED)
    one_trade = list(0.0105 + 0.022 * rng.standard_normal(30))
    es = _evidence_sizing(one_trade)
    out["one_trade_30_bars_sizing"] = {"status": es.status, "n_informative": es.n_informative,
                                       "t_squared": round(es.t_squared, 2),
                                       "sized_fraction": round(es.sized_fraction, 3),
                                       "full_kelly": round(es.full_kelly, 2),
                                       "gbp_at_10k": round(es.sized_fraction * BANKROLL_GBP, 0)}
    return out


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    reg = build_default_registry()
    cells, n_rows = load_cells()
    rng = np.random.default_rng(SEED)
    part_a = {m: [per_cell(reg, c, d_mode=m) for c in cells]
              for m in ("none", "per_strategy", "ramp25")}
    # forward-fed reading: what the estate's own (a) gives today
    fwd = [{"sym": c["sym"], "family": c["family"], "fwd": c["fwd"]} for c in cells]
    # part C: the book on IBKR
    sizes_none = [r.get("final_gbp", 0.0) or 0.0 for r in part_a["none"]]
    part_c = {"sum_gbp_stage_lifted": sum(sizes_none),
              "sum_gbp_per_strategy_micro": sum(r.get("final_gbp", 0.0) or 0.0 for r in part_a["per_strategy"]),
              "bankroll_gbp": BANKROLL_GBP, "micro_book_gbp": MICRO * BANKROLL_GBP,
              "n_viable_stage_lifted": sum(1 for r in part_a["none"] if r.get("viable")),
              "amd_two_cells_sum_gbp": sum((r.get("final_gbp") or 0) for r in part_a["none"] if r["sym"] == "AMD.US"),
              "mxnzar_two_cells_sum_gbp": sum((r.get("final_gbp") or 0) for r in part_a["none"] if r["sym"] == "MXNZAR.FOREX")}
    out = {"as_of": str(AS_OF), "seed": SEED, "bankroll_gbp_per_venue": BANKROLL_GBP,
           "gbpusd": GBPUSD, "gbpusd_source": GBPUSD_SRC, "pass_rows": n_rows,
           "distinct_cells": len(cells), "part_a": part_a, "forward_today": fwd,
           "part_b": part_b(rng), "part_c": part_c, "part_d": part_d(reg),
           "part_e": part_e(reg, cells)}
    (OUT / "breaktest.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    for m, rows in part_a.items():
        print(f"\n== d_mode={m}")
        for r in rows:
            print(f"{r['sym']:13s} {r['family']:18s} mu={r['mu_gross_bps']:7.1f} n_bt={r['backtest_trades']:5.0f} "
                  f"viable={r.get('viable')} final={r.get('final_gbp')} bind={r.get('binding')} "
                  f"cost={r.get('cost_bps')} net={r.get('net_bps')} minEcon={r.get('min_econ_size_gbp')} "
                  f"lim={r.get('limits_gbp')}")
    print(json.dumps(out["part_c"], indent=1))
    print(json.dumps(out["part_d"], indent=1, default=str))
    print(json.dumps(out["part_e"], indent=1, default=str)[:6000])
    for p in out["part_b"]["population"]:
        print(f"\npi0={p['pi0']} passes={p['passes']} null share of passes={p['null_share_of_passes']:.3f}")
        for a in p["arms"]:
            print("  ", json.dumps(a))
    print(out["part_b"]["years_to_30_trades"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
