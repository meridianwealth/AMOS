"""F18 STATISTICAL-POLICY gate — the break test for CL-15 and CL-97.

Six invariants, each stated as a property of the estate's OWN code (the
MinTRL in `research/deflated_sharpe`, the attribution in `research/
sufficiency_attribution`, the rule and the evaluation ban in `research/
outlier_policy` at the values in `config/outlier_policy.yaml`), each paired
with a PLANT that violates it on the same path and must read RED:

  I1  MORE BARS DO NOT REACH MinTRL. At a fixed calendar span the door's pass
      rate at 1d, 1h and 15m sampling agrees within 4 standard errors.
      Plant: the per-bar Sharpe NOT rescaled by sqrt(k) — the model the
      CL-15 row's remedy implies — must separate.
  I2  MORE CALENDAR DOES. Pass rate rises with the span (x1, x2, x4).
      Plant: the same three spans with the edge removed must NOT rise.
  I3  BREADTH DOES, CAPPED BY CORRELATION. 16 uncorrelated bets pass more
      than 16 at rho 0.3 by a margin, and the module's own instrument count
      is None exactly where m^2 rho >= 1. Plant: rho 0.3 treated as 0.
  I4  THE DATA-ERROR RULE DISCRIMINATES, at the policy file's values, on
      three planted worlds: large glitches caught >= 85%, real jumps and real
      one-bar overreactions flagged <= 2%, clean bars <= 1 per 10,000.
      Plant: the estate's running R8MAD rule on the same worlds must fail it.
  I5  THE GRANULARITY ALLOWANCE IS LOAD-BEARING. A valid series quantised to
      one significant digit yields no exclusion. Plant: the same rule with
      granularity_ticks 0 must exclude.
  I6  EVALUATION P&L IS NOT WINSORIZED, AND HERE IS WHY. Raw PSR's false
      pass on zero-edge short-volatility P&L stays near nominal. Plant: the
      same series winsorized at 1%/99% must exceed 25%.

The verdict names how many plants RAN and how many read RED — a gate once
claimed GREEN with zero plants run. Run twice on one seed and diff: the
numbers must be identical (no hash seeding, no clock).

Usage:
    py -3.14 scripts/mc_f18_statistical_policy.py --seed 20261007 [--write]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research.deflated_sharpe import (  # noqa: E402
    DeflatedSharpeMisuse, minimum_track_record_length)
from adaptive_apex.research.outlier_policy import (  # noqa: E402
    load_policy, neighbour_flags, scan_with_policy, winsorization_flattery)
from adaptive_apex.research.sufficiency_attribution import (  # noqa: E402
    instruments_for_sharpe_multiple)

R24 = {
    "red": ["I1 plant: per-bar Sharpe not rescaled by sqrt(k) separates the "
            "intraday pass rates",
            "I2 plant: no edge, so a longer span does not raise the pass rate",
            "I3 plant: rho 0.3 treated as independent breadth",
            "I4 plant: the running R8MAD rule flags real jumps",
            "I5 plant: granularity_ticks 0 excludes valid price increments",
            "I6 plant: winsorized zero-edge short-vol P&L passes PSR"],
    "green": ["I1-I6 twins: the estate's own MinTRL, attribution, policy rule "
              "and raw-P&L PSR on the same worlds"],
    "same_path": "each plant and twin run the same estate function on the "
                 "same seeded world; only the property under test differs",
    "seeds": {"fixed": [20261007, 20261008], "fresh": "the run day, as --seed"},
}

ARTIFACT = os.path.join("artifacts", "mc_f18_statistical_policy.json")
YEARS = 1917 / 252   # the judged store's median daily holdout (2026-10-07)


# --------------------------------------------------------------- MinTRL door

def _moments(x):
    m = x.mean(); d = x - m; s2 = (d ** 2).mean()
    return float((d ** 3).mean() / s2 ** 1.5), float((d ** 4).mean() / s2 ** 2)


def _door_pass(x) -> bool:
    """The door as `scripts/loop_background.py` runs it: MinTRL on the
    holdout's own Sharpe, threshold 0; Sharpe <= 0 is 'never'."""
    sr = x.mean() / x.std(ddof=1)
    if sr <= 0:
        return False
    sk, ku = _moments(x)
    try:
        return len(x) >= minimum_track_record_length(
            sharpe=float(sr), threshold=0.0, skewness=sk, kurtosis=ku)
    except DeflatedSharpeMisuse:
        return False


def _rate(rng, n, sr_bar, reps):
    hits = 0
    for _ in range(reps):
        e = rng.standard_t(4, size=n) / math.sqrt(2.0)
        hits += _door_pass(e + sr_bar)
    return hits / reps


def _se(p, n):
    return math.sqrt(max(p * (1 - p), 1e-6) / n)


