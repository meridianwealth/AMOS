r"""Break tests for the three BREADTH rulings the fault log asks of Hussain — CL-32 (the theme vocabulary),
CL-35 (the admission bar: effective bets must rise by x), CL-44 (the closed set of variants per theme).

    python scripts/mc_breadth_rulings.py [--reps 300] [--artifact artifacts/mc_breadth_rulings.json]

WHY (Hussain, 2026-10-03): "do proper research and break test your research on the rulings you require from
me. then present each ruling one by one in one line high level language with your recommendation attached".

RESEARCH (A unless marked). Meucci 2009, "Managing Diversification", Risk 22(5) — effective number of bets
ENB = exp(entropy of the principal-portfolio variance shares); Choueifaty & Coignard 2008, J. Investment
Management — the diversification ratio; Roncalli & Weisang 2016 — risk-factor parity; Lopez de Prado 2020 (B)
— clustered optimisation and the participation ratio of the correlation eigenspectrum; Jensen, Kelly &
Pedersen 2023 — 13 correlation-clustered themes, within-cluster correlation > 0.5 for 10 of 13 (REPORT4_A);
Asness, Ilmanen, Israel & Moskowitz 2015 (B) — four styles across asset classes; Bailey, Borwein, Lopez de
Prado & Zhu 2014 — E[max of k nulls] and MinBTL; Arnott, Harvey & Markowitz 2019 — correlation-ADJUSTED
trial counts; Harvey, Liu & Zhu 2016. The ESTATE's fact (CL-18): participation ratio 4.04-4.74 of 16
families, top eigenvalue ~42%, within-shape pairs at +0.85-0.88.

THE BOOK (a priori, matching CL-18): 16 strategies in 6 shape clusters (4/3/3/2/2/2), within-cluster
correlation 0.85, across-cluster 0.35, daily returns t5 over 3,300 bars — the participation ratio of its
TRUE correlation matrix is printed (must land near 4.4 or the model is wrong).

TEST A — the ADMISSION BAR (CL-35). Three candidates: NEW THEME (correlation 0.10 to every existing strategy,
Sharpe 0.5), VARIANT (0.85 to one cluster, Sharpe 0.5), NOISE (0.0 to all, Sharpe 0 — a strategy with no edge
raises every diversification measure). Four bars: ENB rise >= 0.25 / 0.50 / 1.00; max correlation to the book
<= 0.5; the diversification ratio rises. Each measured on the SAMPLE correlation at 3,300 bars (the estate
has no other), so the sampling noise of the ENB change is part of the answer. Score: admission rate per
candidate per bar; the right bar admits NEW, refuses VARIANT, and — because NOISE must be refused by the edge
screen and not by this check — reports NOISE's admission honestly.

TEST B — the CLOSED SET PER THEME (CL-44). A theme with k variants (k 1..12) at within-theme correlation 0.70,
each with true Sharpe s (0 or 0.5) on 3,300 bars; the judge passes a variant at PSR >= 0.95 after Bailey's
deflation for k_eff trials (AHM: k_eff from the variants' correlation, k_eff = 1 + (k - 1)(1 - rho_bar)); score
P(at least one variant passes) on the null (the family-wise false pass) and on the edge, by k. The closed set
is the k past which power stops rising while the null rate keeps paying.

PLANTS. A: the VARIANT must not clear whatever bar admits NEW (else the bar is not a bar); B: the undeflated
judge's family-wise false pass must rise with k (the deflation is doing something).
DETERMINISM: one seed.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.stats import norm

ANN = 252.0
T = 3300
CLUSTERS = [4, 3, 3, 2, 2, 2]
RHO_IN, RHO_OUT = 0.85, 0.35


def book_corr():
    n = sum(CLUSTERS); C = np.full((n, n), RHO_OUT); i = 0
    for k in CLUSTERS:
        C[i:i + k, i:i + k] = RHO_IN; i += k
    np.fill_diagonal(C, 1.0); return C


def enb(C):
    """The WEIGHTS-FREE effective number of bets the estate measures (CL-18): exp(entropy of the eigenvalue shares
    of the correlation matrix) — the effective rank. Meucci's weight-based ENB on an EQUAL-WEIGHT book of
    positively correlated strategies reads ~1.0 (one dominant principal portfolio), which is a statement about
    the weights, not the book's independent sources — measured on the first run (1.03) and set aside, stated."""
    vals = np.maximum(np.linalg.eigvalsh(C), 1e-12); p = vals / vals.sum()
    return float(math.exp(-(p * np.log(p)).sum()))


