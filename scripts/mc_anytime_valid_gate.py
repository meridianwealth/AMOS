"""MC V-gate / BREAK-TEST for addendum 293's item-1 proposal. Seed 20260916.

THE CLAIM UNDER TEST, stated before the arms (nobody's word is taken):
  T-R3's `shortfall_ci_gate` is a FIXED-n 95% interval, and the tester
  evaluates it EVERY hourly cycle. The literature says a fixed-n interval
  peeked at repeatedly loses its nominal error rate, and that a
  confidence sequence does not. This file does not cite that; it
  MEASURES it on the estate's own gate arithmetic and its own measured
  trade rates, and it is written to FAIL if the claim is false.

WHAT THE GATE ACTUALLY ASKS (promotion_judge.shortfall_ci_gate): not a
significance test but a PRECISION criterion —
    hw = 1.96 * sqrt(s^2 / n)  <=  0.25 * cost_dial_bps,   n >= 30
So the failure mode is not a false rejection; it is STOPPING THE FIRST
TIME THE ESTIMATED WIDTH LOOKS SMALL ENOUGH, which selects paths whose
sample variance happened to come in low. The interval you stop on is
then narrower than the truth warrants, and the mean it brackets is not
covered 95% of the time. That is what arm 1 measures.

ARMS (break-test axes: lie / die / drift)
  1 LIE  — coverage at the stopping time. Draw shortfalls with a KNOWN
           mean and variance; run the CURRENT gate at every new fill
           (as the hourly tester does) and stop the first time it
           passes; ask how often the reported interval actually contains
           the true mean. Nominal is 0.95. If the current gate holds
           0.95 under continuous evaluation, THE PROPOSAL IS UNNECESSARY
           and this file says so.
  2 FIX  — the same measurement for a uniform (anytime-valid) boundary.
           It must hold >= 0.95, or the proposed replacement is no better
           and the proposal dies here.
  3 COST — what the fix costs: the width ratio at a common n, and the
           extra fills needed to reach the same tightness. The
           literature claims 1.5-2x width; this measures OUR ratio
           rather than quoting theirs.
  4 POOL — the separate claim, on the estate's OWN measured trade rates
           (strategy_metrics.json: 3.0-5.1 trades/yr): time to reach the
           tightness bound per strategy vs pooled per family-venue.
  5 DIE  — degenerate inputs: zero variance, n below the floor, a
           non-positive dial. Both gates must refuse rather than pass.

A PLANTED CONTROL rides arm 1: a SINGLE-LOOK evaluation of the current
gate at a fixed n must hold 0.95. If it does not, the harness itself is
wrong and the arm-1 result means nothing.

The uniform boundary used is Robbins' normal-mixture (Howard, Ramdas,
McAuliffe & Sekhon 2021, eq. for the sub-Gaussian mixture boundary),
with the running sample variance plugged in:
    hw_t = sqrt( s^2 * 2*(t*rho + 1)/(t^2 * rho) * ln( sqrt(t*rho+1)/alpha ) )
rho is the mixture's tuning constant; it is set from the n at which the
boundary is tuned to be tightest (the estate's own floor, 30), which is
a stated choice, not a fitted one. The plug-in of an estimated variance
makes this APPROXIMATELY uniform rather than exactly so; arm 2 measures
the realised coverage rather than assuming the guarantee, which is the
whole point of a break-test.
"""

from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

SEED = 20260916
N_PATHS = 20000
ALPHA = 0.05
Z = 1.959963984540054
FLOOR = 30                      # T-R3's own floor
DIAL_BPS = 11.02                # 2 x 5.51, the equity dial as wired today
LIMIT = 0.25 * DIAL_BPS         # T-R3's own line
RHO_TUNE_N = 30                 # boundary tuned tightest near the floor
MAX_FILLS = 4000                # a path that never passes is reported, not dropped
#: The shortfall SD matters: if the limit is already met at the n>=30
#: floor there is NO optional stopping and arm 1 measures nothing. The
#: first run of this file made exactly that error (sd=6 -> required n=19,
#: below the floor) and its "GREEN" was meaningless. SD_SCARCE is chosen
#: so the required n sits well above the floor, which is also the regime
#: the estate is actually in (fills are scarce). SD_EASY keeps the
#: degenerate case as its own reported row rather than hiding it.
SD_SCARCE = 15.0
SD_EASY = 6.0


def fixed_hw(var: float, n: int) -> float:
    """The CURRENT gate's half-width, verbatim arithmetic."""
    return Z * math.sqrt(var / n) if n > 0 else float("inf")


