r"""Planted-control comparison of EDGE SCREENS — the cheap first test between hunt and
judge: which statistic passes planted edges and refuses planted nulls on the DEV window,
and what each costs in judge calls per true edge admitted.

    python scripts/mc_edge_screen.py [--reps 120] [--families ts_momentum,breakout,stretch_reversion]
                                     [--artifact artifacts/mc_edge_screen.json]
    python scripts/mc_edge_screen.py --plant misaligned     (must go RED)
    python scripts/mc_edge_screen.py --plant coin           (must go RED)

WHY (Hussain, 2026-10-01): "let's screen first. also can you check if we do the initial
screening in fabric already as I remember building it." We do, three times, and none of
it runs: the L1 light scan (`prospecting/light_scan.py`, zero callers), the tier-3 fresh
presence screen (`prospecting/fresh_screen.py`, zero callers, refuses without a P-R33
ruling reference), and 7,459 of 7,471 presence records are tier-1 RECUTS of creation's
own cells. What runs is creation's screen on CL-22: `present = m_on > m_off`, a bare
mean comparison with no test and no threshold, which passes ~73% of what reaches it,
99.3% of which the judge then refuses. Every screen is a counted trial.

WHAT A SCREEN IS FOR, STATED
============================
A screen reads the DEV window only, under the family's default candidate (the loop's
own inputs), and answers one question cheaply: send this cell to the judge or not. It is
scored on three things — power on planted edges, false-pass on planted nulls, and the
judge calls spent per true edge admitted at a stated prior — never on holdout
performance, which is the judge's. Wiecki et al. 2016 (A): in-sample performance
metrics predict out-of-sample at R² < 0.025, so a screen that ranks by in-sample
Sharpe would be measuring noise; the arms here are tests of PREDICTABILITY, not of
performance, and P-R35's prohibition is respected by construction.

ARMS (graded; A = peer-reviewed/primary, B = practitioner/working paper)
=======================================================================
  estate_mean     creation's screen: on-position mean return > off-position mean, dev
                  window, no threshold. The incumbent (CL-22).
  fabric_sign     tier-3 fresh screen for trend shapes: fraction of bars where the sign
                  of the trailing 12-bar return (skipping the latest) matches the next
                  bar's sign, ≥ 0.55 — `fresh_screen.sign_predictability`, imported.
                  Pre-registered 2026-09-02 (E as a threshold).
  fabric_vr5      tier-3 fresh screen for reversion shapes: Lo-MacKinlay 1988 (A)
                  variance ratio VR(5) ≤ 0.95 — `fresh_screen.variance_ratio_5`,
                  imported. Reported on every family; its own shape is reversion.
  light_scan      L1: Spearman of three pre-registered features with the next bar's
                  return against a seeded permutation null — `light_scan.light_scan`,
                  imported; pass = any feature p < 0.05 (stated — the module emits an
                  attention signal, not a verdict).
  nw_t2 / nw_t3   on-minus-off mean with a Newey-West HAC standard error (1987, A;
                  Bartlett lag floor(4(n/100)^(2/9))), pass at t ≥ 2 (conventional) and
                  t ≥ 3 (Harvey-Liu-Zhu 2016, A; Chordia-Goyal-Saretto 2020 put the
                  time-series hurdle at 3.8 — reported as the stricter bar).
  bll_rw          Brock-Lakonishok-LeBaron 1992 (A): the rule's on-minus-off mean
                  against its distribution when the SAME rule is re-run on 199 series
                  drawn from the random-walk-with-drift null (iid resample of the dev
                  returns — the paper's first null; drift and the unconditional
                  distribution kept, all dependence destroyed), pass at p < 0.05.
  pt_dir          Pesaran-Timmermann 1992 (A): directional accuracy of the rule's
                  position for the next bar's sign, against independence; p < 0.05.
                  Timing skill only — a pure premium has none, by construction.
  hold_psr        the PREMIUM route's screen: PSR ≥ 0.95 at 0 of buying and holding
                  the instrument over the dev window (Bailey-López de Prado 2012, A).
                  Not a timing screen — it nominates the hold route (CL-74).
  two_route       bll_rw OR hold_psr — a timing screen and a premium screen, each
                  sending to its own route.

THE WORLD (a priori, stated)
============================
454/459's generators, in memory: NULL; DRIFT 0.5 / 1.0 (premia); DECAY (edge in dev,
halving from the holdout — a screen on dev SHOULD pass it; catching the decay is the
forward phase's job, not the screen's); TREND (sign-persistent drift, ~120 bars,
perfect follower ~1.0); REVERT — added here so the reversion screens have something to
find: an MA(1) with theta = -0.15 on the bootstrapped innovations (VR(5) ≈ 0.76 a
priori). Buckets: B-NULL, B-PREMIUM (members 0.4), B-TREND (shared sign), rho 0.3,
screened on the equal-weight BASKET under the same rules. 4,400 bars; dev = the first
75% after warm-up, by count (the judge's split; labels not applied — stated).
Families: ts_momentum (N=252), breakout (20/10), stretch_reversion (20, 2.0) — the
defaults the loop judges at.

COST (a priori, stated): prior share of edge cells pi = 0.10 — chosen so the arithmetic
is readable; CL-22's record (99.3% of passes refused downstream) says the real prior is
lower, which makes false-pass control matter MORE, not less. Judge calls per true edge
= (0.9 FP + 0.1 TP) / (0.1 TP), with TP the mean power over the edge classes.

PLANTS (must go RED)
====================
  --plant misaligned   the rule's positions are shifted by a random offset before the
                       statistics read them: every timing screen's power must collapse
  --plant coin         the screen is a seeded coin flip: the harness must score it at
                       zero value (power equals false-pass), not as "balanced". The
                       bar is 3 binomial SE at the reps run: the first run used an
                       absolute 0.15 at 20 reps and read GREEN on sampling noise
                       (max |value| 0.18, SE 0.09), corrected and re-run at 500 reps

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

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import scripts.plant_strategies as ps  # noqa: E402
import scripts.run_specifications as rs  # noqa: E402
from adaptive_apex.prospecting.fresh_screen import (  # noqa: E402
    SIGN_PREDICT_THRESHOLD, VR5_THRESHOLD, sign_predictability, variance_ratio_5)
from adaptive_apex.prospecting.light_scan import light_scan  # noqa: E402
from adaptive_apex.research.deflated_sharpe import DeflatedSharpeMisuse, probabilistic_sharpe  # noqa: E402

ANN = 252.0
N_BARS = ps.N_BARS
RHO, MEMBERS = 0.3, 6
PI_EDGE = 0.10
BLL_DRAWS = 199
CLASSES = ("NULL", "DRIFT_0.5", "DRIFT_1.0", "DECAY", "TREND", "REVERT", "B-NULL", "B-PREMIUM", "B-TREND")
EDGE_CLASSES = ("DRIFT_0.5", "DRIFT_1.0", "DECAY", "TREND", "REVERT", "B-PREMIUM", "B-TREND")
ARMS = ["estate_mean", "fabric_sign", "fabric_vr5", "light_scan", "nw_t2", "nw_t3", "bll_rw", "pt_dir", "hold_psr", "two_route"]
DATES = ps._bdays(N_BARS, ps.END)


# ---------------------------------------------------------------- world
def _sign_path(rng, n, persistence):
    sign = np.empty(n); s = 1.0
    for t in range(n):
        if rng.random() < 1.0 / persistence:
            s = -s
        sign[t] = s
    return sign


def make_returns(rng, bases, cls):
    """One instrument's (or one basket's) log returns, planted per class."""
    if cls.startswith("B-"):
        F = ps._boot(rng, bases[rng.integers(0, len(bases))], N_BARS); F = F / F.std()
        shared = _sign_path(rng, N_BARS, 120) if cls == "B-TREND" else None
        members = []
        for _ in range(MEMBERS):
            base = bases[rng.integers(0, len(bases))]; sigma = float(base.std())
            e = ps._boot(rng, base, N_BARS) / sigma
            r = sigma * (math.sqrt(RHO) * F + math.sqrt(1 - RHO) * e)
            if cls == "B-PREMIUM":
                r = r + 0.4 * sigma / math.sqrt(ANN)
            elif cls == "B-TREND":
                r = r + 1.0 * sigma / math.sqrt(ANN) * shared
            members.append(r)
        return np.mean(members, axis=0)
    base = bases[rng.integers(0, len(bases))]; sigma = float(base.std())
    r = ps._boot(rng, base, N_BARS)
    if cls.startswith("DRIFT"):
        r = r + float(cls.split("_")[1]) * sigma / math.sqrt(ANN)
    elif cls == "DECAY":
        dec = np.ones(N_BARS); dec[ps.DEV_N:] = 0.5 ** (np.arange(N_BARS - ps.DEV_N) / 300)
        r = r + 0.8 * sigma / math.sqrt(ANN) * dec
    elif cls == "TREND":
        r = r + 1.0 * sigma / math.sqrt(ANN) * _sign_path(rng, N_BARS, 120)
    elif cls == "REVERT":
        theta = -0.15
        r = r + theta * np.concatenate([[0.0], r[:-1]])
    return r


def to_series(r):
    px = 100.0 * np.exp(np.cumsum(r))
    return list(zip(DATES, px.tolist()))


# ---------------------------------------------------------------- the rule on dev
def positions(series, fam, cand):
    fn = rs.SINGLE[fam]; pos = 0; out = {}
    for i in range(rs.WARMUP, len(series)):
        pos = fn(series, i, cand, pos); out[i] = pos
    return out


def dev_frame(series, fam, cand, shift=0):
    """Returns r_t and the position held INTO t (pos at t-1) over the dev window."""
    posmap = positions(series, fam, cand)
    n_after = len(series) - rs.WARMUP
    dev_end = rs.WARMUP + int(n_after * 0.75)
    idx = np.arange(rs.WARMUP + 1, dev_end)
    r = np.array([math.log(series[i][1] / series[i - 1][1]) for i in idx])
    p = np.array([posmap.get(i - 1, 0) for i in idx], dtype=float)
    if shift:
        p = np.roll(p, shift)
    return r, p, idx


# ---------------------------------------------------------------- statistics
def nw_t(r, p):
    """t-stat of the slope in r = a + b*p + e with Newey-West (Bartlett) HAC errors."""
    n = len(r); X = np.column_stack([np.ones(n), p])
    XtX_inv = np.linalg.inv(X.T @ X); beta = XtX_inv @ X.T @ r; e = r - X @ beta
    L = int(math.floor(4 * (n / 100) ** (2 / 9)))
    u = X * e[:, None]; S = u.T @ u
    for l in range(1, L + 1):
        w = 1 - l / (L + 1); G = u[l:].T @ u[:-l]; S += w * (G + G.T)
    V = XtX_inv @ S @ XtX_inv
    return float(beta[1] / math.sqrt(max(V[1, 1], 1e-30)))


def on_off_diff(r, p):
    on = r[p > 0]; off = r[p <= 0]
    if len(on) < 2 or len(off) < 2:
        return 0.0, False
    return float(on.mean() - off.mean()), True


def bll_rw_p(series, fam, cand, rng, draws=BLL_DRAWS):
    """BLL 1992 random-walk-with-drift null: iid resample of DEV returns, same rule re-run."""
    r, p, idx = dev_frame(series, fam, cand)
    obs, ok = on_off_diff(r, p)
    if not ok:
        return 1.0
    dev_closes = np.array([c for _, c in series[: idx[-1] + 1]])
    dev_r = np.diff(np.log(dev_closes))
    k = 0
    for _ in range(draws):
        rr = rng.choice(dev_r, size=len(dev_r), replace=True)
        px = dev_closes[0] * np.exp(np.cumsum(np.concatenate([[0.0], rr])))
        s2 = list(zip(DATES[: len(px)], px.tolist()))
        r2, p2, _ = dev_frame(s2, fam, cand)
        d2, ok2 = on_off_diff(r2, p2)
        k += (ok2 and d2 >= obs)
    return (k + 1) / (draws + 1)


def pt_p(r, p):
    """Pesaran-Timmermann 1992 directional accuracy: forecast sign = position (1 → up, 0 → not up)."""
    y = (r > 0).astype(float); x = (p > 0).astype(float); n = len(y)
    if n < 10:
        return 1.0
    P = float((y == x).mean()); py, px_ = y.mean(), x.mean()
    Pstar = py * px_ + (1 - py) * (1 - px_)
    vP = Pstar * (1 - Pstar) / n
    vPs = ((2 * py - 1) ** 2 * px_ * (1 - px_) / n + (2 * px_ - 1) ** 2 * py * (1 - py) / n
           + 4 * py * px_ * (1 - py) * (1 - px_) / n ** 2)
    denom = vP - vPs
    if denom <= 0:
        return 1.0
    z = (P - Pstar) / math.sqrt(denom)
    return float(0.5 * math.erfc(z / math.sqrt(2)))      # one-sided: better than chance


def hold_psr(series, idx):
    closes = np.array([c for _, c in series[: idx[-1] + 1]])
    r = np.diff(np.log(closes))[rs.WARMUP:]
    sd = r.std(ddof=1)
    if sd <= 0:
        return 0.0
    sr = r.mean() / sd; m = r.mean(); z = (r - m) / r.std()
    try:
        return probabilistic_sharpe(sharpe=sr, threshold=0.0, observations=len(r), skewness=float((z ** 3).mean()), kurtosis=float((z ** 4).mean()))
    except DeflatedSharpeMisuse:
        return 0.0


def screen_all(series, fam, cand, rng, plant=None, seed=0):
    if plant == "coin":
        # a coin needs no statistics; computing them would only slow the plant down
        return {k: bool(rng.random() < 0.5) for k in ARMS}
    shift = int(rng.integers(50, 500)) if plant == "misaligned" else 0
    r, p, idx = dev_frame(series, fam, cand, shift=shift)
    d, ok = on_off_diff(r, p)
    dev_closes = [c for _, c in series[: idx[-1] + 1]]
    dev_rets = [math.log(dev_closes[i] / dev_closes[i - 1]) for i in range(1, len(dev_closes))]
    sp, _ = sign_predictability(dev_rets)
    vr, _ = variance_ratio_5(dev_rets)
    scan = light_scan(series[: idx[-1] + 1], instrument="PLANT", computed_on="2026-10-01", seed=seed)
    t = nw_t(r, p) if ok else 0.0
    bll = bll_rw_p(series, fam, cand, rng) if plant != "misaligned" else _bll_shifted(series, fam, cand, rng, shift)
    out = {
        "estate_mean": ok and d > 0,
        "fabric_sign": sp >= SIGN_PREDICT_THRESHOLD,
        "fabric_vr5": vr <= VR5_THRESHOLD,
        "light_scan": any(pv < 0.05 for pv in scan.p_values),
        "nw_t2": t >= 2.0,
        "nw_t3": t >= 3.0,
        "bll_rw": bll < 0.05,
        "pt_dir": pt_p(r, p) < 0.05,
        "hold_psr": hold_psr(series, idx) >= 0.95,
    }
    out["two_route"] = out["bll_rw"] or out["hold_psr"]
    if plant == "coin":
        out = {k: bool(rng.random() < 0.5) for k in out}
    return {k: bool(v) for k, v in out.items()}


def _bll_shifted(series, fam, cand, rng, shift, draws=BLL_DRAWS):
    r, p, idx = dev_frame(series, fam, cand, shift=shift)
    obs, ok = on_off_diff(r, p)
    if not ok:
        return 1.0
    dev_closes = np.array([c for _, c in series[: idx[-1] + 1]]); dev_r = np.diff(np.log(dev_closes)); k = 0
    for _ in range(draws):
        rr = rng.choice(dev_r, size=len(dev_r), replace=True)
        px = dev_closes[0] * np.exp(np.cumsum(np.concatenate([[0.0], rr])))
        r2, p2, _ = dev_frame(list(zip(DATES[: len(px)], px.tolist())), fam, cand, shift=shift)
        d2, ok2 = on_off_diff(r2, p2); k += (ok2 and d2 >= obs)
    return (k + 1) / (draws + 1)


# ---------------------------------------------------------------- run
def run(reps, families, seed, plant, store):
    """Resumable at the REP level: one store row per (family, class, rep) so a 600 s
    chunk wastes at most one cell; the rep's own seed makes a resumed rep identical."""
    bases = ps._bases()
    flags = {}
    if store.exists():
        for l in store.read_text(encoding="utf-8").splitlines():
            if l.strip():
                row = json.loads(l); flags[(row["family"], row["cls"], row["rep"])] = row["flags"]
    import time
    for fam in families:
        _, cand = rs.GRIDS[fam]
        for cls in CLASSES:
            t0 = time.perf_counter(); fresh = 0
            for k in range(reps):
                if (fam, cls, k) in flags:
                    continue
                rng = np.random.default_rng([seed, sum(ord(ch) for ch in fam), CLASSES.index(cls), k])   # no str hash: PYTHONHASHSEED varies per process
                series = to_series(make_returns(rng, bases, cls))
                f = screen_all(series, fam, cand, rng, plant, seed=seed + k)
                flags[(fam, cls, k)] = f; fresh += 1
                with store.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps({"family": fam, "cls": cls, "rep": k, "flags": f}) + chr(10))
            if fresh:
                print(f"{fam:18s} {cls:10s} {fresh} new cells, {(time.perf_counter() - t0) / fresh:.1f} s/cell", flush=True)
    done = {}
    for (fam, cls, k), f in flags.items():
        d = done.setdefault((fam, cls), {"family": fam, "cls": cls, "reps": 0, "_c": {a: 0 for a in ARMS}})
        d["reps"] += 1
        for a in ARMS:
            d["_c"][a] += f[a]
    for d in done.values():
        d["pass_rate"] = {a: d["_c"][a] / d["reps"] for a in ARMS}; del d["_c"]
    return done