def participation_ratio(C):
    vals = np.maximum(np.linalg.eigvalsh(C), 1e-12); return float(vals.sum() ** 2 / (vals ** 2).sum())


def div_ratio(C):
    w = np.full(len(C), 1.0 / len(C)); return float(1.0 / math.sqrt(w @ C @ w))


def draw_returns(rng, C, sharpes, t=T):
    L = np.linalg.cholesky(C); z = rng.standard_t(5, (t, len(C))) / math.sqrt(5 / 3)
    r = z @ L.T; return r * 0.01 + np.asarray(sharpes) * 0.01 / math.sqrt(ANN)


def test_admission(rng, reps):
    C0 = book_corr(); n = len(C0); out = {}
    cands = {"NEW": (0.10, 0.5), "VARIANT": (0.85, 0.5), "NOISE": (0.0, 0.0)}
    bars = ("enb+0.25", "enb+0.50", "enb+1.00", "maxcorr<=0.5", "divratio_up")
    for name, (rho_c, sr) in cands.items():
        acc = {b: 0 for b in bars}; d_enb = []
        for _ in range(reps):
            C = np.eye(n + 1); C[:n, :n] = C0
            if name == "VARIANT":
                C[n, :4] = C[:4, n] = rho_c; C[n, 4:n] = C[4:n, n] = RHO_OUT * 0.9
            else:
                C[n, :n] = C[:n, n] = rho_c
            R = draw_returns(rng, C, [0.5] * n + [sr])
            S0 = np.corrcoef(R[:, :n].T); S1 = np.corrcoef(R.T)
            de = enb(S1) - enb(S0); d_enb.append(de)
            acc["enb+0.25"] += de >= 0.25; acc["enb+0.50"] += de >= 0.50; acc["enb+1.00"] += de >= 1.00
            acc["maxcorr<=0.5"] += np.abs(S1[n, :n]).max() <= 0.5; acc["divratio_up"] += div_ratio(S1) > div_ratio(S0)
        out[name] = {b: acc[b] / reps for b in bars}; out[name]["mean_enb_change"] = float(np.mean(d_enb)); out[name]["sd_enb_change"] = float(np.std(d_enb))
    # the sampling noise of the ENB itself on the book alone
    e0 = [enb(np.corrcoef(draw_returns(rng, C0, [0.5] * n).T)) for _ in range(reps)]
    out["book_enb_sample"] = {"mean": float(np.mean(e0)), "sd": float(np.std(e0)), "true": enb(C0), "pr_true": participation_ratio(C0)}
    return out


def expected_max_null(k, se):
    if k <= 1:
        return 0.0
    g = 0.5772156649; return se * ((1 - g) * norm.ppf(1 - 1 / k) + g * norm.ppf(1 - 1 / (k * math.e)))


