r"""Break tests, by simulation, of claims from the per-shape SCREEN papers (reading batch 2)
that the shape harnesses (addenda 464, 469, 475) had not put on planted controls.

    python scripts/mc_reading_breaks2.py [--reps 300] [--artifact artifacts/mc_reading_breaks2.json]
    python scripts/mc_reading_breaks2.py --sections A,B,C,D

WHY (Hussain, 2026-10-02): "downloaded new articles to the folder for screening by shape
research. do proper research and break test it. then propose and add onto the previous
recommendation." The external half is the readers' reports on the 14 papers; this is the
simulation half.

A. REVERSAL DECOMPOSITION (Da, Liu & Schaumburg 2011, NY Fed SR 513). Their claim: short-
   term reversal is the sum of a LIQUIDITY component (price pressure that reverts) and an
   INFORMATION component (news that does not); the profit lives in the first. Our oscillator
   screen (475) reads closes only. Sim: a world where every large move is either a liquidity
   shock (reverts over the next 1–5 bars) or news (persists), marked by a latent that a
   volume series reveals; the RSI rule's screen unconditioned vs conditioned on the volume
   mark; the bid-ask BOUNCE break beside both. If conditioning adds power, the oscillator
   shape needs a volume input the estate's close-only data gate waives.
B. AMIHUD-HURVICH (2004) with THEIR standard error (eq 10: SE^c = sqrt{(phi^c)^2 (1+3/n+9/n^2)^2
   SE(rho)^2 + SE(beta^c)^2}) against the plain OLS SE that 469's arm used, and KOSTAKIS-
   MAGDALINOS-STAMATOGIANNIS IVX (2015) with the finite-sample intercept term n zbar^2 Omega_FM
   that 475's arm omitted, on 469's predictive world (AR(1) predictor, innovation correlation
   delta). The Campbell-Yogo pretest proper (DF-GLS confidence interval for c against their
   Table 1) is NOT built here: it needs their tabulated regions, which the reader transcribed as
   a procedure and not as numbers; recorded as open in the addendum.
C. DANIEL-MOSKOWITZ (2016), LONG-ONLY TRANSPOSITION. Reader D: their crash is the SHORT leg of
   WML in the rebound after a bear state (I_B: trailing 24-month market return < 0) with high
   variance (126-day); the fix is w* = (1/2 lambda) mu/sigma^2 with mu forecast from the state.
   A long-only follower has no short leg: its exposure to the same episode is being FLAT in
   the rebound. Sim: BEAR-REBOUND world (250-bar decline, 120-bar rebound, both at 2x variance)
   beside a NULL whose panic has 2x variance and zero drift (a true null for a direction test;
   the first draft's null carried the drift and read 33% false in panic). Measured: the
   follower's shortfall vs HOLD in the rebound and in calm, the ex-ante state's hit rate on the
   rebound bars, and the Sharpe of hold / follower / state-gated follower (the long-only form of
   w*: zero weight in the state, one outside it).
D. LOW-VOLATILITY: is "Sharpe decreasing in volatility" (475's planted world) separable
   from "heterogeneous betas on one priced factor" (Frazzini-Pedersen) by the managed-on-
   unmanaged alpha screen? Sim: BETA-ONLY-PREMIUM world (names differ only in beta to a
   factor with positive drift; no idiosyncratic premium): the low-vol tercile's alpha on the
   universe basket and the inverse-vol basket's alpha must read ZERO (the factor prices
   them), while 475's LOWVOL-PREMIUM world reads positive. If the screen cannot tell them
   apart, the low-vol shape is reading beta, which Novy-Marx says is most of it.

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

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import scripts.plant_strategies as ps  # noqa: E402
from scripts.mc_edge_screen_shapes3 import rsi_pos, pt_p, frame, on_off, nw_t_alpha, WARM  # noqa: E402

ANN = 252.0
N = 3300


# ---------------------------------------------------------------- A
def reversal_world(rng, bases, kind):
    """Returns r (closes), vol (a volume mark), and the latent shock flags."""
    base = bases[rng.integers(0, len(bases))]; sigma = float(base.std())
    r = ps._boot(rng, base, N); r = r / r.std() * sigma
    vol = np.exp(0.3 * rng.standard_normal(N))                      # baseline volume
    shock = np.zeros(N, bool); news = np.zeros(N, bool)
    p_event = 0.04
    for t in range(1, N - 6):
        u = rng.random()
        if u < p_event / 2:
            # LIQUIDITY shock: a 3-sigma move that reverts 60% over the next 3 bars
            s = rng.choice([-1, 1]) * 3 * sigma; r[t] += s; r[t + 1:t + 4] -= 0.6 * s / 3
            vol[t] *= 3.0; shock[t] = True
        elif u < p_event:
            # NEWS: a 3-sigma move that persists (no reversal)
            s = rng.choice([-1, 1]) * 3 * sigma; r[t] += s; vol[t] *= 3.0; news[t] = True
    if kind == "NULL":
        # same volume marks, no reversal and no persistence: the large moves are pure noise
        r = ps._boot(rng, base, N); r = r / r.std() * sigma
        for t in np.where(shock | news)[0]:
            vol[t] *= 1.0
    if kind == "BOUNCE":
        true_px = 100.0 * np.exp(np.cumsum(ps._boot(rng, base, N) / base.std() * sigma))
        side = rng.choice([-1.0, 1.0], N); obs = true_px * (1 + side * 0.006 / 2)
        r = np.diff(np.log(obs), prepend=math.log(obs[0])); r[0] = 0.0
    return r, vol, shock, news


def reversal_screens(r, vol, rng):
    px = 100.0 * np.exp(np.cumsum(r))
    pos = rsi_pos(px, 14, 30, 70)
    rr, pp = frame(r, pos)
    uncond = pt_p(rr, pp) < 0.05
    # volume-conditioned: only hold an RSI entry that was triggered on a high-volume bar
    hi = vol > np.quantile(vol, 0.9)
    gated = np.zeros(N); p = 0
    for i in range(1, N):
        if pos[i] and not pos[i - 1]:
            p = 1 if hi[i] else 0
        elif not pos[i]:
            p = 0
        gated[i] = p
    rr2, pp2 = frame(r, gated)
    cond = pt_p(rr2, pp2) < 0.05 if (pp2 > 0).sum() > 20 else False
    # the decomposition read directly: mean next-3-bar return after high-volume down moves
    d_idx = np.where(hi[:-4] & (r[:-4] < -2 * r.std()))[0]
    rev = float(np.mean([r[i + 1:i + 4].sum() for i in d_idx])) if len(d_idx) > 10 else 0.0
    t_rev = rev / (r.std() * math.sqrt(3) / math.sqrt(max(len(d_idx), 1))) if len(d_idx) > 10 else 0.0
    # the same post-shock read with a CLOSE-ONLY shock mark (|r| > 2 sigma, no volume): is volume required?
    d2 = np.where(r[:-4] < -2 * r.std())[0]
    rev2 = float(np.mean([r[i + 1:i + 4].sum() for i in d2])) if len(d2) > 10 else 0.0
    t_rev2 = rev2 / (r.std() * math.sqrt(3) / math.sqrt(max(len(d2), 1))) if len(d2) > 10 else 0.0
    return {"rsi_pt_uncond": bool(uncond), "rsi_pt_volume_gated": bool(cond),
            "post_shock_reversal_t2_volume_mark": bool(t_rev >= 2.0), "post_shock_reversal_t2_close_only": bool(t_rev2 >= 2.0)}


def sim_reversal(rng, bases, reps):
    out = {}
    for kind in ("NULL", "MIXED", "BOUNCE"):
        c = {}
        for _ in range(reps):
            r, vol, shock, news = reversal_world(rng, bases, kind)
            f = reversal_screens(r, vol, rng)
            for k, v in f.items():
                c[k] = c.get(k, 0) + v
        out[kind] = {k: v / reps for k, v in c.items()}
    return out


# ---------------------------------------------------------------- D
def lowvol_world(rng, bases, kind, n_names=20):
    F, sF = ps._boot(rng, bases[rng.integers(0, len(bases))], N), None; F = F / F.std()
    vols = np.linspace(0.5, 2.0, n_names); R = np.empty((N, n_names))
    if kind == "BETA-ONLY-PREMIUM":
        F = F + 0.7 / math.sqrt(ANN)                                  # one priced factor
        betas = np.linspace(0.5, 1.5, n_names)
    else:
        betas = np.ones(n_names)
    for i in range(n_names):
        e, s = ps._boot(rng, bases[rng.integers(0, len(bases))], N), None
        e = e / e.std(); si = 0.01 * vols[i]
        R[:, i] = si * (math.sqrt(0.3) * betas[i] * F + math.sqrt(0.7) * e)
        if kind == "LOWVOL-PREMIUM":
            R[:, i] += (0.9 - 0.8 * (i / (n_names - 1))) * si / math.sqrt(ANN)
    return R, vols


def lowvol_screens(R):
    T, n = R.shape; W = 60
    V = np.sqrt(np.stack([np.concatenate([np.full(W - 1, np.nan), np.convolve(R[:, i] ** 2, np.ones(W) / W, "valid")]) for i in range(n)], 1))
    Wt = 1.0 / np.maximum(V, 1e-12); Wt = Wt / np.nansum(Wt, 1, keepdims=True); Wt = np.concatenate([np.full((1, n), np.nan), Wt[:-1]])
    iv = np.nansum(Wt * R, 1)[WARM:]; ew = R.mean(1)[WARM:]
    low = R[WARM:, np.argsort(np.nanmean(V[WARM:], 0))[: n // 3]].mean(1)
    # alpha on the equal-weight universe (475's reading) and on the FACTOR itself (the beta-adjusted reading)
    return {"lowtercile_alpha_on_ew_t2": bool(nw_t_alpha(low, ew) >= 2.0), "ivbasket_alpha_on_ew_t2": bool(nw_t_alpha(iv, ew) >= 2.0)}


def sim_lowvol(rng, bases, reps):
    out = {}
    for kind in ("NULL", "LOWVOL-PREMIUM", "BETA-ONLY-PREMIUM"):
        c = {}
        for _ in range(reps):
            R, _ = lowvol_world(rng, bases, kind); f = lowvol_screens(R)
            for k, v in f.items():
                c[k] = c.get(k, 0) + v
        out[kind] = {k: v / reps for k, v in c.items()}
    return out


# ---------------------------------------------------------------- B (filled from reader B's transcriptions)
from scipy.signal import lfilter  # noqa: E402


def predictive_world(rng, bases, rho, delta, edge, n=N):
    """469's world: x AR(1) with innovation correlation delta to the return innovation; iid real-tailed noise."""
    base = bases[rng.integers(0, len(bases))]; sigma = float(base.std())
    e_r = rng.choice(base, n, replace=True) / sigma
    e_x = delta * e_r + math.sqrt(1 - delta ** 2) * rng.standard_normal(n)
    x = lfilter([1.0], [1.0, -rho], np.concatenate([[0.0], e_x[1:]]))
    beta = math.sqrt(0.002 / (1 - 0.002) * (1 - rho ** 2)) if edge else 0.0
    r = sigma * (beta * np.concatenate([[0.0], x[:-1]]) + e_r)
    return r, x