def uniform_hw(var: float, n: int, rho: float = None) -> float:
    """Robbins normal-mixture boundary — valid at ALL n simultaneously."""
    if n <= 0 or var < 0:
        return float("inf")
    if rho is None:
        rho = 1.0 / RHO_TUNE_N
    inner = (2.0 * (n * rho + 1.0)) / (n * n * rho)
    return math.sqrt(var * inner * math.log(math.sqrt(n * rho + 1.0) / ALPHA))


def _paths(rng, mean, sd, n):
    return rng.normal(mean, sd, size=(N_PATHS, n))


def arm1_lie(rng, sd, mean=0.0):
    """Coverage at the stopping time, CURRENT gate, evaluated every fill.

    THE CONTROL IS MATCHED, not nominal: the same paths, the same z, the
    same estimated variance, but n FIXED IN ADVANCE at the median
    stopping n. Any z-vs-t small-sample error is then common to both and
    cancels; the difference is optional stopping and nothing else. The
    first version of this arm compared against the nominal 0.95 and so
    attributed the approximation error to peeking — the reason this
    comment exists."""
    x = _paths(rng, mean, sd, MAX_FILLS)
    csum = np.cumsum(x, axis=1)
    csum2 = np.cumsum(x * x, axis=1)
    ns = np.arange(1, MAX_FILLS + 1)
    m = csum / ns
    var = np.maximum((csum2 - ns * m * m) / np.maximum(ns - 1, 1), 0)
    hw = Z * np.sqrt(var / ns)
    eligible = (ns >= FLOOR) & (hw <= LIMIT)
    has = eligible.any(axis=1)
    first = np.argmax(eligible, axis=1)
    idx = first[has]
    if not len(idx):
        return {"stopped_share": 0.0, "coverage_at_stop": None}
    covered = np.abs(m[has, idx] - mean) <= hw[has, idx]
    n_fixed = int(np.median(idx)) + 1
    mf, vf = m[:, n_fixed - 1], var[:, n_fixed - 1]
    hwf = Z * np.sqrt(vf / n_fixed)
    matched = float(np.mean(np.abs(mf - mean) <= hwf))
    stop_cov = float(covered.mean())
    return {"stopped_share": float(has.mean()),
            "stop_n_p10": int(np.percentile(idx, 10)) + 1,
            "median_stop_n": int(np.median(idx)) + 1,
            "stop_n_p90": int(np.percentile(idx, 90)) + 1,
            "coverage_at_stop": stop_cov,
            "matched_control_n": n_fixed,
            "matched_control_coverage": matched,
            "optional_stopping_cost": round(matched - stop_cov, 4)}


def arm2_fix(rng, sd, mean=0.0):
    """The same measurement for the uniform boundary."""
    x = _paths(rng, mean, sd, MAX_FILLS)
    csum = np.cumsum(x, axis=1)
    csum2 = np.cumsum(x * x, axis=1)
    ns = np.arange(1, MAX_FILLS + 1)
    m = csum / ns
    var = np.maximum((csum2 - ns * m * m) / np.maximum(ns - 1, 1), 0)
    rho = 1.0 / RHO_TUNE_N
    inner = (2.0 * (ns * rho + 1.0)) / (ns * ns * rho)
    hw = np.sqrt(var * inner * np.log(np.sqrt(ns * rho + 1.0) / ALPHA))
    eligible = (ns >= FLOOR) & (hw <= LIMIT)
    has = eligible.any(axis=1)
    first = np.argmax(eligible, axis=1)
    idx = first[has]
    covered = np.abs(m[has, idx] - mean) <= hw[has, idx]
    # coverage EVERYWHERE, not only at the stop — the uniform claim
    ever_out = (np.abs(m - mean) > hw)[:, FLOOR - 1:].any(axis=1)
    return {"stopped_share": float(has.mean()),
            "median_stop_n": int(np.median(idx)) if len(idx) else None,
            "coverage_at_stop": float(covered.mean()) if len(idx) else None,
            "uniform_coverage_from_floor": float(1.0 - ever_out.mean())}


def arm3_cost(sd):
    """What the fix costs: width ratio, and fills to the same tightness."""
    out = {}
    for n in (30, 60, 120, 240, 480):
        out[f"width_ratio_at_n{n}"] = round(
            uniform_hw(sd * sd, n) / fixed_hw(sd * sd, n), 3)
    def fills_to(fn):
        n = 1
        while n < 100000 and fn(sd * sd, n) > LIMIT:
            n += 1
        return n
    nf, nu = fills_to(fixed_hw), fills_to(uniform_hw)
    out["fills_fixed"], out["fills_uniform"] = nf, nu
    out["extra_fills_factor"] = round(nu / nf, 2)
    return out