def test_closed_set(rng, reps, rho=0.70):
    out = {}
    se = math.sqrt((1 + 0.5 ** 2 / 2) / (T / ANN))
    for k in (1, 2, 3, 4, 6, 8, 12):
        C = np.full((k, k), rho); np.fill_diagonal(C, 1.0)
        k_eff = 1 + (k - 1) * (1 - rho)
        res = {}
        for sr in (0.0, 0.5):
            fam_raw = 0; fam_defl = 0
            for _ in range(reps):
                R = draw_returns(rng, C, [sr] * k)
                srs = R.mean(0) / R.std(0) * math.sqrt(ANN)
                z = srs * math.sqrt(T / ANN) / np.sqrt(1 + srs ** 2 / 2)             # PSR z against 0
                fam_raw += (z >= 1.645).any()
                bar = 1.645 + expected_max_null(k_eff, 1.0)                           # the deflated bar: the expected best of k_eff nulls
                fam_defl += (z >= bar).any()
            res[f"SR{sr}"] = {"raw_any_pass": fam_raw / reps, "deflated_any_pass": fam_defl / reps}
        out[f"k{k}"] = {"k_eff": k_eff, **res}
    return out


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20261003)
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    rng = np.random.default_rng(a.seed)
    A = test_admission(rng, a.reps)
    print(f"BOOK: true ENB {A['book_enb_sample']['true']:.2f}, participation ratio {A['book_enb_sample']['pr_true']:.2f} (CL-18 measured 4.04-4.74); "
          f"sample ENB at 3,300 bars {A['book_enb_sample']['mean']:.2f} ± {A['book_enb_sample']['sd']:.2f}")
    print(f"\nTEST A — admission rate by bar ({a.reps} reps); the right bar admits NEW, refuses VARIANT; NOISE is the edge screen's to refuse")
    print(f"{'candidate':10s}{'enb+0.25':>10s}{'enb+0.50':>10s}{'enb+1.00':>10s}{'maxcorr':>9s}{'divratio':>10s}{'ΔENB mean':>11s}{'sd':>6s}")
    for name in ("NEW", "VARIANT", "NOISE"):
        v = A[name]
        print(f"{name:10s}{v['enb+0.25']*100:9.0f}%{v['enb+0.50']*100:9.0f}%{v['enb+1.00']*100:9.0f}%{v['maxcorr<=0.5']*100:8.0f}%{v['divratio_up']*100:9.0f}%{v['mean_enb_change']:11.2f}{v['sd_enb_change']:6.2f}")
    B = test_closed_set(rng, a.reps)
    print(f"\nTEST B — a theme's closed set: P(at least one of k variants passes PSR 95%), within-theme ρ 0.70, 3,300 bars")
    print(f"{'k':>3s}{'k_eff':>7s}{'null raw':>10s}{'null defl':>11s}{'edge raw':>10s}{'edge defl':>11s}")
    for k, v in B.items():
        print(f"{k[1:]:>3s}{v['k_eff']:7.2f}{v['SR0.0']['raw_any_pass']*100:9.0f}%{v['SR0.0']['deflated_any_pass']*100:10.0f}%{v['SR0.5']['raw_any_pass']*100:9.0f}%{v['SR0.5']['deflated_any_pass']*100:10.0f}%")
    plant_a = A["VARIANT"]["enb+0.50"] <= 0.10 and A["NEW"]["enb+0.50"] >= 0.80
    plant_b = B["k12"]["SR0.0"]["raw_any_pass"] > B["k1"]["SR0.0"]["raw_any_pass"] + 0.10
    print(f"\nPLANT A (the variant must not clear the bar that admits the new theme at ENB +0.50): NEW {A['NEW']['enb+0.50']*100:.0f}%, VARIANT {A['VARIANT']['enb+0.50']*100:.0f}% -> " + ("RED" if plant_a else "GREEN: FIX THE HARNESS"))
    print(f"PLANT B (the undeflated family-wise false pass must rise with k): k1 {B['k1']['SR0.0']['raw_any_pass']*100:.0f}% -> k12 {B['k12']['SR0.0']['raw_any_pass']*100:.0f}% -> " + ("RED" if plant_b else "GREEN: FIX THE HARNESS"))
    payload = {"seed": a.seed, "reps": a.reps, "admission": A, "closed_set": B, "plant_a": "RED" if plant_a else "GREEN", "plant_b": "RED" if plant_b else "GREEN"}
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
