"""Gate for R-CL1171-1 (F03 / CL-1171): T2 condition (b) never reads MET
without an expected in-sample rate, and an unchecked (b) neither passes nor
refuses. Pre-registered in research/R-CL1171-1-trade-range-four-steps.md
section 4 (step 4a) BEFORE this script existed.

    py -3.14 scripts/mc_cl1171_b_not_checked.py [--seed N] [--plant NAME] [--live ROOT] [--record]

It SIMULATES step 3's rule (O4r) and imports no build of it. Plants:
head-range, refuse-unchecked, o1-band. Exit 0 = every invariant GREEN.
No clock and no unseeded randomness.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
if REPO not in sys.path:
    sys.path.insert(0, REPO)

R24 = {
    "red": [
        "--plant-head-range: (b) is lo <= count <= hi on (1, 10 ** 6), today's t2_live_run call. I1 RED: "
        "(b) reads MET with no in-sample rate.",
        "--plant-refuse-unchecked: an unchecked (b) refuses. I2 RED: promote differs from (b)-removed.",
        "--plant-o1-band: (b) is a family-plan 99% Poisson band counted toward promote. I2 RED.",
    ],
    "green": "O4r as step 3 states it: I1-I3 hold on W-live and on W-sim at the fixed seeds and a fresh one",
    "same_path": ("Healthy and planted runs score the same worlds through one function, b_condition(mode); a "
                  "plant changes the mode, never the world."),
    "seeds": {"fixed": [1171, 20261222], "fresh": "--seed, any value; figures reproduce exactly"},
    "basis": "pre-registered in research/R-CL1171-1-trade-range-four-steps.md section 4; NB k = 1 chosen a "
             "priori (Bacry et al. 2015: clustered events are over-dispersed)",
}
SEEDS = (1171, 20261222)
PLANTS = ("head-range", "refuse-unchecked", "o1-band")
NOT_CHECKED, MET, NOT_MET = "NOT CHECKED", "MET", "NOT MET"


def pois_cdf(k: int, lam: float) -> float:
    if k < 0:
        return 0.0
    s, t = 0.0, math.exp(-lam)
    for i in range(k + 1):
        s += t
        t *= lam / (i + 1)
    return min(s, 1.0)


def tails(n: int, lam: float):
    return pois_cdf(n, lam), 1.0 - pois_cdf(n - 1, lam)


def b_condition(mode: str, n: int, plan_lam: float, insample_lam):
    """(b)'s reading and whether it counts toward promote: (reading, counts, passes)."""
    if mode == "head-range":
        return (MET if 1 <= n <= 10 ** 6 else NOT_MET), True, 1 <= n <= 10 ** 6
    if mode == "o1-band":
        lo, hi = tails(n, plan_lam)
        ok = not (lo < 0.005 or hi < 0.005)
        return (MET if ok else NOT_MET), True, ok
    if insample_lam is None:
        if mode == "refuse-unchecked":
            return NOT_CHECKED, True, False
        return NOT_CHECKED, False, True
    # an in-sample rate exists: O4r still gates nothing in this build (O2 is the successor)
    return NOT_CHECKED, False, True


def promote(others_ok: bool, b) -> bool:
    _, counts, passes = b
    return others_ok and (passes if counts else True)


def nb_draw(rng: random.Random, mean: float, k: float) -> int:
    lam = rng.gammavariate(k, mean / k) if mean > 0 else 0.0
    # Poisson by inversion, deterministic under rng
    L, p, n = math.exp(-lam), 1.0, 0
    while True:
        p *= rng.random()
        if p <= L:
            return n
        n += 1


def pois_draw(rng: random.Random, lam: float) -> int:
    L, p, n = math.exp(-lam), 1.0, 0
    while True:
        p *= rng.random()
        if p <= L:
            return n
        n += 1


def sim_world(seed: int, n: int = 2000):
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        N = rng.uniform(0.1, 12.0)
        days = rng.uniform(3.0, 180.0)
        lam = 2.0 * N * days / 365.25
        nb = rng.random() < 0.5
        count = nb_draw(rng, lam, 1.0) if nb else pois_draw(rng, lam)
        ins = lam if rng.random() < 0.5 else None
        out.append({"lam": lam, "days": days, "nb": nb, "n": count, "insample": ins,
                    "others_ok": rng.random() < 0.5})
    return out


def live_world(root: str):
    import subprocess
    r = subprocess.run([sys.executable, os.path.join(REPO, "research", "measure_cl1171_trade_rate.py"), root],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def score(worlds, mode: str):
    i1 = i2 = 0
    refused = {"poisson": [0, 0], "nb": [0, 0], "short": [0, 0]}
    for w in worlds:
        b = b_condition(mode, w["n"], w["lam"], w["insample"])
        if b[0] == MET and w["insample"] is None:
            i1 += 1
        if promote(w["others_ok"], b) != promote(w["others_ok"], (None, False, True)):
            i2 += 1
        lo, hi = tails(w["n"], w["lam"])
        o1_refuses = lo < 0.005 or hi < 0.005
        for key, on in (("nb" if w["nb"] else "poisson", True), ("short", w["days"] < 30)):
            if on:
                refused[key][0] += o1_refuses
                refused[key][1] += 1
    return i1, i2, {k: round(a / b, 4) if b else None for k, (a, b) in refused.items()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--plant", choices=PLANTS)
    ap.add_argument("--live", default=None, help="live root for W-live (read-only)")
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    mode = a.plant or "o4r"
    seeds = a.seed or list(SEEDS)
    report = {"R24": R24, "mode": mode, "seeds": seeds, "sim": {}, "live": None, "verdict": None}
    ok = True
    for s in seeds:
        i1, i2, o1 = score(sim_world(s), mode)
        report["sim"][str(s)] = {"I1_violations": i1, "I2_violations": i2, "I4_o1_refusal_share": o1}
        ok &= (i1 == 0 and i2 == 0)
    if a.live:
        d = live_world(a.live)
        rows = {r["sid"]: r for r in d["rows"] if "skip" not in r}
        b39, b64 = rows.get("S-BG-0239", {}), rows.get("S-BG-15164", {})
        i3 = (d["measured"] == 10 and d["n"] == 49 and b39.get("ratio") == 4.23
              and b39.get("p_high") == 0.00037 and b64.get("ratio") == 17.88)
        lw = [{"lam": r["expected_fills"], "days": r["years"] * 365.25, "nb": False, "n": r["fills"],
               "insample": None, "others_ok": True} for r in rows.values()]
        li1, li2, _ = score(lw, mode)
        report["live"] = {"as_of": d["as_of"], "I3": i3, "I1_violations": li1, "I2_violations": li2,
                          "S-BG-0239": b39, "S-BG-15164": b64}
        ok &= i3 and li1 == 0 and li2 == 0
    report["verdict"] = "GREEN" if ok else "RED"
    text = json.dumps(report, indent=1, sort_keys=True)
    print(text)
    if a.record:
        from adaptive_apex.governance import gate_report
        tag = "_".join(str(s) for s in seeds)
        held = gate_report.write_record(
            text, os.path.join(REPO, "artifacts", "mc_cl1171_b_not_checked", f"{mode}_seeds_{tag}.json"))
        print(f"record: {held}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