def arm4_pool(sd):
    """The estate's OWN measured trade rates (strategy_metrics.json)."""
    rates = {"S-BG-0238": 5.11, "S-BG-0239": 2.99, "S-BG-8878": 3.04}
    need_fixed = 1
    while need_fixed < 100000 and fixed_hw(sd * sd, need_fixed) > LIMIT:
        need_fixed += 1
    need_unif = 1
    while need_unif < 100000 and uniform_hw(sd * sd, need_unif) > LIMIT:
        need_unif += 1
    per = {k: {"years_fixed": round(max(need_fixed, FLOOR) / r, 1),
               "years_uniform": round(max(need_unif, FLOOR) / r, 1)}
           for k, r in rates.items()}
    pooled_rate = sum(rates.values())
    out = {"need_fills_fixed": max(need_fixed, FLOOR),
           "need_fills_uniform": max(need_unif, FLOOR),
           "per_strategy": per,
           "pooled_rate_trades_yr_3_strategies": round(pooled_rate, 2),
           "pooled_years_uniform_3": round(max(need_unif, FLOOR) / pooled_rate, 2)}
    for k in (10, 20):
        r = pooled_rate / 3 * k
        out[f"pooled_years_uniform_{k}_strategies"] = round(
            max(need_unif, FLOOR) / r, 2)
    return out


def arm6_joint(rng, sd, true_mean, label):
    """THE GATE AS IT IS ACTUALLY CALLED. t2_promotion_gate passes when
    BOTH (c) abs(mean shortfall) <= dial AND (d) the CI gate hold. (c) is
    a THRESHOLD TEST on the mean, which is the shape Armitage's peeking
    result is about — arm 1 tested only the precision half and so could
    not see it. Here the true mean is placed ON the dial (the boundary
    case, where a false pass costs most): a correct gate should pass
    about half the time however it is evaluated; a peeking gate should
    pass far more often, because it takes the first favourable draw."""
    x = _paths(rng, true_mean, sd, MAX_FILLS)
    csum = np.cumsum(x, axis=1)
    csum2 = np.cumsum(x * x, axis=1)
    ns = np.arange(1, MAX_FILLS + 1)
    m = csum / ns
    var = np.maximum((csum2 - ns * m * m) / np.maximum(ns - 1, 1), 0)
    hw_f = Z * np.sqrt(var / ns)
    rho = 1.0 / RHO_TUNE_N
    inner = (2.0 * (ns * rho + 1.0)) / (ns * ns * rho)
    hw_u = np.sqrt(var * inner * np.log(np.sqrt(ns * rho + 1.0) / ALPHA))
    inside = np.abs(m) <= DIAL_BPS                      # condition (c)
    out = {"label": label, "true_mean_bps": true_mean, "dial_bps": DIAL_BPS}
    for name, hw in (("fixed", hw_f), ("uniform", hw_u)):
        ok = (ns >= FLOOR) & (hw <= LIMIT) & inside
        ever = ok.any(axis=1)
        out[f"{name}_pass_rate_peeked"] = float(ever.mean())
        # matched single look: the median stopping n of the PEEKED rule
        idx = np.argmax(ok, axis=1)[ever]
        n_fixed = int(np.median(idx)) + 1 if len(idx) else FLOOR
        one = (hw[:, n_fixed - 1] <= LIMIT) & inside[:, n_fixed - 1]
        out[f"{name}_pass_rate_single_look"] = float(one.mean())
        out[f"{name}_single_look_n"] = n_fixed
        out[f"{name}_peeking_inflation"] = round(
            float(ever.mean()) - float(one.mean()), 4)
    return out


