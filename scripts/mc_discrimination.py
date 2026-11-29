r"""MC: how well the judge DISCRIMINATES real edge from noise — today, and with the
proposed build folded in. Seed 20260930.

    python scripts/mc_discrimination.py                 # 400 worlds per edge level
    python scripts/mc_discrimination.py --worlds 200 --spa-worlds 30
    python scripts/mc_discrimination.py --plant-leak    # must go RED
    python scripts/mc_discrimination.py --artifact artifacts/mc_discrimination.json

*Dated note, 2026-10-08 (F02, CL-13): this script is a MODEL of the judge —
arm T is MinTRL AND KC4 only — and addendum 454 measured the real judge at 0%
where T predicted 80% at Sharpe 1.0. Its figures stand as upper bounds for the
statistical doors alone. The same question asked of the REAL judge (the
seven doors after addendum 622, KC4, g2 as a ranking score), sandboxed, with
per-door discrimination, is leg J of `scripts/mc_f02_gates.py`. Left
unchanged otherwise, so its artifact stays reproducible.*

THE QUESTION, STATED BEFORE THE ARMS
====================================
Discrimination is two numbers on ONE population: the pass rate on worlds with
a PLANTED edge of known size (power) and the pass rate on edge-free worlds
(false pass). CL-13 holds 6% and 18.64% from two scripts on two days and says
in its own row they cannot be a ratio. This script makes them one population
so they can be.

WORLDS (R1 provenance)
======================
Null worlds are stationary block bootstraps (L=20, the estate's own choice in
`mc_order_races` and `break_five_arms`) of six REAL demeaned daily log-return
series from the cache (AMD.US, BTC-USD, CHRW.US, EURUSD, MCK.US, SPY.US), so
tails and dependence are the estate's, not a Normal's. An edge of annualised
Sharpe s is PLANTED by adding s*sigma/sqrt(252) to every bar. Dev/holdout is
3,300/1,100 bars — the loop's own 75/25 at its own history depth. Edge levels
s in {0, 0.25, 0.5, 0.75, 1.0}: chosen a priori to bracket the passes the loop
has actually recorded (holdout Sharpes +0.3 to +1.2, CL-57).

ARMS — each is one STATISTIC applied to the same worlds
=======================================================
  T   TODAY's judge, its two statistical doors: `sample_sufficiency`
      (MinTRL at 95% <= holdout length, `deflated_sharpe`) AND KC4 (Hansen SPA
      on the dev window against a pool of 8 correlated variants,
      `hansen_spa.spa_test`, alpha 0.05). g2 (DSR at eff_n=2) is RECORDED as
      the judge records it. The non-statistical doors (cost, regime,
      drawdown, KC1-3) are not modelled — they are not what the proposal
      changes.
  N   PSR >= 0.95 at threshold 0 on the holdout (the normal approximation the
      estate's PSR uses) — the baseline the proposed arms are measured against.
  D   POOL-WIDE DEFLATION (CL-07's fix): DSR >= 0.95 with the trial count set
      to the pool's effective N. N_eff in {2 (today), 20, 200}: a grid, chosen
      a priori, because the clustered pool count is not yet built (CL-07).
  P   POOLING ACROSS INSTRUMENTS (CL-45/51): the family's edge shared by K=8
      instruments whose returns share a common factor at rho=0.3 (a priori —
      the estate measured 0.73 WITHIN family on one instrument, nothing across
      instruments); PSR >= 0.95 on the pooled series.
  L   LEDOIT-WOLF: studentized circular block bootstrap CI (B=200, L=20) for
      the holdout Sharpe; pass iff the lower 95% bound > 0.
  S   ANYTIME-VALID FORWARD EVIDENCE: 1,500 forward bars after the holdout;
      pass when the running mean clears Robbins' mixture boundary
      (`mc_anytime_valid_gate.uniform_hw`, rho tuned at n=30, the estate's own
      floor) — versus the same test with a FIXED-n 95% interval peeked at
      every bar, which is the tester's hourly habit.
  H   HARVEY-LIU HURDLE: with a prior fraction pi=0.10 of real strategies at
      s=0.5 (a priori; the loop's own pass rate is 6%), the PSR hurdle that
      holds FDR at 5% is found from arm N's own pass distributions, and the
      power at that hurdle is reported beside power at the fixed 0.95.

WHAT IS AND IS NOT CLAIMED
==========================
Every world's edge is CONSTANT through the series; no regime, no decay. That
flatters every arm equally and says nothing about which arm survives a regime
change. The KC4 arm is run on fewer worlds (`--spa-worlds`) because the
estate's SPA is pure Python; its column carries its own n.

PLANTS
======
  --plant-leak   SNOOP: generate eight correlated variants per world, pick
                 the one with the best FULL-sample Sharpe (holdout included),
                 and score THAT variant's holdout — selection on the window
                 being judged. The null pass must RISE above the calibrated
                 band; a harness that cannot see snooping cannot be trusted
                 on power. RED is the pass. (The first version of this plant
                 merely appended the dev window to the scored series, which
                 adds noise and leaks nothing — it came back GREEN and was
                 replaced, recorded here so it is not reinstated.)
  the null column itself is the calibration control: arm N's null pass must
  sit inside [2%, 10%] or the worlds are wrong, and the run says so.

DETERMINISM: one seed, numpy Generator, no clock.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.research import deflated_sharpe as ds          # noqa: E402
from adaptive_apex.research import hansen_spa as hs               # noqa: E402

#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "--plant-leak: RED (plant seen) in its own words on seed 20261003"
    ],
    "green": [
        "the unplanted run over the gate's own worlds: exit 0 on seed 20261003"
    ],
    "same_path": "the gate's own worlds under the as-built rule (green) and the planted rule (red)",
    "seeds": {
        "fixed": [
            20260930
        ],
        "fresh": "--seed 20261003 run on 2026-10-03"
    },
    "derived_by": "tools/r24_run_gates.py --declare, 2026-10-03, measured not declared"
}

REPO = Path(__file__).resolve().parents[1]
SERIES = ["AMD_US", "BTC-USD_CC", "CHRW_US", "EURUSD_FOREX", "MCK_US", "SPY_US"]
DEV_N, HOLD_N, FWD_N = 3300, 1100, 1500
BLOCK = 20
EDGES = (0.0, 0.25, 0.5, 0.75, 1.0)
ANN = 252.0
RHO_X = 0.3          # cross-instrument common factor, a priori (stated above)
K_POOL = 8
LW_B = 200
NEFF_GRID = (2, 20, 200)
PI_REAL, S_STAR, FDR_TARGET = 0.10, 0.5, 0.05


# ------------------------------------------------------------------ worlds
def _load_returns():
    out = []
    for name in SERIES:
        p = REPO / "data" / "cache" / f"{name}_daily.csv"
        px = np.array([float(l.split(",")[1]) for l in p.read_text(encoding="utf-8").splitlines()[1:]
                       if l and float(l.split(",")[1]) > 0])
        r = np.diff(np.log(px))
        r = r[np.isfinite(r)]
        r = r - r.mean()
        out.append(r)
    return out


def _block_bootstrap(rng, base, n):
    idx = np.empty(n, dtype=np.int64)
    i = 0
    m = len(base)
    while i < n:
        start = rng.integers(0, m)
        L = min(BLOCK, n - i)
        idx[i:i + L] = (start + np.arange(L)) % m
        i += L
    return base[idx]


def _world(rng, bases, s, n):
    base = bases[rng.integers(0, len(bases))]
    r = _block_bootstrap(rng, base, n)
    sigma = base.std()
    return r + s * sigma / math.sqrt(ANN)


# ------------------------------------------------------------------ stats
def _sr(x):
    sd = x.std(ddof=1)
    return 0.0 if sd == 0 else x.mean() / sd


def _moments(x):
    sd = x.std(ddof=1)
    if sd == 0:
        return 0.0, 3.0
    z = (x - x.mean()) / sd
    return float((z ** 3).mean()), float((z ** 4).mean())


def psr_pass(x, thr=0.0, conf=0.95):
    sk, ku = _moments(x)
    p = ds.probabilistic_sharpe(sharpe=_sr(x), threshold=thr, observations=len(x),
                                skewness=sk, kurtosis=ku)
    return p >= conf, p


def mintrl_pass(x):
    sr = _sr(x)
    if sr <= 0:
        return False
    sk, ku = _moments(x)
    m = ds.minimum_track_record_length(sharpe=sr, threshold=0.0, skewness=sk, kurtosis=ku)
    return m <= len(x)


def dsr_pass(x, trials, var_sr, conf=0.95):
    sk, ku = _moments(x)
    if trials < 2:
        return psr_pass(x)[0]
    res = ds.deflate(sharpe=_sr(x), observations=len(x), skewness=sk, kurtosis=ku,
                     trials=trials, trial_sr_variance=var_sr, kurtosis_is_excess=False)
    val = getattr(res, "deflated_sharpe", None)
    if val is None:
        val = getattr(res, "dsr", None)
    return float(val) >= conf


def lw_pass(rng, x, B=LW_B):
    """Studentized circular block bootstrap CI for the Sharpe (Ledoit-Wolf
    2008, the block variant). Pass iff the lower 95% bound is above zero."""
    n = len(x)
    sr = _sr(x)
    boots = np.empty(B)
    for b in range(B):
        xb = _block_bootstrap(rng, x, n)
        boots[b] = _sr(xb)
    se = boots.std(ddof=1)
    if se == 0:
        return sr > 0
    # studentize: t_b = (sr_b - sr)/se_b with se_b from a cheap inner estimate
    inner = np.empty(B)
    for b in range(B):
        xb = _block_bootstrap(rng, x, n)
        # delta-method se for the Sharpe of one series (Lo 2002)
        m, sd = xb.mean(), xb.std(ddof=1)
        inner[b] = (m / sd - sr) / (math.sqrt((1 + 0.5 * (m / sd) ** 2) / n)) if sd > 0 else 0.0
    q = np.quantile(inner, 0.95)
    se_hat = math.sqrt((1 + 0.5 * sr ** 2) / n)
    lower = sr - q * se_hat
    return lower > 0


def _pooled_world(rng, bases, s, n):
    base = bases[rng.integers(0, len(bases))]
    sigma = base.std()
    common = _block_bootstrap(rng, base, n)
    cols = []
    for _ in range(K_POOL):
        own = _block_bootstrap(rng, base, n)
        r = math.sqrt(RHO_X) * common + math.sqrt(1 - RHO_X) * own
        cols.append(r + s * sigma / math.sqrt(ANN))
    return np.mean(cols, axis=0)


def pooled_pass(rng, bases, s, n):
    """K instruments sharing the family's edge and a common factor."""
    return psr_pass(_pooled_world(rng, bases, s, n))[0]


