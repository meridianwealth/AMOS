r"""Planted-control test of the TWO-WAY RATCHET on the published prior — the add-on to 486's rule
after the prior/shrinkage papers were read in full (ledger addendum of 2026-10-02).

    python scripts/mc_prior_ratchet.py [--reps 200] [--artifact artifacts/mc_prior_ratchet.json]
    python scripts/mc_prior_ratchet.py --plant shuffle      (must go RED: ordering collapses for every rule)

WHY (Hussain, 2026-10-02): "research, triangulate and use a two way ratchet and then only
propose an add on to the recommendation above."

WHAT THE READING CORRECTED IN 486 (readers A/B/C, reports under artifacts/reading_reports/REPORT3_*)
  - the homogeneity GATE is an invention: no paper gates borrowing on a test; Jones-Shanken call
    a prior that refuses to pool until a test rejects "dogmatic", and it is sign-wrong when the
    cells are genuinely alike. On the estate's OWN ledger (14,336 looks) the gate passes on the
    screen's BIAS (chi-square p ~ 0; pass rate drifting 0.55 -> 0.93 -> 0.70 by month), and the
    486 rule's weight on the published component falls to 0.00 by phase 6-7 and never returns.
  - the mixture weight (Schmidli 2014; Harvey-Liu 2018 eq. D.3) is already two-way and continuous;
    Schmidli's vague weight is 0.1 (486 used 0.2, unsourced).
  - a geometric discount SATURATES (N <= 1/(1-gamma); Garivier-Moulines p.8) so the prior's share
    floors invisibly; the sliding window is tighter and bias-free (their Remark 9).
  - no paper carries hysteresis: a notched ratchet is a DECISION rule, pre-committed (Jones-Shanken
    p.515), with a stated loss (Morris p.54) — proven here by simulation, not by citation.
  - Harvey-Liu: shrink "edge found" harder than "no edge" (p.2526) — the band is asymmetric.

THE WORLDS. 486's six (RIGHT, WRONG, COIN, STREAK, CLUSTERED, DRIFT) plus four that test the UP
direction and the calibration leg:
  BIASED-COIN      the screen is the estate's coin at the LEDGER's own per-cell pass rates (crypto
                   0.63-0.97, equity 0.46-0.83, fx 0.65-0.84 — measured 2026-10-02): heterogeneous
                   but uninformative; the calibration check reads the coin's false-pass rate
  COIN-LATE        measured screens for 8 phases, then the screen degrades into the biased coin
  THIN             a RIGHT prior; phases 1-5 a +0.3 burst on half the cells (misleading evidence),
                   then 2 looks per cell a phase from phase 6 with the truth back at p0 (the loop
                   starved after a streak) — the prior should regain its weight
  WRONG-THEN-RIGHT the true rate departs from a RIGHT prior by +0.3 on half the cells for phases
                   1-8 and returns to the published value from phase 9

THE CALIBRATION CHECK. Each phase the screen is re-measured on 40 planted nulls (the 464-475
harnesses); a measured false-pass above 0.15 (a priori: 0.05 + 3 SE over 40) FAILS the phase and
its looks are QUARANTINED — not evidence. Under measured screens the check reads 0.05.

THE RULES
  disc486         486's rule as shipped: homogeneity guard, mixture 0.2, Kish counts, 0.9 discount
  mix_gateless    the continuous mixture, vague 0.1, cumulative counts, no gate, no discount
  window10        mix_gateless on the last 10 phases only (the window; a priori = 486's ~200 looks)
  calib_window10  window10 with quarantined phases dropped
  ratchet         THE ADD-ON: a DECISION layer over calib_window10. The STANDARDISED DISCREPANCY
                  z = |data mean - p0| / own standard error (the classical test of p = p0; Hobbs's
                  v0 term in the denominator capped z near 3.3 for a prior wrong by 0.3 and left the
                  last notch unreachable — first draft, measured, dropped) read at phase ends only
                  moves an ORDERING weight on the published
                  component through notches {1, 3/4, 1/2, 1/4, 0}: the target notch is one per unit
                  of z (full prior below z 1, no prior above z 4); DOWN one notch when z exceeds the
                  next notch's threshold by the band at TWO consecutive phase ends; UP one notch
                  when z is under the current threshold by the band at two consecutive phase ends,
                  OR effective looks in the window < 30 (one notch per phase), OR the calibration
                  check fails (-> full prior at once). Band 0.5 z for a move that claims MORE edge
                  than the prior, 0.3 z for a move that claims less (Harvey-Liu's asymmetry).
                  WHY NOT THE MIXTURE WEIGHT: measured here, Schmidli's weight with a Beta(1,1)
                  vague component reads 0.20 under a decisive conflict (data 0.25 vs prior 0.55 over
                  200 looks, z ~ 10) — the mixture MEAN decides by conjugacy, the weight barely
                  moves; a notch keyed on it stalled at 3/4 (first draft, kept on record).
  ratchet_noup    PLANT: the ratchet that never clicks up — must lose on COIN-LATE and THIN
  ratchet_band0   PLANT: bands 0, one phase end — must CHATTER
  estimate = notch * p0 + (1 - notch) * window data mean

SCORE per world: ordering quality (Spearman vs TRUE p over the 12 cells; under the coins the
order that matters is the one the prior carried); premature moves from a RIGHT prior; phases to
truth (WRONG, DRIFT); RETURN time — first phase after the change at which every cell is back
within 0.05 of p0 (WRONG-THEN-RIGHT from phase 9; COIN-LATE from phase 9); CHATTER — notch
changes per cell per run; the prior's share at phase 20.

PLANT: --plant shuffle — true p shuffled across cells at scoring; every rule must collapse.
DETERMINISM: one seed; nothing reads the clock.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from scipy.special import betaln
from scipy.stats import norm, spearmanr

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.mc_prior_update import N_CELLS, PHASES, LOOKS, TRUE_P, homogeneity_p  # noqa: E402

WORLDS = ("RIGHT", "WRONG", "COIN", "STREAK", "CLUSTERED", "DRIFT", "BIASED-COIN", "COIN-LATE", "THIN", "WRONG-THEN-RIGHT")
RULES = ("static", "disc486", "mix_gateless", "window10", "calib_window10", "ratchet", "ratchet_noup", "ratchet_band0")
# the ledger's own per-cell screen pass rates, 2026-10-02 (crypto, equity, fx x shapes) — the biased coin
LEDGER_COIN = np.array([0.93, 0.97, 0.63, 0.93, 0.72, 0.80, 0.45, 0.48, 0.78, 0.46, 0.75, 0.83])
NOTCHES = (1.0, 0.75, 0.5, 0.25, 0.0)
N_CALIB, CALIB_FAIL = 40, 0.15
WINDOW = 10
N0_PUB = 30


def world(rng, name):
    p0 = TRUE_P.copy(); p = np.tile(TRUE_P, (PHASES, 1)); n_looks = np.full(PHASES, LOOKS)
    coin = np.zeros(PHASES, bool); rho = 0.0
    if name == "WRONG":
        p0 = np.clip(TRUE_P + np.where(np.arange(N_CELLS) % 2 == 0, 0.3, -0.3) * (np.arange(N_CELLS) < 6), 0.02, 0.9)
    if name == "COIN":
        p[:] = 0.5; coin[:] = True
    if name == "BIASED-COIN":
        p[:] = LEDGER_COIN; coin[:] = True
    if name == "COIN-LATE":
        p[8:] = LEDGER_COIN; coin[8:] = True
    if name == "THIN":
        # a RIGHT prior; phases 1-5 the true rate bursts +0.3 on half the cells (misleading evidence), then the
        # loop starves: 2 looks a phase from phase 6 while the truth is back at the published value
        p[:5] = np.clip(TRUE_P + 0.3 * (np.arange(N_CELLS) % 2 == 0), 0.02, 0.9); n_looks[5:] = 2
    if name == "WRONG-THEN-RIGHT":
        p[:8] = np.clip(TRUE_P + 0.3 * (np.arange(N_CELLS) % 2 == 0), 0.02, 0.9)
    if name == "DRIFT":
        p[10:, 0] = 0.05
    if name == "CLUSTERED":
        rho = 0.3
    looks = np.full((PHASES, N_CELLS, LOOKS), np.nan)
    for t in range(PHASES):
        m = n_looks[t]
        for c in range(N_CELLS):
            if rho > 0:
                z = np.repeat(rng.standard_normal(m // 6 + 1), 6)[:m]; e = rng.standard_normal(m)
                lat = math.sqrt(rho) * z + math.sqrt(1 - rho) * e
                looks[t, c, :m] = (norm.cdf(lat) < p[t, c]).astype(float)
            else:
                looks[t, c, :m] = (rng.random(m) < p[t, c]).astype(float)
    if name == "STREAK":
        looks[0, 5, :10] = np.array([1, 1, 0, 1, 1, 0, 1, 0, 1, 0], dtype=float)
    # the calibration stream: 40 planted nulls a phase; a coin passes them at its own rate
    calib_rate = np.where(coin, np.where(coin, LEDGER_COIN.mean() if name != "COIN" else 0.5, 0.05), 0.05)
    calib_fp = rng.binomial(N_CALIB, calib_rate) / N_CALIB
    calib_ok = calib_fp <= CALIB_FAIL
    truth = p.copy()
    if name in ("COIN", "BIASED-COIN"):
        truth[:] = TRUE_P                   # the order that matters under a coin is the real one the prior carried
    if name == "COIN-LATE":
        truth[8:] = TRUE_P
    return p0, looks, truth, calib_ok, n_looks


def mix_weight(k, n, p0, n0=N0_PUB, eps=0.1):
    """Schmidli / Harvey-Liu (D.3): posterior weight on the published component, Beta-Binomial marginals."""
    a1, b1 = n0 * p0, n0 * (1 - p0)
    lm1 = betaln(a1 + k, b1 + n - k) - betaln(a1, b1)
    lm2 = betaln(1 + k, 1 + n - k) - betaln(1, 1)
    w1 = (1 - eps) * np.exp(lm1); w2 = eps * np.exp(lm2)
    w = w1 / (w1 + w2)
    mean = w * (a1 + k) / (a1 + b1 + n) + (1 - w) * (1 + k) / (2 + n)
    return mean, w


def run_rules(p0, looks, calib_ok, clustered):
    est = {r: np.zeros((PHASES, N_CELLS)) for r in RULES}
    chatter = {r: np.zeros(N_CELLS) for r in RULES}
    deff = (1 + 5 * 0.3) if clustered else 1.0
    kt_all = np.nansum(looks, axis=2); nt_all = np.sum(~np.isnan(looks), axis=2).astype(float)
    # 486 as shipped
    k_disc = np.zeros(N_CELLS); n_disc = np.zeros(N_CELLS)
    # ratchet state
    notch = {r: np.zeros(N_CELLS, dtype=int) for r in ("ratchet", "ratchet_noup", "ratchet_band0")}
    below = {r: np.zeros(N_CELLS, dtype=int) for r in notch}; above = {r: np.zeros(N_CELLS, dtype=int) for r in notch}
    for t in range(PHASES):
        kt, nt = kt_all[t], nt_all[t]
        est["static"][t] = p0
        # disc486: guard on discounted Kish counts, mixture 0.2, discount 0.9 — exactly 486's "discounted" rule
        k_disc = 0.9 * k_disc + kt; n_disc = 0.9 * n_disc + nt
        kd, nd = k_disc / deff, n_disc / deff
        informative = homogeneity_p(kd, nd) < 0.05 if nd.sum() > 0 else False
        est["disc486"][t] = mix_weight(kd, nd, p0, eps=0.2)[0] if informative else p0
        # gateless cumulative mixture 0.1
        K, N = kt_all[: t + 1].sum(0) / deff, nt_all[: t + 1].sum(0) / deff
        est["mix_gateless"][t] = mix_weight(K, N, p0)[0]
        # window 10
        lo = max(0, t + 1 - WINDOW)
        Kw, Nw = kt_all[lo: t + 1].sum(0) / deff, nt_all[lo: t + 1].sum(0) / deff
        est["window10"][t] = mix_weight(Kw, Nw, p0)[0]
        # calibrated window: quarantined phases dropped
        ok = calib_ok[lo: t + 1]
        Kc = (kt_all[lo: t + 1][ok].sum(0) / deff) if ok.any() else np.zeros(N_CELLS)
        Nc = (nt_all[lo: t + 1][ok].sum(0) / deff) if ok.any() else np.zeros(N_CELLS)
        mean_c, w_c = mix_weight(Kc, Nc, p0)
        est["calib_window10"][t] = mean_c
        data_mean = (1 + Kc) / (2 + Nc)
        # Hobbs eq. 5's object: the discrepancy against its own noise floor — own-data variance plus the published
        # component's variance (worth N0_PUB looks). z is the standardised discrepancy; the mixture weight w is NOT used
        # to drive the notch because with a Beta(1,1) vague component it reads 0.20 under a decisive conflict (z ~ 10,
        # 200 looks) — the mixture MEAN decides by conjugacy, the weight barely moves (measured, docstring).
        # z against the OWN standard error only (the classical test of p = p0): the published value is a point the
        # ratchet weighs, not a quantity with its own variance — adding p0(1-p0)/30 to the denominator (Hobbs's v0,
        # the first draft) caps z near 3.3 for a prior wrong by 0.3 and leaves the last notch unreachable (measured)
        var_own = np.maximum(data_mean * (1 - data_mean), 0.01) / np.maximum(Nc, 1.0)
        z = np.abs(data_mean - p0) / np.sqrt(var_own)
        for r in notch:
            band_more, band_less, need = (0.5, 0.3, 2) if r != "ratchet_band0" else (0.0, 0.0, 1)
            allow_up = r != "ratchet_noup"
            for c in range(N_CELLS):
                i = notch[r][c]
                band = band_more if data_mean[c] > p0[c] else band_less
                # target notch from z: 0 (full prior) below 1, then one notch per unit of z, floor at 4 (no prior)
                # the band is the hysteresis: the target must be beyond the next notch by `band` in z units
                down_ok = i < len(NOTCHES) - 1 and z[c] > (i + 1) + band
                up_ok = i > 0 and z[c] < i - band
                below[r][c] = below[r][c] + 1 if down_ok else 0
                above[r][c] = above[r][c] + 1 if up_ok else 0
                new = i
                if not calib_ok[t] and allow_up:
                    new = 0
                elif Nc[c] < 30 and i > 0 and allow_up:
                    new = i - 1
                elif below[r][c] >= need and i < len(NOTCHES) - 1:
                    new = i + 1
                elif above[r][c] >= need and i > 0 and allow_up:
                    new = i - 1
                if new != i:
                    chatter[r][c] += 1; below[r][c] = 0; above[r][c] = 0
                notch[r][c] = new
            nw = np.array([NOTCHES[i] for i in notch[r]])
            est[r][t] = nw * p0 + (1 - nw) * data_mean
    return est, chatter


def score(est, chatter, truth, p0, wname, perm=None):
    out = {}
    for r, E in est.items():
        q = []; prem = 0; to_truth = None; ret = None
        for t in range(PHASES):
            tr = truth[t] if perm is None else truth[t][perm]
            rho = spearmanr(E[t], tr).correlation; q.append(0.0 if np.isnan(rho) else rho)
            if wname in ("RIGHT", "STREAK") and np.any(np.abs(E[t] - p0) > 0.1):
                prem += 1
            if to_truth is None and wname in ("WRONG", "DRIFT") and np.all(np.abs(E[t] - truth[t]) < 0.05):
                to_truth = t + 1
            if ret is None and wname in ("WRONG-THEN-RIGHT", "COIN-LATE") and t >= 8 and np.all(np.abs(E[t] - p0) < 0.05):
                ret = t + 1 - 8
            if ret is None and wname == "THIN" and t >= 5 and np.all(np.abs(E[t] - p0) < 0.05):
                ret = t + 1 - 5
        share = float(np.mean(np.abs(E[-1] - p0) < 1e-9)) if r == "static" else None
        out[r] = {"ordering_mean": float(np.mean(q)), "ordering_last": float(q[-1]), "ordering_post": float(np.mean(q[8:])),
                  "premature_phases": prem, "phases_to_truth": to_truth, "return_phases": ret,
                  "chatter": float(chatter[r].mean()) if r in chatter and r.startswith("ratchet") else None,
                  "abs_err_last": float(np.abs(E[-1] - truth[-1]).mean())}
    return out


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--seed", type=int, default=20261002)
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
            p0, looks, truth, calib_ok, _ = world(rng, w)
            est, chat = run_rules(p0, looks, calib_ok, w == "CLUSTERED")
            perm = rng.permutation(N_CELLS) if a.plant == "shuffle" else None
            sc = score(est, chat, truth, p0, w, perm)
            for r in RULES:
                acc[r].append(sc[r])
        res[w] = {}
        for r in RULES:
            res[w][r] = {}
            for kk in acc[r][0]:
                vals = [x[kk] for x in acc[r] if x[kk] is not None]
                res[w][r][kk] = float(np.mean(vals)) if vals else None
            res[w][r]["reached_share"] = float(np.mean([x["phases_to_truth"] is not None for x in acc[r]]))
            res[w][r]["returned_share"] = float(np.mean([x["return_phases"] is not None for x in acc[r]]))
    tag = f"  [PLANT {a.plant}]" if a.plant else ""
    print(f"TWO-WAY RATCHET — ordering quality (mean over 20 phases / phases 9-20), {a.reps} reps{tag}")
    print(f"{'rule':16s}" + "".join(f"{w[:12]:>13s}" for w in WORLDS))
    for r in RULES:
        print(f"{r:16s}" + "".join(f"{res[w][r]['ordering_mean']:6.2f}/{res[w][r]['ordering_post']:5.2f} " for w in WORLDS))
    print(f"\n{'rule':16s}{'prem(RIGHT)':>12s}{'->truth WRONG':>15s}{'->truth DRIFT':>15s}{'RETURN W-T-R':>14s}{'RETURN THIN':>14s}{'RETURN COIN-LATE':>18s}{'chatter WRONG':>14s}{'chatter RIGHT':>14s}{'chatter DRIFT':>14s}")
    for r in RULES:
        g = lambda w, k: (res[w][r][k] if res[w][r][k] is not None else float("nan"))
        print(f"{r:16s}{g('RIGHT','premature_phases'):12.1f}"
              f"{g('WRONG','phases_to_truth'):9.1f} ({res['WRONG'][r]['reached_share']*100:3.0f}%)"
              f"{g('DRIFT','phases_to_truth'):9.1f} ({res['DRIFT'][r]['reached_share']*100:3.0f}%)"
              f"{g('WRONG-THEN-RIGHT','return_phases'):8.1f} ({res['WRONG-THEN-RIGHT'][r]['returned_share']*100:3.0f}%)"
              f"{g('THIN','return_phases'):8.1f} ({res['THIN'][r]['returned_share']*100:3.0f}%)"
              f"{g('COIN-LATE','return_phases'):12.1f} ({res['COIN-LATE'][r]['returned_share']*100:3.0f}%)"
              f"{g('WRONG','chatter'):14.2f}{g('RIGHT','chatter'):14.2f}{g('DRIFT','chatter'):14.2f}")
    payload = {"seed": a.seed, "reps": a.reps, "plant": a.plant, "results": res}
    if a.plant == "shuffle":
        worst = max(abs(res[w][r]["ordering_mean"]) for w in WORLDS for r in RULES if r != "static")
        red = worst < 0.15
        print(f"\nPLANT shuffle: largest |ordering| under shuffled truth {worst:.2f} -> " + ("RED (the harness measures the truth)" if red else "GREEN: FIX THE HARNESS"))
        payload["plant_result"] = "RED" if red else "GREEN"
    else:
        # the two harness plants inside the rule set
        noup_loses = (res["THIN"]["ratchet_noup"]["returned_share"] < res["THIN"]["ratchet"]["returned_share"] - 0.2) or \
                     (res["WRONG-THEN-RIGHT"]["ratchet_noup"]["returned_share"] < res["WRONG-THEN-RIGHT"]["ratchet"]["returned_share"] - 0.2)
        band0_chatters = res["WRONG"]["ratchet_band0"]["chatter"] > 1.5 * res["WRONG"]["ratchet"]["chatter"] + 0.5
        print(f"\nPLANT never-up: returns to a RIGHT prior less often than the ratchet by >20 points on THIN or WRONG-THEN-RIGHT -> " + ("RED" if noup_loses else "GREEN: FIX THE HARNESS"))
        print(f"PLANT band-0: chatters more than 1.5x the ratchet (+0.5) on WRONG -> " + ("RED" if band0_chatters else "GREEN: FIX THE HARNESS"))
        payload["plant_noup"] = "RED" if noup_loses else "GREEN"; payload["plant_band0"] = "RED" if band0_chatters else "GREEN"
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
