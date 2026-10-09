"""Is there a statistically optimal L (loss tolerance) per asset class? — research record, read by nothing.

Hussain, 2026-10-09: *"what is statistically the most optimal risk % based on
research that prevents the risk to ruin and provides the maximum upside on
each asset class without leverage"*.

This script sweeps L — the most lost on a venue's GBP 10,000 from its high
point (addendum 665, ratified framework; L stated as 30%) — from 5% to 60%,
per asset class, and measures what each L buys and costs under the RATIFIED
framework: hard stop at L, Tier-2 de-risk at 1/2 L and 3/4 L, Grossman-Zhou
melt on new entries, book vol budget L/2.165, gap budget, ERC on
max(all-days, stress) correlation, registry costs at the deployed size with
the R-ECON-1 drop, gross <= 1 (no leverage). It decides nothing and writes
only under artifacts/optimal_L_2026-10-09/.

PROVENANCE (R1)
* Framework mechanics: imported UNCHANGED from scripts/mc_portfolio_risk_thresholds.py
  (proposed_weights, cost_at, rt_bps, worst_day, aligned_returns, boot_index,
  tier2, bm_mdd_quantile, kelly_fraction_for) — the break-test behind addendum 665.
* Cells: artifacts/cost_wiring_2026-10-08/rejudge.json "recorded" rows (D, reused).
  14 distinct passes; MXNZAR x2 VOID (addendum 665 s.1); ATEYY excluded (fails
  at real cost, per the brief); ABBN.SW, 009150.KO, DPLM.LSE, MCK.US, PSO.US
  registry-ABSENT (no silent zero) -> 6 priced IBKR cells: 4 US equity, 2 FX.
* Crypto and UK ETF: NO passing cell exists (0 of 14). Their cells are PLANTED
  (E): a stated true gross Sharpe, holding days and trips; q=1 (every edge
  null) is the measured truth today.
* Backtest inflation 1.45 (prior break-test, D) and swept to 2.0 and 3.0;
  null share q swept 0.27..1.0 (0.27 prior measurement, D).
* Edge estimation error: SE(SR_ann) = sqrt((1 + SR^2/2) / years_dev) (Lo 2002
  iid form; A, recalled — the estate's PSR uses the same family), years_dev =
  dev_n / 252 from the recorded row.
* Horizon 5 years (E); 3 years reported for comparison with the prior run.
* Knee: smallest L whose median CAGR reaches 90% of the curve's maximum over
  the grid (E, a priori; a 'half the steepest marginal' definition is also
  reported). Grid 5..60% (E).

DETERMINISM: SEED fixed; common random numbers across L (same bootstrap,
same real/null draws, same entry/exit draws) so the curve in L is smooth;
no clock read.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_portfolio_risk_thresholds as base  # noqa: E402

SEED = 20261009
P = int(sys.argv[sys.argv.index("--npaths") + 1]) if "--npaths" in sys.argv else 2000
YEARS = 5
T = 252 * YEARS
LS = (0.05, 0.075, 0.10, 0.125, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50, 0.60, 0.80, 0.90)
OUT = REPO / "artifacts" / "optimal_L_2026-10-09"
OUT_NAME = "mc_optimal_L.json" if "--npaths" not in sys.argv else "determinism_check.json"
DD_X = (0.10, 0.20, 0.30, 0.40, 0.50)
INFL = base.INFLATION                    # 1.45
base.CACHE["ISUS"] = "ISUS_LSE"

REAL = {  # (sym, family) -> class; the priced, non-void, cost-passing passes
    ("AMD.US", "breakout"): "us_eq", ("AMD.US", "ma_cross"): "us_eq",
    ("AIQUY.US", "divergence"): "us_eq", ("CHRW.US", "rsi_reversion"): "us_eq",
    ("CHFSGD.FOREX", "stretch_reversion"): "fx", ("CHFZAR.FOREX", "stretch_reversion"): "fx",
}
EXCLUDED = {
    ("MXNZAR.FOREX", "stretch_reversion"): "VOID, addendum 665 s.1",
    ("MXNZAR.FOREX", "stoch_rsi"): "VOID, addendum 665 s.1",
    ("ATEYY.US", "macd"): "fails at real cost (cost_wiring 2026-10-08)",
}


def log(msg, buf=[]):
    print(msg, flush=True)
    buf.append(msg)
    return buf


def real_cells(reg, vol_d):
    rj = json.loads((REPO / "artifacts/cost_wiring_2026-10-08/rejudge.json").read_text(encoding="utf-8"))
    out, skipped = {"us_eq": [], "fx": []}, []
    seen = set()
    for r in rj["rows"]:
        if r["label"] != "recorded":
            continue
        k = (r["sym"], r["family"])
        if k in seen:
            continue
        seen.add(k)
        if k not in REAL:
            skipped.append({"cell": " ".join(k), "why": EXCLUDED.get(k, "registry ABSENT")})
            continue
        sym = r["sym"]
        px = base.last_close(sym) if sym.endswith(".US") else None
        costs = [base.rt_bps(reg, sym, "ibkr", a, px) for a in base.GRID]
        trips = r["trips_per_year"]
        sr_t = r["gross_sr_dev"] / math.sqrt(trips)
        sig_trade = r["capture_bps"] / sr_t / 1e4
        hold = float(min(max((sig_trade / vol_d[sym]) ** 2, 1.0), 0.8 * 252.0 / trips))
        yrs = r["dev_n"] / 252.0
        sr = r["gross_sr_dev"]
        out[REAL[k]].append({
            "sym": sym, "family": r["family"], "venue": "ibkr", "mu_bt_bps": r["capture_bps"],
            "trips": trips, "hold_days": hold, "costs": costs, "price": px,
            "sr_bt": sr, "dev_years": yrs, "se_sr": math.sqrt((1 + sr * sr / 2) / yrs)})
    return out, skipped


def planted(reg, sym, venue, vol_d, sr_true, hold, trips):
    """A hypothetical cell whose TRUE gross annual Sharpe is sr_true (E)."""
    sig_trade = vol_d[sym] * math.sqrt(hold)
    cap_true = sr_true / math.sqrt(trips) * sig_trade * 1e4
    costs = [base.rt_bps(reg, sym, venue, a, None) for a in base.GRID]
    return {"sym": sym, "family": f"planted_SR{sr_true}", "venue": venue,
            "mu_bt_bps": cap_true * INFL, "trips": trips, "hold_days": hold, "costs": costs,
            "price": None, "sr_bt": sr_true * INFL, "dev_years": None, "se_sr": None}


# ----------------------------------------------------------------- simulation
def simulate(cells, R, cols, idx, mu_true, w, L, *, mode, seed, kcap=None):
    """mode 'proposed' = ratified framework; 'voltarget' = same weights, no melt,
    no tiers, no stop (what L-sized risk does WITHOUT the loss machinery).
    mu_true (P,S): true per-trade edge (fraction), 0 for a null cell.
    kcap (S,): optional per-strategy notional cap as a fraction of equity."""
    rng = np.random.default_rng(seed)
    S = len(cells)
    hold = np.array([c["hold_days"] for c in cells])
    flat = np.maximum(252.0 / np.array([c["trips"] for c in cells]) - hold, 1.0)
    p_exit, p_enter = 1.0 / hold, 1.0 / flat
    edge_d = mu_true / hold[None, :]
    P_ = idx.shape[0]
    E = np.full(P_, base.BANKROLL)
    peak = E.copy()
    maxdd = np.zeros(P_)
    uw = np.zeros(P_)
    maxuw = np.zeros(P_)
    halted = np.zeros(P_, bool)
    inpos = np.zeros((P_, S), bool)
    notional = np.zeros((P_, S))
    lvl = np.ones((P_, S))
    cost_paid = np.zeros(P_)
    gross_sum = np.zeros(P_)
    rs1 = np.zeros(P_)
    rs2 = np.zeros(P_)
    for t in range(idx.shape[1]):
        r = R[idx[:, t]][:, cols]
        E_prev = E
        E = E + np.where(inpos, notional * (r + edge_d), 0.0).sum(axis=1)
        rb = np.where(E_prev > 0, E / np.maximum(E_prev, 1e-9) - 1.0, 0.0)
        rs1 += rb
        rs2 += rb * rb
        peak = np.maximum(peak, E)
        dd = 1.0 - E / peak
        maxdd = np.maximum(maxdd, dd)
        uw = np.where(E >= peak * (1 - 1e-12), 0.0, uw + 1)
        maxuw = np.maximum(maxuw, uw)
        gross_sum += np.where(E > 0, notional.sum(axis=1) / np.maximum(E, 1e-9), 0.0)
        t2 = np.ones(P_)
        if mode == "proposed":
            halted |= dd >= L
            frac = dd / L
            t2 = np.where(halted, 0.0, base.tier2(frac))
            m = np.minimum(np.maximum(0.0, 1.0 - frac), t2)
            # discrete cuts of OPEN positions at Tier-2 steps only (finding 2 of the prior note)
            cut = inpos & (t2[:, None] < lvl - 1e-12)
            if cut.any():
                ratio = np.where(lvl > 0, t2[:, None] / np.maximum(lvl, 1e-12), 0.0)
                amt = np.where(cut, notional * (1 - ratio), 0.0)
                for s in range(S):
                    a = amt[:, s]
                    if (a > 0).any():
                        c = base.cost_at(cells[s], np.maximum(a, 1.0)) / 2e4 * a
                        E -= c
                        cost_paid += c
                notional -= amt
                lvl = np.where(cut, t2[:, None], lvl)
        else:
            m = np.ones(P_)
        ex = inpos & ((rng.random((P_, S)) < p_exit[None, :]) | halted[:, None])
        for s in range(S):
            e = ex[:, s]
            if e.any():
                c = base.cost_at(cells[s], np.maximum(notional[e, s], 1.0)) / 2e4 * notional[e, s]
                E[e] -= c
                cost_paid[e] += c
        inpos &= ~ex
        notional = np.where(inpos, notional, 0.0)
        en = (~inpos) & (~halted[:, None]) & (w[None, :] > 0) & (rng.random((P_, S)) < p_enter[None, :])
        for s in range(S):
            e = en[:, s]
            if e.any():
                frac_w = w[s] * m[e]
                if kcap is not None:
                    frac_w = np.minimum(frac_w, kcap[s])
                amt = frac_w * np.maximum(E[e], 0.0)
                c = base.cost_at(cells[s], np.maximum(amt, 1.0)) / 2e4 * amt
                E[e] -= c
                cost_paid[e] += c
                notional[e, s] = amt
                lvl[e, s] = t2[e]
        inpos |= en & (notional > 0)
    yrs = idx.shape[1] / 252
    Ep = np.maximum(E, 1e-9)
    cagr = (Ep / base.BANKROLL) ** (1 / yrs) - 1
    nT = idx.shape[1]
    mb = rs1 / nT
    vb = np.sqrt(np.maximum(rs2 / nT - mb * mb, 0.0))
    srb = np.where(vb > 0, mb / np.maximum(vb, 1e-12) * math.sqrt(252), 0.0)
    out = {
        "book_vol_ann_median": float(np.median(vb) * math.sqrt(252)),
        "book_sr_ann_median": float(np.median(srb)),
        "cagr_median": float(np.median(cagr)), "cagr_p10": float(np.quantile(cagr, 0.10)),
        "cagr_p90": float(np.quantile(cagr, 0.90)),
        "log_growth_mean": float(np.mean(np.log(Ep / base.BANKROLL)) / yrs),
        "P_stop": float(halted.mean()) if mode == "proposed" else None,
        "P_loss_at_end": float((E < base.BANKROLL).mean()),
        "maxdd_median": float(np.median(maxdd)), "maxdd_p95": float(np.quantile(maxdd, 0.95)),
        "max_underwater_years_median": float(np.median(maxuw) / 252),
        "max_underwater_years_p90": float(np.quantile(maxuw, 0.90) / 252),
        "P_underwater_at_end": float((E < peak * (1 - 1e-9)).mean()),
        "avg_gross": float(gross_sum.mean() / idx.shape[1]),
        "cost_paid_median_gbp": float(np.median(cost_paid)),
    }
    for x in DD_X:
        out[f"P_dd_gt_{int(x*100)}"] = float((maxdd > x + 1e-12).mean())
    return out


def knee(curve):
    """curve: list of (L, cagr_median). 90%-of-max knee and the half-steepest
    marginal knee. None when no L grows (then the growth-optimal L is 0)."""
    Ls = [c[0] for c in curve]
    G = [c[1] for c in curve]
    gmax = max(G)
    if gmax <= 0:
        return {"knee90": None, "knee_marginal": None, "Lmax": None, "gmax": gmax,
                "reading": "no L grows: the growth-optimal exposure is zero"}
    k90 = next(L for L, g in zip(Ls, G) if g >= 0.9 * gmax)
    marg = [(G[i + 1] - G[i]) / ((Ls[i + 1] - Ls[i]) * 100) for i in range(len(G) - 1)]
    mmax = max(marg)
    km = next((Ls[i] for i in range(len(marg)) if i >= marg.index(mmax) and marg[i] < 0.5 * mmax), Ls[-1])
    return {"knee90": k90, "knee_marginal": km, "Lmax": Ls[G.index(gmax)], "gmax": gmax,
            "marginal_pp_per_pp": [round(x * 100, 4) for x in marg]}


# ---------------------------------------------------------------------- main
def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    reg = base.build_default_registry()
    z1 = base.bm_mdd_quantile(1.0)[0]
    lines = log(f"zero-drift BM maxDD q95 at H=1y: {z1:.4f} sigma (prior 2.165)")
    classes = {
        "us_eq": ["AMD.US", "AIQUY.US", "CHRW.US"],
        "fx": ["CHFSGD.FOREX", "CHFZAR.FOREX"],
        "ibkr_all": ["AMD.US", "AIQUY.US", "CHRW.US", "CHFSGD.FOREX", "CHFZAR.FOREX"],
        "crypto": ["BTC-USD", "XRP-USD"],
        "uk_etf": ["ISUS"],
    }
    data = {}
    for cl, syms in classes.items():
        R, days = base.aligned_returns(syms, *base.WIN)
        R = R - R.mean(axis=0)
        vol_d = {s: float(R[:, i].std()) for i, s in enumerate(syms)}
        vol_a = {s: v * math.sqrt(252) for s, v in vol_d.items()}
        gaps = {s: base.worst_day(base.load_series(s))[0] for s in syms}
        if len(syms) > 1:
            c_all, c_st, _ = base.stress_corr(R)
            corr = [[max(float(c_all[i][j]), float(c_st[i][j])) for j in range(len(syms))]
                    for i in range(len(syms))]
        else:
            corr = [[1.0]]
        first = np.array([d < base.SPLIT for d in days])
        data[cl] = {"R": R, "days": days, "syms": syms, "vol_d": vol_d, "vol_a": vol_a,
                    "gaps": gaps, "corr": corr, "first": first}
        lines = log(f"{cl}: {len(days)} aligned weekdays {days[0]}..{days[-1]}; vol "
                    + ", ".join(f"{s} {vol_a[s]:.3f}" for s in syms)
                    + "; worst day " + ", ".join(f"{s} {gaps[s]:.3f}" for s in syms))

    vol_all = {}
    for cl in data.values():
        vol_all.update(cl["vol_d"])
    rc, skipped = real_cells(reg, vol_all)
    cellsets = {
        "us_eq": rc["us_eq"], "fx": rc["fx"], "ibkr_all": rc["us_eq"] + rc["fx"],
    }
    planted_sets = {
        ("crypto", 0.5): [planted(reg, s, "kraken", vol_all, 0.5, 10.0, 5.0) for s in classes["crypto"]],
        ("crypto", 1.0): [planted(reg, s, "kraken", vol_all, 1.0, 10.0, 5.0) for s in classes["crypto"]],
        ("uk_etf", 0.3): [planted(reg, "ISUS", "ibkr", vol_all, 0.3, 20.0, 4.0)],
        ("uk_etf", 0.6): [planted(reg, "ISUS", "ibkr", vol_all, 0.6, 20.0, 4.0)],
    }
    lines = log(f"real cells: {[c['sym']+' '+c['family'] for c in rc['us_eq']+rc['fx']]}; skipped {len(skipped)}")

    # per-cell evidence table (A formula, D inputs)
    evidence = []
    for c in rc["us_eq"] + rc["fx"]:
        row = {"cell": f"{c['sym']} {c['family']}", "sr_bt": c["sr_bt"], "dev_years": c["dev_years"],
               "se_sr": c["se_sr"], "trips": c["trips"], "hold_days": c["hold_days"],
               "capture_bt_bps": c["mu_bt_bps"]}
        for h in (1.45, 2.0, 3.0):
            sr = c["sr_bt"] / h
            tt = sr / c["se_sr"]
            row[f"sr_true_h{h}"] = sr
            row[f"t_h{h}"] = tt
            row[f"shrink_h{h}"] = tt * tt / (1 + tt * tt)
        row["rt_bps_at_gbp"] = {str(a): round(float(base.cost_at(c, a)), 1) for a in (250, 500, 1000, 2000, 4000)}
        evidence.append(row)

    results = []
    curves = {}

    def run(cl, label, cells, q, h, mode="proposed", *, edge_draw=False, kelly=False,
            idx_key="all", years=YEARS, occupancy=False):
        d = data[cl if cl in data else "ibkr_all"]
        syms = d["syms"]
        cols = np.array([syms.index(c["sym"]) for c in cells])
        R = d["R"]
        if idx_key == "all":
            ix = d.setdefault("_idx", {}).get(years)
            if ix is None:
                ix = base.boot_index(np.random.default_rng(SEED), len(R), P, 252 * years)
                d["_idx"][years] = ix
        elif idx_key == "oos":
            sec = np.where(~d["first"])[0]
            ix = d.get("_oos")
            if ix is None:
                ix = sec[base.boot_index(np.random.default_rng(SEED + 1), len(sec), P, T)]
                d["_oos"] = ix
        else:  # crisis
            crisis = np.where([("2020-02-15" <= x <= "2020-05-15") or ("2022-01-01" <= x <= "2022-10-31")
                               for x in d["days"][:len(R)]])[0]
            ix = d.get("_crisis")
            if ix is None:
                ix = crisis[base.boot_index(np.random.default_rng(SEED + 3), len(crisis), P, T)]
                d["_crisis"] = ix
        S = len(cells)
        rr = np.random.default_rng(SEED + 7 + int(round(q * 100)))
        real = rr.random((P, S)) >= q
        mu_hat = np.array([c["mu_bt_bps"] for c in cells]) / 1e4 / h
        if edge_draw:
            z = np.random.default_rng(SEED + 13).standard_normal((P, S))
            sr_hat = np.array([c["sr_bt"] for c in cells]) / h
            se = np.array([c["se_sr"] for c in cells])
            mu = mu_hat[None, :] * (sr_hat[None, :] + z * se[None, :]) / sr_hat[None, :]
        else:
            mu = np.broadcast_to(mu_hat, (P, S))
        mu_true = np.where(real, mu, 0.0)
        out_curve = []
        for L in LS:
            vol_use = d["vol_a"]
            w, info = base.proposed_weights(cells, L, L / z1, vol_use,
                                            [[d["corr"][syms.index(a["sym"])][syms.index(b["sym"])]
                                              for b in cells] for a in cells], d["gaps"],
                                            occupancy=occupancy)
            kcap = None
            if kelly:
                cL = min(0.25, base.kelly_fraction_for(L))
                kc = []
                for c in cells:
                    vd = d["vol_d"][c["sym"]]
                    kel = (c["mu_bt_bps"] / 1e4 / h / c["hold_days"]) / (vd * vd)
                    tt = (c["sr_bt"] / h) / c["se_sr"] if c["se_sr"] else 1e9
                    kc.append(cL * kel * tt * tt / (1 + tt * tt))
                kcap = np.array(kc)
            res = simulate(cells, R, cols, ix, mu_true, w, L, mode=mode, seed=SEED + 11, kcap=kcap)
            res.update({"class": cl, "label": label, "L": L, "q": q, "haircut": h, "mode": mode,
                        "years": ix.shape[1] / 252, "gross_all_open": float(w.sum()),
                        "binding": info["binding"], "funded": int((w > 0).sum()), "of": S,
                        "kelly_cap_c": min(0.25, base.kelly_fraction_for(L))})
            results.append(res)
            out_curve.append((L, res["cagr_median"]))
            log(f"  {cl:<8} {label:<26} q={q:.2f} h={h:.2f} L={L:5.1%}: CAGRmed {res['cagr_median']:+.2%} "
                f"p10 {res['cagr_p10']:+.2%} stop {res['P_stop'] if res['P_stop'] is not None else float('nan'):.3f} "
                f"DD>20 {res['P_dd_gt_20']:.3f} DD>30 {res['P_dd_gt_30']:.3f} p95DD {res['maxdd_p95']:.3f} "
                f"UWp90 {res['max_underwater_years_p90']:.2f}y gross(all-open) {w.sum():.2f} "
                f"SRbook {res['book_sr_ann_median']:.2f} volbook {res['book_vol_ann_median']:.3f} UWmed {res['max_underwater_years_median']:.2f}y "
                f"[{info['binding']}] funded {int((w>0).sum())}/{S} avg {res['avg_gross']:.2f}")
        key = f"{cl}|{label}|q{q}|h{h}|{mode}"
        curves[key] = {"curve": out_curve, "knee": knee(out_curve)}
        log(f"  KNEE {key}: {curves[key]['knee'].get('knee90')} (marginal {curves[key]['knee'].get('knee_marginal')}, "
            f"max at {curves[key]['knee'].get('Lmax')}, gmax {curves[key]['knee']['gmax']:+.2%})")

    for cl in ("us_eq", "fx", "ibkr_all"):
        cs = cellsets[cl]
        log(f"\n=== {cl}")
        for q in (0.27, 0.5, 0.8, 1.0):
            run(cl, "framework", cs, q, 1.45)
        for h in (2.0, 3.0):
            for q in (0.27, 0.5):
                run(cl, "framework", cs, q, h)
        run(cl, "framework+edge_draw", cs, 0.27, 1.45, edge_draw=True)
        run(cl, "framework+edge_draw", cs, 0.5, 2.0, edge_draw=True)
        run(cl, "framework+kelly_cap(c(L))", cs, 0.27, 1.45, kelly=True)
        run(cl, "framework+kelly_cap(c(L))", cs, 0.5, 2.0, kelly=True)
        for q in (0.27, 1.0):
            run(cl, "vol_target_only(no stop)", cs, q, 1.45, mode="voltarget")
    log("\n=== attacks on the IBKR venue book")
    run("ibkr_all", "framework OOS 2021-26", cellsets["ibkr_all"], 0.27, 1.45, idx_key="oos")
    run("ibkr_all", "framework OOS 2021-26", cellsets["ibkr_all"], 0.5, 2.0, idx_key="oos")
    run("ibkr_all", "framework crisis-only", cellsets["ibkr_all"], 0.5, 2.0, idx_key="crisis")
    run("ibkr_all", "framework occupancy-scaled", cellsets["ibkr_all"], 0.27, 1.45, occupancy=True)
    run("ibkr_all", "framework occupancy-scaled", cellsets["ibkr_all"], 0.5, 2.0, occupancy=True)
    run("ibkr_all", "framework occupancy-scaled", cellsets["ibkr_all"], 1.0, 1.45, occupancy=True)
    run("ibkr_all", "framework 3y horizon", cellsets["ibkr_all"], 0.27, 1.45, years=3)
    for (cl, sr), cs in planted_sets.items():
        log(f"\n=== {cl} PLANTED true gross SR {sr}")
        for q in (0.0, 0.5):
            run(cl, f"planted SR{sr}", cs, q, INFL)
        run(cl, f"planted SR{sr}", cs, 0.0, INFL, mode="voltarget")
    for cl, sr in (("crypto", 0.5), ("uk_etf", 0.3)):
        log(f"\n=== {cl} every edge null (today's measured truth: 0 passes)")
        run(cl, "all null", planted_sets[(cl, sr)], 1.0, INFL)
        run(cl, "all null", planted_sets[(cl, sr)], 1.0, INFL, mode="voltarget")
    run("crypto", "planted SR1.0 crisis-only", planted_sets[("crypto", 1.0)], 0.5, INFL, idx_key="crisis")

    out = {"seed": SEED, "paths": P, "years": YEARS, "Ls": LS, "z1": z1,
           "classes": {k: {"syms": v["syms"], "aligned_days": len(v["days"]), "window": [v["days"][0], v["days"][-1]],
                           "vol_ann": v["vol_a"], "worst_day": v["gaps"], "corr_default": v["corr"]}
                       for k, v in data.items()},
           "evidence": evidence, "skipped": skipped,
           "planted": {f"{k[0]}|SR{k[1]}": [{kk: vv for kk, vv in c.items() if kk != "costs"} for c in v]
                       for k, v in planted_sets.items()},
           "results": results, "curves": curves}
    blob = json.dumps(out, indent=1, sort_keys=True, default=float)
    (OUT / OUT_NAME).write_text(blob, encoding="utf-8")
    if OUT_NAME == "mc_optimal_L.json":
        (OUT / "run.log").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("sha1", hashlib.sha1(blob.encode()).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