def build_pass(rng, bases, s):
    """THE BUILD FOLDED IN, jointly: the family judged on its POOLED holdout
    (K=8), deflated by the pool's effective N (20), and admitted to forward
    only then; forward evidence on the pooled series must clear the
    anytime-valid boundary within FWD_N bars. Returns (holdout_pass,
    joint_pass, bars)."""
    held = _pooled_world(rng, bases, s, HOLD_N)
    h_ok = dsr_pass(held, 20, 1e-4)
    if not h_ok:
        return False, False, None
    fwd = _pooled_world(rng, bases, s, FWD_N)
    rho = 1.0 / 30.0
    cs, cs2 = np.cumsum(fwd), np.cumsum(fwd * fwd)
    for t in range(30, FWD_N + 1):
        m = cs[t - 1] / t
        var = max((cs2[t - 1] - t * m * m) / (t - 1), 1e-18)
        if m - _uniform_hw(var, t, rho) > 0:
            return True, True, t
    return True, False, None


def _uniform_hw(var, n, rho):
    inner = (2.0 * (n * rho + 1.0)) / (n * n * rho)
    return math.sqrt(var * inner * math.log(math.sqrt(n * rho + 1.0) / 0.05))


def sequential(rng, bases, s):
    """Forward evidence: anytime-valid boundary vs a peeked fixed-n interval.
    Returns (anytime_pass, anytime_bar, peek_pass, peek_bar)."""
    x = _world(rng, bases, s, FWD_N)
    rho = 1.0 / 30.0
    cs = np.cumsum(x)
    cs2 = np.cumsum(x * x)
    a_pass, a_bar, p_pass, p_bar = False, None, False, None
    for t in range(30, FWD_N + 1):
        m = cs[t - 1] / t
        var = max((cs2[t - 1] - t * m * m) / (t - 1), 1e-18)
        if not a_pass and m - _uniform_hw(var, t, rho) > 0:
            a_pass, a_bar = True, t
        if not p_pass and m - 1.96 * math.sqrt(var / t) > 0:
            p_pass, p_bar = True, t
        if a_pass and p_pass:
            break
    return a_pass, a_bar, p_pass, p_bar