def ah_tests(r, x):
    """Amihud-Hurvich 2004 exactly: rho_c (eq 7), theta_c, v_c (eq 6), augmented OLS, SE^c (eq 10). Returns (t_ols_se, t_ah_se)."""
    y = r[1:]; xl = x[:-1]; xt = x[1:]; n = len(y)
    X1 = np.column_stack([np.ones(n), xl]); b1, *_ = np.linalg.lstsq(X1, xt, rcond=None)
    rho_hat = float(b1[1]); e1 = xt - X1 @ b1; s2_1 = float(e1 @ e1) / (n - 2)
    se_rho = math.sqrt(s2_1 * np.linalg.inv(X1.T @ X1)[1, 1])
    rho_c = rho_hat + (1 + 3 * rho_hat) / n + 3 * (1 + 3 * rho_hat) / n ** 2
    theta_c = (1 - rho_c) * x[1:].mean()
    v_c = xt - theta_c - rho_c * xl
    X = np.column_stack([np.ones(n), xl, v_c]); XtX_inv = np.linalg.inv(X.T @ X); b = XtX_inv @ X.T @ y
    e = y - X @ b; s2 = float(e @ e) / (n - 3)
    se_beta_ols = math.sqrt(s2 * XtX_inv[1, 1]); phi_c = float(b[2])
    se_c = math.sqrt(phi_c ** 2 * (1 + 3 / n + 9 / n ** 2) ** 2 * se_rho ** 2 + se_beta_ols ** 2)
    return float(b[1] / se_beta_ols), float(b[1] / se_c)


