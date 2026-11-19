"""CL-762 (F196): which reading of a noisy delay curve the F28 delay dial takes,
decided by a PRE-REGISTERED simulation on the shipped path.

The pre-registration is `research/R-CL762-delay-sweep.md` section
"Pre-registration", committed before this gate's first run. It is restated
here so the gate carries its own criterion.

WORLDS. A price path whose drift is planted: at each event bar j a rule takes a
position held H bars (into bars j+1 .. j+H), and the event plants a drift
A * phi**(t - j - 1) on every later bar t (a decaying impulse; S4 adds a
one-bar reversal first). Bar noise is Gaussian, sd SIGMA. The TRUE curve is
the same code on the same events with the noise switched off over a path
LONG enough that it is flat in sampling error; the true crossing k* is where
that noise-free capture meets the cost. Every estimate runs through
`delay_sweep.curve` and `delay_sweep.dial`: the shipped path, nothing re-coded.

SCENARIOS (cost 0.004 log per round trip, K = 10):
  S1 fast   phi 0.50, H 5     k* near 1
  S2 slow   phi 0.85, H 10    k* mid-sweep
  S3 none   phi 0.995, H 20   no crossing within K (truth censored)
  S4 bounce a -A one-bar reversal then phi 0.80 drift: non-monotone truth
  S5 thin   S2's shape with the impulse scaled so capture starts just over cost
each at N = 40 and N = 120 round trips in the development window, SIGMA 0.01.

METRICS per rule and world, over REPS replications:
  late  = P(dial >= k* + 1)   (the costly error: a delay-caused fade then
          routes to "genuine edge decay - retire")
  early = P(dial <= k* - 1)   (a false latency review; cheap)
  For S3 (truth censored at K): early = P(not censored and dial <= K - 1);
  late is 0 by construction.
  mae   = mean |dial - k*| (k* = K where censored)

DECISION (pre-registered): the rule whose WORST late rate over the ten worlds
is lowest, among rules whose early rate is <= 0.25 in every world; within 0.02
of that lowest worst-late, the lowest pooled mae. If no rule meets the early
cap, the lowest worst-late is chosen and the record says NO RULE MEETS THE
EARLY CAP. The verdict is read on the fixed seeds and CONFIRMED on a fresh
one; a disagreement is recorded, never re-tuned.

INVARIANTS:
  I1 PLANT `--plant-legacy`: the F28 block as written before CL-762 (no
     sweep) reads delay_dial_bars None in every world whose truth crosses
     within K: RED. Healthy: the shipped f28_block with the sweep reads a
     number in every replication of every world: GREEN.
  I2 the chosen rule meets the decision above on the fixed seeds.
  I3 determinism: a repeat of any seed reproduces every figure exactly.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from adaptive_apex.research import creation_feedback as cf  # noqa: E402
from adaptive_apex.research import delay_sweep as ds  # noqa: E402

R24 = {
    "red": [
        "--plant-legacy: f28_block called as before CL-762 (no delay block) in every "
        "world; I1 RED: delay_dial_bars None where the true crossing lies within the "
        "sweep, the declared gap itself.",
    ],
    "green": [
        "the shipped f28_block fed delay_sweep.record on every replication: a numeric "
        "dial in every world (I1), the chosen rule meets the pre-registered decision (I2), "
        "and a repeated seed reproduces every figure (I3).",
    ],
    "same_path": (
        "Healthy and plant both build the world with make_world(), run "
        "delay_sweep.record / delay_sweep.dial over it and hand the result to "
        "creation_feedback.f28_block; the plant only omits the delay block."),
    "seeds": {
        "fixed": [762, 20261119],
        "fresh": "--seed, any value; figures reproduce exactly on a repeat",
    },
}

COST = 0.004
K = 10
SIGMA = 0.01
REPS = 150
WARMUP = 5
EARLY_CAP = 0.25
TIE = 0.02
NS = (40, 120)
TRUTH_TRIPS = 4000

SCENARIOS = {
    "S1_fast": {"phi": 0.50, "H": 5, "A": 0.0050, "bounce": 0.0},
    "S2_slow": {"phi": 0.85, "H": 10, "A": 0.0018, "bounce": 0.0},
    "S3_none": {"phi": 0.995, "H": 20, "A": 0.0010, "bounce": 0.0},
    "S4_bounce": {"phi": 0.80, "H": 8, "A": 0.0025, "bounce": 0.0040},
    "S5_thin": {"phi": 0.85, "H": 10, "A": 0.00090, "bounce": 0.0},
}


def make_world(sc, trips, rng, noise=True):
    """(series, posmap, dates, trips_per_bar) with ~``trips`` round trips."""
    H = sc["H"]
    gap = 2 * H + K + 3                    # events never overlap
    n = WARMUP + K + 2 + trips * gap + H + K + 2
    drift = [0.0] * n
    pos = {i: 0 for i in range(n)}
    j = WARMUP + K + 2
    for _ in range(trips):
        for h in range(H):
            pos[j + h] = 1
        if sc["bounce"]:
            drift[j + 1] -= sc["bounce"]
        for t in range(j + 1, min(n, j + 1 + 60)):
            drift[t] += sc["A"] * sc["phi"] ** (t - j - 1)
        j += rng.randint(gap, gap + 3) if noise else gap
        if j + H + K + 2 >= n:
            break
    px, series = 100.0, []
    for i in range(n):
        r = drift[i] + (rng.gauss(0.0, SIGMA) if noise else 0.0)
        px *= math.exp(r)
        series.append((f"d{i:07d}", px))
    flips = sum(1 for i in range(1, n) if pos[i] != pos[i - 1])
    posmap = {i: pos[i] for i in range(WARMUP, n)}
    dates = [d for d, _ in series[WARMUP + 1:]]
    return series, posmap, dates, flips / len(posmap)


def truth(sc):
    s, pm, dates, tpb = make_world(sc, TRUTH_TRIPS, random.Random(0), noise=False)
    pts = ds.curve(s, pm, dates, warmup=WARMUP, trips_per_bar=tpb, max_delay=K)
    caps = [p["capture"] for p in pts]
    k = ds._crossing(caps, COST)
    return (k if k is not None else None), caps


def run(seed, plant_legacy=False):
    rng = random.Random(seed)
    out = {"seed": seed, "worlds": {}, "i1_dials_none": 0, "i1_runs": 0}
    for name, sc in SCENARIOS.items():
        kstar, tcaps = truth(sc)
        for n in NS:
            w = f"{name}/N{n}"
            per = {r: {"late": 0, "early": 0, "abs": 0.0} for r in ds.RULES}
            for _ in range(REPS):
                s, pm, dates, tpb = make_world(sc, n, rng)
                rec = ds.record(s, pm, dates, warmup=WARMUP, trips_per_bar=tpb,
                                cost=COST, interval="1d")
                f28 = (cf.f28_block(capture_per_trip_bps=None, g1_doors=())
                       if plant_legacy else
                       cf.f28_block(capture_per_trip_bps=None, g1_doors=(),
                                    delay=rec))
                out["i1_runs"] += 1
                if f28["delay_dial_bars"] is None and kstar is not None:
                    out["i1_dials_none"] += 1
                pts = rec.get("curve")
                if not pts:
                    continue
                for r in ds.RULES:
                    d = ds.dial(pts, COST, rule=r)
                    if kstar is None:
                        if not d["censored"] and d["bars"] <= K - 1:
                            per[r]["early"] += 1
                        per[r]["abs"] += abs(d["bars"] - K)
                    else:
                        if d["bars"] >= kstar + 1:
                            per[r]["late"] += 1
                        if d["bars"] <= kstar - 1:
                            per[r]["early"] += 1
                        per[r]["abs"] += abs(d["bars"] - kstar)
            out["worlds"][w] = {
                "k_star": kstar, "true_capture": [round(c, 6) for c in tcaps],
                "rules": {r: {"late": v["late"] / REPS, "early": v["early"] / REPS,
                              "mae": v["abs"] / REPS} for r, v in per.items()}}
    return out


def decide(res):
    worlds = res["worlds"]
    stats = {}
    for r in ds.RULES:
        stats[r] = {
            "worst_late": max(w["rules"][r]["late"] for w in worlds.values()),
            "worst_early": max(w["rules"][r]["early"] for w in worlds.values()),
            "mae": sum(w["rules"][r]["mae"] for w in worlds.values()) / len(worlds)}
    ok = [r for r in ds.RULES if stats[r]["worst_early"] <= EARLY_CAP]
    pool = ok or list(ds.RULES)
    best = min(stats[r]["worst_late"] for r in pool)
    near = [r for r in pool if stats[r]["worst_late"] <= best + TIE]
    chosen = min(near, key=lambda r: stats[r]["mae"])
    return {"stats": stats, "chosen": chosen,
            "note": "" if ok else "NO RULE MEETS THE EARLY CAP"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--plant-legacy", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    seeds = a.seed or R24["seeds"]["fixed"]
    record = {"gate": "mc_cl762_delay_sweep", "seeds": seeds, "runs": []}
    green = True
    for sd in seeds:
        res = run(sd, plant_legacy=a.plant_legacy)
        dec = decide(res)
        i1 = res["i1_dials_none"] == 0
        i2 = dec["chosen"] == ds.DIAL_RULE and not dec["note"]
        again = run(sd, plant_legacy=a.plant_legacy)
        i3 = json.dumps(again, sort_keys=True) == json.dumps(res, sort_keys=True)
        print(f"seed {sd}: I1 {'GREEN' if i1 else 'RED'} "
              f"({res['i1_dials_none']}/{res['i1_runs']} dials None where truth "
              f"crosses) | I2 {'GREEN' if i2 else 'RED'} chosen {dec['chosen']} "
              f"(in force {ds.DIAL_RULE}) {dec['note']} | I3 "
              f"{'GREEN' if i3 else 'RED'}")
        for r, s in dec["stats"].items():
            print(f"    {r:22s} worst_late {s['worst_late']:.3f} "
                  f"worst_early {s['worst_early']:.3f} mae {s['mae']:.2f}")
        for w, v in res["worlds"].items():
            print(f"    {w:14s} k* {v['k_star'] if v['k_star'] is None else round(v['k_star'], 2)} "
                  + " ".join(f"{r[:5]} L{x['late']:.2f}/E{x['early']:.2f}"
                             for r, x in v["rules"].items()))
        green &= i1 and i2 and i3
        record["runs"].append({"result": res, "decision": dec,
                               "I1": i1, "I2": i2, "I3": i3})
    record["verdict"] = "GREEN" if green else "RED"
    print("VERDICT", record["verdict"])
    if a.write:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(record, indent=1, sort_keys=True) + "\n",
                     "artifacts/mc_cl762_delay_sweep.json")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
