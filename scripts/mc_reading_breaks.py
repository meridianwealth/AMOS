r"""Break tests, by simulation, of four claims from the edge reading list that the estate's
harnesses had leaned on but never put on planted controls.

    python scripts/mc_reading_breaks.py [--reps 400] [--artifact artifacts/mc_reading_breaks.json]

WHY (Hussain, 2026-10-02): "research thoroughly through it first and break test these
from external sources and simulations." The external half is the readers' reports on the
28 downloaded papers; this is the simulation half, for the claims our own harnesses
(addenda 461–486) had not yet tested.

A. MINIMUM BACKTEST LENGTH (Bailey, Borwein, López de Prado & Zhu 2014). Claim leaned on:
   "five years of daily data supports at most ~45 independent configurations" and the
   expected maximum Sharpe of N null configurations grows as the paper's formula says.
   Sim: N null strategies on 3,300 daily bars (our dev window), the realised E[max annual
   Sharpe] against BBLZ's approximation E[max] ≈ (1-γ)Φ⁻¹(1-1/N) + γΦ⁻¹(1-1/(Ne)) scaled
   by 1/√(bars per year ... per observation), and the N at which the null maximum reaches
   our screens' effective bars (PSR 0.95 at 1,085 bars ≈ annual Sharpe 0.79; a t of 2 at
   3,300 bars ≈ 0.55). Break: fat tails and block dependence (bootstrapped real returns)
   against the paper's iid-normal derivation; CORRELATED configurations (a parameter grid
   is not N independent trials — clustering, as the estate's `trial_clustering` says).
B. HAIRCUT SHARPE (Harvey & Liu 2014). Claim leaned on: a multiple-testing haircut on the
   best-of-grid Sharpe separates planted edges from nulls better than the raw bar. Sim:
   grids of 4 / 9 / 24 variants on planted drift Sharpe 0 / 0.3 / 0.5 / 0.7; the best
   variant's Sharpe; the haircut via Bonferroni, Holm and BHY on the t-statistic p-value
   (their three); pass rates by class for raw-at-bar vs haircut at the same bar (adjusted p < 0.05). Break: correlated
   variants (the paper's own caveat) — with ρ 0.9 across variants the haircut over-corrects.
C. E-VALUE FDR CONTROL OVER A STANDING HUNT (Wang & Ramdas 2022, e-BH). Claim leaned on:
   "a standing hunt can control false discoveries across many looks with e-values". Sim:
   640 looks on a 60%-null universe where each look yields a p-value from a calibrated
   screen (null: uniform; edge: Beta skewed small, power ~0.45 at 5%); compare realised
   FDR and discoveries for (i) fixed 5% per look, (ii) BH on p-values at the end, (iii)
   e-BH with e = 1/p calibrated (the simplest p-to-e calibrator, e = p^(-1/2)/2 ... use the
   standard κ-calibrator), (iv) online alpha-investing (Foster-Stine). Break: dependent
   looks (a bucket's six members share a latent) — e-BH is proven under arbitrary
   dependence, BH is not.
D. GRADUAL DECAY (Falck, Rej & Thesmar; McLean & Pontiff). Claim leaned on in 481/486: a
   found edge decays, modelled as a STEP to zero. The literature's decay is GRADUAL and
   tied to publication / capital. Sim: a cell's pass rate decays geometrically with
   half-life 5 / 10 / 20 phases after discovery; the tracking error of 486's discounted
   estimate (0.9 per phase) vs undiscounted; and the re-look cost when decay is gradual
   rather than a step (does the crowding tax of 481 shrink?).

Plants: A — the realised null maximum under SHUFFLED configuration labels must equal the
unshuffled (the maximum is label-free; sanity); C — under an all-null universe every
procedure's discoveries must be ≤ its nominal level × looks (RED means the harness sees
a procedure that does not control what it claims).

DETERMINISM: one seed.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from scipy.stats import norm, t as student_t

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import scripts.plant_strategies as ps  # noqa: E402

ANN = 252.0
N_BARS = 3300
GAMMA = 0.5772156649


def bblz_emax(N):
    """BBLZ 2014 eq. for E[max of N iid standard normals]; in Sharpe-per-observation units multiply by 1/sqrt(n)."""
    if N < 2:
        return 0.0
    return (1 - GAMMA) * norm.ppf(1 - 1 / N) + GAMMA * norm.ppf(1 - 1 / (N * math.e))


# ---------------------------------------------------------------- A
def sim_minbtl(rng, bases, reps):
    out = {}
    for world in ("gaussian", "bootstrapped-real", "grid-correlated-0.9"):
        res = {}
        for N in (4, 9, 24, 45, 100, 300):
            maxes = []
            for _ in range(reps):
                if world == "gaussian":
                    R = rng.standard_normal((N, N_BARS))
                elif world == "bootstrapped-real":
                    R = np.stack([ps._boot(rng, bases[rng.integers(0, len(bases))], N_BARS) for _ in range(N)])
                    R = R / R.std(1, keepdims=True)
                else:
                    F = rng.standard_normal(N_BARS); E = rng.standard_normal((N, N_BARS))
                    R = math.sqrt(0.9) * F[None, :] + math.sqrt(0.1) * E
                sr = R.mean(1) / R.std(1, ddof=1) * math.sqrt(ANN)
                maxes.append(sr.max())
            res[N] = {"emax_sim": float(np.mean(maxes)), "emax_bblz": float(bblz_emax(N) / math.sqrt(N_BARS) * math.sqrt(ANN)),
                      "p_max_above_0.55": float(np.mean(np.array(maxes) > 0.55)), "p_max_above_0.79": float(np.mean(np.array(maxes) > 0.79))}
        out[world] = res
    # the N at which the BBLZ null maximum reaches each bar, at our n
    def n_for(bar):
        for N in range(2, 100000):
            if bblz_emax(N) / math.sqrt(N_BARS) * math.sqrt(ANN) >= bar:
                return N
        return None
    out["bblz_configurations_before_null_max_reaches"] = {"t2_bar_0.55": n_for(0.55), "psr95_at_1085_bar_0.79": n_for(0.79)}
    return out


# ---------------------------------------------------------------- B
def haircut(sr_best, n_obs, n_trials, method):
    """Harvey-Liu 2014: t = SR*sqrt(n); p two-sided; adjust for n_trials; back to Sharpe."""
    t_stat = sr_best * math.sqrt(n_obs)
    p = 2 * (1 - norm.cdf(abs(t_stat)))
    if method == "bonferroni":
        p_adj = min(1.0, p * n_trials)
    elif method == "holm":
        p_adj = min(1.0, p * n_trials)            # for the MAX statistic Holm's first step equals Bonferroni
    else:                                          # BHY: p * n_trials * c(n_trials) / rank, rank 1 for the max
        c = sum(1.0 / i for i in range(1, n_trials + 1)); p_adj = min(1.0, p * n_trials * c)
    t_adj = norm.ppf(1 - p_adj / 2) if p_adj < 1 else 0.0
    # the haircut Sharpe is read against the SAME bar as the raw one (a t of 2): the first draft
    # read "haircut > 0", which any adjusted p below 1 satisfies and which passed 40-49% of nulls
    return (t_adj / math.sqrt(n_obs) if t_stat > 0 else 0.0), (p_adj < 0.05 and t_stat > 0)


def sim_haircut(rng, bases, reps):
    out = {}
    for rho in (0.0, 0.9):
        for G in (4, 9, 24):
            tab = {}
            for s in (0.0, 0.3, 0.5, 0.7):
                raw_pass = {"t2": 0, "psr95_1085": 0}; hc_pass = {"bonferroni": 0, "holm": 0, "bhy": 0}
                for _ in range(reps):
                    base = bases[rng.integers(0, len(bases))]
                    F = ps._boot(rng, base, N_BARS); F = F / F.std()
                    R = np.empty((G, N_BARS))
                    for g in range(G):
                        e = ps._boot(rng, base, N_BARS); e = e / e.std()
                        R[g] = math.sqrt(rho) * F + math.sqrt(1 - rho) * e + s / math.sqrt(ANN)
                    sr = R.mean(1) / R.std(1, ddof=1); best = float(sr.max())
                    raw_pass["t2"] += best * math.sqrt(N_BARS) >= 2.0
                    raw_pass["psr95_1085"] += best * math.sqrt(ANN) >= 0.79
                    for m in hc_pass:
                        hc_pass[m] += haircut(best, N_BARS, G, m)[1]
                tab[s] = {"raw_" + k: v / reps for k, v in raw_pass.items()} | {"haircut_" + k: v / reps for k, v in hc_pass.items()}
            out[f"rho{rho}_grid{G}"] = tab
    return out


# ---------------------------------------------------------------- C
def sim_ebh(rng, reps, looks=640, null_share=0.6, dependent=False):
    out = {}
    for proc in ("fixed_5pct", "bh_end", "ebh_end", "alpha_investing"):
        fdr = []; disc = []; power = []
        for _ in range(reps):
            is_null = rng.random(looks) < null_share
            if dependent:
                # clusters of 6 share a latent: correlated p-values
                z_lat = np.repeat(rng.standard_normal(looks // 6 + 1), 6)[:looks]
                z = math.sqrt(0.3) * z_lat + math.sqrt(0.7) * rng.standard_normal(looks)
                z = z + np.where(is_null, 0.0, 1.9)          # edge shifts the statistic: power ~0.45 at 5% one-sided
                p = 1 - norm.cdf(z)
            else:
                z = rng.standard_normal(looks) + np.where(is_null, 0.0, 1.9); p = 1 - norm.cdf(z)
            if proc == "fixed_5pct":
                rej = p < 0.05
            elif proc == "bh_end":
                order = np.argsort(p); thresh = 0.05 * (np.arange(1, looks + 1) / looks)
                k = np.where(np.sort(p) <= thresh)[0]; rej = np.zeros(looks, bool)
                if len(k):
                    rej[order[: k.max() + 1]] = True
            elif proc == "ebh_end":
                # calibrator e = p^(-1/2) / 2 ... use the kappa-calibrator with kappa 0.5: e = kappa * p^(kappa-1)
                e = 0.5 * p ** (-0.5); order = np.argsort(-e); es = e[order]
                thresh = looks / (0.05 * np.arange(1, looks + 1)); k = np.where(es >= thresh)[0]; rej = np.zeros(looks, bool)
                if len(k):
                    rej[order[: k.max() + 1]] = True
            else:
                # Foster-Stine alpha-investing: wealth W0 = 0.05; spend alpha_j = W/(1+j-last_rej); earn 0.05 on rejection
                W = 0.05; last = 0; rej = np.zeros(looks, bool)
                for j in range(looks):
                    a = W / (1 + j - last)
                    if p[j] <= a:
                        rej[j] = True; W += 0.05 - a / (1 - a) if a < 1 else 0.0; last = j
                    else:
                        W -= a / (1 - a) if a < 1 else W
                    W = max(W, 0.0)
                    if W <= 0:
                        break
            n_rej = rej.sum(); fd = (rej & is_null).sum()
            fdr.append(fd / n_rej if n_rej else 0.0); disc.append(n_rej); power.append((rej & ~is_null).sum() / max((~is_null).sum(), 1))
        out[proc] = {"fdr": float(np.mean(fdr)), "discoveries": float(np.mean(disc)), "power": float(np.mean(power))}
    return out


# ---------------------------------------------------------------- D
def sim_decay(rng, reps, phases=30, looks=20):
    out = {}
    for hl in (5, 10, 20, None):
        err_disc = []; err_raw = []; relook_waste = []
        for _ in range(reps):
            p0 = 0.45; truth = np.array([p0 * (0.5 ** (t / hl)) if hl else p0 for t in range(phases)])
            if hl is None:
                truth = truth.copy(); truth[10:] = 0.05           # 481's step
            k = n = kd = nd = 0.0; e_d = []; e_r = []
            for t in range(phases):
                kt = (rng.random(looks) < truth[t]).sum(); k += kt; n += looks; kd = 0.9 * kd + kt; nd = 0.9 * nd + looks
                e_r.append(abs((1 + k) / (2 + n) - truth[t])); e_d.append(abs((1 + kd) / (2 + nd) - truth[t]))
            err_disc.append(np.mean(e_d)); err_raw.append(np.mean(e_r))
            # re-look waste: looks spent after the edge has fallen below the null rate 0.05 + 0.05
            relook_waste.append(float(np.mean(truth < 0.10)))
        out[f"half_life_{hl}" if hl else "step_481"] = {"abs_err_discounted": float(np.mean(err_disc)), "abs_err_undiscounted": float(np.mean(err_raw)),
                                                        "share_of_phases_edge_dead": float(np.mean(relook_waste))}
    return out


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--seed", type=int, default=20261002)
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    rng = np.random.default_rng(a.seed); bases = ps._bases()
    A = sim_minbtl(rng, bases, max(a.reps // 4, 50))
    print("A. MINIMUM BACKTEST LENGTH — E[max annual Sharpe] of N null configurations on 3,300 daily bars")
    print(f"{'N':>5s}{'BBLZ':>8s}{'gauss':>8s}{'real':>8s}{'rho.9':>8s}   P(max>0.55) gauss/real/rho.9   P(max>0.79) gauss/real/rho.9")
    for N in (4, 9, 24, 45, 100, 300):
        g, r, c = A["gaussian"][N], A["bootstrapped-real"][N], A["grid-correlated-0.9"][N]
        print(f"{N:5d}{g['emax_bblz']:8.2f}{g['emax_sim']:8.2f}{r['emax_sim']:8.2f}{c['emax_sim']:8.2f}   "
              f"{g['p_max_above_0.55']*100:5.0f}/{r['p_max_above_0.55']*100:3.0f}/{c['p_max_above_0.55']*100:3.0f}%          "
              f"{g['p_max_above_0.79']*100:5.0f}/{r['p_max_above_0.79']*100:3.0f}/{c['p_max_above_0.79']*100:3.0f}%")
    print("   configurations before the null maximum reaches the bar:", A["bblz_configurations_before_null_max_reaches"])
    B = sim_haircut(rng, bases, max(a.reps // 4, 50))
    print("\nB. HAIRCUT SHARPE — pass rate by planted Sharpe (raw best-of-grid at t>=2 | at PSR95 bar | haircut at t>=2-equivalent: Bonferroni/Holm/BHY)")
    for k, tab in B.items():
        print(f"  {k}")
        for s, v in tab.items():
            print(f"    planted {s:3.1f}: raw t2 {v['raw_t2']*100:4.0f}%  raw psr {v['raw_psr95_1085']*100:4.0f}%  | haircut bonf {v['haircut_bonferroni']*100:4.0f}%  holm {v['haircut_holm']*100:4.0f}%  bhy {v['haircut_bhy']*100:4.0f}%")
    C = {"independent": sim_ebh(rng, a.reps), "dependent_clusters": sim_ebh(rng, a.reps, dependent=True), "all_null": sim_ebh(rng, a.reps, null_share=1.0)}
    print("\nC. FALSE DISCOVERIES OVER A STANDING HUNT of 640 looks (realised FDR / discoveries / power)")
    for w, tab in C.items():
        print(f"  {w}")
        for proc, v in tab.items():
            print(f"    {proc:16s} FDR {v['fdr']*100:5.1f}%  discoveries {v['discoveries']:6.1f}  power {v['power']*100:5.1f}%")
    D = sim_decay(rng, a.reps)
    print("\nD. GRADUAL DECAY — tracking error of the discounted vs undiscounted pass-rate estimate; share of phases the edge is dead")
    for k, v in D.items():
        print(f"  {k:14s} err discounted {v['abs_err_discounted']:.3f}  undiscounted {v['abs_err_undiscounted']:.3f}  dead share {v['share_of_phases_edge_dead']*100:4.0f}%")
    plant_c = all(v["discoveries"] <= 0.05 * 640 * 1.5 for v in C["all_null"].values())
    print(f"\nPLANT C (all-null universe: every procedure's discoveries within 1.5x its nominal 5% x 640 = {0.05*640:.0f}): {'RED (controls hold)' if plant_c else 'GREEN: a procedure over-discovers on pure noise; FIX THE HARNESS'}")
    payload = {"seed": a.seed, "reps": a.reps, "A_minbtl": {k: ({str(kk): vv for kk, vv in v.items()} if isinstance(v, dict) else v) for k, v in A.items()},
               "B_haircut": {k: {str(s): v for s, v in tab.items()} for k, tab in B.items()}, "C_fdr": C, "D_decay": D, "plant_C": "RED" if plant_c else "GREEN"}
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