def ivx_wald_kms(r, x, with_intercept_correction=True, beta_z=0.95):
    """KMS 2015 eqs 13-21, univariate: demeaned Y and X, z NOT demeaned, Newey-West lag n^(1/3), and the
    finite-sample term n z_bar^2 (1 - rho_eu^2) in M that my 475 implementation OMITTED."""
    y = r[1:]; xl = x[:-1]; n = len(y)
    Y = y - y.mean(); X = xl - xl.mean()
    dx = np.diff(x); z = lfilter([1.0], [1.0, -(1 - 1.0 / n ** beta_z)], dx)      # z_t = R z_{t-1} + dx_t, z_0 = 0
    zl = np.concatenate([[0.0], z[:-1]])[: n]                                    # z_{t-1} aligned with x_{t-1}
    A = float((Y @ zl) / (X @ zl))
    # residuals for the covariance pieces (OLS of y on x_{t-1}; AR(1) of x)
    b_ols = float((X @ Y) / (X @ X)); eps = Y - b_ols * X
    b_ar, *_ = np.linalg.lstsq(np.column_stack([np.ones(n), xl]), x[1:], rcond=None); u = x[1:] - np.column_stack([np.ones(n), xl]) @ b_ar
    s_ee = float(eps @ eps) / n; s_eu = float(eps @ u) / n; s_uu = float(u @ u) / n
    M_lag = int(n ** (1 / 3)); L_uu = 0.0; L_ue = 0.0
    for h in range(1, M_lag + 1):
        w = 1 - h / (M_lag + 1); L_uu += w * float(u[h:] @ u[:-h]) / n; L_ue += w * float(u[h:] @ eps[:-h]) / n
    O_uu = s_uu + 2 * L_uu; O_eu = s_eu + L_ue
    O_FM = s_ee - O_eu ** 2 / O_uu
    zbar = zl.mean()
    M = float(zl @ zl) * s_ee - (n * zbar ** 2 * O_FM if with_intercept_correction else 0.0)
    Q = M / float(X @ zl) ** 2
    return A * A / max(Q, 1e-30)