def score(done, families):
    """Per family and pooled: power per edge class, false pass, judge calls per true edge at PI_EDGE."""
    out = {}
    for fam in families + ["POOLED"]:
        rows = {cls: done[(f, cls)] for f in (families if fam == "POOLED" else [fam]) for cls in CLASSES if (f, cls) in done}
        if not rows:
            continue
        fam_rows = [done[(f, cls)] for f in (families if fam == "POOLED" else [fam]) for cls in CLASSES if (f, cls) in done]
        res = {}
        for a in ARMS:
            def rate(c):
                v = [r["pass_rate"][a] for r in fam_rows if r["cls"] == c]
                return sum(v) / len(v) if v else None
            fp = (rate("NULL") or 0 + 0) if rate("NULL") is not None else None
            fpb = rate("B-NULL")
            powers = {c: rate(c) for c in EDGE_CLASSES if rate(c) is not None}
            tp = sum(powers.values()) / len(powers) if powers else 0.0
            fp_all = [x for x in (fp, fpb) if x is not None]; fpm = sum(fp_all) / len(fp_all) if fp_all else 0.0
            sends = (1 - PI_EDGE) * fpm + PI_EDGE * tp
            res[a] = {"false_pass": fpm, "power_by_class": powers, "mean_power": tp,
                      "judge_calls_per_true_edge": (sends / (PI_EDGE * tp)) if tp > 0 else None,
                      "precision_at_prior": (PI_EDGE * tp / sends) if sends > 0 else None,
                      "value": tp - fpm}
        out[fam] = res
    return out


