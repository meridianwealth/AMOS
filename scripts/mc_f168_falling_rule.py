"""MONTE CARLO for "falling across four weeks" (F168 / CL-683 (b), the four-step redo).

    py -3.14 scripts/mc_f168_falling_rule.py              # seeds 7, 11, 683 and one fresh seed
    py -3.14 scripts/mc_f168_falling_rule.py --seed N     # the three plus N

PRE-REGISTERED in research/R-F168-four-step-redo.md, step 4a, commit 57fb886e, before this file
existed. Compared: F1 (SHIPPED, `trading_constraint.falling`: the last four records strictly
decreasing) and R1d (the last four records all below the lowest of the four before; F1 until
eight records), with F2 (non-strict, net fall) and F3 (week-on-week) as references. F3 is the
RED plant: the gate must read it RED on flat noise, or its verdict is void.

A week is scored only when its newest count is non-zero: "zero" names the stage first in
`trading_constraint.constraint` whatever the falling rule does.

The R-24 declaration is the module-level dict `R24` below (F345 / CL-1591: it was a string until
2026-12-24, which the census read as malformed under CL-835).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import trading_constraint as TC  # noqa: E402

R24 = {
    "red": ["F3 (week-on-week fall) on flat Poisson noise (w1_flat): its false-alarm rate per scored week must "
            "exceed FALSE_MAX at some lambda, else the verdict is VOID"],
    "green": ["R1d on the same flat noise: false-alarm rate per scored week at most FALSE_MAX at every lambda "
              "(pre-registered clause 1)"],
    "same_path": "one w1_flat Poisson series per run, scored by flags() over the non-zero weeks 9..34, for every rule",
    "seeds": {"fixed": [7, 11, 683], "fresh": "os.urandom(3) unless --seed"},
    "runs_per_cell": 4000,
    "preregistered": "research/R-F168-four-step-redo.md step 4a, commit 57fb886e",
}
SEEDS = (7, 11, 683)
RUNS = 4000
WEEKS = 34
LAMBDAS = (2, 4, 6, 10)
FALSE_MAX = 0.10          # carried from scripts/mc_cl683_trading_constraint.py
ART = ROOT / "artifacts" / "mc_f168_falling_rule.json"


def F1(s):
    return TC.falling(s)


def R1d(s):
    if len(s) < 8:
        return TC.falling(s)
    return max(s[-4:]) < min(s[-8:-4])


def F2(s):
    t = list(s)[-4:]
    return len(t) == 4 and all(b <= a for a, b in zip(t, t[1:])) and t[-1] < t[0]


def F3(s):
    return len(s) >= 2 and s[-1] < s[-2]


RULES = {"F1": F1, "R1d": R1d, "F2": F2, "F3": F3}


def poisson(rng, lam):
    if lam <= 0:
        return 0
    L, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1


def flags(rule, series, weeks):
    """Weeks (1-based) in `weeks` on which `rule` flags, scoring non-zero weeks only."""
    return [w for w in weeks if series[w - 1] != 0 and rule(series[:w])]


def w1_flat(rng, lam):
    return [poisson(rng, lam) for _ in range(WEEKS)]


def w2_step(rng, lam):
    return [poisson(rng, lam if w <= 16 else lam / 2) for w in range(1, WEEKS + 1)]


def w3_decline(rng, lam):
    def rate(w):
        if w <= 16:
            return lam
        if w >= 24:
            return lam / 2
        return lam - (lam / 2) * (w - 16) / 8
    return [poisson(rng, rate(w)) for w in range(1, WEEKS + 1)]


def w4_burst(rng, lam):
    return [poisson(rng, 3 * lam if w == 16 else lam) for w in range(1, WEEKS + 1)]


def w5_stock(rng, losing):
    stock, out = 0, []
    for w in range(1, WEEKS + 1):
        q = 0.25 if (losing and w >= 17) else 0.05
        stock = stock - sum(1 for _ in range(stock) if rng.random() < q) + poisson(rng, 1.0)
        out.append(stock)
    return out


def run_seed(seed):
    rng = random.Random(seed)
    res = {}
    for lam in LAMBDAS:
        cell = {}
        for name, rule in RULES.items():
            fa_num = fa_den = 0
            step = dec = burst = 0
            for _ in range(RUNS):
                s = w1_flat(rng, lam)
                scored = [w for w in range(9, WEEKS + 1) if s[w - 1] != 0]
                fa_den += len(scored)
                fa_num += len(flags(rule, s, scored))
                step += bool(flags(rule, w2_step(rng, lam), range(17, 23)))
                dec += bool(flags(rule, w3_decline(rng, lam), range(17, 27)))
                burst += bool(flags(rule, w4_burst(rng, lam), range(17, 25)))
            cell[name] = {"flat_false_per_week": round(fa_num / max(fa_den, 1), 4),
                          "step_detect": round(step / RUNS, 4),
                          "decline_detect": round(dec / RUNS, 4),
                          "burst_false": round(burst / RUNS, 4)}
        res[f"lambda_{lam}"] = cell
    stock = {}
    for name, rule in RULES.items():
        fa_num = fa_den = det = 0
        for _ in range(RUNS):
            s = w5_stock(rng, False)
            scored = [w for w in range(9, WEEKS + 1) if s[w - 1] != 0]
            fa_den += len(scored)
            fa_num += len(flags(rule, s, scored))
            det += bool(flags(rule, w5_stock(rng, True), range(17, 25)))
        stock[name] = {"healthy_false_per_week": round(fa_num / max(fa_den, 1), 4),
                       "loss_detect": round(det / RUNS, 4)}
    res["stock"] = stock
    return res


def verdict(r):
    """The pre-registered five clauses, and the plant."""
    fails = []
    for lam in LAMBDAS:
        c = r[f"lambda_{lam}"]
        if not (c["R1d"]["flat_false_per_week"] <= FALSE_MAX
                and c["R1d"]["flat_false_per_week"] <= c["F1"]["flat_false_per_week"] + 0.01):
            fails.append(f"1 (flat false alarm) at lambda {lam}")
        if not c["R1d"]["burst_false"] <= c["F1"]["burst_false"] + 0.02:
            fails.append(f"2 (burst) at lambda {lam}")
        if lam in (4, 6, 10) and not c["R1d"]["step_detect"] >= c["F1"]["step_detect"] + 0.20:
            fails.append(f"3 (held step) at lambda {lam}")
        if not c["R1d"]["decline_detect"] >= c["F1"]["decline_detect"]:
            fails.append(f"4 (decline) at lambda {lam}")
    st = r["stock"]
    if not (st["R1d"]["loss_detect"] >= st["F1"]["loss_detect"]
            and st["R1d"]["healthy_false_per_week"] <= FALSE_MAX):
        fails.append("5 (stock)")
    plant_red = any(r[f"lambda_{lam}"]["F3"]["flat_false_per_week"] > FALSE_MAX for lam in LAMBDAS)
    return fails, plant_red


def record_series():
    """W6: the back-measured series of step 1 (reported, not gated)."""
    s1 = [0] * 19 + [4, 4, 4, 5, 2, 4, 0, 0, 0, 0, 0, 0]
    s3 = [0] * 20 + [1, 2, 1, 6, 2, 4, 3, 2, 2, 2, 6]
    ex = [4, 3, 2, 2, 2, 6]
    return {name: {"stage1": flags(rule, s1, range(1, len(s1) + 1)),
                   "stage3": flags(rule, s3, range(1, len(s3) + 1)),
                   "ruling_example": flags(rule, ex, range(1, len(ex) + 1))}
            for name, rule in RULES.items()}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    a = ap.parse_args(argv)
    fresh = a.seed if a.seed is not None else int.from_bytes(os.urandom(3), "big")
    out = {"r24": R24, "fresh_seed": fresh, "seeds": {}, "record": record_series()}
    ok = True
    for seed in SEEDS + (fresh,):
        r = run_seed(seed)
        fails, plant_red = verdict(r)
        out["seeds"][str(seed)] = {"results": r, "fails": fails, "plant_F3_red": plant_red}
        print(f"seed {seed}: {'ADOPT R1d' if not fails else 'KEEP F1 - ' + '; '.join(fails)}"
              f"; plant F3 {'RED' if plant_red else 'NOT RED (gate void)'}")
        ok = ok and plant_red
    adopt = all(not v["fails"] for v in out["seeds"].values())
    out["verdict"] = ("VOID: the plant did not read RED" if not ok
                      else "ADOPT R1d" if adopt else "KEEP F1")
    from adaptive_apex.governance import gate_report as GR
    GR.write_record(json.dumps(out, indent=1), ART)    # never over a record that says otherwise
    print("VERDICT:", out["verdict"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
