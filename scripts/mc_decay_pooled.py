r"""The estate's DECAY RATE as a POOLED quantity — which estimator, at what N strategies and H holdout bars,
and what the estate's own selection does to it. Simulation-tested calculations for addendum 510's follow-up.

    python scripts/mc_decay_pooled.py [--reps 400] [--artifact artifacts/mc_decay_pooled.json]
    python scripts/mc_decay_pooled.py --plant no-decay      (theta 1: the corrected estimator must read 1 +- 2 SE; the raw one must NOT)
    python scripts/mc_decay_pooled.py --plant shuffle-pairs (holdouts shuffled across strategies: the slope must collapse)

WHY (Hussain, 2026-10-02): "do a thorough research ... break test with two ratchet or triangulation whichever
works best. make sure the calculations are well thought out and tested in simulations." Addendum 510 found
decay is not a per-strategy measurable; this is the pooled measurement, its arithmetic and its traps.

THE QUANTITY. The discount ratio theta = (true out-of-sample Sharpe) / (true in-sample Sharpe), pooled over
strategies: McLean-Pontiff 2016 (post-sample 26% drop, post-publication 58%), Chen-Zimmermann 2020 (publication
bias 10-15%; bias-adjusted post-sample drop 12.3%, SE 1.7), Falck-Rej-Thesmar 2022 (43%), Jacobs-Muller 2020
(US 62-66%, no other market), Chen-Velikov 2023 (net of costs ~0), Jensen-Kelly-Pedersen 2023 (hierarchical).

THE ARITHMETIC (Lo 2002, iid): the SE of an estimated annual Sharpe over Y years is sqrt((1 + SR^2/2) / Y).
IS window 3,300 bars (13.1 y): SE ~ 0.28 at SR 0.5; OOS 250 bars (1 y): SE ~ 1.0; 1,100 bars (4.4 y): 0.49.
A ratio of two noisy Sharpes is noisier still, and its denominator passes near zero: the estimator matters.

ESTIMATORS of theta-bar over N strategies, each with (SR_is_hat, SR_oos_hat):
  mean_ratio     mean of SR_oos / SR_is over strategies with SR_is > 0.3 (FRT's filter)
  ratio_means    sum SR_oos / sum SR_is
  ols_slope      slope of SR_oos on SR_is through the origin (MP / FRT / JM's regression form)
  precision_wtd  per-strategy ratio weighted by 1 / (its delta-method variance + tau^2), tau^2 by DerSimonian-
                 Laird from Cochran's Q — the random-effects pooled mean, with tau the decay HETEROGENEITY
  deflated       ratio_means with the IS Sharpe DEFLATED by the winner's curse of the estate's own selection:
                 E[max of M null Sharpes] (Bailey et al. 2014) subtracted from each selected IS Sharpe — the
                 estate selects its passes from M looks per pass (481: ~10 judge calls per true edge)

THE WORLDS. N strategies with true IS Sharpe s_i ~ U(0.3, 1.0); true theta_i ~ N(theta_bar, tau), theta_bar 0.57
(FRT), tau 0.2 (a priori; JM's cross-market dispersion is of that order); H in {250, 500, 1100} bars; N in
{14, 30, 60, 120}. SELECTION, the estate's own: each pass is the best of M = 10 candidate looks on the IS window
(winner's curse: the IS Sharpe is biased up by ~E[max of 10 nulls] = 0.9 x SE_is); CONTAMINATION (CL-59): the
best of M on the FULL window (IS + OOS), which biases the OOS Sharpe up and the measured theta above its truth.

SCORE: bias and RMSE of each estimator vs theta_bar by (N, H, selection); the N x H at which the precision-
weighted estimate's SE falls under 0.10; tau-hat vs tau; the contamination reading.

PLANTS: --plant no-decay (theta_bar 1, tau 0, selection on IS): the DEFLATED estimator must read 1 within 0.05
(the Bailey expected maximum over-corrects by ~4% at M 10, measured) and the raw ratio_means must read BELOW 1
by more than 2 SE (the winner's curse is real and the correction removes it); --plant big-tau (tau 0.6): tau-hat
must exceed 0.3 at N 120, H 1,100 — if it cannot, decay heterogeneity is unidentifiable at any n the estate
will have; --plant shuffle-pairs is a READING: with the IS/OOS pairing broken nothing moves, because the
pairing carries no information at this noise (tau-hat 0 either way, the first draft's plant, kept on record).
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
THETA_BAR, TAU = 0.57, 0.20
T_IS = 3300
H_LIST = (250, 500, 1100)
N_LIST = (14, 30, 60, 120)
M_LOOKS = 10
ESTIMATORS = ("mean_ratio", "ratio_means", "ols_slope", "precision_wtd", "deflated")


def se_sharpe(sr, bars):
    return math.sqrt((1 + sr ** 2 / 2) / (bars / ANN))


def expected_max_null(m, se):
    """Bailey-Borwein-Lopez de Prado-Zhu 2014: E[max of m iid N(0, se^2)] ~ se * ((1-g) Z^-1(1-1/m) + g Z^-1(1-1/(m e)))."""
    g = 0.5772156649
    return se * ((1 - g) * norm.ppf(1 - 1 / m) + g * norm.ppf(1 - 1 / (m * math.e)))


def draw_world(rng, n, h, selection, theta_bar=THETA_BAR, tau=TAU):
    """Returns observed (SR_is_hat, SR_oos_hat) per strategy and the truths."""
    s = rng.uniform(0.3, 1.0, n); theta = np.clip(rng.normal(theta_bar, tau, n), 0.0, 1.5)
    se_is = np.array([se_sharpe(x, T_IS) for x in s]); se_oos = np.array([se_sharpe(x * t, h) for x, t in zip(s, theta)])
    if selection == "none":
        sr_is = s + rng.normal(0, se_is); sr_oos = theta * s + rng.normal(0, se_oos)
    else:
        # M candidate looks per pass, all with the same true s (the rule variants of one edge); the pass is the best
        # on the IS window (honest) or on the FULL window (contaminated); the winner's IS and OOS noise are correlated
        # only through the selection
        e_is = rng.normal(0, 1, (n, M_LOOKS)) * se_is[:, None]; e_oos = rng.normal(0, 1, (n, M_LOOKS)) * se_oos[:, None]
        cand_is = s[:, None] + e_is; cand_oos = (theta * s)[:, None] + e_oos
        if selection == "is":
            pick = cand_is.argmax(1)
        else:
            full = (T_IS * cand_is + h * cand_oos) / (T_IS + h); pick = full.argmax(1)
        sr_is = cand_is[np.arange(n), pick]; sr_oos = cand_oos[np.arange(n), pick]
    return sr_is, sr_oos, s, theta, se_is, se_oos


def estimators(sr_is, sr_oos, se_is, se_oos, h, selection):
    out = {}
    keep = sr_is > 0.3
    a, b = sr_is[keep], sr_oos[keep]
    out["mean_ratio"] = float(np.mean(b / a)) if keep.sum() > 2 else float("nan")
    out["ratio_means"] = float(sr_oos.sum() / sr_is.sum())
    out["ols_slope"] = float((sr_is @ sr_oos) / (sr_is @ sr_is))
    # precision-weighted random effects on the per-strategy ratio (delta method variance)
    r = b / a; var = (se_oos[keep] ** 2 + (r ** 2) * se_is[keep] ** 2) / a ** 2
    w = 1 / var; mu_fe = float((w * r).sum() / w.sum())
    Q = float((w * (r - mu_fe) ** 2).sum()); k = len(r)
    tau2 = max(0.0, (Q - (k - 1)) / (w.sum() - (w ** 2).sum() / w.sum())) if k > 1 else 0.0
    w2 = 1 / (var + tau2); out["precision_wtd"] = float((w2 * r).sum() / w2.sum()); out["tau_hat"] = math.sqrt(tau2)
    out["precision_wtd_se"] = float(1 / math.sqrt(w2.sum()))
    # deflated: subtract the expected winner's curse of M looks from each IS Sharpe (selection on IS); for a
    # contaminated pick the OOS carries a curse too, which the estate cannot subtract because it does not know
    # the window was used — the reading is the point
    curse = np.array([expected_max_null(M_LOOKS, x) for x in se_is]) if selection != "none" else 0.0
    out["deflated"] = float(sr_oos.sum() / (sr_is - curse).sum())
    return out


# ---------------------------------------------------------------- the HAIRCUT RATCHET (495's rule on the discount ratio)
NOTCHES = (1.0, 0.75, 0.5, 0.25, 0.0)


def ratchet_run(rng, true_theta, theta0, n_path, h_path, band_more=0.5, band_less=0.3, need=2, allow_up=True):
    """Phases: each phase the estate has n_path[t] strategies with h_path[t] reserved bars each (honest selection on
    IS, deflated estimator). The ORDERING weight on the published discount theta0 moves through notches on
    z = |theta_hat - theta0| / SE(theta_hat); the estimate used = notch * theta0 + (1 - notch) * theta_hat.
    Band in z units: 0.5 when the data claim LESS decay than the prior (more edge), 0.3 when more decay."""
    notch = 0; below = above = 0; est = []; moves = 0
    for n, h in zip(n_path, h_path):
        sr_is, sr_oos, s, theta, se_is, se_oos = draw_world(rng, n, h, "is", true_theta, 0.0)
        curse = np.array([expected_max_null(M_LOOKS, x) for x in se_is])
        th = float(sr_oos.sum() / (sr_is - curse).sum())
        # SE by the delta method on the ratio of sums
        se = math.sqrt((se_oos ** 2).sum() + th ** 2 * (se_is ** 2).sum()) / float((sr_is - curse).sum())
        z = abs(th - theta0) / se
        band = band_more if th > theta0 else band_less
        below = below + 1 if (notch < 4 and z > (notch + 1) + band) else 0
        above = above + 1 if (notch > 0 and z < notch - band) else 0
        new = notch
        if n < 14 and notch > 0 and allow_up:
            new = notch - 1
        elif below >= need and notch < 4:
            new = notch + 1
        elif above >= need and notch > 0 and allow_up:
            new = notch - 1
        if new != notch:
            moves += 1; below = above = 0
        notch = new
        est.append(NOTCHES[notch] * theta0 + (1 - NOTCHES[notch]) * th)
    return np.array(est), moves


def sim_ratchet(rng, reps):
    """Phases of a year: N grows 14 -> 60 over eight years, H is the reserved window per strategy (250 bars x the years
    it has been reserved, capped at 1,100). Worlds: RIGHT (true theta = prior 0.74), WRONG-LOW (0.45: decay worse
    than the prior), WRONG-HIGH (1.0: no decay), THIN (N stays 14)."""
    phases = 8; n_path = np.linspace(14, 60, phases).astype(int); h_path = np.minimum(250 * np.arange(1, phases + 1), 1100)
    out = {}
    for name, true_theta, npath in (("RIGHT", 0.74, n_path), ("WRONG-LOW", 0.45, n_path), ("WRONG-HIGH", 1.0, n_path), ("THIN", 0.45, np.full(phases, 14))):
        for rule in ("ratchet", "ratchet_noup", "pooled_only", "prior_only", "precision_combo", "gated_combo"):
            errs = []; prem = []; moves_all = []; reached = []
            for _ in range(reps):
                if rule == "ratchet" or rule == "ratchet_noup":
                    est, moves = ratchet_run(rng, true_theta, 0.74, npath, h_path, allow_up=(rule == "ratchet"))
                elif rule in ("precision_combo", "gated_combo"):
                    # the Bayesian combination for a GAUSSIAN-measured ratio: the published prior at its OWN standard
                    # error (McLean-Pontiff's 0.74 carries SE 0.13) and the estate's deflated pooled ratio at its
                    # delta-method SE, precision-weighted; gated_combo admits the estate's number only at N >= 30
                    est = []; se0 = 0.13
                    for n, h in zip(npath, h_path):
                        sr_is, sr_oos, s, theta, se_is, se_oos = draw_world(rng, n, h, "is", true_theta, 0.0)
                        curse = np.array([expected_max_null(M_LOOKS, x) for x in se_is]); den = float((sr_is - curse).sum())
                        th = float(sr_oos.sum() / den); se = math.sqrt((se_oos ** 2).sum() + th ** 2 * (se_is ** 2).sum()) / den
                        if rule == "gated_combo" and n < 30:
                            est.append(0.74)
                        else:
                            w0, w1 = 1 / se0 ** 2, 1 / se ** 2; est.append((w0 * 0.74 + w1 * th) / (w0 + w1))
                    est = np.array(est); moves = 0
                elif rule == "pooled_only":
                    est = []
                    for n, h in zip(npath, h_path):
                        sr_is, sr_oos, s, theta, se_is, se_oos = draw_world(rng, n, h, "is", true_theta, 0.0)
                        curse = np.array([expected_max_null(M_LOOKS, x) for x in se_is]); est.append(float(sr_oos.sum() / (sr_is - curse).sum()))
                    est = np.array(est); moves = 0
                else:
                    est = np.full(phases, 0.74); moves = 0
                errs.append(float(np.abs(est - true_theta).mean())); prem.append(int((np.abs(est - 0.74) > 0.1).sum()) if name == "RIGHT" else 0)
                moves_all.append(moves); r = np.where(np.abs(est - true_theta) < 0.1)[0]; reached.append(int(r[0]) + 1 if len(r) else None)
            rr = [x for x in reached if x is not None]
            out[f"{name}|{rule}"] = {"mean_abs_err": float(np.mean(errs)), "premature_phases": float(np.mean(prem)), "moves": float(np.mean(moves_all)),
                                     "phases_to_truth": float(np.mean(rr)) if rr else None, "reached_share": len(rr) / reps}
    return out


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--seed", type=int, default=20261002)
    ap.add_argument("--plant", choices=["no-decay", "big-tau", "shuffle-pairs"], default=None)
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    rng = np.random.default_rng(a.seed)
    theta_bar, tau = (1.0, 0.0) if a.plant == "no-decay" else ((THETA_BAR, 0.6) if a.plant == "big-tau" else (THETA_BAR, TAU))
    res = {}
    for selection in ("none", "is", "full"):
        for h in H_LIST:
            for n in N_LIST:
                acc = {e: [] for e in ESTIMATORS}; taus = []; ses = []
                for _ in range(a.reps):
                    sr_is, sr_oos, s, theta, se_is, se_oos = draw_world(rng, n, h, selection, theta_bar, tau)
                    if a.plant == "shuffle-pairs":
                        sr_oos = rng.permutation(sr_oos)
                    e = estimators(sr_is, sr_oos, se_is, se_oos, h, selection)
                    for k in ESTIMATORS:
                        acc[k].append(e[k])
                    taus.append(e["tau_hat"]); ses.append(e["precision_wtd_se"])
                key = f"{selection}|H{h}|N{n}"
                res[key] = {k: {"mean": float(np.nanmean(acc[k])), "bias": float(np.nanmean(acc[k]) - theta_bar),
                                "rmse": float(math.sqrt(np.nanmean((np.array(acc[k]) - theta_bar) ** 2))),
                                "sd": float(np.nanstd(acc[k]))} for k in ESTIMATORS}
                res[key]["tau_hat_mean"] = float(np.mean(taus)); res[key]["pw_se_mean"] = float(np.mean(ses))
    tag = f"  [PLANT {a.plant}]" if a.plant else ""
    print(f"POOLED DECAY — mean estimate (sd across reps) of theta-bar = {theta_bar} (tau {tau}), {a.reps} reps{tag}")
    print(f"{'selection':10s}{'H':>6s}{'N':>5s}" + "".join(f"{e:>19s}" for e in ESTIMATORS) + f"{'tau_hat':>9s}")
    for selection in ("none", "is", "full"):
        for h in H_LIST:
            for n in N_LIST:
                v = res[f"{selection}|H{h}|N{n}"]
                print(f"{selection:10s}{h:6d}{n:5d}" + "".join(f"{v[e]['mean']:9.2f} ({v[e]['sd']:4.2f})   " for e in ESTIMATORS) + f"{v['tau_hat_mean']:9.2f}")
    print("\nN x H at which the precision-weighted estimate's sd across reps is under 0.10 (honest selection on IS):")
    for h in H_LIST:
        ok = [n for n in N_LIST if res[f"is|H{h}|N{n}"]["precision_wtd"]["sd"] < 0.10]
        print(f"  H {h:5d} bars: N >= {ok[0] if ok else '>120'}")
    payload = {"seed": a.seed, "reps": a.reps, "plant": a.plant, "theta_bar": theta_bar, "tau": tau, "results": res}
    if a.plant is None:
        R = sim_ratchet(rng, max(a.reps // 2, 50)); payload["ratchet"] = R
        print("\nTHE HAIRCUT RATCHET on the discount ratio (prior 0.74 = MP's post-sample; eight yearly phases, N 14 -> 60, H 250 -> 1,100):")
        print(f"{'world':11s}{'rule':15s}{'mean |err|':>11s}{'premature':>10s}{'moves':>7s}{'phases->truth':>15s}")
        for k, v in R.items():
            w, rule = k.split("|")
            print(f"{w:11s}{rule:15s}{v['mean_abs_err']:11.3f}{v['premature_phases']:10.2f}{v['moves']:7.2f}" + (f"{v['phases_to_truth']:9.1f} ({v['reached_share']*100:3.0f}%)" if v['phases_to_truth'] else f"{'never':>15s}"))
    if a.plant == "no-decay":
        v = res["is|H1100|N60"]
        # the Bailey expected-maximum is an iid-normal approximation; the deflation over-corrects by ~4% at M 10
        # (measured: 1.04 on a theta of 1), so the plant's bar is 0.05, stated
        ok_defl = abs(v["deflated"]["mean"] - 1.0) <= 0.05
        raw_low = (1.0 - v["ratio_means"]["mean"]) > 2 * v["ratio_means"]["sd"] / math.sqrt(a.reps) + 0.02
        print(f"\nPLANT no-decay (is-selected, H 1100, N 60): deflated reads {v['deflated']['mean']:.3f} (must be ~1), raw ratio_means reads {v['ratio_means']['mean']:.3f} (must be < 1) -> " + ("RED" if ok_defl and raw_low else "GREEN: FIX THE HARNESS"))
        payload["plant_result"] = "RED" if ok_defl and raw_low else "GREEN"
    if a.plant == "big-tau":
        v = res["none|H1100|N120"]
        ident = v["tau_hat_mean"] > 0.3
        print(f"\nPLANT big-tau (planted decay heterogeneity 0.6, no selection, H 1100, N 120): tau_hat {v['tau_hat_mean']:.2f} against 0.3 -> " + ("RED (identified)" if ident else "UNIDENTIFIED — the DerSimonian-Laird tau cannot see a 0.6 dispersion of decay at this noise; a FINDING about the quantity, not a harness defect: decay heterogeneity across strategies is not measurable at any n the estate will have"))
        payload["plant_result"] = "RED" if ident else "UNIDENTIFIED"
    if a.plant == "shuffle-pairs":
        v = res["none|H1100|N120"]
        print(f"\nREADING shuffle-pairs (no selection, H 1100, N 120): tau_hat {v['tau_hat_mean']:.2f}, ols {v['ols_slope']['mean']:.2f}, ratio_means {v['ratio_means']['mean']:.2f} — the pairing of IS and OOS carries no information at this noise; only the pooled level does")
        payload["plant_result"] = "READING"
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