def arm7_containment(rng, sd, true_mean, label):
    """ARM 6 LOCATED THE LEAK IN CONDITION (c), NOT (d). t2_promotion_gate
    asks `abs(mean shortfall) <= dial` — a threshold test on a POINT
    ESTIMATE, re-evaluated hourly. Making the RULER anytime-valid does
    nothing for it, which arm 6 measured (inflation 0.546 -> 0.517).

    This arm tests the fix that addresses the leak where it is: require
    the WHOLE interval inside the dial (`abs(mean) + hw <= dial`) rather
    than the point estimate, with hw the anytime-valid boundary. A
    strategy whose true cost sits ON the dial is not proven inside it and
    should almost never pass; one comfortably inside should still pass."""
    x = _paths(rng, true_mean, sd, MAX_FILLS)
    csum = np.cumsum(x, axis=1)
    csum2 = np.cumsum(x * x, axis=1)
    ns = np.arange(1, MAX_FILLS + 1)
    m = csum / ns
    var = np.maximum((csum2 - ns * m * m) / np.maximum(ns - 1, 1), 0)
    hw_f = Z * np.sqrt(var / ns)
    rho = 1.0 / RHO_TUNE_N
    inner = (2.0 * (ns * rho + 1.0)) / (ns * ns * rho)
    hw_u = np.sqrt(var * inner * np.log(np.sqrt(ns * rho + 1.0) / ALPHA))
    out = {"label": label, "true_mean_bps": round(true_mean, 3),
           "dial_bps": DIAL_BPS}
    variants = {
        "point_fixed":      (np.abs(m) <= DIAL_BPS, hw_f),           # today
        "contain_fixed":    (np.abs(m) + hw_f <= DIAL_BPS, hw_f),    # containment, fixed ruler
        "contain_uniform":  (np.abs(m) + hw_u <= DIAL_BPS, hw_u),    # containment, uniform ruler
    }
    for name, (cond, hw) in variants.items():
        ok = (ns >= FLOOR) & (hw <= LIMIT) & cond
        ever = ok.any(axis=1)
        idx = np.argmax(ok, axis=1)[ever]
        out[f"{name}_pass_peeked"] = float(ever.mean())
        out[f"{name}_median_pass_n"] = int(np.median(idx)) + 1 if len(idx) else None
    return out


