r"""Planted-control comparison of PRIOR-UPDATE rules — when is there ENOUGH evidence for a
published asset-class prior on where to look to give way to the estate's own look ledger?

    python scripts/mc_prior_update.py [--reps 300] [--artifact artifacts/mc_prior_update.json]
    python scripts/mc_prior_update.py --plant shuffle    (must go RED: ordering quality collapses for every rule)

WHY (Hussain, 2026-10-01): "published weight should only shrink once we have enough
evidence to accumulate. you have to research now on what is enough evidence."

THE RESEARCH, GRADED (A = peer-reviewed/primary; B = practitioner/working paper)
=================================================================================
Shrinkage and partial pooling: Efron & Morris 1975, JASA (A) — James-Stein: pool toward
  the group mean in proportion to each cell's own sample size; Morris 1983, JASA (A) —
  parametric empirical Bayes, the prior's strength expressed as a PSEUDO-COUNT of
  observations (the Beta-Binomial form used here).
The fund-skill literature settled this exact question — how much track record moves a
  prior about skill: Baks, Metrick & Wachter 2001, J. Finance (A) — even an extremely
  sceptical prior is moved by modest records; Pastor & Stambaugh 2002, JFE (A) — the
  prior's TIGHTNESS is a stated quantity, and the posterior is the precision-weighted
  average; Jones & Shanken 2005, JFE (A) — learn the prior ACROSS cells, so one cell's
  evidence informs the others; Harvey & Liu 2018, RFS (A) — random effects over the
  cross-section dominate per-cell OLS.
Borrowing from historical evidence (clinical trials, where the regulator asks "how much
  may the old study count"): Ibrahim & Chen 2000 (A) — the power prior, old evidence
  raised to a power in [0, 1]; Hobbs et al. 2012 (A) — the commensurate prior; Schmidli
  et al. 2014, Biometrics (A) — the ROBUST meta-analytic-predictive prior, a mixture of
  the informative prior and a vague one whose posterior weight moves to the vague
  component when the new data CONFLICT, so borrowing is dynamic: the published weight
  shrinks faster the more the evidence disagrees. The prior's effective sample size
  (ESS) is the unit in which "how much is borrowed" is stated.
When evidence is enough, formally: the power calculation for a proportion (A, standard —
  25 looks separate 0.5 from 0.8; 1,047 separate 0.5 from 0.55); anytime-valid
  confidence sequences and e-processes (Howard & Ramdas 2021, Ann. Stat.; Ramdas et al.
  2023, A) — a trigger that may be checked after every look without inflating error.
Evidence that is not independent: Kish 1965 (A) — effective sample size n / (1 + (m-1)
  rho) for clustered observations; a bucket's six members are one cluster.
Evidence that goes stale: Garivier & Moulines 2011 (A) — discounted and sliding-window
  estimators for non-stationary arms; McLean-Pontiff decay says a cell's pass rate falls.

THE WORLD (a priori, stated)
============================
Twelve cells — three asset classes × four shapes — each with a true pass rate p (the
probability a look passes the measured screen): under the measured screens a cell rich
in its edge passes ~0.45 of looks and a null cell ~0.05 (464-475). A published prior
gives each cell p0. Evidence arrives in phases of 20 looks per cell for 20 phases.
Worlds: RIGHT (p0 = p); WRONG (p0 off by ±0.3 on half the cells); COIN (the screen is
the estate's mean comparison: every cell passes 0.5 regardless of edge — the evidence
carries no information); STREAK (p0 right; one null cell gets 6 passes in its first 10
looks by chance); CLUSTERED (looks arrive in clusters of 6 with outcome correlation 0.3
— a bucket); DRIFT (p0 right; at phase 10 the richest cell's p falls to 0.05 —
McLean-Pontiff).

RULES (the estimate each produces per cell after each phase)
=============================================================
  static          the published prior, never updated
  immediate       own data only, from the first look (Beta(1,1) posterior mean)
  pseudo_10/30/100  Beta-Binomial: (n0 p0 + k) / (n0 + n) — the prior counts as n0 looks
  floor30_pseudo30  no move until 30 looks, then pseudo_30 — R-CL-14's floor, cited
  robust_mix      Schmidli's robust mixture: 0.8 Beta(30 p0, 30 (1-p0)) + 0.2 Beta(1,1);
                  the posterior mixture weight does the borrowing
  eprocess        the prior until an anytime-valid e-process rejects p = p0 at 1/0.05,
                  then pseudo_30
  guarded_robust  robust_mix, but updates ONLY while the evidence is informative: a
                  chi-square test of homogeneity across the twelve cells rejects (p<0.05)
                  — under a coin all cells look alike and nothing moves
  effn_robust     guarded_robust counting Kish-effective looks, not raw looks
  discounted      effn_robust with own-data counts discounted by 0.9 per phase

SCORE per world: ordering quality = Spearman between the rule's estimates and the TRUE
p across the twelve cells (the prior exists to ORDER looks); absolute error; phases to
truth (first phase at which every cell is within 0.05); premature moves (a cell moved
>0.1 from a RIGHT prior); and under COIN the ordering quality must stay at the prior's
(1.0) — a rule that updates under a coin throws the prior away for noise.

PLANT: --plant shuffle — the true p's are shuffled across cells at scoring: every
rule's ordering quality must collapse toward 0 (the harness measures the truth, not
the rule's confidence).

DETERMINISM: one seed; nothing reads the clock.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.special import betaln
from scipy.stats import chi2, spearmanr

N_CELLS, PHASES, LOOKS = 12, 20, 20
P_EDGE_RICH, P_NULL = 0.45, 0.05
TRUE_P = np.array([0.45, 0.35, 0.25, 0.15, 0.10, 0.05, 0.40, 0.30, 0.20, 0.12, 0.08, 0.05])
WORLDS = ("RIGHT", "WRONG", "COIN", "STREAK", "CLUSTERED", "DRIFT")
RULES = ("static", "immediate", "pseudo_10", "pseudo_30", "pseudo_100", "floor30_pseudo30",
         "robust_mix", "eprocess", "guarded_robust", "effn_robust", "discounted")
N0_PUB, N0_MIX, EPS_MIX = 30, 30, 0.2


def world(rng, name):
    p = TRUE_P.copy(); p0 = TRUE_P.copy()
    if name == "WRONG":
        p0 = p + np.where(np.arange(N_CELLS) % 2 == 0, 0.3, -0.3) * (np.arange(N_CELLS) < 6); p0 = np.clip(p0, 0.02, 0.9)
    if name == "COIN":
        p = np.full(N_CELLS, 0.5)
    rho = 0.3 if name == "CLUSTERED" else 0.0
    looks = np.zeros((PHASES, N_CELLS, LOOKS), dtype=float)
    for t in range(PHASES):
        pt = p.copy()
        if name == "DRIFT" and t >= 10:
            pt[0] = 0.05
        for c in range(N_CELLS):
            if rho > 0:
                # clusters of 6 with a shared latent: outcome correlation ~rho
                z = np.repeat(rng.standard_normal(LOOKS // 6 + 1), 6)[:LOOKS]
                e = rng.standard_normal(LOOKS)
                lat = math.sqrt(rho) * z + math.sqrt(1 - rho) * e
                from scipy.stats import norm
                looks[t, c] = (norm.cdf(lat) < pt[c]).astype(float)
            else:
                looks[t, c] = (rng.random(LOOKS) < pt[c]).astype(float)
    if name == "STREAK":
        looks[0, 5, :10] = np.array([1, 1, 0, 1, 1, 0, 1, 0, 1, 0], dtype=float)   # a null cell's lucky first ten
    truth = np.tile(p, (PHASES, 1))
    if name == "DRIFT":
        truth[10:, 0] = 0.05
    return p0, looks, truth


def e_process_bernoulli(ks, ns, p0):
    """Robbins' mixture e-value for H0: p = p0 (Beta(1/2,1/2) mixture over the alternative)."""
    out = []
    for k, n, q in zip(ks, ns, np.broadcast_to(p0, np.shape(ks))):
        if n == 0:
            out.append(1.0); continue
        log_num = betaln(k + 0.5, n - k + 0.5) - betaln(0.5, 0.5)
        log_den = k * math.log(q) + (n - k) * math.log(1 - q)
        out.append(math.exp(min(log_num - log_den, 700)))
    return np.array(out)