def sim_predictive(rng, bases, reps):
    out = {}
    for n in (250, 3300):
        for rho, delta in ((0.99, -0.9), (0.9, -0.9), (0.5, -0.9), (0.99, 0.0)):
            for edge in (False, True):
                c = {"ah_ols_se_t2": 0, "ah_their_se_t2": 0, "ivx_no_correction": 0, "ivx_kms": 0}
                for _ in range(reps):
                    r, x = predictive_world(rng, bases, rho, delta, edge, n)
                    t1, t2 = ah_tests(r, x); c["ah_ols_se_t2"] += abs(t1) >= 1.96; c["ah_their_se_t2"] += abs(t2) >= 1.96
                    c["ivx_no_correction"] += ivx_wald_kms(r, x, False) >= 3.84; c["ivx_kms"] += ivx_wald_kms(r, x, True) >= 3.84
                out[f"n{n} rho{rho} d{delta} {'EDGE' if edge else 'NULL'}"] = {k: v / reps for k, v in c.items()}
    return out


# ---------------------------------------------------------------- C (Daniel-Moskowitz, from reader D's transcription)
def market_state_world(rng, bases, kind, n=N):
    """A market factor with two PANIC episodes and one long-only instrument loading 0.3 on it.
    NULL          panic = 2x variance, ZERO drift (a true null for a direction test)
    BEAR-REBOUND  panic = 250 bars of decline then 120 bars of sharp rebound, both at 2x variance
                  (Daniel-Moskowitz's crash state: trailing 24-month market return < 0 AND high
                  variance, followed by the rebound); the instrument has NO trend of its own
    TREND         calm market (NULL's panic) plus a 120-bar sign-persistent trend in the instrument"""
    base = bases[rng.integers(0, len(bases))]; sigma = float(base.std())
    m = ps._boot(rng, base, n) / base.std() * sigma
    panic = np.zeros(n, bool); rebound = np.zeros(n, bool)
    starts = [700, 2100]
    for start in starts:
        m[start:start + 250] = 2 * sigma * rng.standard_normal(250)
        m[start + 250:start + 370] = 2 * sigma * rng.standard_normal(120)
        if kind == "BEAR-REBOUND":
            m[start:start + 250] -= 0.0040          # ~-60% over 250 bars at daily sigma ~1-2%
            m[start + 250:start + 370] += 0.0060     # ~+70% over 120 bars
        panic[start:start + 370] = True; rebound[start + 250:start + 370] = True
    e = ps._boot(rng, base, n) / base.std() * sigma
    r = math.sqrt(0.3) * m + math.sqrt(0.7) * e
    if kind == "TREND":
        flips = rng.random(n) < 1 / 120; sign = np.where(np.cumsum(flips) % 2 == 0, 1.0, -1.0)
        r = r + 1.0 * sigma / math.sqrt(252) * sign * 3
    return r, m, panic, rebound


def dm_state(m, n):
    """Daniel-Moskowitz's ex-ante state: I_B = trailing 24-month (504-bar) market return < 0; high
    variance = trailing 126-bar variance above its own expanding median. Both read at t-1."""
    cm = np.concatenate([[0.0], np.cumsum(m)])
    IB = np.zeros(n, bool); var = np.full(n, np.nan)
    for t in range(504, n):
        IB[t] = (cm[t] - cm[t - 504]) < 0
    sq = np.concatenate([[0.0], np.cumsum(m ** 2)])
    for t in range(126, n):
        var[t] = (sq[t] - sq[t - 126]) / 126
    hi = np.zeros(n, bool)
    for t in range(252, n):
        hi[t] = var[t - 1] > np.nanmedian(var[126:t])
    state = np.zeros(n, bool); state[1:] = IB[:-1] & hi[1:]
    return state


