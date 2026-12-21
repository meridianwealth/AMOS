"""Gate for R-CL1192-1 (F68 / CL-1192, session A2): which window the capacity ceiling's ADV is read over.

Pre-registered at 131a3a11 in research/R-CL1192-1-adv-window-and-currency.md section 5, before this file
existed. Worlds calibrated on our own caches (research/cl1192/calibration_2026-12-21.json). Arms W20, W63,
W250, W-all: the median daily notional over the window ending at the decision day. Truth: the median
realised notional over the next 20 bars. Plants P-all, P-C0, P-CC must be RED on their own invariant.

Usage: py -3.14 scripts/mc_cl1192_adv_window.py --seed N [--timelines 300]
Exit 0 when every bar holds and every plant is RED; 1 otherwise. No clock; seeded.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import sys

R24 = {"plants": ["P-all: the whole-history median", "P-C0: W20 in AUD read as GBP (x 1/0.5067)",
                  "P-CC: W20 with crypto's quote volume multiplied by a price of 45,753.32"],
       "twin": "W20 in GBP, price not multiplied, on the plants' paths",
       "red": ["P-all fails G1 in TYPICAL T", "P-C0 fails G2 in TYPICAL S", "P-CC fails G2 in TYPICAL S"],
       "green": ["G1: E95(W20) <= log 2 in every TYPICAL world",
                 "G2: OVER(W20) <= 0.05 in every TYPICAL world",
                 "G3: E95(W20) <= min(E95(W63), E95(W250)) + 0.10 in every world and setting"],
       "same_path": "every arm and plant reads the same simulated notional path and the same truth",
       "seeds": {"fixed": [1192, 20261221], "fresh": "passed as --seed, distinct from both"}}

FIXED_SEEDS = (1192, 20261221)
SETTINGS = {"TYPICAL": (0.521, 0.342), "HARD": (0.895, 1.012)}   # calibration record: median; worst series
T_DF = 6
SPIKE_SHARE = 0.018
SPIKE_MULT = 3.0
BARS = 1500
DECISION_DAYS = 230
FWD = 20
WINDOWS = {"W20": 20, "W63": 63, "W250": 250, "W-all": None}
AUD_FACTOR = 0.5067
BTC_PRICE = 45753.32
LOG2 = math.log(2.0)


def _t(rng: random.Random) -> float:
    z = rng.gauss(0.0, 1.0)
    chi = sum(rng.gauss(0.0, 1.0) ** 2 for _ in range(T_DF))
    return z / math.sqrt(chi / T_DF) / math.sqrt(T_DF / (T_DF - 2))   # unit variance


def path(world: str, phi: float, sd: float, rng: random.Random) -> list:
    level = [0.0] * BARS
    if world in ("D", "U"):
        k = rng.randrange(BARS - DECISION_DAYS - FWD - 20, BARS - FWD)
        step = math.log(4.0) * (-1 if world == "D" else 1)
        level = [0.0 if i < k else step for i in range(BARS)]
    elif world == "T":
        level = [math.log(100.0) * i / (BARS - 1) for i in range(BARS)]
    dev, out = 0.0, []
    for i in range(BARS):
        dev = phi * dev + sd * _t(rng)
        x = math.exp(14.0 + level[i] + dev)
        if rng.random() < SPIKE_SHARE:
            x *= SPIKE_MULT
        out.append(x)
    return out


def score(world: str, setting: str, timelines: int, seed: int) -> dict:
    phi, sd = SETTINGS[setting]
    rng = random.Random(f"{seed}|{world}|{setting}")
    errs = {k: [] for k in list(WINDOWS) + ["P-C0", "P-CC"]}
    over = {k: 0 for k in errs}
    n = 0
    for _ in range(timelines):
        xs = path(world, phi, sd, rng)
        for t in range(BARS - FWD - DECISION_DAYS, BARS - FWD):
            truth = statistics.median(xs[t + 1: t + 1 + FWD])
            n += 1
            for name, w in WINDOWS.items():
                est = statistics.median(xs[: t + 1] if w is None else xs[t + 1 - w: t + 1])
                errs[name].append(abs(math.log(est / truth)))
                over[name] += est > 2 * truth
            w20 = statistics.median(xs[t + 1 - 20: t + 1])
            for name, est in (("P-C0", w20 / AUD_FACTOR), ("P-CC", w20 * BTC_PRICE)):
                errs[name].append(abs(math.log(est / truth)))
                over[name] += est > 2 * truth
    res = {}
    for k in errs:
        e = sorted(errs[k])
        res[k] = {"E95": round(e[int(0.95 * (len(e) - 1))], 4), "OVER": round(over[k] / n, 4)}
    return res


def run(seed: int, timelines: int) -> dict:
    table = {f"{s}/{w}": score(w, s, timelines, seed) for s in SETTINGS for w in "SDUT"}
    fails, plants = [], {}
    for key, r in table.items():
        setting = key.split("/")[0]
        if setting == "TYPICAL":
            if r["W20"]["E95"] > LOG2:
                fails.append(f"G1 {key}: E95(W20) {r['W20']['E95']} > {LOG2:.4f}")
            if r["W20"]["OVER"] > 0.05:
                fails.append(f"G2 {key}: OVER(W20) {r['W20']['OVER']} > 0.05")
        best = min(r["W63"]["E95"], r["W250"]["E95"])
        if r["W20"]["E95"] > best + 0.10:
            fails.append(f"G3 {key}: E95(W20) {r['W20']['E95']} > {best} + 0.10")
    plants["P-all"] = table["TYPICAL/T"]["W-all"]["E95"] > LOG2
    plants["P-C0"] = table["TYPICAL/S"]["P-C0"]["OVER"] > 0.05
    plants["P-CC"] = table["TYPICAL/S"]["P-CC"]["OVER"] > 0.05
    twin_green = (table["TYPICAL/S"]["W20"]["E95"] <= LOG2 and table["TYPICAL/S"]["W20"]["OVER"] <= 0.05)
    ok = not fails and all(plants.values()) and twin_green
    return {"seed": seed, "timelines": timelines, "table": table, "bar_failures": fails,
            "plants_red": plants, "twin_green": twin_green, "verdict": "GREEN" if ok else "RED"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--timelines", type=int, default=300)
    a = ap.parse_args(argv)
    out = run(a.seed, a.timelines)
    print(json.dumps(out, indent=1))
    return 0 if out["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
