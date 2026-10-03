r"""Break test of the estate's own Sharpe inference under SERIAL DEPENDENCE — the PSR / MinTRL the judge
uses (Bailey & Lopez de Prado 2014, `adaptive_apex/research/deflated_sharpe.py`) carry sqrt(T - 1): an
iid sample. A long-only rule holds a position for days, so its daily P&L is autocorrelated whenever
the instrument's drift persists; the effective sample is smaller than T and the PSR overstates confidence.

    python scripts/mc_sharpe_serial.py [--reps 400] [--artifact artifacts/mc_sharpe_serial.json]

WHY (Hussain, 2026-10-03): "what else do we need to cover for ... doing statistical analysis of edge?
review the fault log thoroughly and do a triangulating or two way ratchet research and break test it."
The fault log (88 rows) carries no row on serial dependence in the Sharpe inference; this measures
whether it needs one.

THE RESEARCH (A). Lo 2002, Financial Analysts Journal 58(4) "The Statistics of Sharpe Ratios": under
iid returns SE(SR_hat) = sqrt((1 + SR^2/2)/T); under serial correlation the iid SE is wrong, and for
positively autocorrelated returns it is too SMALL — Lo's Table shows the iid-based annualised Sharpe
overstated by up to 65% at rho 0.5. Bailey & Lopez de Prado 2012/2014: the PSR's sqrt(T - 1) with the
skew/kurtosis term assumes iid; MinTRL inherits it. Newey & West 1987 (A): the HAC long-run variance
is the correction. Christie 2005 / Opdyke 2007 (A): the Sharpe's SE under general dependence.
THE ESTATE'S FACT (measured below on its own rules and cached series): the lag-1 autocorrelation of a
rule's daily P&L on the estate's instruments.

THE CORRECTION tested: the EFFECTIVE sample T_eff = T / (1 + 2 sum_{k=1..L} w_k rho_k) with Bartlett
weights w_k = 1 - k/(L+1), L = 4 (T/100)^(2/9) (Newey-West automatic), the autocorrelations of the
strategy's own daily P&L; the PSR evaluated at T_eff instead of T. Plant: on iid returns T_eff must read
T within noise and the corrected PSR must keep the nominal 5%.

WORLDS. Strategy daily P&L as AR(1) with rho in {0, 0.1, 0.2, 0.3}, true Sharpe 0 (the null) and 0.5,
T 1,100 (the judge's holdout) and 3,300; the rate at which PSR(threshold 0) >= 0.95 — nominal 5% on the
null — with and without the correction; MinTRL at 95% with and without.
REAL. The lag-1 autocorrelation of daily P&L of the default candidate of each of the estate's single
rules on its six base series (the plants' bases), and of the real 14 pass cells: is the dependence
material in the estate's own book?
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from adaptive_apex.research.deflated_sharpe import probabilistic_sharpe, DeflatedSharpeMisuse  # noqa: E402
import scripts.plant_strategies as ps  # noqa: E402
import scripts.run_specifications as rs  # noqa: E402
import scripts.loop_background as lb  # noqa: E402
from scripts.mc_decay_predictors import cache_series, REAL_CELLS  # noqa: E402

ANN = 252.0


def psr0(x, n_eff=None):
    x = np.asarray(x, float); sd = x.std(ddof=1)
    if sd <= 0:
        return 0.0
    sr = x.mean() / sd; z = (x - x.mean()) / x.std()
    n = len(x) if n_eff is None else max(int(n_eff), 3)
    try:
        return probabilistic_sharpe(sharpe=sr, threshold=0.0, observations=n, skewness=float((z ** 3).mean()), kurtosis=float((z ** 4).mean()))
    except DeflatedSharpeMisuse:
        return 0.0


def t_eff(x):
    """Newey-West effective sample size: T / (1 + 2 sum w_k rho_k), Bartlett weights, automatic lag."""
    x = np.asarray(x, float); n = len(x); e = x - x.mean(); v = float(e @ e) / n
    if v <= 0:
        return n
    L = int(math.floor(4 * (n / 100) ** (2 / 9))); s = 0.0
    for k in range(1, L + 1):
        s += (1 - k / (L + 1)) * float(e[k:] @ e[:-k]) / n / v
    return n / max(1 + 2 * s, 0.2)


def ar1(rng, n, rho, sr_annual):
    e = rng.standard_t(5, n) / math.sqrt(5 / 3); x = np.empty(n); x[0] = e[0]
    for t in range(1, n):
        x[t] = rho * x[t - 1] + e[t] * math.sqrt(1 - rho ** 2)
    x = x / x.std(); return x * 0.01 + sr_annual * 0.01 / math.sqrt(ANN)


def sim(rng, reps):
    out = {}
    for n in (1100, 3300):
        for rho in (0.0, 0.1, 0.2, 0.3):
            for sr in (0.0, 0.5):
                raw = []; corr = []; teff = []
                for _ in range(reps):
                    x = ar1(rng, n, rho, sr)
                    raw.append(psr0(x) >= 0.95); te = t_eff(x); teff.append(te / n); corr.append(psr0(x, te) >= 0.95)
                out[f"T{n} rho{rho} SR{sr}"] = {"psr_pass_raw": float(np.mean(raw)), "psr_pass_corrected": float(np.mean(corr)), "t_eff_over_t": float(np.mean(teff))}
    return out


def real_autocorr():
    rows = []
    bases = ps._bases()
    for fam in ("ts_momentum", "ma_cross", "breakout", "stretch_reversion", "rsi_reversion"):
        default = rs.GRIDS[fam][1]
        for i, base in enumerate(bases):
            px = 100.0 * np.exp(np.cumsum(base)); series = [(str(k), float(p)) for k, p in enumerate(px)]
            pnl = np.array(rs.single_returns({"X": series}, fam, default, lb.DEFAULT_COST), float)
            held = pnl[pnl != 0]
            r1 = float(np.corrcoef(pnl[1:], pnl[:-1])[0, 1]) if pnl.std() > 0 else 0.0
            rows.append({"family": fam, "base": ps.SERIES[i], "rho1": r1, "t_eff_over_t": t_eff(pnl) / len(pnl), "psr_raw": psr0(pnl), "psr_corrected": psr0(pnl, t_eff(pnl))})
    for inst, fam in REAL_CELLS:
        if fam not in rs.SINGLE or fam not in rs.GRIDS:
            continue
        series = cache_series(inst); pnl = np.array(rs.single_returns({"X": series}, fam, rs.GRIDS[fam][1], lb.DEFAULT_COST), float)
        r1 = float(np.corrcoef(pnl[1:], pnl[:-1])[0, 1]) if pnl.std() > 0 else 0.0
        rows.append({"family": fam, "base": inst, "rho1": r1, "t_eff_over_t": t_eff(pnl) / len(pnl), "psr_raw": psr0(pnl), "psr_corrected": psr0(pnl, t_eff(pnl)), "real_pass": True})
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--seed", type=int, default=20261003)
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    rng = np.random.default_rng(a.seed)
    S = sim(rng, a.reps)
    print(f"PSR >= 0.95 pass rate under AR(1) daily P&L (nominal 5% on the null), {a.reps} reps; T_eff/T by Newey-West")
    print(f"{'world':24s}{'raw':>8s}{'corrected':>11s}{'T_eff/T':>9s}")
    for k, v in S.items():
        print(f"{k:24s}{v['psr_pass_raw']*100:7.1f}%{v['psr_pass_corrected']*100:10.1f}%{v['t_eff_over_t']:9.2f}")
    R = real_autocorr()
    print("\nREAL: lag-1 autocorrelation of the estate's rules' daily P&L (default candidate, full series, cost charged)")
    print(f"{'family':18s}{'series':16s}{'rho1':>7s}{'T_eff/T':>9s}{'PSR raw':>9s}{'PSR corr':>9s}")
    for r in R:
        print(f"{r['family']:18s}{r['base']:16s}{r['rho1']:7.3f}{r['t_eff_over_t']:9.2f}{r['psr_raw']:9.3f}{r['psr_corrected']:9.3f}" + ("  <- real pass" if r.get("real_pass") else ""))
    plant_ok = S["T3300 rho0.0 SR0.0"]["psr_pass_corrected"] <= 0.08 and abs(S["T3300 rho0.0 SR0.0"]["t_eff_over_t"] - 1) < 0.1
    print(f"\nPLANT iid: corrected PSR keeps 5% and T_eff/T ~ 1 on iid returns -> " + ("RED" if plant_ok else "GREEN: FIX THE HARNESS"))
    payload = {"seed": a.seed, "reps": a.reps, "sim": S, "real": R, "plant_iid": "RED" if plant_ok else "GREEN"}
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