def sim_market_state(rng, bases, reps):
    out = {}
    for kind in ("NULL", "BEAR-REBOUND", "TREND"):
        c = {"pt_uncond": 0, "pt_calm_only": 0, "state_flags_rebound": 0.0, "follower_minus_hold_rebound_bp": 0.0,
             "follower_minus_hold_calm_bp": 0.0, "follower_in_panic_bp": 0.0, "sr_hold": 0.0, "sr_follower": 0.0, "sr_follower_state_gated": 0.0}
        for _ in range(reps):
            r, m, panic, rebound = market_state_world(rng, bases, kind)
            px = 100.0 * np.exp(np.cumsum(r)); pos = np.zeros(N); pos[252:] = (px[252:] > px[:-252]).astype(float)
            state = dm_state(m, N)
            gated = pos * (~state)
            rr, pp = frame(r, pos); _, gg = frame(r, gated)
            c["pt_uncond"] += pt_p(rr, pp) < 0.05
            pan = panic[WARM:]; reb = rebound[WARM:]; calm = ~pan
            if (pp[calm] > 0).sum() > 20:
                c["pt_calm_only"] += pt_p(rr[calm], pp[calm]) < 0.05
            st = state[WARM:]
            c["state_flags_rebound"] += float(st[reb].mean())
            f = rr * pp; h = rr
            c["follower_minus_hold_rebound_bp"] += float((f[reb] - h[reb]).mean()) * 1e4
            c["follower_minus_hold_calm_bp"] += float((f[calm] - h[calm]).mean()) * 1e4
            c["follower_in_panic_bp"] += float(f[pan].mean()) * 1e4
            c["sr_hold"] += float(h.mean() / h.std() * math.sqrt(ANN))
            c["sr_follower"] += float(f.mean() / f.std() * math.sqrt(ANN)) if f.std() > 0 else 0.0
            g = rr * gg
            c["sr_follower_state_gated"] += float(g.mean() / g.std() * math.sqrt(ANN)) if g.std() > 0 else 0.0
        out[kind] = {k: v / reps for k, v in c.items()}
    return out


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20261002)
    ap.add_argument("--sections", default="A,B,C,D")
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    rng = np.random.default_rng(a.seed); bases = ps._bases(); payload = {"seed": a.seed, "reps": a.reps}
    secs = [s.strip() for s in a.sections.split(",")]
    if "A" in secs:
        A = sim_reversal(rng, bases, a.reps); payload["A_reversal_decomposition"] = A
        print("A. REVERSAL DECOMPOSITION — pass rate of the oscillator screen, unconditioned vs volume-gated; and the direct post-shock reversal read")
        for k, v in A.items():
            print(f"  {k:8s} " + "  ".join(f"{kk} {vv*100:4.0f}%" for kk, vv in v.items()))
    if "B" in secs:
        B = sim_predictive(rng, bases, max(a.reps // 2, 50)); payload["B_predictive"] = B
        print("\nB. PREDICTIVE REGRESSION — Amihud-Hurvich with the OLS SE vs THEIR SE (eq 10); IVX without vs with KMS's intercept correction (rejection rates)")
        for k, v in B.items():
            print(f"  {k:28s} " + "  ".join(f"{kk} {vv*100:4.0f}%" for kk, vv in v.items()))
    if "C" in secs:
        C = sim_market_state(rng, bases, a.reps); payload["C_market_state"] = C
        print("\nC. MARKET STATE (Daniel-Moskowitz, long-only transposition) — the follower shortfall vs HOLD in the rebound, whether the ex-ante state (I_B and high variance) flags it, and the state-gated follower (bp/day; annualised Sharpe)")
        for k, v in C.items():
            print(f"  {k:14s} " + "  ".join((f"{kk} {vv*100:4.0f}%" if kk.startswith(("pt_", "state_")) else f"{kk} {vv:+6.2f}") for kk, vv in v.items()))
    if "D" in secs:
        D = sim_lowvol(rng, bases, a.reps); payload["D_lowvol_vs_beta"] = D
        print("\nD. LOW-VOL: can the alpha screens tell a planted low-vol PREMIUM from heterogeneous BETAS on one priced factor?")
        for k, v in D.items():
            print(f"  {k:18s} " + "  ".join(f"{kk} {vv*100:4.0f}%" for kk, vv in v.items()))
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
