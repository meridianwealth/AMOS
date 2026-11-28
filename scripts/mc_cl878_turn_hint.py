"""MC gate for F233 / CL-878: does trying a turn an EARLIER close already proved, before bisecting, cut a close's
localisation probes without ever naming a commit bisection would not?

THE QUESTION. `red_cause.find_turn` bisects every red from scratch. Measured on the close queue's record
(research/R-CL878-close-localisation-cost.md, "Measured"): 224 of 592 test-red probes (38%) re-located a
(node, commit) turn an earlier finished close had already located, 13 of 32 located turns. The build passes such
a turn to `find_turn` as a HINT: after the head and start probes, the hint's pair (state hint-1, state hint) is
probed and re-run once; a pair that reads green then red on both runs is the turn, anything else falls through to
the unchanged bisection. A hint never decides alone: it is re-proved here, at this close's own commits.

ARMS, on ONE world per draw (common random numbers: the same true turn and the same flake draws per state):
  B    the shipped bisection, no hint (today)
  HC   the build, a CORRECT hint (the recorded turn is this window's turn)
  HW   the build, a WRONG hint (a turn of another window, a random state not the true turn)
  HN   the build, a NEAR-MISS hint (the true turn +/- 1)
  PL   the PLANT: a hint accepted without probing its pair (what reuse-by-label would do)

A world: a timeline of n states, state 0 green and state n red, one true turn k uniform in 1..n (bisection's own
premise, red_cause's LIMITS); each probe reads the true colour flipped with probability `flake`, independently.

PRE-REGISTERED, before the build's first run (research note, section "Pre-registration"):
  H1  no worse naming: in every (n, flake, hint kind) cell, the build's WRONG-TURN rate (a turn returned that is not
      k) <= B's + 2 combined standard errors + 0.005.
  H2  cost: with a correct hint, the build's mean probes <= 0.6 x B's mean probes, at every n >= 200 and flake 0.
  H3  a bad hint is bounded: with a wrong or near-miss hint, the build's MAX probes <= B's max + HINT_PROBES.
  H4  plants: at flake 0 a wrong hint is never returned (0 of every world), and a correct hint is found in exactly
      6 probes (head, start, the pair, the pair again).
  H5  the PLANT is RED: PL's wrong-turn rate on wrong hints exceeds B's by more than 0.5 at flake 0.

Run: py -3.14 scripts/mc_cl878_turn_hint.py [--seed N ...] [--plant]
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import red_cause as RC  # noqa: E402

R24 = {
    "red": [
        "--plant: a hint accepted WITHOUT probing its pair (reuse by label). H5: on wrong-hint worlds at flake 0 it "
        "names the wrong commit in every world, against bisection's 0.",
    ],
    "green": [
        "The shipped find_turn with a hint on the SAME worlds: H1 no worse naming in any cell, H2 a correct hint "
        "costs at most 0.6x bisection's probes, H3 a bad hint costs at most HINT_PROBES more, H4 the exact plants.",
    ],
    "same_path": (
        "One world per draw (true turn and per-state flake draws fixed by the seed); B, HC, HW, HN and PL differ only "
        "in the hint passed to the SHIPPED red_cause.find_turn (PL alone short-circuits it)."),
    "seeds": {
        "fixed": [878, 20261119],
        "fresh": "the run day as YYYYMMDD, passed with --seed, run once after the fixed seeds",
    },
}

#: Window sizes in states. DERIVED FROM DATA: the record's located windows run 18 to 916 commits, median 165
#: (research note, "Measured"); 50, 200 and 600 span it inside MAX_PROBES' 1,000.
SIZES = (50, 200, 600)
#: Flake rates. Chosen a priori to match the CL-599 gate's levels (0, 0.02, 0.10), so the two gates read alike.
FLAKES = (0.0, 0.02, 0.10)
#: Worlds per cell. Chosen a priori: 2,000 gives a standard error under 0.011 on any rate.
WORLDS = 2000


def world(rng: random.Random, n: int):
    k = rng.randint(1, n)
    return k


def run_arm(n, k, flake, rng, hint=None, plant=False):
    """One arm on one world. The flake draws come from `rng`, re-seeded identically per arm by the caller."""
    def red_at(i):
        truth = i >= k
        return (not truth) if rng.random() < flake else truth
    if plant and hint is not None:
        return {"turn": hint, "probes": ["accepted"]}
    return RC.find_turn(n, red_at, hint=hint)


def cell(seed, n, flake, plant):
    out = {a: {"wrong": 0, "right": 0, "none": 0, "probes": [], } for a in ("B", "HC", "HW", "HN", "PL")}
    for w in range(WORLDS):
        wr = random.Random(f"{seed}:{n}:{flake}:{w}")
        k = world(wr, n)
        wrong = wr.choice([j for j in (wr.randint(1, n) for _ in range(4)) if j != k] or [1 if k != 1 else n])
        near = k + wr.choice((-1, 1))
        near = near if 1 <= near <= n else (k + 1 if k < n else k - 1)
        hints = {"B": None, "HC": k, "HW": wrong, "HN": near, "PL": wrong}
        fseed = wr.random()
        for arm, h in hints.items():
            if arm == "PL" and not plant:
                continue
            r = run_arm(n, k, flake, random.Random(fseed), hint=h, plant=(arm == "PL"))
            o = out[arm]
            o["probes"].append(len(r["probes"]))
            if "turn" in r:
                o["right" if r["turn"] == k else "wrong"] += 1
            else:
                o["none"] += 1
    return out


def rate(o):
    m = len(o["probes"])
    return (o["wrong"] / m) if m else 0.0, math.sqrt(max(o["wrong"], 1) / m * (1 - o["wrong"] / m) / m) if m else 0.0


def run(seed, plant):
    res, fails = [], []
    for n in SIZES:
        for flake in FLAKES:
            c = cell(seed, n, flake, plant)
            b_w, b_se = rate(c["B"])
            b_mean = sum(c["B"]["probes"]) / WORLDS
            row = {"n": n, "flake": flake, "B_wrong": round(b_w, 4), "B_probes_mean": round(b_mean, 2),
                   "B_probes_max": max(c["B"]["probes"])}
            for arm in ("HC", "HW", "HN"):
                w, se = rate(c[arm])
                row[f"{arm}_wrong"] = round(w, 4)
                row[f"{arm}_probes_mean"] = round(sum(c[arm]["probes"]) / WORLDS, 2)
                row[f"{arm}_probes_max"] = max(c[arm]["probes"])
                if w > b_w + 2 * math.sqrt(b_se ** 2 + se ** 2) + 0.005:
                    fails.append(f"H1 {arm} n={n} flake={flake}: wrong {w:.4f} vs B {b_w:.4f}")
            if flake == 0.0 and n >= 200 and row["HC_probes_mean"] > 0.6 * b_mean:
                fails.append(f"H2 n={n}: correct hint {row['HC_probes_mean']} probes vs 0.6 x {b_mean:.2f}")
            for arm in ("HW", "HN"):
                if row[f"{arm}_probes_max"] > row["B_probes_max"] + RC.HINT_PROBES:
                    fails.append(f"H3 {arm} n={n} flake={flake}: max {row[f'{arm}_probes_max']} vs B "
                                 f"{row['B_probes_max']} + {RC.HINT_PROBES}")
            if flake == 0.0:
                if c["HW"]["wrong"]:
                    fails.append(f"H4 n={n}: a wrong hint was returned {c['HW']['wrong']} time(s)")
                if set(c["HC"]["probes"]) != {6}:
                    fails.append(f"H4 n={n}: a correct hint took {sorted(set(c['HC']['probes']))} probes, not 6")
            if plant:
                pw, _ = rate(c["PL"])
                row["PL_wrong"] = round(pw, 4)
                if flake == 0.0 and not pw > b_w + 0.5:
                    fails.append(f"H5 n={n}: the plant named a wrong turn at {pw:.4f}, not > B + 0.5")
            res.append(row)
    return {"seed": seed, "plant": plant, "cells": res, "fails": fails, "PASS": not fails}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--plant", action="store_true", help="add the PL arm; H5 must read it RED")
    a = ap.parse_args(argv)
    ok = True
    for s in a.seed or R24["seeds"]["fixed"]:
        v = run(s, a.plant)
        print(json.dumps(v, sort_keys=True))
        ok &= v["PASS"]
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
