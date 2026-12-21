"""Gate for research/R-F53-7-stage1-asks.md step 4 (F53 / hand #7, session A1): three simulated legs
through the SHIPPED readers, each against the note's pre-registration.

    py -3.14 scripts/mc_f53_7_stage1_asks.py [--seed N] [--worlds N] [--out PATH]

LEG A (R-CL1159-1): S1-1's read rule. AR(1) normal excess at the measured sd 0.00992 a period, book IR
0 / 0.5 / 1 / 2 a year (365 periods), rho 0 and 0.2, 12 windows of 63 periods. Options: O0 as ruled
(shipped `s42_instruments.windows`, MET if ANY window's lower > 0), O0-1 (window 1 alone), O5
group-sequential (one look per window, a Pocock constant calibrated here on a SEPARATE seed at IR 0,
rho 0), O6 (one look over 252 periods).
LEG B (R-CL1182-1): S1-6 through the shipped `continuation` at par and at T-R8's 0.5: the capital that
clears GBP 100 a month, and the identity that it doubles.
LEG C (R-CL1227-1): S1-5's time to decide from (truth) the real ask day, (O1) a back-filled record
whose writer supplies the date, (O3) the git-witnessed lower bound (the note added on or before the
ask), through the shipped median rule (<= 2 days).

No clock, every random draw from the seed. Reads no store.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import statistics
import sys
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from adaptive_apex.health import s42_instruments as S  # noqa: E402

R24 = {
    "red": ["O0 as ruled, read every window: false pass at IR 0 over 12 windows must be >= 0.30 (leg A plant)",
            "O1 back-filled asks at a true median of 4 days: MET >= 0.90 (leg C plant)"],
    "green": ["O5 false pass at IR 0, rho 0 <= 0.06 on the fixed and the fresh seed",
              "O3 witnessed bound: MET at a true median of 4 days <= 0.05"],
    "same_path": "s42_instruments.windows, continuation and the reliance median rule, shipped",
    "seeds": {"fixed": [20261221], "calibration": 1221, "fresh": "--seed <an unseen integer>"},
}

SD = 0.00992
PERIODS_A_YEAR = 365
W = S.WINDOW
K = 12
D0 = date(2026, 11, 17)


def excess_path(rng, n, ir, rho):
    mu = ir * SD / math.sqrt(PERIODS_A_YEAR)
    e = math.sqrt(1 - rho * rho) * SD
    x, out = 0.0, []
    for _ in range(n):
        x = rho * x + rng.gauss(0.0, e)
        out.append(mu + x)
    return out


def series(path):
    return [((D0 + timedelta(days=i)).isoformat(), r, 0.0) for i, r in enumerate(path)]


def bound(xs, z):
    return statistics.fmean(xs) - z * statistics.stdev(xs) / math.sqrt(len(xs))


def calibrate_pocock(worlds, seed):
    rng = random.Random(seed)
    maxima = []
    for _ in range(worlds):
        p = excess_path(rng, W * K, 0.0, 0.0)
        maxima.append(max(statistics.fmean(p[k * W:(k + 1) * W]) / (statistics.stdev(p[k * W:(k + 1) * W])
                                                                  / math.sqrt(W)) for k in range(K)))
    maxima.sort()
    return maxima[int(math.ceil(0.95 * worlds)) - 1]


def leg_a(worlds, seed, c):
    out = {}
    for rho in (0.0, 0.2):
        for ir in (0.0, 0.5, 1.0, 2.0):
            rng = random.Random(f"{seed}|A|{rho}|{ir}")
            o0 = o01 = o5 = o6 = 0
            for _ in range(worlds):
                p = excess_path(rng, W * K, ir, rho)
                ws = S.windows(series(p))
                o0 += any(w.met for w in ws)
                o01 += ws[0].met
                o5 += any(bound(p[k * W:(k + 1) * W], c) > 0 for k in range(K))
                o6 += bound(p[:252], S._z95()) > 0
            out[f"rho {rho} IR {ir}"] = {"O0_any_of_12": o0 / worlds, "O0_window_1": o01 / worlds,
                                         "O5_pocock_12": o5 / worlds, "O6_one_look_252": o6 / worlds}
    return out


def leg_b():
    w = S.windows(series([0.003 + (0.001 if i % 2 else -0.001) for i in range(W)]))[0]
    cost = S.Cost("2026-11-16", 100.0, 0.0, "GBP 100, ledger note 513b23c6")
    rows = {}
    for rate in (1.0, 0.5):
        # the capital at which the shipped reading turns MET, by bisection on equity
        lo, hi = 1.0, 1e7
        for _ in range(80):
            mid = (lo + hi) / 2
            if S.continuation(w, equity_gbp=mid * rate, cost=cost).state == S.MET:
                hi = mid
            else:
                lo = mid
        rows[f"rate {rate}"] = round(hi, 2)
    rows["ratio"] = rows["rate 0.5"] / rows["rate 1.0"]
    return rows


def leg_c(worlds, seed):
    out = {}
    for m_true in (1.0, 2.0, 4.0):
        rng = random.Random(f"{seed}|C|{m_true}")
        met = {"truth": 0, "O1_backfilled": 0, "O3_witnessed": 0}
        for _ in range(worlds):
            lags, wit = [], []
            for _ in range(84):
                lag = rng.expovariate(math.log(2) / m_true)          # median m_true days
                lags.append(math.floor(lag))
                if rng.random() < 60 / 84:                           # 60 of 84 carry a note (measured)
                    gap = rng.expovariate(1 / 2.0)                   # note added before the ask
                    if rng.random() < 3 / 60:                        # 3 of 60 post-date the decision
                        continue
                    wit.append(math.floor(lag + gap))
            med = statistics.median
            met["truth"] += med(lags) <= S.RELIANCE_MEDIAN_DAYS
            met["O1_backfilled"] += med([0] * len(lags)) <= S.RELIANCE_MEDIAN_DAYS  # writer dates the ask the day decided
            met["O3_witnessed"] += bool(wit) and med(wit) <= S.RELIANCE_MEDIAN_DAYS
        out[f"true median {m_true}"] = {k: v / worlds for k, v in met.items()}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--worlds", type=int, default=2000)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    c = calibrate_pocock(4000, R24["seeds"]["calibration"])
    res = {"seed": a.seed, "worlds": a.worlds, "pocock_c": c,
           "A": leg_a(a.worlds, a.seed, c), "B": leg_b(), "C": leg_c(a.worlds, a.seed)}
    A, C = res["A"], res["C"]
    res["verdict"] = {
        "plant_A_red": A["rho 0.0 IR 0.0"]["O0_any_of_12"] >= 0.30,
        "plant_C_red": C["true median 4.0"]["O1_backfilled"] >= 0.90,
        "H_A1_o5_false_pass": A["rho 0.0 IR 0.0"]["O5_pocock_12"] <= 0.06,
        "H_A2_o5_power_gain": A["rho 0.0 IR 1.0"]["O5_pocock_12"] >= A["rho 0.0 IR 1.0"]["O0_window_1"] + 0.20,
        "H_B_identity": abs(res["B"]["ratio"] - 2.0) < 1e-3,
        "H_C1_o3_no_false_met": C["true median 4.0"]["O3_witnessed"] <= 0.05,
    }
    txt = json.dumps(res, indent=1, sort_keys=True)
    print(txt)
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(txt + "\n", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
