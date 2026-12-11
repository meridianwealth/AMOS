"""CL-1328's gate, run 2 (F20): 48 NULL cells a seed, the clustered in-control world centred on 0.05.

    py -3.14 scripts/mc_cl1328_null_pooled_run2.py --seed <fresh> [--n 2000] [--out PATH]

Pre-registered in research/R-CL1328-null-band-pooled.md, "Pre-registration, run 2", committed before this
file. It reuses run 1's gate (scripts/mc_cl1328_null_pooled.py) for its helpers, unchanged, and passes the
48-cell week explicitly. B0 is the SHIPPED `plant_weekly.power_receipt` on the newest seed alone; B1 adds
the last 4 seeds pooled under an exact one-sided binomial test at 0.01; B3 adds a binomial CUSUM whose h is
calibrated here on 48-cell weeks. Nothing is written but the record; no clock; seeded only.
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
sys.path.insert(0, os.path.join(REPO, "scripts"))

import mc_cl1328_null_pooled as R1  # noqa: E402

R24 = {"plants": ["P-S10", "P-S20", "P-SFAM"],
       "twin": "T-INCONTROL",
       "red": ["P-S10: admission 0.10 from week 17, 48 independent cells a week: AMBER by the 4th look in >= 80%",
               "P-S20: admission 0.20 from week 17: AMBER by the 2nd look in >= 90%",
               "P-SFAM: one family at 0.40 from week 17, clustered and centred: AMBER by the 4th look in >= 80%"],
       "green": ["T-INCONTROL: 0.05, independent: AMBER on <= 5% of weeks 9-16",
                 "T-INCONTROL-CLUSTERED: marginal 0.05 (centred), s_u 0.5, s_v 1.0: AMBER on <= 10% of weeks 9-16"],
       "same_path": "every arm reads the same simulated weekly counts; B0 through the shipped power_receipt",
       "seeds": {"fixed": [1328, 20261211], "fresh": "passed as --seed (pre-registered: 71328)"}}

SYMBOLS, FAMILIES = 12, 4
N = SYMBOLS * FAMILIES
S_U, S_V = 0.5, 1.0


_U_GRID = None


def centred_intercept(target: float, v: Sequence[float], _rng=None) -> float:
    """The logit intercept a whose marginal rate over symbols (u ~ N(0, S_U), integrated on 41 normal
    quantiles, deterministic) and these families is `target`."""
    global _U_GRID
    if _U_GRID is None:
        from statistics import NormalDist
        _U_GRID = [NormalDist(0, S_U).inv_cdf((i + 0.5) / 41) for i in range(41)]
    us = _U_GRID

    def marginal(a: float) -> float:
        return sum(R1._logistic(a + u + vf) for u in us for vf in v) / (len(us) * len(v))
    lo, hi = -12.0, 4.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if marginal(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def week_count(rng: random.Random, intercepts: Sequence[float], s_u: float, v: Sequence[float]) -> int:
    k = 0
    for _s in range(SYMBOLS):
        u = rng.gauss(0, s_u) if s_u else 0.0
        for f in range(FAMILIES):
            k += rng.random() < R1._logistic(intercepts[f] + u + v[f])
    return k


def calibrate_h(rng: random.Random, runs: int = 2000) -> Dict[str, float]:
    a0 = R1._logit(R1.P0)
    paths = [[week_count(rng, [a0] * FAMILIES, 0.0, [0.0] * FAMILIES) for _ in range(260)] for _ in range(runs)]
    h = 0.5
    while h < 20:
        lengths = []
        for path in paths:
            s, rl = 0.0, len(path) + 1
            for i, k in enumerate(path, 1):
                s = R1.cusum_step(s, k, N)
                if s > h:
                    rl = i
                    break
            lengths.append(rl)
        arl = sum(lengths) / len(lengths)
        if arl >= R1.ARL_FLOOR:
            return {"h": round(h, 2), "arl0": arl}
        h += 0.05
    return {"h": h, "arl0": float("nan")}


CLUSTERED = {"T-INCONTROL-CLUSTERED", "P-SFAM"}


def run_scenario(rng: random.Random, name: str, n: int, h: float) -> Dict[str, Dict[str, float]]:
    arms = ("B0", "B1", "B3")
    false_weeks = {a: 0 for a in arms}
    detected = {a: {2: 0, 4: 0} for a in arms}
    for _ in range(n):
        clustered = name in CLUSTERED
        v = [rng.gauss(0, S_V) for _f in range(FAMILIES)] if clustered else [0.0] * FAMILIES
        base_a = centred_intercept(R1.P0, v) if clustered else R1._logit(R1.P0)
        counts: List[int] = []
        s = 0.0
        first = {a: None for a in arms}
        for week in range(1, R1.WEEKS + 1):
            if week < R1.STEP or name.startswith("T-"):
                ints = [base_a] * FAMILIES
            elif name == "P-S10":
                ints = [R1._logit(0.10)] * FAMILIES
            elif name == "P-S20":
                ints = [R1._logit(0.20)] * FAMILIES
            elif name == "P-SFAM":
                # the shifted family's cells at 0.40 whatever its own effect; the others stay centred
                ints = [R1._logit(0.40) - v[0]] + [base_a] * (FAMILIES - 1)
            else:
                raise ValueError(name)
            k = week_count(rng, ints, S_U if clustered else 0.0, v)
            counts.append(k)
            s = R1.cusum_step(s, k, N)
            base = R1.a0(k, N)
            amber = {"B0": base, "B1": base or R1.pooled(counts, 4, N), "B3": base or s > h}
            for a in arms:
                if 9 <= week <= 16 and amber[a]:
                    false_weeks[a] += 1
                if week >= R1.STEP and amber[a] and first[a] is None:
                    first[a] = week - R1.STEP + 1
        for a in arms:
            for look in (2, 4):
                if first[a] is not None and first[a] <= look:
                    detected[a][look] += 1
    return {a: {"amber_weeks_9_16": false_weeks[a] / (8 * n),
                "by_look_2": detected[a][2] / n, "by_look_4": detected[a][4] / n} for a in arms}


def run(seed: int, n: int) -> Dict[str, object]:
    rng = random.Random(seed)
    cal = calibrate_h(random.Random(seed + 1))
    res = {name: run_scenario(rng, name, n, cal["h"])
           for name in ("T-INCONTROL", "T-INCONTROL-CLUSTERED", "P-S10", "P-S20", "P-SFAM")}
    holds = {}
    for arm in ("B0", "B1", "B3"):
        ok = []
        for name, key, op, bar in R1.BARS:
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
    if a.seed in R1.FIXED_SEEDS:
        print("--seed is the FRESH seed; the fixed seeds run anyway", file=sys.stderr)
        return 2
    out = {"R24": R24, "runs": [run(s, a.n) for s in (*R1.FIXED_SEEDS, a.seed)]}
    adoptable = [arm for arm in ("B0", "B1", "B3") if all(r["arms"][arm]["adoptable"] for r in out["runs"])]
    order = {"B1": 0, "B3": 1, "B0": 2}
    choice = sorted(adoptable, key=lambda x: (round(max(r["scenarios"]["T-INCONTROL-CLUSTERED"][x]["amber_weeks_9_16"]
                                                        for r in out["runs"]), 3), order[x]))
    out["verdict"] = {"adoptable_on_every_seed": adoptable, "adopt": choice[0] if choice else None}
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
