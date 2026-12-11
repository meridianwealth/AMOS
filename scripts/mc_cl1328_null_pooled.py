"""CL-1328's gate (F20): how the weekly sealed-plant check should read the Judge's NULL false acceptance.

    py -3.14 scripts/mc_cl1328_null_pooled.py --seed <fresh> [--n 2000] [--out PATH]

Pre-registered at a3716893 (research/R-CL1328-null-band-pooled.md, "Pre-registration"), committed alone
after it. A week is one sealed seed: 6 NULL symbols x 4 families = 24 cells, admitted with probability
logistic(logit(p) + u_symbol + v_family); u is redrawn each week, v is held for a timeline. A0 is the
SHIPPED `plant_weekly.power_receipt` on the newest seed alone; A1/A2 add the last K sound seeds pooled
under an exact one-sided binomial test; A3 adds a binomial CUSUM whose decision interval is set here
from the independent in-control scenario (run length >= 52 weeks) and then held. Nothing is written but
the record; no clock; seeded only.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
from typing import Dict, List, Sequence

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health.plant_weekly import power_receipt  # noqa: E402

R24 = {"plants": ["P-S10", "P-S20", "P-SFAM"],
       "twin": "T-INCONTROL",
       "red": ["P-S10: Judge's NULL admission doubles to 0.10 at week 17 (independent cells): AMBER by the 4th look in >= 80% of timelines",
               "P-S20: admission 0.20 from week 17 (independent): AMBER by the 2nd look in >= 90%",
               "P-SFAM: one family's NULL cells admitted at 0.40 from week 17 (clustered): AMBER by the 4th look in >= 80%"],
       "green": ["T-INCONTROL: admission 0.05, independent: AMBER on <= 5% of weeks 9-16",
                 "T-INCONTROL-CLUSTERED: admission 0.05, s_u 0.5, s_v 1.0: AMBER on <= 10% of weeks 9-16"],
       "same_path": "every arm reads the same simulated weekly counts; A0 through the shipped power_receipt",
       "seeds": {"fixed": [1328, 20261211], "fresh": "passed as --seed, distinct from 1328 and 20261211 (pre-registered at a3716893)"}}

FIXED_SEEDS = (1328, 20261211)
SYMBOLS, FAMILIES = 6, 4
P0, P1, ALPHA = 0.05, 0.10, 0.01
WEEKS, STEP = 24, 17           # 16 in control, then 8 weeks shifted
ARL_FLOOR = 52


def _logit(p: float) -> float:
    return math.log(p / (1 - p))


def _logistic(x: float) -> float:
    return 1 / (1 + math.exp(-x))


def week_count(rng: random.Random, p_by_family: Sequence[float], s_u: float, v: Sequence[float]) -> int:
    k = 0
    for _s in range(SYMBOLS):
        u = rng.gauss(0, s_u) if s_u else 0.0
        for f in range(FAMILIES):
            k += rng.random() < _logistic(_logit(p_by_family[f]) + u + v[f])
    return k


def binom_upper(k: int, n: int, p: float) -> float:
    """P(X >= k), X ~ Binomial(n, p), exact."""
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def a0(k: int, n: int = SYMBOLS * FAMILIES) -> bool:
    r = power_receipt("2026-12-11", {"power": {"NULL": (k, n)}}, "mc_cl1328")
    return r.outcome == "AMBER"


def pooled(counts: Sequence[int], window: int, n: int = SYMBOLS * FAMILIES) -> bool:
    last = list(counts)[-window:]
    return binom_upper(sum(last), n * len(last), P0) < ALPHA


LLR_HIT = math.log(P1 / P0)
LLR_MISS = math.log((1 - P1) / (1 - P0))


def cusum_step(s: float, k: int, n: int = SYMBOLS * FAMILIES) -> float:
    return max(0.0, s + k * LLR_HIT + (n - k) * LLR_MISS)


def calibrate_h(rng: random.Random, runs: int = 2000, cap: int = 2080) -> Dict[str, float]:
    """Smallest h on a 0.05 grid with an in-control (independent, p0) mean run length >= ARL_FLOOR."""
    paths: List[List[int]] = []
    for _ in range(runs):
        paths.append([week_count(rng, [P0] * FAMILIES, 0.0, [0.0] * FAMILIES) for _ in range(260)])
    h = 0.5
    while h < 20:
        lengths = []
        for path in paths:
            s, rl = 0.0, len(path) + 1
            for i, k in enumerate(path, 1):
                s = cusum_step(s, k)
                if s > h:
                    rl = i
                    break
            lengths.append(rl)
        arl = sum(lengths) / len(lengths)
        if arl >= ARL_FLOOR:
            return {"h": round(h, 2), "arl0": arl}
        h += 0.05
    return {"h": h, "arl0": float("nan")}


def scenario_p(name: str, week: int) -> List[float]:
    if week < STEP or name in ("T-INCONTROL", "T-INCONTROL-CLUSTERED"):
        return [P0] * FAMILIES
    if name == "P-S10":
        return [0.10] * FAMILIES
    if name == "P-S20":
        return [0.20] * FAMILIES
    if name == "P-SFAM":
        return [0.40] + [P0] * (FAMILIES - 1)
    raise ValueError(name)


CLUSTERED = {"T-INCONTROL-CLUSTERED", "P-SFAM"}


def run_scenario(rng: random.Random, name: str, n: int, h: float) -> Dict[str, Dict[str, float]]:
    arms = ("A0", "A1", "A2", "A3")
    false_weeks = {a: 0 for a in arms}
    detected = {a: {2: 0, 4: 0} for a in arms}
    for _ in range(n):
        s_u, s_v = (0.5, 1.0) if name in CLUSTERED else (0.0, 0.0)
        v = [rng.gauss(0, s_v) if s_v else 0.0 for _f in range(FAMILIES)]
        counts: List[int] = []
        s = 0.0
        first = {a: None for a in arms}
        for week in range(1, WEEKS + 1):
            k = week_count(rng, scenario_p(name, week), s_u, v)
            counts.append(k)
            s = cusum_step(s, k)
            base = a0(k)
            amber = {"A0": base, "A1": base or pooled(counts, 4), "A2": base or pooled(counts, 8),
                     "A3": base or s > h}
            for a in arms:
                if 9 <= week <= 16 and amber[a]:
                    false_weeks[a] += 1
                if week >= STEP and amber[a] and first[a] is None:
                    first[a] = week - STEP + 1
        for a in arms:
            for look in (2, 4):
                if first[a] is not None and first[a] <= look:
                    detected[a][look] += 1
    return {a: {"amber_weeks_9_16": false_weeks[a] / (8 * n),
                "by_look_2": detected[a][2] / n, "by_look_4": detected[a][4] / n} for a in arms}


BARS = (("T-INCONTROL", "amber_weeks_9_16", "<=", 0.05),
        ("T-INCONTROL-CLUSTERED", "amber_weeks_9_16", "<=", 0.10),
        ("P-S10", "by_look_4", ">=", 0.80),
        ("P-S20", "by_look_2", ">=", 0.90),
        ("P-SFAM", "by_look_4", ">=", 0.80))


def run(seed: int, n: int) -> Dict[str, object]:
    rng = random.Random(seed)
    cal = calibrate_h(random.Random(seed + 1))
    res = {name: run_scenario(rng, name, n, cal["h"])
           for name in ("T-INCONTROL", "T-INCONTROL-CLUSTERED", "P-S10", "P-S20", "P-SFAM")}
    holds = {}
    for arm in ("A0", "A1", "A2", "A3"):
        ok = []
        for name, key, op, bar in BARS:
            val = res[name][arm][key]
            ok.append({"bar": f"{name} {key} {op} {bar}", "value": round(val, 4),
                       "holds": val <= bar if op == "<=" else val >= bar})
        holds[arm] = {"bars": ok, "adoptable": all(b["holds"] for b in ok)}
    return {"seed": seed, "n": n, "cusum": cal, "scenarios": res, "arms": holds}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.seed in FIXED_SEEDS:
        print("--seed is the FRESH seed; the fixed seeds run anyway", file=sys.stderr)
        return 2
    out = {"R24": R24, "runs": [run(s, a.n) for s in (*FIXED_SEEDS, a.seed)]}
    adoptable = [arm for arm in ("A0", "A1", "A2", "A3")
                 if all(r["arms"][arm]["adoptable"] for r in out["runs"])]
    clustered_false = {arm: max(r["scenarios"]["T-INCONTROL-CLUSTERED"][arm]["amber_weeks_9_16"]
                                for r in out["runs"]) for arm in adoptable}
    order = {"A1": 0, "A2": 1, "A3": 2, "A0": 3}
    choice = sorted(adoptable, key=lambda x: (round(clustered_false[x], 3), order[x]))
    out["verdict"] = {"adoptable_on_every_seed": adoptable,
                      "adopt": choice[0] if choice else None}
    text = json.dumps(out, indent=1, sort_keys=True)
    if a.out:
        os.makedirs(os.path.dirname(a.out), exist_ok=True)
        with open(a.out, "x", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(json.dumps(out["verdict"]))
    for r in out["runs"]:
        print(r["seed"], "h", r["cusum"], {arm: [(b["bar"].split()[0], b["value"], b["holds"]) for b in v["bars"]]
                                          for arm, v in r["arms"].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
