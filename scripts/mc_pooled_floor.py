"""MC BREAK-TEST for build-order item 1 — POOL THE PAPER FLOOR (T-R12).

Seed 20260918. Runs the estate's OWN gate (`promotion_judge.
shortfall_ci_gate` / `t2_promotion_gate`), never a re-implementation.

THE RULED DESIGN UNDER TEST: T-R12 — "the T-R3 precision requirement may
pool shortfall observations across strategies of the same family on the
same venue"; basis "cost per trade is a venue/family property, not a
strategy property". The build assembles per (family, venue) before
calling the gate and reports per-strategy n beside pooled n.

WHAT THIS FILE IS FOR: to find where pooling LIES before it ships. The
gate has four conditions; pooling touches only (d). Condition (c) — the
strategy's OWN mean inside the dial — is still evaluated on the
strategy's own fills, which at n = 1..5 is a coin. So the leak to
measure is: a strategy whose TRUE cost exceeds the dial, inside a pool
of cheap siblings, passes (d) on their precision and (c) on its own
noise. If that probability is material, pooling as ruled needs a
diagnostic beside it — and the diagnostic's POWER must itself be
measured, or it is decoration.

ARMS
  0 CONTROL  — single-look coverage of the pooled CI on a homogeneous
               pool must be ~0.95, or this harness is wrong.
  1 GAIN     — homogeneous pool at the estate's measured trade rates:
               months to pass (d) pooled vs years per strategy.
  2 LEAK     — heterogeneous pool: one member's true mean ABOVE the dial.
               P(bad member passes (c) AND (d)) with pooling, by its
               own n. The break-test of T-R12 as ruled.
  3 KEY      — pool across VENUES (two dials): the pooled CI covers
               neither venue's truth. Why venue is in the key.
  4 POWER    — does Cochran's Q / I^2 detect arm 2's heterogeneity at
               the n where the gate passes? Measured, not assumed.
  5 DIE      — degenerate inputs must refuse, never pass.
  6 PINS     — the existing test file's pinned cases, replayed through
               the pooled assembly: nothing pinned may move.

R1 — BASES. Trade rates: derived from data (strategy_metrics.json,
2026-09-16). SD of paper shortfall: ASSUMPTION 15 bps, carried from
mc_anytime_valid_gate.py and labelled there — paper charges its declared
cost by construction, so real dispersion is zero today. Heterogeneity
statistic: Cochran (1954) Q; tau^2 by DerSimonian & Laird (1986); I^2
by Higgins & Thompson (2002). Cited from knowledge, not fetched.

GUARDS: mirror (n/a — no code search); silent pass (every arm returns a
dict and main refuses to summarise on an empty one); planted control.
DETERMINISM: fixed seed; no clock.

Usage: python scripts/mc_pooled_floor.py
"""

from __future__ import annotations

import json
import math
import pathlib
import sys

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing.promotion_judge import (   # noqa: E402
    JudgeMisuse, shortfall_ci_gate, t2_promotion_gate)

SEED = 20260918
N_PATHS = 20000
DIAL_EQ = 11.02            # 2 x 5.51, equity/ibkr as wired
DIAL_CR = 160.0            # 2 x 80, crypto/kraken as wired
SD = 15.0                  # ASSUMPTION — see docstring
FLOOR = 30
#: DEFECT FOUND BY RUN 1, KEPT AS A NOTE: arms 2 and 4 first used a pool of
#: 60 fills, but at SD 15 the pooled half-width is 3.8 bps against a limit of
#: 2.76, so condition (d) NEVER passed and the "leak" arm reported 0.0 while
#: measuring nothing. Arm 1 says 114 fills are needed; the pool is now 120.
N_POOL = 120
#: measured trades/yr, strategy_metrics.json 2026-09-16 (BH-ISUS-001 = 0)
RATES = {"S-BG-0238": 5.11, "S-BG-0239": 2.99, "S-BG-7669": 4.98,
         "S-BG-7685": 5.34, "S-BG-7900": 1.48, "S-BG-7903": 3.04,
         "S-BG-8878": 3.04}


# ------------------------------------------------- heterogeneity (the diag)

