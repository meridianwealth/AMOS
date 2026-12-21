"""Gate for research/R-F53-7-stage1-asks.md section 6 (round 2, R-CL1159-1 only; F53 / hand #7, session A1).

    py -3.14 scripts/mc_f53_7_round2.py [--seed N] [--worlds N] [--out PATH]

S1-1's read rule over 12 looks of 63 periods: O0 as ruled through the SHIPPED `s42_instruments.windows`
(any window MET), O5c cumulative Pocock (the t statistic of all excess to date at each look), O5h the same
with a Newey-West long-run sd. Constants calibrated at IR 0, rho 0 on their own seed. No clock, no store.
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
    "red": ["O0 as ruled, read every window: false pass at IR 0, rho 0 >= 0.20"],
    "green": ["O5c false pass at IR 0, rho 0 <= 0.06", "O5h false pass at IR 0, rho 0.2 <= 0.08"],
    "same_path": "s42_instruments.windows, shipped, for O0",
    "seeds": {"fixed": [20261221], "calibration": 1221, "fresh": "--seed <an unseen integer>"},
}

SD = 0.00992
PERIODS_A_YEAR = 365
W = S.WINDOW
K = 12
D0 = date(2026, 11, 17)


def path(rng, n, ir, rho):
    mu = ir * SD / math.sqrt(PERIODS_A_YEAR)
    e = math.sqrt(1 - rho * rho) * SD
    x, out = 0.0, []
    for _ in range(n):
        x = rho * x + rng.gauss(0.0, e)
        out.append(mu + x)
    return out


def nw_sd(xs):
    n = len(xs)
    m = statistics.fmean(xs)
    d = [v - m for v in xs]
    lag = int(math.floor(4 * (n / 100.0) ** (2.0 / 9.0)))
    g0 = sum(v * v for v in d) / n
    s = g0
    for j in range(1, lag + 1):
        gj = sum(d[i] * d[i - j] for i in range(j, n)) / n
        s += 2 * (1 - j / (lag + 1)) * gj
    return math.sqrt(max(s, 1e-30))


def stats(p, hac):
    out = []
    for k in range(1, K + 1):
        xs = p[:k * W]
        sd = nw_sd(xs) if hac else statistics.stdev(xs)
        out.append(statistics.fmean(xs) / (sd / math.sqrt(len(xs))))
    return out


def calibrate(hac, worlds, seed):
    rng = random.Random(f"{seed}|cal|{hac}")
    mx = sorted(max(stats(path(rng, W * K, 0.0, 0.0), hac)) for _ in range(worlds))
    return mx[int(math.ceil(0.95 * worlds)) - 1]


def run(worlds, seed, c5, ch):
    out = {}
    for rho in (0.0, 0.2):
        for ir in (0.0, 0.5, 1.0, 2.0):
            rng = random.Random(f"{seed}|R2|{rho}|{ir}")
            o0 = o01 = o5c = o5h = 0
            for _ in range(worlds):
                p = path(rng, W * K, ir, rho)
                ws = S.windows([((D0 + timedelta(days=i)).isoformat(), r, 0.0) for i, r in enumerate(p)])
                o0 += any(w.met for w in ws)
                o01 += ws[0].met
                o5c += any(t > c5 for t in stats(p, False))
                o5h += any(t > ch for t in stats(p, True))
            out[f"rho {rho} IR {ir}"] = {"O0_any_of_12": o0 / worlds, "O0_window_1": o01 / worlds,
                                         "O5c": o5c / worlds, "O5h": o5h / worlds}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--worlds", type=int, default=2000)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    c5 = calibrate(False, 4000, R24["seeds"]["calibration"])
    ch = calibrate(True, 4000, R24["seeds"]["calibration"])
    A = run(a.worlds, a.seed, c5, ch)
    res = {"seed": a.seed, "worlds": a.worlds, "c_O5c": c5, "c_O5h": ch, "A": A, "verdict": {
        "plant_A2_red": A["rho 0.0 IR 0.0"]["O0_any_of_12"] >= 0.20,
        "H_A1p": A["rho 0.0 IR 0.0"]["O5c"] <= 0.06,
        "H_A2p": A["rho 0.0 IR 1.0"]["O5c"] >= A["rho 0.0 IR 1.0"]["O0_window_1"] + 0.20,
        "H_A3": A["rho 0.2 IR 0.0"]["O5h"] <= 0.08}}
    txt = json.dumps(res, indent=1, sort_keys=True)
    print(txt)
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(txt + "\n", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