def robust_posterior_mean(k, n, p0, n0=N0_MIX, eps=EPS_MIX):
    """Schmidli et al.: mixture (1-eps) Beta(n0 p0, n0 (1-p0)) + eps Beta(1,1); posterior mixture weights by marginal likelihood."""
    a1, b1 = n0 * p0, n0 * (1 - p0)
    lm1 = betaln(a1 + k, b1 + n - k) - betaln(a1, b1)
    lm2 = betaln(1 + k, 1 + n - k) - betaln(1, 1)
    w1 = (1 - eps) * np.exp(lm1); w2 = eps * np.exp(lm2); w = w1 / (w1 + w2)
    return w * (a1 + k) / (a1 + b1 + n) + (1 - w) * (1 + k) / (2 + n), w


def homogeneity_p(ks, ns):
    """Chi-square test that the twelve cells share one pass rate (the evidence is informative iff rejected)."""
    tot_k, tot_n = ks.sum(), ns.sum()
    if tot_n == 0 or tot_k == 0 or tot_k == tot_n:
        return 1.0
    p = tot_k / tot_n; exp = ns * p
    stat = ((ks - exp) ** 2 / (exp * (1 - p))).sum()
    return float(chi2.sf(stat, N_CELLS - 1))


def run_rules(p0, looks, clustered):
    """Returns estimates[rule][phase] (array of 12)."""
    est = {r: np.zeros((PHASES, N_CELLS)) for r in RULES}
    k = np.zeros(N_CELLS); n = np.zeros(N_CELLS); k_disc = np.zeros(N_CELLS); n_disc = np.zeros(N_CELLS)
    e_triggered = np.zeros(N_CELLS, dtype=bool)
    deff = (1 + 5 * 0.3) if clustered else 1.0            # Kish: m = 6 per cluster, rho 0.3
    for t in range(PHASES):
        kt = looks[t].sum(1); nt = np.full(N_CELLS, LOOKS, dtype=float)
        k += kt; n += nt
        k_disc = 0.9 * k_disc + kt; n_disc = 0.9 * n_disc + nt
        est["static"][t] = p0
        est["immediate"][t] = (1 + k) / (2 + n)
        for n0, name in ((10, "pseudo_10"), (30, "pseudo_30"), (100, "pseudo_100")):
            est[name][t] = (n0 * p0 + k) / (n0 + n)
        est["floor30_pseudo30"][t] = np.where(n >= 30, (30 * p0 + k) / (30 + n), p0)
        est["robust_mix"][t], _ = robust_posterior_mean(k, n, p0)
        ev = e_process_bernoulli(k, n, p0); e_triggered |= ev >= 20
        est["eprocess"][t] = np.where(e_triggered, (30 * p0 + k) / (30 + n), p0)
        informative = homogeneity_p(k, n) < 0.05
        est["guarded_robust"][t] = robust_posterior_mean(k, n, p0)[0] if informative else p0
        ke, ne = k / deff, n / deff
        informative_e = homogeneity_p(ke, ne) < 0.05
        est["effn_robust"][t] = robust_posterior_mean(ke, ne, p0)[0] if informative_e else p0
        kd, nd = k_disc / deff, n_disc / deff
        informative_d = homogeneity_p(kd, nd) < 0.05
        est["discounted"][t] = robust_posterior_mean(kd, nd, p0)[0] if informative_d else p0
    return est


