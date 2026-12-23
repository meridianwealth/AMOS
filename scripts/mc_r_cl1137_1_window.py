"""R-CL1137-1 gate (F283 / CL-1137, session A2): keep the ruled maturation window (W0), or credit
earlier, when edges decay?

Pre-registered in research/R-CL1137-1-maturation-window.md section 4 (commit 5c147c103), before
this script and before any run. Gate 2's world (scripts/mc_r_cl1134_1b_maturation.py) plus a decay
half-life H in {inf, 3y, 1y} (a priori; S4 gives no half-life):
  (a) no-decay world: W0 within 0.5 bp/day of T1 on every seed;
  (b) the recommendation FALLS if W4's |bias vs T2| is smaller than W0's by more than 0.5 bp/day in
      BOTH decay worlds on every seed AND W4 is within 0.5 bp/day of T1 with no decay;
  (c) W1/2 and W4 biases and credits per patch at years 3/5/7, reported, no bar.
  RED --plant-survivors: W0 credits only strategies not stopped out before the window ends; (a) must
  fail on at least one seed.

SAME PATH: research.drawdown_limit.calculate (TP leg and stop-out loss),
research.holdout_discipline.mintrl_at_target (MinTRL leg).
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

from adaptive_apex.research.drawdown_limit import DrawdownLimitMisuse, calculate  # noqa: E402
from adaptive_apex.research.holdout_discipline import mintrl_at_target  # noqa: E402

R24 = {
    "red": ["--plant-survivors: W0 credits only strategies not stopped out before their window; (a) must fail"],
    "green": ["healthy: criterion (a) holds for every seed; (b) is the decision, reported either way"],
    "same_path": "drawdown_limit.calculate, holdout_discipline.mintrl_at_target",
    "seeds": {"fixed": [1137, 2026], "fresh": "the run day as YYYYMMDD"},
}

SD = 0.01
YEARS = 7
T = YEARS * 252
WORLDS = 8
PATCHES = 20
BOUND_BP = 0.5
DECAYS = {"none": math.inf, "H3y": 3 * 252, "H1y": 252}
RULES = ("W0", "W12", "W4")
REDRAWS = [0]


def world(rng, H, plant_survivors=False):
    qs = [rng.uniform(0.1, 0.9) for _ in range(PATCHES)]
    mt = {"W0": mintrl_at_target(252, 0.0, 3.0, 1.0), "W12": mintrl_at_target(252, 0.0, 3.0, 2.0)}
    rows = {r: [] for r in RULES}  # (credit_day, patch, credit, t1, t2)
    for p in range(PATCHES):
        t = 0
        while True:
            t += int(rng.expovariate(1 / 120))
            if t > 4 * 252:
                break
            real = rng.random() < qs[p]
            sr_true = rng.uniform(0.5, 1.5) if real else -0.2
            sr_c = max(0.3, max(sr_true, 0.0) + 0.8 + rng.gauss(0, 0.3))
            mu_c = sr_c / math.sqrt(252) * SD
            while True:
                dev = [rng.gauss(mu_c, SD) for _ in range(504)]
                try:
                    lim = calculate(dev)
                    break
                except DrawdownLimitMisuse:
                    REDRAWS[0] += 1
            tp, ddlim = lim.time_under_water_limit_bars, lim.binding_loss
            mu0 = sr_true / math.sqrt(252) * SD
            n = T - t
            eq = peak = 0.0
            retired = None
            rets, mus = [], []
            for d in range(n):
                m = 0.0 if retired is not None else mu0 * (2.0 ** (-d / H) if math.isfinite(H) else 1.0)
                r = 0.0 if retired is not None else rng.gauss(m, SD)
                rets.append(r)
                mus.append(m)
                if retired is None:
                    eq += r
                    peak = max(peak, eq)
                    if peak - eq > ddlim:
                        retired = d
            for rule in ("W0", "W12"):
                w = int(math.ceil(max(tp, mt[rule])))
                if w > n:
                    continue
                if plant_survivors and rule == "W0" and retired is not None and retired < w:
                    continue
                rows[rule].append((t + w, p, sum(rets[:w]) / w, sum(mus[:w]) / w,
                                   mus[w - 1] if w - 1 < len(mus) else 0.0))
            k = 63
            while k <= n and (t + k) % 63 != 0:
                k += 1
            if k <= n:
                rows["W4"].append((t + k, p, sum(rets[:k]) / k, sum(mus[:k]) / k, mus[k - 1]))
    return qs, rows


def _bp(x):
    return x * 1e4


def run_seed(seed, plant):
    rng = random.Random(seed)
    out = {}
    for dname, H in DECAYS.items():
        acc = {r: {"cred": 0.0, "t1": 0.0, "t2": 0.0, "n": 0, "y3": 0, "y5": 0, "y7": 0} for r in RULES}
        for _ in range(WORLDS):
            _, rows = world(rng, H, plant_survivors=plant)
            for r, lst in rows.items():
                a = acc[r]
                for day, _p, c, t1, t2 in lst:
                    a["cred"] += c
                    a["t1"] += t1
                    a["t2"] += t2
                    a["n"] += 1
                    for y in (3, 5, 7):
                        if day <= y * 252:
                            a[f"y{y}"] += 1
        res = {}
        for r, a in acc.items():
            n = max(a["n"], 1)
            res[r] = {"credits": a["n"],
                      "bias_t1_bp": round(_bp((a["cred"] - a["t1"]) / n), 3),
                      "bias_t2_bp": round(_bp((a["cred"] - a["t2"]) / n), 3),
                      **{f"per_patch_y{y}": round(a[f"y{y}"] / (WORLDS * PATCHES), 2) for y in (3, 5, 7)}}
        out[dname] = res
    return out


def criteria(per):
    a = {s: abs(r["none"]["W0"]["bias_t1_bp"]) <= BOUND_BP for s, r in per.items()}
    b_each = {}
    for s, r in per.items():
        beats = all(abs(r[d]["W4"]["bias_t2_bp"]) < abs(r[d]["W0"]["bias_t2_bp"]) - BOUND_BP
                    for d in ("H3y", "H1y"))
        b_each[s] = beats and abs(r["none"]["W4"]["bias_t1_bp"]) <= BOUND_BP
    return {"a_every_seed": all(a.values()), "a": a,
            "b_recommendation_falls": all(b_each.values()), "b": b_each}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", type=int, required=True)
    ap.add_argument("--plant-survivors", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    seeds = R24["seeds"]["fixed"] + [a.fresh]
    per = {str(s): run_seed(s, a.plant_survivors) for s in seeds}
    crit = criteria(per)
    if a.plant_survivors:
        outcome = "RED-AS-EXPECTED" if not crit["a_every_seed"] else "RED-NOT-CAUGHT"
    else:
        outcome = "PASS" if crit["a_every_seed"] else "FAIL"
    rec = {"gate": "mc_r_cl1137_1_window", "outcome": outcome, "criteria": crit, "per_seed": per,
           "redraws": REDRAWS[0], "r24": R24, "plant_survivors": a.plant_survivors}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(rec, indent=1) + "\n", a.out)
    print(json.dumps({"outcome": outcome, "criteria": crit}, indent=1))
    return 0 if outcome in ("PASS", "RED-AS-EXPECTED") else 1


if __name__ == "__main__":
    sys.exit(main())
