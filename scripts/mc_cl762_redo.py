"""CL-762 four-step redo, STEP 4: the FRESH pre-registered gate for R-CL762-1/2/3.

The pre-registration is `research/R-CL762-four-step-redo.md` section "Step 4a"
(commit 85981ce2), committed before this script existed. This script carries
its criteria verbatim in `CRITERIA` and refuses to run on any other code than
the blobs it pins.

WORLDS. A decision at bar j holds H bars (into j+1 .. j+H) and plants a drift
A * phi**(t - j - 1) on the next TAIL bars (BOUNCE adds -B at t = j+1). Events
are on a FIXED grid (gap GAP bars), so the truth and every noisy draw share one
drift path; the TRUTH is `delay_sweep.curve` on that path with the noise off.
The noise sd is set per world so that the expected c0/se0 is the target:
se0 ~= sd * sqrt(H / N), so sd = c0_true / (target * sqrt(H / N)).

READINGS: first_point_crossing, isotonic_crossing, lower_band_crossing, each
through `delay_sweep.dial(..., rule=...)` on the K = 20 sweep; K = 10 is read on
the first 11 points of the same sweep (the same dates).
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adaptive_apex.research import creation_feedback as cf  # noqa: E402
from adaptive_apex.research import delay_sweep as ds  # noqa: E402

PINS = {
    "adaptive_apex/research/delay_sweep.py": "a6a76e09131ccfc8a006d5d69ff11728024c2893",
    "adaptive_apex/research/fold_refit.py": "bc9ea683e790b29f47523e83c747efdbccd44c8a",
}

R24 = {
    "red": [
        "--plant-legacy: f28_block called as before CL-762 (no delay block); I1 RED where "
        "the truth crosses within the sweep.",
    ],
    "green": [
        "the shipped f28_block fed delay_sweep.record: a numeric dial on every draw (I1); "
        "the blob pins match (I2); a repeated seed reproduces (I3).",
    ],
    "same_path": (
        "Healthy and plant both build make_world(), run delay_sweep.curve / dial and hand "
        "delay_sweep.record to creation_feedback.f28_block; the plant omits the delay block."),
    "seeds": {
        "fixed": [7621, 20261120],
        "fresh": "4418, declared in the pre-registration and run once after the fixed seeds",
    },
}

CRITERIA = {
    "F-a": "isotonic late exceeds point late by more than 0.10 in any world",
    "F-b": "isotonic false twin crossing exceeds 0.05 in any world with k* > 2",
    "F-c": "isotonic worst late over worlds with N >= 60 exceeds 0.35",
    "P2": "isotonic worst late or early at K=20 exceeds K=10 by more than 0.05 on worlds with k* < 10",
    "P3": "isotonic censor recall at N >= 60 below 0.80",
}

COST = 0.0025
H = 11
K = 20
TAIL = 40
GAP = H + K + 2
WARMUP = 5
NS = (20, 60, 130, 260)
SNRS = (1.7, 2.5, 5.0)
REPS = 40
READINGS = (ds.POINT, ds.ISOTONIC, ds.LOWER_BAND)


def _amp(phi, kstar):
    """A so that the noise-free capture at delay kstar equals COST."""
    s = sum(phi ** (t - 1) for t in range(kstar + 1, kstar + H + 1) if t <= TAIL)
    return COST / s


SHAPES = {
    "FAST": {"phi": 0.5, "A": _amp(0.5, 1) * 0.5 ** -0.5, "B": 0.0},
    "MID": {"phi": 0.8, "A": _amp(0.8, 5), "B": 0.0},
    "SLOW": {"phi": 0.9, "A": _amp(0.9, 12), "B": 0.0},
    "NONE": {"phi": 0.995, "A": 3.0 * _amp(0.995, 20), "B": 0.0},
    "BOUNCE": {"phi": 0.8, "A": _amp(0.8, 5) * 1.25, "B": 4.0 * _amp(0.8, 5)},
}


def check_pins():
    bad = {}
    for rel, want in PINS.items():
        got = subprocess.run(["git", "-C", str(ROOT), "hash-object", rel],
                             capture_output=True, text=True).stdout.strip()
        if got != want:
            bad[rel] = got
    return bad


def make_world(shape, n, sd, rng):
    sc = SHAPES[shape]
    nbar = WARMUP + K + 2 + n * GAP + TAIL
    drift = [0.0] * nbar
    pos = [0] * nbar
    j = WARMUP + K + 2
    for _ in range(n):
        for h in range(H):
            pos[j + h] = 1
        if sc["B"]:
            drift[j + 1] -= sc["B"]
        for t in range(j + 1, min(nbar, j + 1 + TAIL)):
            drift[t] += sc["A"] * sc["phi"] ** (t - j - 1)
        j += GAP
    px, series = 100.0, []
    for i in range(nbar):
        px *= math.exp(drift[i] + (rng.gauss(0.0, sd) if sd else 0.0))
        series.append((f"d{i:07d}", px))
    posmap = {i: pos[i] for i in range(WARMUP, nbar)}
    flips = sum(1 for i in range(1, nbar) if pos[i] != pos[i - 1])
    return series, posmap, [d for d, _ in series[WARMUP + 1:]], flips / len(posmap)


def truth(shape, n):
    s, pm, dates, tpb = make_world(shape, n, 0.0, random.Random(0))
    pts = ds.curve(s, pm, dates, warmup=WARMUP, trips_per_bar=tpb, max_delay=K)
    caps = [p["capture"] for p in pts]
    return ds._crossing(caps, COST), caps[0]


def run(seed, plant_legacy=False, only=None):
    rng = random.Random(seed)
    res = {"seed": seed, "worlds": {}, "i1_none": 0, "i1_runs": 0}
    for shape in SHAPES:
        for n in NS:
            kstar, c0 = truth(shape, n)
            for snr in SNRS:
                w = f"{shape}/N{n}/SNR{snr}"
                if only and w not in only:
                    continue
                sd = c0 / (snr * math.sqrt(H / n))
                tally = {f"{r}@{k}": {"late": 0, "early": 0, "twin": 0, "cens": 0}
                         for r in READINGS for k in (10, 20)}
                for _ in range(REPS):
                    s, pm, dates, tpb = make_world(shape, n, sd, rng)
                    pts = ds.curve(s, pm, dates, warmup=WARMUP, trips_per_bar=tpb,
                                   max_delay=K)
                    rec = ds.record(s, pm, dates, warmup=WARMUP, trips_per_bar=tpb,
                                    cost=COST, interval="1d")
                    f28 = (cf.f28_block(capture_per_trip_bps=None, g1_doors=())
                           if plant_legacy else
                           cf.f28_block(capture_per_trip_bps=None, g1_doors=(),
                                        delay=rec))
                    res["i1_runs"] += 1
                    if f28["delay_dial_bars"] is None and kstar is not None:
                        res["i1_none"] += 1
                    for kk in (10, 20):
                        sub = pts[:kk + 1]
                        ks = kstar if (kstar is not None and kstar <= kk) else None
                        for r in READINGS:
                            d = ds.dial(sub, COST, rule=r)
                            t = tally[f"{r}@{kk}"]
                            if d["censored"]:
                                t["cens"] += 1
                            if ks is None:
                                if not d["censored"] and d["bars"] <= kk - 1:
                                    t["early"] += 1
                            else:
                                if d["bars"] >= ks + 1:
                                    t["late"] += 1
                                if d["bars"] <= ks - 1:
                                    t["early"] += 1
                            if kstar is not None and kstar > 2 and d["bars"] <= 1.0 \
                                    and not d["censored"]:
                                t["twin"] += 1
                            if kstar is None and d["bars"] <= 1.0 and not d["censored"]:
                                t["twin"] += 1
                res["worlds"][w] = {
                    "shape": shape, "n": n, "snr": snr, "k_star": kstar,
                    "c0_true": c0, "sd": sd,
                    "rates": {key: {m: v / REPS for m, v in t.items()}
                              for key, t in tally.items()}}
    return res


def verdicts(res):
    W = res["worlds"].values()
    iso, pt = f"{ds.ISOTONIC}@20", f"{ds.POINT}@20"
    out = {}
    fa = [(w["shape"], w["n"], w["snr"]) for w in W
          if w["rates"][iso]["late"] - w["rates"][pt]["late"] > 0.10]
    out["F-a"] = {"fires": bool(fa), "worlds": fa}
    fb = [(w["shape"], w["n"], w["snr"]) for w in W
          if (w["k_star"] is None or w["k_star"] > 2) and w["rates"][iso]["twin"] > 0.05]
    out["F-b"] = {"fires": bool(fb), "worlds": fb}
    big = [w for w in W if w["n"] >= 60]
    worst = max(w["rates"][iso]["late"] for w in big)
    out["F-c"] = {"fires": worst > 0.35, "worst_late_n_ge_60": worst,
                  "worlds": [(w["shape"], w["n"], w["snr"]) for w in big
                             if w["rates"][iso]["late"] > 0.35]}
    i10 = f"{ds.ISOTONIC}@10"
    under = [w for w in W if w["k_star"] is not None and w["k_star"] < 10]
    p2 = [(w["shape"], w["n"], w["snr"]) for w in under
          if max(w["rates"][iso]["late"] - w["rates"][i10]["late"],
                 w["rates"][iso]["early"] - w["rates"][i10]["early"]) > 0.05]
    out["P2"] = {"fires": bool(p2), "worlds": p2}
    none = [w for w in big if w["k_star"] is None]
    rec = min(w["rates"][iso]["cens"] for w in none) if none else None
    out["P3"] = {"fires": rec is not None and rec < 0.80, "min_censor_recall": rec}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--plant-legacy", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    bad = check_pins()
    i2 = not bad
    print(f"I2 blob pins {'GREEN' if i2 else 'RED ' + json.dumps(bad)}")
    if not i2:
        return 1
    seeds = a.seed or R24["seeds"]["fixed"]
    record = {"gate": "mc_cl762_redo", "prereg": "85981ce2", "pins": PINS,
              "criteria": CRITERIA, "seeds": seeds, "runs": []}
    green = True
    for sd in seeds:
        res = run(sd, plant_legacy=a.plant_legacy)
        v = verdicts(res)
        i1 = res["i1_none"] == 0
        probe = list(res["worlds"])[:2]
        again = run(sd, plant_legacy=a.plant_legacy, only=set(probe))
        i3 = all(json.dumps(again["worlds"][w], sort_keys=True)
                 == json.dumps(res["worlds"][w], sort_keys=True) for w in probe)
        print(f"seed {sd}: I1 {'GREEN' if i1 else 'RED'} ({res['i1_none']}/{res['i1_runs']} "
              f"None where truth crosses) | I3 {'GREEN' if i3 else 'RED'}")
        for c, x in v.items():
            print(f"    {c}: {'FIRES' if x['fires'] else 'holds'} "
                  + json.dumps({k: y for k, y in x.items() if k != 'fires'})[:300])
        green &= i1 and i3
        record["runs"].append({"result": res, "verdicts": v, "I1": i1, "I3": i3})
    record["invariants"] = "GREEN" if green else "RED"
    print("INVARIANTS", record["invariants"])
    if a.write:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(record, indent=1, sort_keys=True) + "\n",
                     "artifacts/mc_cl762_redo.json")
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