def kc4_pass(rng, dev, seed):
    """The estate's own SPA on the dev window against 8 correlated variants."""
    pool = {}
    for i in range(8):
        noise = rng.standard_normal(len(dev)) * dev.std()
        v = 0.85 * dev + math.sqrt(1 - 0.85 ** 2) * noise   # ~0.85 corr, the pool's shape
        pool[f"v{i}"] = list(v)
    res = hs.spa_test(candidate="cand", candidate_returns=list(dev), pool_returns=pool,
                      block_length=BLOCK, resamples=100, seed=seed)
    return hs.kc4_verdict(res, alpha=hs.KC4_SIGNIFICANCE_LEVEL)


# ------------------------------------------------------------------ run
def run(worlds, spa_worlds, seed, plant_leak):
    rng = np.random.default_rng(seed)
    bases = _load_returns()
    rows = {}
    t0 = time.time()
    for s in EDGES:
        c = {k: 0 for k in ("N", "L", "P", "mintrl", "kc4", "T", "a_pass", "p_pass", "B_hold", "B")}
        c.update({f"D{n}": 0 for n in NEFF_GRID})
        psr_vals, a_bars, p_bars, b_bars = [], [], [], []
        n_spa = 0
        for w in range(worlds):
            full = _world(rng, bases, s, DEV_N + HOLD_N)
            dev, held = full[:DEV_N], full[DEV_N:]
            scored = held
            if plant_leak:
                best, best_sr = None, -1e9
                for _ in range(8):
                    noise = rng.standard_normal(len(full)) * full.std()
                    v = 0.85 * full + math.sqrt(1 - 0.85 ** 2) * noise
                    if _sr(v) > best_sr:
                        best, best_sr = v, _sr(v)
                scored = best[DEV_N:]
            ok, p = psr_pass(scored)
            c["N"] += ok
            psr_vals.append(p)
            c["L"] += lw_pass(rng, scored)
            # trial-Sharpe variance as the judge computes it: over variants' dev Sharpes
            # PER-BAR Sharpe variance across variants, the unit the judge's
            # `var_sh` carries: sd 0.01 per bar is ~0.16 annualised spread,
            # consistent with the loop's recorded passes (+0.3..+1.2). A priori.
            var_sr = 1e-4
            for n_eff in NEFF_GRID:
                c[f"D{n_eff}"] += dsr_pass(scored, n_eff, var_sr)
            c["P"] += pooled_pass(rng, bases, s, HOLD_N)
            mt = mintrl_pass(scored)
            c["mintrl"] += mt
            if w < spa_worlds:
                n_spa += 1
                k4 = kc4_pass(rng, dev, seed + w)
                c["kc4"] += k4
                c["T"] += (mt and k4)
            bh, bj, bb = build_pass(rng, bases, s)
            c["B_hold"] += bh
            c["B"] += bj
            if bb:
                b_bars.append(bb)
            a_ok, a_bar, p_ok, p_bar = sequential(rng, bases, s)
            c["a_pass"] += a_ok
            c["p_pass"] += p_ok
            if a_bar:
                a_bars.append(a_bar)
            if p_bar:
                p_bars.append(p_bar)
        rows[s] = {"n": worlds, "n_spa": n_spa, "counts": c,
                   "psr_vals": psr_vals,
                   "anytime_median_bar": float(np.median(a_bars)) if a_bars else None,
                   "build_median_bar": float(np.median(b_bars)) if b_bars else None,
                   "peek_median_bar": float(np.median(p_bars)) if p_bars else None}
        print(f"  s={s:<4} done in {time.time() - t0:5.0f}s", flush=True)
    return rows