def i1(rng, reps):
    out, plant = {}, {}
    for k in (1, 7, 26):
        n = int(YEARS * 252 * k)
        out[k] = _rate(rng, n, 0.5 / math.sqrt(252 * k), reps)
        plant[k] = _rate(rng, n, 0.5 / math.sqrt(252), reps)   # not rescaled
    spread = max(out.values()) - min(out.values())
    tol = 4 * math.sqrt(2) * max(_se(p, reps) for p in out.values())
    pspread = max(plant.values()) - min(plant.values())
    return {"rates": out, "spread": spread, "tolerance": tol,
            "holds": spread <= tol,
            "plant_rates": plant, "plant_red": pspread > tol}


def i2(rng, reps):
    rates = [_rate(rng, int(YEARS * m * 252), 0.5 / math.sqrt(252), reps)
             for m in (1, 2, 4)]
    null = [_rate(rng, int(YEARS * m * 252), 0.0, reps) for m in (1, 2, 4)]
    tol = 4 * _se(0.05, reps)
    return {"rates": rates, "holds": rates[0] < rates[1] < rates[2],
            "plant_rates": null,
            "plant_red": not (null[2] - null[0] > tol)}


def _pooled_rate(rng, m, rho, reps):
    """A REAL pooled book: m instruments, each annual SR 0.3, correlated at
    `rho` through one common factor, averaged equal-weight — simulated, not
    read off the effective-count formula, so the formula is TESTED here."""
    n = int(YEARS * 252)
    mu = 0.3 / math.sqrt(252)
    hits = 0
    for _ in range(reps):
        f = rng.standard_normal(n)
        idio = rng.standard_normal((m, n))
        legs = math.sqrt(rho) * f + math.sqrt(1 - rho) * idio + mu
        hits += _door_pass(legs.mean(axis=0))
    return hits / reps


def i3(rng, reps):
    """The breadth route as `sufficiency_attribution` models it, against a
    simulated correlated book. First draft's plant re-used the invariant's
    own margin and so could never disagree with it — replaced by an
    independent simulation (break-tested 2026-10-07)."""
    def formula_rate(m, rho):
        s = 0.3 * math.sqrt(m / (1 + (m - 1) * rho))
        return _rate(rng, int(YEARS * 252), s / math.sqrt(252), reps)
    sim_corr = _pooled_rate(rng, 16, 0.3, reps)
    sim_indep = _pooled_rate(rng, 16, 0.0, reps)
    f_corr = formula_rate(16, 0.3)
    tol = 4 * math.sqrt(2) * max(_se(sim_corr, reps), _se(f_corr, reps))
    cap_ok = (instruments_for_sharpe_multiple(1.9, 0.3) is None
              and instruments_for_sharpe_multiple(1.8, 0.3) is not None)
    return {"simulated_rho0.3_M16": sim_corr, "formula_rho0.3_M16": f_corr,
            "simulated_independent_M16": sim_indep, "tolerance": tol,
            "cap_exact": cap_ok,
            "holds": abs(sim_corr - f_corr) <= tol and cap_ok,
            # PLANT: an independent book read at the rho-0.3 formula — the
            # formula must NOT fit a book whose correlation it misstates
            "plant_red": abs(sim_indep - f_corr) > tol}


# -------------------------------------------------------------- data errors

def _garch_t(rng, n, df, omega, a, b, stale):
    r = np.empty(n); h = omega / (1 - a - b)
    z = rng.standard_t(df, n) / math.sqrt(df / (df - 2))
    for i in range(n):
        r[i] = math.sqrt(h) * z[i]; h = omega + a * r[i] ** 2 + b * h
    if stale:
        r[rng.random(n) < stale] = 0.0
    return r


WORLDS = {"equity_1d": (4, 2e-6, 0.08, 0.90, 0.00),
          "crypto_1h": (3, 4e-7, 0.10, 0.88, 0.05),
          "illiquid": (3, 4e-6, 0.08, 0.90, 0.35)}


def _world(rng, params, n=1500):
    r = _garch_t(rng, n, *params)
    truth = {}
    for j in rng.choice(np.arange(100, n - 100), 3, replace=False):
        r[j] += rng.choice([-1, 1]) * rng.uniform(0.15, 0.40)
        r[j + 1:j + 21] *= 3
        truth[int(j) + 1] = "real"
    for j in rng.choice(np.arange(100, n - 100), 2, replace=False):
        if any(t in truth for t in (j, j + 1, j + 2)):
            continue
        big = rng.choice([-1, 1]) * 8 * r[max(0, j - 50):j].std()
        r[j] += big; r[j + 1] -= 0.5 * big
        truth[int(j) + 1] = "real"
    p = 100 * np.exp(np.concatenate([[0.0], np.cumsum(r)]))
    free = [i for i in range(60, n - 60) if all(abs(i - t) > 3 for t in truth)]
    for c, i in enumerate(rng.choice(free, 6, replace=False)):
        kind = c % 3
        if kind == 0:
            p[i] *= 10.0 if rng.random() < 0.5 else 0.1
        elif kind == 1:
            p[i] *= rng.uniform(1.5, 3) ** rng.choice([-1, 1])
        else:
            p[i] = 0.0
        truth[int(i)] = "glitch"
    return p, truth


