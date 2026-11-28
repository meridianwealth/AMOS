r"""Per-strategy loss limits DERIVED FROM L — research and break test (decides nothing).

    python scripts/mc_per_strategy_limits.py [--paths 600] [--no-write]

Hussain, 2026-10-09, "yes" to: should each strategy's limits come from its
share of the 30% (addendum 665's L) rather than from its own history? The
census in `research/R-RISKFIT-per-strategy-throttles.md` found the ruled
ladder keyed to each strategy's own R-CL-16 stop-out (0.19 to 0.94 of its
exposure) never engaged on 57 real cells. This asks which L-derived budget
should replace it.

THE RULES COMPARED — every one uses the RULED ladder shape (addendum 151:
exposure 1/2 at half the budget, 1/4 at three quarters, stop AT it), applied
to the strategy's own P&L contribution in VENUE-CAPITAL terms, on top of the
ratified book ladder (1/2 at 15%, 1/4 at 22.5%, stop at L = 30%):
  NONE  book ladder only (the ratified framework as it stands)
  R0    today: the strategy's own R-CL-16 stop-out, scaled by its weight
  R1    an equal slice, L / N — additive, the worst case of perfect correlation
  R2    L / sqrt(N_eff) — diversification credit, N_eff the participation ratio
  R3    Euler-CED (Goldberg & Mahmoud): the strategy's standalone drawdown that
        corresponds to an EQUAL share L/N of the book's Conditional Expected
        Drawdown, scaled by standalone CED / Euler contribution

DATA (R1): the passed DAILY cells on `data/loop_state/bg_passes.jsonl`, minus
the two MXNZAR cells VOIDED by addendum 665; each family's DEFAULT candidate at
the loop's default cost (rows do not carry the candidate — stated), aligned on
common weekdays and DEMEANED so the only edge is the planted one. Budgets,
weights and correlations are fitted on the FIRST half; worlds are built from
the SECOND half only, so no budget sees the data it is tested on.

WORLDS: 3-year paths, stationary block bootstrap of whole cross-sectional ROWS
(mean block 17 — cross-correlation and stress co-movement kept), each strategy
assigned a planted type a priori: REAL (annual Sharpe +0.5 throughout), NULL
(0), BROKEN (+0.5 for one year, then -0.5 — the dead edge that bleeds, which a
per-strategy limit exists to catch). Mixes: 27% non-real (the prior
break-test's measured null share) and 50%.

SIZING (ratified, addendum 665): equal risk per strategy against a book
volatility budget L / 2.165 = 13.86% a year, stress correlation (the worst 10%
of book days), no leverage (gross <= 1).

METRICS per rule: P(book drawdown > L); median annual book return; p95 book
drawdown; stop rate by type (REAL stopped = FALSE stop; BROKEN stopped = TRUE
stop); median days from BROKEN's turn to its stop; discrimination = true-stop
rate minus false-stop rate.

R24: plants must go RED against their invariant:
  --plant-lookahead   the per-strategy ladder reads the bar it trades: on
                      NULL-only worlds it shows a positive premium no causal
                      rule can (hindsight) — invariant H
  --plant-leak        budgets fitted on the test half: the fitted budgets move
                      — invariant K (the shipped run fits on the first half)
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

R24 = {
    "red": [
        "--plant-lookahead: a per-strategy ladder that reads the bar it trades shows a positive premium on NULL-only worlds (H RED)",
        "--plant-leak: budgets fitted on the test half differ from the shipped first-half fit (K RED)",
    ],
    "green": ["the shipped causal ladders on first-half budgets: H and K hold"],
    "same_path": "each plant is the shipped simulation with one property reversed, same seeds and worlds",
    "seeds": {"fixed": [20261009, 20261010], "fresh": "the run day"},
}
ARTIFACT = REPO / "artifacts" / "mc_per_strategy_limits.json"
L = 0.30
VOL_BUDGET = L / 2.165
YEAR, H = 252, 756
RAW = None
RAW_FIT = None
VOIDED = {("MXNZAR.FOREX", "stretch_reversion"), ("MXNZAR.FOREX", "stoch_rsi")}


def load_matrix():
    import scripts.run_specifications as rs
    import scripts.loop_background as lb
    cells = set()
    for line in (REPO / "data" / "loop_state" / "bg_passes.jsonl").read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("interval") == "1d" and (r["instrument"], r["family"]) not in VOIDED:
            cells.add((r["instrument"], r["family"]))
    series = {}
    for inst, fam in sorted(cells):
        p = REPO / "data" / "cache" / f"{inst.replace('.', '_')}_daily.csv"
        if not p.exists() or fam not in rs.GRIDS:
            continue
        ser = [(a, float(b)) for a, b in (l.split(",")[:2] for l in p.read_text(encoding="utf-8").splitlines()[1:]) if b and float(b) > 0]
        net = rs.single_returns({inst: ser}, fam, rs.GRIDS[fam][1], lb.DEFAULT_COST)
        dates = [d for d, _ in ser[rs.WARMUP:]]
        series[f"{inst}|{fam}"] = dict(zip(dates, net))
    common = sorted(set.intersection(*(set(v) for v in series.values())))
    common = [d for d in common if len(d) == 10]
    names = sorted(series)
    X = np.array([[series[n][d] for n in names] for d in common], dtype=float)
    # FOUND by the first run (2026-10-09): R-CL-16's `calculate` REFUSES a
    # zero-mean series, so fitting R0 on the demeaned matrix left 10 of 11
    # own limits NaN — read by the ladder as "no limit", R0 silently NONE.
    # R0 is the limit the judge computed on the strategy's OWN record, so it
    # is fitted on the RAW returns; the worlds stay demeaned.
    global RAW
    RAW = X.copy()
    X = X - X.mean(axis=0)
    return names, common, X


def stationary_rows(rng, n, h, block=17.0):
    idx, p = np.empty(h, dtype=np.int64), 1.0 / block
    i = rng.integers(n)
    for t in range(h):
        if t and rng.random() < p:
            i = rng.integers(n)
        else:
            i = (i + 1) % n if t else i
        idx[t] = i
    return idx


def fit(Xf, rng):
    """Weights, budgets per rule, from the CALIBRATION rows only."""
    from adaptive_apex.research.drawdown_limit import calculate
    from adaptive_apex.research.monte_carlo import path_risk
    n = Xf.shape[1]
    sig = Xf.std(axis=0, ddof=1) * math.sqrt(YEAR)
    book = Xf.mean(axis=1)
    stress = Xf[book <= np.quantile(book, 0.10)]
    C = np.corrcoef(stress.T) if len(stress) > n else np.corrcoef(Xf.T)
    rho = (C.sum() - n) / (n * (n - 1))
    w = VOL_BUDGET / (sig * math.sqrt(n * (1 + (n - 1) * max(rho, 0.0))))
    if w.sum() > 1.0:
        w = w / w.sum()
    lam = np.clip(np.linalg.eigvalsh(np.corrcoef(Xf.T)), 0, None)
    n_eff = lam.sum() ** 2 / (lam ** 2).sum()
    own = []
    for j in range(n):
        try:
            col = list((RAW_FIT if RAW_FIT is not None else Xf)[:, j])
            own.append(calculate(col, bootstrap_p95=path_risk(col, seed=31 + j, paths=300).maxdd_p95).binding_loss)
        except Exception:                                  # noqa: BLE001
            own.append(float("nan"))
    own = np.array(own)
    # R3: Euler contributions of CED (Goldberg & Mahmoud): on tail book paths,
    # each strategy's loss over the book's own max-drawdown interval
    contrib, stand = np.zeros(n), np.zeros(n)
    dds, parts, sdd = [], [], []
    for _ in range(300):
        idx = stationary_rows(rng, len(Xf), YEAR)
        P = Xf[idx] * w
        eq = np.cumsum(P.sum(axis=1)); pk = np.maximum.accumulate(np.maximum(eq, 0))
        trough = int(np.argmax(pk - eq)); peak_t = int(np.argmax(eq[:trough + 1])) if trough > 0 else 0
        dds.append(pk[trough] - eq[trough])
        parts.append(-(P[peak_t + 1:trough + 1].sum(axis=0)) if trough > peak_t else np.zeros(n))
        ce = np.cumsum(P, axis=0); cp = np.maximum.accumulate(np.maximum(ce, 0), axis=0)
        sdd.append((cp - ce).max(axis=0))
    dds, parts, sdd = np.array(dds), np.array(parts), np.array(sdd)
    tail = dds >= np.quantile(dds, 0.95)
    contrib = parts[tail].mean(axis=0)
    stand = sdd[sdd.sum(axis=1) >= 0].mean(axis=0)
    stand_tail = np.quantile(sdd, 0.95, axis=0)
    ratio = np.where(contrib > 1e-9, stand_tail / np.maximum(contrib, 1e-9), np.nan)
    budgets = {
        "NONE": np.full(n, np.inf),
        "R0": own * w,
        "R1": np.full(n, L / n),
        "R2": np.full(n, L / math.sqrt(n_eff)),
        "R3": np.where(np.isfinite(ratio), (L / n) * ratio, L / n),
    }
    return {"w": w, "sig": sig, "rho_stress": rho, "n_eff": n_eff, "own": own,
            "budgets": budgets, "ced_contrib": contrib, "stand_tail": stand_tail}


def ladder(dd, limit):
    if not np.isfinite(limit):
        return 1.0
    f = dd / limit
    return 0.0 if f >= 1 else 0.25 if f >= 0.75 else 0.5 if f >= 0.5 else 1.0


def simulate(Xt, F, rng, *, paths, nonreal_share, lookahead=False, null_only=False):
    n = Xt.shape[1]
    sig_d = F["sig"] / math.sqrt(YEAR)
    edge_d = 0.5 * sig_d / math.sqrt(YEAR) * math.sqrt(YEAR) / math.sqrt(YEAR) * math.sqrt(YEAR)
    edge_d = 0.5 * sig_d / math.sqrt(YEAR)   # Sharpe 0.5 a year, per day
    out = {}
    for rule, B in F["budgets"].items():
        res = {"breach": 0, "ret": [], "dd": [], "stop": {"REAL": [0, 0], "NULL": [0, 0], "BROKEN": [0, 0]},
               "broken_days": [], "prem_null": []}
        prng = np.random.default_rng(rng.integers(1 << 31))
        for _ in range(paths):
            types = np.where(prng.random(n) < (1.0 if null_only else nonreal_share),
                             np.where(prng.random(n) < (1.0 if null_only else 0.5), "NULL", "BROKEN"), "REAL")
            idx = stationary_rows(prng, len(Xt), H)
            R = Xt[idx].copy()
            for j in range(n):
                if types[j] == "REAL":
                    R[:, j] += edge_d[j]
                elif types[j] == "BROKEN":
                    R[:YEAR, j] += edge_d[j]; R[YEAR:, j] -= edge_d[j]
            book_eq, book_pk = 1.0, 1.0
            s_eq, s_pk = np.zeros(n), np.zeros(n)
            mult = np.ones(n); stopped = np.zeros(n, bool); stop_day = np.full(n, -1)
            bmult, maxdd, total, unmanaged = 1.0, 0.0, 0.0, 0.0
            for t in range(H):
                contrib = R[t] * F["w"]
                if lookahead:
                    nxt = s_eq + contrib; npk = np.maximum(s_pk, nxt)
                    mult = np.array([ladder(npk[j] - nxt[j], B[j]) for j in range(n)])
                    mult[stopped] = 0.0
                g = contrib * mult * bmult
                s_eq = s_eq + contrib * mult
                s_pk = np.maximum(s_pk, s_eq)
                day = g.sum(); total += day; unmanaged += contrib.sum()
                book_eq *= math.exp(day); book_pk = max(book_pk, book_eq)
                bdd = 1 - book_eq / book_pk; maxdd = max(maxdd, bdd)
                if not lookahead:
                    for j in range(n):
                        if not stopped[j]:
                            m = ladder(s_pk[j] - s_eq[j], B[j])
                            mult[j] = m
                            if m == 0.0:
                                stopped[j] = True; stop_day[j] = t
                bmult = 0.0 if bdd >= L else 0.25 if bdd >= 0.75 * L else 0.5 if bdd >= 0.5 * L else 1.0
                if bmult == 0.0:
                    break
            res["breach"] += maxdd > L
            res["ret"].append(total / (H / YEAR)); res["dd"].append(maxdd)
            for j in range(n):
                res["stop"][types[j]][1] += 1
                res["stop"][types[j]][0] += bool(stopped[j])
                if types[j] == "BROKEN" and stopped[j] and stop_day[j] >= YEAR:
                    res["broken_days"].append(int(stop_day[j] - YEAR))
            if null_only:
                res["prem_null"].append((total - unmanaged) / (H / YEAR))
        sr = {k: (v[0] / v[1] if v[1] else None) for k, v in res["stop"].items()}
        out[rule] = {
            "p_breach_L": res["breach"] / paths,
            "median_annual_return": float(np.median(res["ret"])),
            "p95_book_dd": float(np.quantile(res["dd"], 0.95)),
            "stop_rate": sr,
            "discrimination": (sr["BROKEN"] - sr["REAL"]) if sr["BROKEN"] is not None and sr["REAL"] is not None else None,
            "broken_median_days_to_stop": (float(np.median(res["broken_days"])) if res["broken_days"] else None),
            "null_only_premium": (float(np.mean(res["prem_null"])) if res["prem_null"] else None),
        }
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--paths", type=int, default=600)
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    names, dates, X = load_matrix()
    half = len(X) // 2
    Xf, Xt = X[:half], X[half:]
    global RAW_FIT
    RAW_FIT = RAW[:half]
    out = {"cells": names, "rows": len(X), "fit_rows": [dates[0], dates[half - 1]],
           "test_rows": [dates[half], dates[-1]], "seeds": R24["seeds"]["fixed"], "runs": {}}
    print(f"{len(names)} cells, {len(X)} common days; fit {dates[0]}..{dates[half-1]}, test {dates[half]}..{dates[-1]}")
    ok = True
    for s in R24["seeds"]["fixed"]:
        rng = np.random.default_rng(s)
        F = fit(Xf, rng)
        print(f"seed {s}: N {len(names)}, N_eff {F['n_eff']:.2f}, stress rho {F['rho_stress']:.3f}, gross {F['w'].sum():.3f}")
        for k, b in F["budgets"].items():
            if k != "NONE":
                print(f"   budget {k}: median {np.nanmedian(b):.4f} of venue capital (min {np.nanmin(b):.4f}, max {np.nanmax(b):.4f})")
        run = {"fit": {"n_eff": F["n_eff"], "rho_stress": F["rho_stress"], "gross": float(F["w"].sum()),
                       "budgets": {k: [None if not np.isfinite(x) else float(x) for x in v] for k, v in F["budgets"].items()}}}
        for share in (0.27, 0.50):
            r = simulate(Xt, F, rng, paths=a.paths, nonreal_share=share)
            run[f"mix_{share}"] = r
            for k, v in r.items():
                print(f"  mix {share:.2f} {k:4s}: P(>L) {v['p_breach_L']:.3f}  ret {v['median_annual_return']:+.4f}  "
                      f"p95dd {v['p95_book_dd']:.3f}  stop REAL {v['stop_rate']['REAL']:.3f} BROKEN {v['stop_rate']['BROKEN']:.3f} "
                      f"NULL {v['stop_rate']['NULL']:.3f}  disc {v['discrimination']:+.3f}  days {v['broken_median_days_to_stop']}")
        # H: no causal rule earns a premium on NULL-only worlds; the look-ahead plant does
        h_twin = simulate(Xt, F, rng, paths=max(100, a.paths // 3), nonreal_share=1.0, null_only=True)
        h_plant = simulate(Xt, F, rng, paths=max(100, a.paths // 3), nonreal_share=1.0, null_only=True, lookahead=True)
        Htw = all((v["null_only_premium"] or 0) <= 0.002 for k, v in h_twin.items() if k != "NONE")
        Hpl = all((v["null_only_premium"] or 0) <= 0.002 for k, v in h_plant.items() if k not in ("NONE",))
        # K: the leak plant fits on the TEST half; the budgets must move
        _keep = RAW_FIT
        globals()["RAW_FIT"] = RAW[half:]
        Fleak = fit(Xt, np.random.default_rng(s))
        globals()["RAW_FIT"] = _keep
        Kpl = all(np.allclose(np.nan_to_num(F["budgets"][k]), np.nan_to_num(Fleak["budgets"][k])) for k in ("R0", "R3"))
        run["H_twin"] = {k: v["null_only_premium"] for k, v in h_twin.items()}
        run["H_plant"] = {k: v["null_only_premium"] for k, v in h_plant.items()}
        run["invariants"] = {"H_twin_holds": Htw, "H_plant_red": not Hpl, "K_plant_red": not Kpl}
        print(f"  invariants: {run['invariants']}")
        ok &= Htw and (not Hpl) and (not Kpl)
        out["runs"][str(s)] = run
    out["verdict"] = f"{'GREEN' if ok else 'RED'}: 2 plants x {len(R24['seeds']['fixed'])} seeds"
    print(out["verdict"])
    if not a.no_write:
        ARTIFACT.write_text(json.dumps(out, indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o)), encoding="utf-8")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