def cochran_q(groups):
    """groups: list of 1-D arrays, each a member's own fills (n >= 2).
    Returns (Q, df, I2, tau2) or None where it cannot be computed."""
    gs = [np.asarray(g, dtype=float) for g in groups if len(g) >= 2]
    if len(gs) < 2:
        return None
    means = np.array([g.mean() for g in gs])
    vars_ = np.array([g.var(ddof=1) for g in gs])
    ns = np.array([len(g) for g in gs])
    se2 = vars_ / ns
    if np.any(se2 <= 0):
        return None
    w = 1.0 / se2
    mu = (w * means).sum() / w.sum()
    q = float((w * (means - mu) ** 2).sum())
    df = len(gs) - 1
    c = w.sum() - (w ** 2).sum() / w.sum()
    tau2 = max(0.0, (q - df) / c) if c > 0 else 0.0
    i2 = max(0.0, (q - df) / q) if q > 0 else 0.0
    return q, df, i2, tau2


def q_crit(df):
    """Chi-square 95% critical values for small df (df 1..6). A priori
    table; beyond 6 the arm reports 'not tabulated' rather than guessing."""
    return {1: 3.841, 2: 5.991, 3: 7.815, 4: 9.488, 5: 11.070,
            6: 12.592}.get(df)


# ------------------------------------------------------------------ arms

def arm0_control(rng):
    """Single look at fixed n: coverage must be ~0.95."""
    n = 60
    x = rng.normal(0.0, SD, size=(N_PATHS, n))
    m = x.mean(1)
    hw = 1.96 * x.std(1, ddof=1) / math.sqrt(n)
    cov = float(np.mean(np.abs(m) <= hw))
    return {"n": n, "coverage": round(cov, 4),
            "ok": abs(cov - 0.95) < 0.01}


def arm1_gain(sd):
    """Fills needed for (d) at this SD, then years per strategy vs pooled."""
    need = FLOOR
    while need < 100000 and 1.96 * sd / math.sqrt(need) > 0.25 * DIAL_EQ:
        need += 1
    per = {k: round(need / r, 1) for k, r in RATES.items()}
    pooled_rate = sum(RATES.values())
    return {"fills_needed": need,
            "years_per_strategy": per,
            "pooled_rate_7": round(pooled_rate, 2),
            "years_pooled_7": round(need / pooled_rate, 2),
            "months_pooled_7": round(12 * need / pooled_rate, 1)}