def harvey_liu(rows):
    """From arm N's PSR distributions: the hurdle holding FDR at 5% with a prior
    pi of real strategies at s*, and the power at that hurdle."""
    null = np.array(rows[0.0]["psr_vals"])
    real = np.array(rows[S_STAR]["psr_vals"])
    best = None
    for h in np.linspace(0.5, 0.999, 500):
        fp = (null >= h).mean()
        tp = (real >= h).mean()
        denom = (1 - PI_REAL) * fp + PI_REAL * tp
        fdr = 1.0 if denom == 0 else (1 - PI_REAL) * fp / denom
        if fdr <= FDR_TARGET:
            best = (float(h), float(tp), float(fp), float(fdr))
            break
    fp95 = (null >= 0.95).mean()
    tp95 = (real >= 0.95).mean()
    d95 = (1 - PI_REAL) * fp95 + PI_REAL * tp95
    fdr95 = 1.0 if d95 == 0 else (1 - PI_REAL) * fp95 / d95
    return {"pi_real": PI_REAL, "s_star": S_STAR,
            "fixed_0.95": {"power": float(tp95), "false_pass": float(fp95), "fdr": float(fdr95)},
            "fdr_5pct_hurdle": None if best is None else
            {"hurdle": best[0], "power": best[1], "false_pass": best[2], "fdr": best[3]}}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--spa-worlds", type=int, default=40)
    ap.add_argument("--seed", type=int, default=20260930)
    ap.add_argument("--artifact", default=None)
    ap.add_argument("--plant-leak", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

    rows = run(a.worlds, a.spa_worlds, a.seed, a.plant_leak)
    arms = ["T", "mintrl", "kc4", "N", "L"] + [f"D{n}" for n in NEFF_GRID] + ["P", "a_pass", "p_pass", "B_hold", "B"]
    names = {"T": "TODAY (mintrl AND kc4)", "mintrl": "  door: MinTRL<=n", "kc4": "  door: KC4 SPA",
             "N": "N  PSR>=0.95 (baseline)", "L": "L  Ledoit-Wolf CI>0",
             "D2": "D  DSR N_eff=2 (today)", "D20": "D  DSR N_eff=20", "D200": "D  DSR N_eff=200",
             "P": "P  pooled K=8 rho=0.3", "a_pass": "S  anytime-valid fwd", "p_pass": "S' peeked fixed-n fwd",
             "B_hold": "B  BUILD: pooled+DSR20 holdout", "B": "B  BUILD + anytime fwd (joint)"}
    print()
    print(f"{'arm':28s}" + "".join(f"{'s=' + str(s):>9s}" for s in EDGES) + "   disc(0.5)")
    table = {}
    for arm in arms:
        vals = []
        for s in EDGES:
            r = rows[s]
            n = r["n_spa"] if arm in ("T", "kc4") else r["n"]
            vals.append(r["counts"][arm] / n if n else float("nan"))
        disc = vals[EDGES.index(0.5)] - vals[0]
        table[arm] = {"by_edge": dict(zip((str(s) for s in EDGES), vals)), "disc_0.5": disc}
        print(f"{names[arm]:28s}" + "".join(f"{v * 100:8.1f}%" for v in vals) + f"   {disc * 100:+6.1f}")
    print()
    for s in EDGES:
        r = rows[s]
        print(f"  s={s}: median bars to pass — anytime {r['anytime_median_bar']}, peeked {r['peek_median_bar']}, build {r['build_median_bar']}")
    hl = harvey_liu(rows)
    print()
    print(f"HARVEY-LIU (pi_real={hl['pi_real']}, s*={hl['s_star']}): fixed 0.95 -> power {hl['fixed_0.95']['power']*100:.1f}%, "
          f"false pass {hl['fixed_0.95']['false_pass']*100:.1f}%, FDR {hl['fixed_0.95']['fdr']*100:.0f}%")
    if hl["fdr_5pct_hurdle"]:
        h = hl["fdr_5pct_hurdle"]
        print(f"  hurdle for FDR 5%: PSR>={h['hurdle']:.3f} -> power {h['power']*100:.1f}%, false pass {h['false_pass']*100:.2f}%")
    else:
        print("  no PSR hurdle reaches FDR 5% at this prior — the statistic cannot, on this n")

    null_n = table["N"]["by_edge"]["0.0"]
    calibrated = 0.02 <= null_n <= 0.10
    print()
    if a.plant_leak:
        # every arm's null pass must rise above its calibrated band
        leaked = null_n > 0.10
        print(f"PLANT leak: null pass under leak = {null_n*100:.1f}% -> {'RED (plant seen)' if leaked else 'GREEN — harness blind'}")
        return 0 if leaked else 2
    print(f"CALIBRATION: arm N null pass {null_n*100:.1f}% -> {'OK' if calibrated else 'WORLDS WRONG'}")
    if a.artifact:
        payload = {"seed": a.seed, "worlds": a.worlds, "spa_worlds": a.spa_worlds,
                   "edges": list(EDGES), "table": table, "harvey_liu": hl,
                   "bars_to_pass": {str(s): {"anytime": rows[s]["anytime_median_bar"],
                                             "peeked": rows[s]["peek_median_bar"],
                                             "build": rows[s]["build_median_bar"]} for s in EDGES},
                   "calibrated": calibrated}
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"artifact: {a.artifact}")
    return 0 if calibrated else 1


if __name__ == "__main__":
    sys.exit(main())