def _r8mad(p):
    lp = np.log(np.where(p > 0, p, np.nan)); lr = np.diff(lp)
    v = lr[np.isfinite(lr)]; med = np.median(v)
    mad = np.median(np.abs(v - med)) or 1e-9
    return set((np.where(np.abs(np.nan_to_num(lr, nan=1e9) - med)
                         > 8 * mad)[0] + 1).tolist())


def i4(rng, reps, policy):
    agg = {"rule": {"g": [0, 0], "r": [0, 0], "bg": [0, 0]},
           "r8mad": {"g": [0, 0], "r": [0, 0], "bg": [0, 0]}}
    for params in WORLDS.values():
        for _ in range(reps):
            p, truth = _world(rng, params)
            near = set()
            for t in truth:
                near |= {t - 1, t, t + 1}
            for name, flags in (("rule", set(scan_with_policy(list(p), policy).indices)),
                                ("r8mad", _r8mad(p))):
                a = agg[name]
                for t, lab in truth.items():
                    if lab == "glitch":
                        a["g"][0] += t in flags; a["g"][1] += 1
                    else:
                        a["r"][0] += bool(flags & {t - 1, t, t + 1}); a["r"][1] += 1
                a["bg"][0] += len(flags - near); a["bg"][1] += len(p) - len(near)

    def summary(a):
        return {"glitch_recall": a["g"][0] / a["g"][1],
                "real_flagged": a["r"][0] / a["r"][1],
                "clean_per_10k": 1e4 * a["bg"][0] / a["bg"][1]}

    def ok(s):
        return (s["glitch_recall"] >= 0.85 and s["real_flagged"] <= 0.02
                and s["clean_per_10k"] <= 1.0)
    rule, r8 = summary(agg["rule"]), summary(agg["r8mad"])
    return {"rule": rule, "holds": ok(rule), "plant_r8mad": r8,
            "plant_red": not ok(r8)}


def i5(rng, policy):
    rule = policy["data_errors"]["rule"]
    # a valid series quantised to one significant digit (the MXNZAR shape)
    walk = 0.00075 * np.exp(np.cumsum(rng.normal(0, 0.004, 3000)))
    q = [round(float(x), 4) for x in walk]
    good = neighbour_flags(q, half_window=int(rule["half_window"]),
                           k=float(rule["k"]), min_side=int(rule["min_side"]),
                           granularity_ticks=float(rule["granularity_ticks"]),
                           rule_version=int(rule["version"]))
    bad = neighbour_flags(q, half_window=int(rule["half_window"]),
                          k=float(rule["k"]), min_side=int(rule["min_side"]),
                          granularity_ticks=0.0, rule_version=int(rule["version"]))
    return {"excluded_with_allowance": len(good.exclusions),
            "excluded_without": len(bad.exclusions),
            "holds": len(good.exclusions) == 0,
            "plant_red": len(bad.exclusions) > 0}


def i6(rng, reps):
    n = 1917
    raw = wins = sym = 0
    for _ in range(reps):
        crash = rng.random(n) < 0.01
        x = -np.where(crash, 0.05, 0.0) + rng.normal(0, 0.006, n) + 0.0005
        f = winsorization_flattery(list(x), lower_q=0.01, upper_q=0.99)
        raw += f.psr_raw > 0.95; wins += f.psr_winsorized > 0.95
        s = rng.standard_t(4, n) * 0.01
        sym += winsorization_flattery(list(s), lower_q=0.01,
                                      upper_q=0.99).psr_raw > 0.95
    return {"raw_false_pass": raw / reps, "symmetric_raw_false_pass": sym / reps,
            "winsorized_false_pass": wins / reps,
            "holds": raw / reps <= 0.08 and sym / reps <= 0.08,
            "plant_red": wins / reps > 0.25}


def run(seed: int, reps: int) -> dict:
    rng = np.random.default_rng(seed)
    policy = load_policy(REPO)
    res = {"I1": i1(rng, reps), "I2": i2(rng, reps), "I3": i3(rng, reps),
           "I4": i4(rng, max(20, reps // 20), policy), "I5": i5(rng, policy),
           "I6": i6(rng, max(200, reps // 2))}
    held = sum(1 for v in res.values() if v["holds"])
    red = sum(1 for v in res.values() if v["plant_red"])
    verdict = ("GREEN" if held == len(res) and red == len(res) else "RED")
    return {"seed": seed, "reps": reps, "invariants": res,
            "verdict": f"{verdict}: {held} of {len(res)} invariants hold; "
                       f"{red} of {len(res)} plants ran and read RED"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--reps", type=int, default=600)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    out = run(a.seed, a.reps)
    print(json.dumps(out, indent=1, default=float))
    if a.write:
        with open(os.path.join(REPO, ARTIFACT), "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1, default=float)
    return 0 if out["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