def score(est, truth, p0, world_name, perm=None):
    out = {}
    for r, E in est.items():
        q = []; err = []; prem = 0; to_truth = None
        for t in range(PHASES):
            tr = truth[t] if perm is None else truth[t][perm]
            if world_name == "COIN":
                tr = TRUE_P if perm is None else TRUE_P[perm]       # under a coin the ORDER that matters is the real edge order the prior carried
            rho = spearmanr(E[t], tr).correlation; q.append(0.0 if np.isnan(rho) else rho)
            err.append(float(np.abs(E[t] - tr).mean()))
            if world_name in ("RIGHT", "STREAK") and np.any(np.abs(E[t] - p0) > 0.1):
                prem += 1
            if to_truth is None and world_name in ("WRONG", "DRIFT") and np.all(np.abs(E[t] - truth[t]) < 0.05):
                to_truth = t + 1
        out[r] = {"ordering_mean": float(np.mean(q)), "ordering_last": float(q[-1]), "abs_err_last": float(err[-1]),
                  "premature_phases": prem, "phases_to_truth": to_truth}
    return out


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20261001)
    ap.add_argument("--plant", choices=["shuffle"], default=None)
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    res = {}
    for w in WORLDS:
        acc = {r: [] for r in RULES}
        for rep in range(a.reps):
            rng = np.random.default_rng([a.seed, WORLDS.index(w), rep])
            p0, looks, truth = world(rng, w)
            est = run_rules(p0, looks, w == "CLUSTERED")
            perm = rng.permutation(N_CELLS) if a.plant == "shuffle" else None
            sc = score(est, truth, p0, w, perm)
            for r in RULES:
                acc[r].append(sc[r])
        res[w] = {r: {kk: (float(np.mean([x[kk] for x in acc[r] if x[kk] is not None])) if any(x[kk] is not None for x in acc[r]) else None)
                      for kk in acc[r][0]} for r in RULES}
        res[w]["_reached_truth_share"] = {r: float(np.mean([x["phases_to_truth"] is not None for x in acc[r]])) for r in RULES}
    print(f"PRIOR UPDATE — ordering quality (Spearman of estimate vs true pass rate across 12 cells), mean over 20 phases / at phase 20; {a.reps} reps" + (f"  [PLANT {a.plant}]" if a.plant else ""))
    hdr = f"{'rule':18s}" + "".join(f"{w:>14s}" for w in WORLDS) + f"{'prem(RIGHT)':>12s}{'phases→truth(WRONG)':>21s}{'→truth(DRIFT)':>15s}"
    print(hdr)
    for r in RULES:
        row = f"{r:18s}" + "".join(f"{res[w][r]['ordering_mean']:6.2f}/{res[w][r]['ordering_last']:5.2f}  " for w in WORLDS)
        pt = res["WRONG"][r]["phases_to_truth"]; pd = res["DRIFT"][r]["phases_to_truth"]
        row += f"{res['RIGHT'][r]['premature_phases']:12.1f}{(pt if pt is not None else float('nan')):12.1f} ({res['WRONG']['_reached_truth_share'][r]*100:3.0f}%)" \
               f"{(pd if pd is not None else float('nan')):9.1f} ({res['DRIFT']['_reached_truth_share'][r]*100:3.0f}%)"
        print(row)
    payload = {"seed": a.seed, "reps": a.reps, "plant": a.plant, "results": res}
    if a.plant == "shuffle":
        worst = max(abs(res[w][r]["ordering_mean"]) for w in WORLDS for r in RULES if r != "static")
        red = worst < 0.15
        print(f"\nPLANT shuffle: largest |ordering quality| under shuffled truth {worst:.2f} -> " + ("RED (the harness measures the truth)" if red else "GREEN: FIX THE HARNESS"))
        payload["plant_result"] = "RED" if red else "GREEN"
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