def arm2_leak(rng):
    """One bad member (true mean 1.5 x dial) among k-1 good (true mean
    0.3 x dial). Pool precision comes from the good ones. Ask: with the
    bad member's OWN n at 1..10, how often does it pass (c) AND (d)?"""
    out = {}
    good_mean, bad_mean = 0.3 * DIAL_EQ, 1.5 * DIAL_EQ
    for k_good in (3, 6):
        for n_bad in (1, 2, 5, 10):
            n_good_each = max(2, (N_POOL - n_bad) // k_good)
            passes = 0
            leaks_c = 0
            for _ in range(2000):
                good = rng.normal(good_mean, SD, size=(k_good, n_good_each))
                bad = rng.normal(bad_mean, SD, size=n_bad)
                pooled = np.concatenate([good.ravel(), bad])
                own_mean = float(bad.mean())
                g = t2_promotion_gate(
                    parity_streak_unbroken=True,
                    paper_trade_count=n_bad, expected_trade_range=(1, 10**6),
                    paper_shortfall_mean_bps=own_mean, cost_dial_bps=DIAL_EQ,
                    pooled_shortfalls_bps=list(pooled))
                if g.conditions["c_shortfall_mean_inside_dial"]:
                    leaks_c += 1
                if g.passed:
                    passes += 1
            out[f"good{k_good}_badn{n_bad}"] = {
                "p_c_passes_on_noise": round(leaks_c / 2000, 3),
                "p_full_gate_passes": round(passes / 2000, 3)}
    return out


def arm3_key(rng):
    """Pool ibkr (dial 11.02) with kraken (dial 160): what does the pooled
    CI cover? Truth per venue is 0.4 x own dial."""
    n = 40
    a = rng.normal(0.4 * DIAL_EQ, SD, size=(N_PATHS, n))
    b = rng.normal(0.4 * DIAL_CR, 4 * SD, size=(N_PATHS, n))
    pooled = np.concatenate([a, b], axis=1)
    m = pooled.mean(1)
    hw = 1.96 * pooled.std(1, ddof=1) / math.sqrt(2 * n)
    cov_eq = float(np.mean(np.abs(m - 0.4 * DIAL_EQ) <= hw))
    cov_cr = float(np.mean(np.abs(m - 0.4 * DIAL_CR) <= hw))
    return {"coverage_of_ibkr_truth": round(cov_eq, 4),
            "coverage_of_kraken_truth": round(cov_cr, 4),
            "pooled_mean_bps": round(float(m.mean()), 2),
            "note": "a cross-venue pool brackets a number that is true of "
                    "no venue — venue must be in the key"}


def arm4_power(rng):
    """At the n where arm 2's pool would pass (d), does Q detect the bad
    member? Power at alpha 0.05, by the bad member's own n."""
    out = {}
    good_mean, bad_mean = 0.3 * DIAL_EQ, 1.5 * DIAL_EQ
    k_good = 3
    for n_bad in (2, 5, 10):
        n_good_each = max(2, (N_POOL - n_bad) // k_good)
        det = 0
        trials = 2000
        for _ in range(trials):
            good = rng.normal(good_mean, SD, size=(k_good, n_good_each))
            bad = rng.normal(bad_mean, SD, size=n_bad)
            r = cochran_q([*good, bad])
            if r is None:
                continue
            q, df, i2, tau2 = r
            crit = q_crit(df)
            if crit is not None and q > crit:
                det += 1
        # false-alarm rate on a homogeneous pool of the same shape
        fa = 0
        for _ in range(trials):
            good = rng.normal(good_mean, SD, size=(k_good + 1, n_good_each))
            r = cochran_q(list(good))
            if r is None:
                continue
            q, df, _, _ = r
            crit = q_crit(df)
            if crit is not None and q > crit:
                fa += 1
        out[f"badn{n_bad}"] = {"power": round(det / trials, 3),
                               "false_alarm_homog": round(fa / trials, 3)}
    return out


def arm5_die():
    out = {}
    try:
        shortfall_ci_gate([], cost_dial_bps=DIAL_EQ)
        out["empty_pool"] = "refused (n=0 below floor)"
    except JudgeMisuse as e:
        out["empty_pool"] = f"raised: {e}"
    r = shortfall_ci_gate([5.0] * 40, cost_dial_bps=DIAL_EQ)
    out["zero_variance_pool"] = ("PASSES hw=0 — a pool of identical fills "
                                 "is the paper ruler measuring itself; "
                                 "reported, this is the known paper state"
                                 if r.met else "refused")
    try:
        shortfall_ci_gate([5.0] * 40, cost_dial_bps=0.0)
        out["zero_dial"] = "PASSED — DEFECT"
    except JudgeMisuse:
        out["zero_dial"] = "raised (correct)"
    out["q_single_member"] = ("None (correct)"
                              if cochran_q([[1.0, 2.0]]) is None else "DEFECT")
    out["q_member_n1"] = ("None (correct)"
                          if cochran_q([[1.0], [2.0, 3.0]]) is None
                          else "DEFECT")
    return out


def arm6_pins():
    """The test file's pinned cases through the gate — unchanged."""
    base = dict(parity_streak_unbroken=True, paper_trade_count=35,
                expected_trade_range=(1, 100), paper_shortfall_mean_bps=6.0,
                cost_dial_bps=40.0,
                pooled_shortfalls_bps=[5.0 + 0.1 * i for i in range(35)])
    ok = t2_promotion_gate(**base).passed
    each = [
        not t2_promotion_gate(**{**base, "parity_streak_unbroken": False}).passed,
        not t2_promotion_gate(**{**base, "paper_trade_count": 0}).passed,
        not t2_promotion_gate(**{**base, "paper_shortfall_mean_bps": 50.0}).passed,
        not t2_promotion_gate(**{**base, "pooled_shortfalls_bps": [6.0] * 10}).passed,
    ]
    return {"all_four_pass": ok, "each_fails_alone": all(each),
            "floor_reason": t2_promotion_gate(
                **{**base, "pooled_shortfalls_bps": [6.0] * 10}).reason[:60]}


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    rng = np.random.default_rng(SEED)
    results = {
        "0_control": arm0_control(np.random.default_rng(SEED + 0)),
        "1_gain": arm1_gain(SD),
        "2_leak": arm2_leak(np.random.default_rng(SEED + 2)),
        "3_key": arm3_key(np.random.default_rng(SEED + 3)),
        "4_power": arm4_power(np.random.default_rng(SEED + 4)),
        "5_die": arm5_die(),
        "6_pins": arm6_pins(),
    }
    empty = [k for k, v in results.items() if not v]
    if empty:
        print(f"HARNESS REFUSES TO SUMMARISE: arms {empty} returned nothing.")
        return 2
    if not results["0_control"]["ok"]:
        print("PLANTED CONTROL FAILED — harness wrong; nothing below counts.")
        print(json.dumps(results["0_control"]))
        return 2
    print(f"MC POOLED FLOOR  seed {SEED}  paths {N_PATHS}  sd {SD} (assumed)")
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
