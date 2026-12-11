"""R-CL1407-1 gate: how a patch climbs the fabric's attention ladder, and how far (F327 / CL-1407).

Pre-registration: research/R-CL1407-1-attention-ladder.md section 9 (commit 5045af81), committed before this
file. Imports one estate name, attention_index.HYSTERESIS (CL-1392's figure, used as it stands); the ladder
rules are written here so each plant removes one guard. Writes no file. Exit 0 only if K1-K4 hold on every
seed.

    py -3.14 scripts/mc_r_cl1407_1_ladder.py [--json] [--fresh N]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adaptive_apex.prospecting.attention_index import HYSTERESIS  # noqa: E402

R24 = {
    "red": ["P-JUMP: the move goes straight to the highest level cleared (cap L3): MULTI > 0",
            "P-NOHOLD: the twin capped at L3 instead of L1: L2 > 0 (no probe exists)",
            "P-NOBAND: the twin with h = 0: mean FLIPS greater than the twin's",
            "P-ONESTEP: a per-level step (mean x 3^L) with ONE step for climb and descent, cap L3: "
            "mean FLIPS > 10 x the twin's + 1",
            "P-SILENT: an unscannable L1 patch writes no row: SILENT > 0"],
    "green": ["O2c (opportunity-rate step, descent against the step into the level, held at L1, "
              "unscannable rows written): MULTI 0, L2 0, SILENT 0 in every world on every seed"],
    "same_path": "every policy, plant and the twin run on the same seeded world per draw (one Random per "
                 "world); a plant is the twin with one guard removed",
    "seeds": {"fixed": [1407, 20261211], "fresh": "a 32-bit integer drawn from the OS at run time"},
    "PREREG": "5045af81",
}

T, PATCHES, WORLDS, TOP_K = 120, 43, 300, 8
MU_MEDIAN, MU_LOGSD = 0.317, math.log(0.982 / 0.093) / 2.56   # derived from data (step 1)
JUMP_P, DRIFT_SD = 0.031, 0.01                                # derived from data (step 1)
UNSCANNABLE_P = 0.10                                          # chosen a priori
SPELL_MIN = 5


def world(seed: int):
    rng = random.Random(seed)
    draw = lambda: math.exp(rng.gauss(math.log(MU_MEDIAN), MU_LOGSD))
    cur = [draw() for _ in range(PATCHES)]
    vals, unscan = [], []
    for _ in range(T):
        row = []
        for p in range(PATCHES):
            if rng.random() < JUMP_P:
                cur[p] = draw()
            else:
                cur[p] *= math.exp(rng.gauss(0.0, DRIFT_SD))
            row.append(cur[p])
        vals.append(row)
        unscan.append([rng.random() < UNSCANNABLE_P for _ in range(PATCHES)])
    return vals, unscan


def _mean(row, L):
    return sum(row) / len(row)


def _median10(row, L):
    return statistics.median(row) * 10 ** L


def _mean3(row, L):
    return sum(row) / len(row) * 3 ** L


TWIN = dict(step=_mean, cap=1, one_step=False, jump=False, h=HYSTERESIS, gated=False, silent=False)
POLICIES = {
    "O2c": TWIN,
    "O5": {**TWIN, "gated": True},
    "O1": {**TWIN, "step": _median10, "cap": 3, "one_step": True},
    "O1'": {**TWIN, "step": _median10, "cap": 3},
    "P-JUMP": {**TWIN, "jump": True, "cap": 3},
    "P-NOHOLD": {**TWIN, "cap": 3},
    "P-NOBAND": {**TWIN, "h": 0.0},
    "P-ONESTEP": {**TWIN, "step": _mean3, "cap": 3, "one_step": True},
    "P-SILENT": {**TWIN, "silent": True},
}


def run_policy(vals, unscan, pol):
    lvl = [0] * PATCHES
    last = [None] * PATCHES   # (direction, tick) of the last move
    levels = []
    m = dict(multi=0, l2=0, flips=0, scans=0, silent=0)
    step, h, cap = pol["step"], pol["h"], pol["cap"]
    for t, row in enumerate(vals):
        top = set(sorted(range(PATCHES), key=lambda p: -row[p])[:TOP_K]) if pol["gated"] else None
        for p, v in enumerate(row):
            L = lvl[p]
            if top is not None and p not in top:
                new = max(0, L - 1)
            elif pol["jump"]:
                new = 0
                while new < cap and v > step(row, new) * (1 + h):
                    new += 1
            else:
                climb = step(row, L)
                desc = climb if pol["one_step"] else (step(row, L - 1) if L > 0 else climb)
                if L < cap and v > climb * (1 + h):
                    new = L + 1
                elif L > 0 and v < desc * (1 - h):
                    new = L - 1
                else:
                    new = L
            if abs(new - L) > 1:
                m["multi"] += 1
            if new != L:
                d = 1 if new > L else -1
                if last[p] is not None and last[p][0] == -d and t - last[p][1] <= 3:
                    m["flips"] += 1
                last[p] = (d, t)
            if new >= 2:
                m["l2"] += 1
            if new >= 1:
                m["scans"] += 1
                if unscan[t][p] and pol["silent"]:
                    m["silent"] += 1
            lvl[p] = new
        levels.append(lvl[:])
    # good spells: true index above the tick's mean x (1 + HYSTERESIS) for >= SPELL_MIN ticks
    miss = spells = 0
    lags = []
    for p in range(PATCHES):
        t = 0
        while t < T:
            if vals[t][p] > _mean(vals[t], 0) * (1 + HYSTERESIS):
                s = t
                while t < T and vals[t][p] > _mean(vals[t], 0) * (1 + HYSTERESIS):
                    t += 1
                if t - s >= SPELL_MIN:
                    spells += 1
                    hit = next((u for u in range(s, t) if levels[u][p] >= 1), None)
                    if hit is None:
                        miss += 1
                    else:
                        lags.append(hit - s)
            else:
                t += 1
    m.update(miss=miss, spells=spells, lag=(sum(lags) / len(lags) if lags else 0.0),
             load=m["scans"] / T)
    return m


def run_seed(seed: int) -> dict:
    master = random.Random(seed)
    per = {k: [] for k in POLICIES}
    for _ in range(WORLDS):
        vals, unscan = world(master.getrandbits(32))
        for k, pol in POLICIES.items():
            per[k].append(run_policy(vals, unscan, pol))
    mean = lambda k, f: sum(r[f] for r in per[k]) / WORLDS
    tw = per["O2c"]
    k1 = all(r["multi"] == 0 and r["l2"] == 0 and r["silent"] == 0 for r in tw)
    red = {
        "P-JUMP": any(r["multi"] > 0 for r in per["P-JUMP"]),
        "P-NOHOLD": any(r["l2"] > 0 for r in per["P-NOHOLD"]),
        "P-NOBAND": mean("P-NOBAND", "flips") > mean("O2c", "flips"),
        "P-ONESTEP": mean("P-ONESTEP", "flips") > 10 * mean("O2c", "flips") + 1,
        "P-SILENT": any(r["silent"] > 0 for r in per["P-SILENT"]),
    }
    k2 = all(red.values())
    k3 = mean("O2c", "flips") <= mean("O5", "flips") and mean("O2c", "miss") <= mean("O5", "miss")
    k4 = mean("O2c", "lag") <= 2.0
    summary = {k: {f: round(mean(k, f), 4) for f in ("flips", "miss", "spells", "lag", "load", "multi", "l2",
                                                      "silent")} for k in POLICIES}
    summary["O1'"]["share_worlds_reach_L2"] = round(sum(1 for r in per["O1'"] if r["l2"] > 0) / WORLDS, 4)
    return {"seed": seed, "K1": k1, "K2": k2, "K3": k3, "K4": k4, "red": red, "policies": summary}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fresh", type=int)
    a = ap.parse_args(argv)
    fresh = a.fresh if a.fresh is not None else int.from_bytes(os.urandom(4), "big")
    seeds = R24["seeds"]["fixed"] + [fresh]
    print(f"fresh seed {fresh}; HYSTERESIS {HYSTERESIS}")
    results = [run_seed(s) for s in seeds]
    ok = True
    for res in results:
        p = res["policies"]
        print(f"seed {res['seed']}: K1 {res['K1']} K2 {res['K2']} K3 {res['K3']} K4 {res['K4']} | red {res['red']}")
        for k in POLICIES:
            print(f"  {k:10s} {p[k]}")
        ok &= res["K1"] and res["K2"] and res["K3"] and res["K4"]
    if a.json:
        # the whole record on stdout; the caller keeps it (this gate writes no file)
        print(json.dumps({"R24": R24, "fresh": fresh, "results": results,
                          "verdict": "GREEN" if ok else "RED"}, sort_keys=True))
    print("GREEN" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