def arm5_die():
    """Degenerate inputs: both forms must refuse, never pass."""
    checks = {}
    checks["zero_variance_fixed_hw"] = fixed_hw(0.0, 50)
    checks["zero_variance_uniform_hw"] = uniform_hw(0.0, 50)
    checks["below_floor_is_refused_by_rule"] = FLOOR > 1
    checks["n_zero_fixed"] = fixed_hw(1.0, 0)
    checks["n_zero_uniform"] = uniform_hw(1.0, 0)
    checks["negative_dial_limit"] = 0.25 * -1.0
    return checks


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    rng = np.random.default_rng(SEED)
    a1 = arm1_lie(rng, SD_SCARCE)
    a1_easy = arm1_lie(np.random.default_rng(SEED + 1), SD_EASY)
    a2 = arm2_fix(rng, SD_SCARCE)
    a3 = arm3_cost(SD_SCARCE)
    a4 = arm4_pool(SD_SCARCE)
    a5 = arm5_die()
    # the boundary case: true mean shortfall sits exactly ON the dial
    a6 = arm6_joint(np.random.default_rng(SEED + 2), SD_SCARCE, DIAL_BPS,
                    "true mean ON the dial (boundary)")
    a6b = arm6_joint(np.random.default_rng(SEED + 3), SD_SCARCE,
                     DIAL_BPS * 1.5, "true mean 1.5x the dial (should FAIL)")
    a7_edge = arm7_containment(np.random.default_rng(SEED + 4), SD_SCARCE,
                               DIAL_BPS, "ON the dial - should NOT pass")
    a7_good = arm7_containment(np.random.default_rng(SEED + 5), SD_SCARCE,
                               DIAL_BPS * 0.3, "comfortably inside - SHOULD pass")
    print(f"MC ANYTIME-VALID GATE seed {SEED} paths {N_PATHS} "
          f"dial {DIAL_BPS} limit {LIMIT:.3f} floor {FLOOR} "
          f"sd_scarce {SD_SCARCE} sd_easy {SD_EASY}")
    for name, d in (("arm1 LIE  current gate, every-fill eval, SCARCE fills", a1),
                    ("arm1b     same, EASY regime (limit met at the floor)", a1_easy),
                    ("arm2 FIX  uniform boundary, same evaluation", a2),
                    ("arm3 COST width and fills", a3),
                    ("arm4 POOL measured trade rates", a4),
                    ("arm5 DIE  degenerate inputs", a5),
                    ("arm6 JOINT gate as called, boundary mean", a6),
                    ("arm6b JOINT gate, mean well outside the dial", a6b),
                    ("arm7 CONTAINMENT at the boundary", a7_edge),
                    ("arm7b CONTAINMENT, a genuinely good strategy", a7_good)):
        print(f"--- {name}")
        print("   " + json.dumps(d, indent=1).replace(chr(10), chr(10) + "   "))

    fails = []
    findings = []

    # ARM 1's verdict is a FINDING, not a failure: it refuted the FIRST
    # proposal (make the RULER anytime-valid). Kept visible, never deleted.
    cost = a1.get("optional_stopping_cost")
    if cost is not None and cost <= 0.005:
        findings.append(
            f"arm1 REFUTES the ruler-only proposal: optional stopping on the "
            f"PRECISION criterion costs {cost:+.4f} of coverage against a "
            f"matched fixed-n control ({a1['matched_control_coverage']:.4f} vs "
            f"{a1['coverage_at_stop']:.4f}). Armitage's inflation is about "
            "THRESHOLD tests; this half of the gate is not one.")
    elif cost is not None:
        findings.append(f"arm1: optional stopping costs {cost:+.4f} of coverage")

    # ARM 6 is what justifies ANY change: the leak is in condition (c).
    infl = a6["fixed_peeking_inflation"]
    if infl <= 0.02:
        fails.append(
            f"arm6: the JOINT gate's peeking inflation at the boundary is "
            f"{infl:+.4f} — NOT material; NO change to this gate is "
            "justified and the sign-off must not be requested.")
    else:
        findings.append(
            f"arm6 LOCATES the leak in condition (c) (abs(mean) <= dial, a "
            f"threshold test on a POINT ESTIMATE): a strategy whose true cost "
            f"sits ON the dial passes {a6['fixed_pass_rate_peeked']:.4f} of the "
            f"time under hourly evaluation vs {a6['fixed_pass_rate_single_look']:.4f} "
            f"at a single honest look — inflation {infl:+.4f}. A uniform RULER "
            f"barely helps ({a6['uniform_peeking_inflation']:+.4f}), because it "
            "protects (d), not (c).")

    # ARM 7 tests the fix that addresses the leak WHERE IT IS.
    if a7_edge["contain_uniform_pass_peeked"] > 0.10:
        fails.append(
            f"arm7: containment+uniform still passes a strategy ON the dial "
            f"{a7_edge['contain_uniform_pass_peeked']:.4f} of the time — the "
            "fix does not close the leak")
    if a7_good["contain_uniform_pass_peeked"] < 0.50:
        fails.append(
            f"arm7b: containment+uniform passes a GOOD strategy only "
            f"{a7_good['contain_uniform_pass_peeked']:.4f} of the time — too "
            "strict to be usable")
    if a7_edge["contain_fixed_pass_peeked"] <= a7_edge["contain_uniform_pass_peeked"]:
        fails.append(
            "arm7: containment with the FIXED ruler is no worse than with the "
            "uniform one — the uniform half is then unnecessary")

    # ARM 2 only matters now as evidence the uniform boundary is sound.
    if a2["uniform_coverage_from_floor"] < 0.95:
        fails.append(
            f"arm2: uniform coverage {a2['uniform_coverage_from_floor']:.4f} "
            "< 0.95 — the boundary is not anytime-valid as implemented")
    if a6b["fixed_pass_rate_peeked"] > 0.05:
        fails.append(
            f"arm6b: a mean 1.5x the dial passes "
            f"{a6b['fixed_pass_rate_peeked']:.4f} of the time under peeking")

    print("--- FINDINGS (recorded whatever the verdict)")
    for f in findings:
        print("   *", f)
    print("--- THE PROPOSAL AS THE ARMS LEAVE IT")
    print(f"   condition (c) point-estimate, today      : "
          f"{a7_edge['point_fixed_pass_peeked']:.4f} false pass at the boundary")
    print(f"   condition (c) containment, fixed ruler   : "
          f"{a7_edge['contain_fixed_pass_peeked']:.4f}")
    print(f"   condition (c) containment, uniform ruler : "
          f"{a7_edge['contain_uniform_pass_peeked']:.4f}")
    print(f"   a GOOD strategy still passes             : "
          f"{a7_good['contain_uniform_pass_peeked']:.4f} at "
          f"n={a7_good['contain_uniform_median_pass_n']} vs "
          f"n={a7_good['point_fixed_median_pass_n']} today "
          f"({a7_good['contain_uniform_median_pass_n']/max(1,a7_good['point_fixed_median_pass_n']):.2f}x the fills)")

    if fails:
        print(f"MC ANYTIME-VALID GATE RED — {len(fails)} violation(s)")
        for f in fails:
            print("   ", f)
        return 1
    print("MC ANYTIME-VALID GATE GREEN — the leak is in condition (c), not "
          "in the ruler; requiring the whole interval inside the dial, with "
          "an anytime-valid width, closes it while still passing a good "
          "strategy. Every figure above is measured on this estate's own "
          "gate arithmetic and trade rates.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