def fmt(done, families, sc):
    for fam in families:
        print(f"\n{fam} — pass rate by class")
        print(f"{'arm':12s}" + "".join(f"{c:>11s}" for c in CLASSES))
        for a in ARMS:
            print(f"{a:12s}" + "".join(f"{done[(fam, c)]['pass_rate'][a]*100:10.0f}%" if (fam, c) in done else f"{'n/a':>11s}" for c in CLASSES))
    print("\nPOOLED over families — false pass (NULL, B-NULL mean) / mean power on edge classes / judge calls per true edge at prior 0.10 / precision")
    for a in ARMS:
        v = sc["POOLED"][a]
        jc = v["judge_calls_per_true_edge"]; pr = v["precision_at_prior"]
        print(f"  {a:12s} FP {v['false_pass']*100:4.0f}%  power {v['mean_power']*100:4.0f}%  calls/edge {jc if jc is None else round(jc, 1)!s:>6}  precision {pr if pr is None else round(pr, 2)!s:>5}  value {v['value']:+.2f}")


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=120)
    ap.add_argument("--seed", type=int, default=20261001)
    ap.add_argument("--families", default="ts_momentum,breakout,stretch_reversion")
    ap.add_argument("--plant", choices=["misaligned", "coin"], default=None)
    ap.add_argument("--store", default=None, help="resumable per-(family,class) results; default under artifacts/")
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    fams = [f.strip() for f in a.families.split(",") if f.strip()]
    store = Path(a.store or f"artifacts/mc_edge_screen_store{'_' + a.plant if a.plant else ''}.jsonl")
    store.parent.mkdir(parents=True, exist_ok=True)
    done = run(a.reps, fams, a.seed, a.plant, store)
    have = [f for f in fams if all((f, c) in done and done[(f, c)]["reps"] >= a.reps for c in CLASSES)]
    if not have:
        print("nothing complete yet"); return 0
    sc = score(done, have)
    fmt(done, have, sc)
    payload = {"seed": a.seed, "reps": {f"{f}:{c}": done[(f, c)]["reps"] for f in have for c in CLASSES}, "plant": a.plant, "families": have, "pi_edge": PI_EDGE,
               "tables": {f"{f}:{c}": done[(f, c)]["pass_rate"] for f in have for c in CLASSES}, "scores": sc}
    if a.plant:
        timing = ["estate_mean", "nw_t2", "bll_rw", "pt_dir"]
        if a.plant == "misaligned":
            worst = max(sc["POOLED"][x]["mean_power"] - sc["POOLED"][x]["false_pass"] for x in timing)
            red = worst < 0.15
            print(f"\nPLANT misaligned: best timing-arm value {worst:+.2f} -> {'RED (power collapsed as it must)' if red else 'GREEN — a timing screen still reads edge from misaligned positions; FIX THE HARNESS'}")
        else:
            # CORRECTED 2026-10-01: the first criterion was an absolute |value| < 0.15, and at
            # 20 reps a coin's value has SE ~0.09, so the max over ten arms sat at 0.18 and the
            # plant read GREEN for a sampling reason. The bar is now 3 SE of a coin's value at
            # the reps actually run (binomial SE of the pooled power and false-pass means).
            reps_c = min(done[(f, c)]["reps"] for f in have for c in CLASSES)
            se = math.sqrt(0.25 / (len(EDGE_CLASSES) * len(have) * reps_c) + 0.25 / (2 * len(have) * reps_c))
            vals = [abs(sc["POOLED"][x]["value"]) for x in ARMS]
            red = max(vals) < 3 * se
            print(f"\nPLANT coin: max |value| {max(vals):.3f} vs 3 SE {3 * se:.3f} at {reps_c} reps -> "
                  + ("RED (a coin scores zero value)" if red else "GREEN: the score rewards a coin; FIX THE HARNESS"))
        payload["plant_result"] = "RED" if red else "GREEN"
    if a.artifact:
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
