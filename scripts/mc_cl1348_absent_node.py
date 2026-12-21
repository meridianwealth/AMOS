"""MC gate for F233 / CL-1348: when the failing node does not exist at the window's start, does reading its absence
as "before the turn" locate the turn without ever naming a commit bisection would not?

THE QUESTION. Before the build, a probe at a state without the node returned None ("could not run") and
`red_cause.find_turn` stopped at state 0 with UNKNOWN. The live record holds 19 such causes in 17 NOT_CLOSED runs
(research/R-CL1348-absent-node-window.md, "Measured"). The build returns `ABSENT` there, which `find_turn` reads as
not red, recorded as "absent", and flags a turn whose lower state is absent as "arrived" (the commit that added it).

ARMS, on ONE world per draw (common random numbers: the same add point, true turn and per-probe flake draws):
  OLD  the SHIPPED find_turn fed today's probe (absent -> None)
  NEW  the SHIPPED find_turn fed the build's probe (absent -> ABSENT)
  PL   the PLANT: an OVER-EAGER absence reader, one that says ABSENT at present states too (states 0..m-1, m
       uniform in k+1..n: a node defined by assignment or inheritance that a def-only reader misses). It is the
       hazard `node_absent_in`'s conservative reading guards against.
  (Struck before any fixed seed ran, 2026-12-21, counted trial 1 of this gate: the first PL, "absence read as RED",
  cannot name a wrong commit at all. State 0 then reads red and find_turn returns OLD's UNKNOWN, so H4 could never
  read it RED. Recorded in the research note's results.)

A world: n states; the node is absent on states 0..a-1 (a uniform in 1..n-1: the window opened before the node
existed, CL-1348's case); the true turn k is a with probability 1/2 (arrived red, chosen a priori: the record's
census tests split between both, research note) and otherwise uniform in a+1..n. A present state reads its true
colour, flipped with probability `flake` per probe; an absent state is read from git and never flips.
TWIN worlds (a = 0, the node present throughout) check that nothing else moved.

PRE-REGISTERED (research note, "Pre-registration"):
  H1  locates: at flake 0, NEW returns the true turn k in EVERY world inside the probe budget, and its "arrived"
      flag is set exactly when k = a; OLD returns a turn in NO world.
  H2  no worse naming: at every flake, NEW's wrong-turn rate (a turn returned that is not k) <= the shipped
      bisection's on the TWIN worlds of the same n and flake + 2 combined standard errors + 0.005.
  H3  twins unmoved: on every twin world NEW's result equals OLD's, probes included.
  H4  the PLANT is RED: at flake 0, PL's wrong-turn rate on worlds with k < n exceeds 0.5.

Run: py -3.14 scripts/mc_cl1348_absent_node.py [--seed N ...]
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
        "PL: an over-eager absence reader (ABSENT past the true turn). H4: at flake 0 it names a commit after the "
        "true turn on every world with k < n, a wrong-turn rate of about 1, against NEW's 0.",
    ],
    "green": [
        "NEW, the shipped find_turn fed ABSENT on the SAME worlds: H1 every turn located at flake 0 with the arrived "
        "flag exact, H2 no worse naming than bisection on present-throughout twins, H3 twins identical to OLD.",
    ],
    "same_path": (
        "One world per draw (add point, true turn and the flake draw of every probe fixed by the seed); OLD, NEW and "
        "PL differ only in what the probe returns at an absent state, and all three call the SHIPPED "
        "red_cause.find_turn."),
    "seeds": {
        "fixed": [1348, 20261221],
        "fresh": "the run day as YYYYMMDD, passed with --seed, run once after the fixed seeds",
    },
}

#: Window sizes in states. DERIVED FROM DATA: the 19 causes' windows ran 302 to 972 states (research note, Measured);
#: 50 and 200 add the short windows the CL-878 gate used, all inside MAX_PROBES' 1,000.
SIZES = (50, 200, 600, 972)
#: Flake rates. Chosen a priori to match the CL-599 and CL-878 gates (0, 0.02, 0.10).
FLAKES = (0.0, 0.02, 0.10)
#: Worlds per cell. Chosen a priori: 2,000 gives a standard error under 0.011 on any rate.
WORLDS = 2000


def world(rng: random.Random, n: int, twin: bool):
    if twin:
        return 0, rng.randint(1, n)
    a = rng.randint(1, n - 1)
    return a, (a if rng.random() < 0.5 else rng.randint(a + 1, n))


def colour_fn(a: int, k: int, flake: float, seed: int, absent_as):
    seen: dict = {}

    def red_at(i: int):
        if i < a:
            return absent_as
        j = seen[i] = seen.get(i, -1) + 1
        # one flip per (state, nth probe of it): the same draws in every arm
        return (i >= k) != (random.Random(f"{seed}/{i}/{j}").random() < flake)
    return red_at


def run(seed: int) -> dict:
    rng = random.Random(seed)
    cells, fails = {}, []
    for n in SIZES:
        for fl in FLAKES:
            c = {"n": n, "flake": fl, "worlds": WORLDS, "old_turns": 0, "new_right": 0, "new_wrong": 0,
                 "arrived_exact": 0, "pl_wrong_late": 0, "late": 0, "twin_wrong": 0, "twin_same": 0,
                 "budget_out": 0}
            for w in range(WORLDS):
                ws = rng.randrange(1 << 30)
                a, k = world(random.Random(ws), n, twin=False)
                old = RC.find_turn(n, colour_fn(a, k, fl, ws, None))
                new = RC.find_turn(n, colour_fn(a, k, fl, ws, RC.ABSENT))
                m = random.Random(ws + 2).randint(k + 1, n) if k < n else n
                pl = RC.find_turn(n, colour_fn(m, k, fl, ws, RC.ABSENT))
                c["old_turns"] += "turn" in old
                if "turn" in new:
                    if new["turn"] == k:
                        c["new_right"] += 1
                        c["arrived_exact"] += bool(new.get("arrived")) == (k == a)
                    else:
                        c["new_wrong"] += 1
                if k < n:
                    c["late"] += 1
                    c["pl_wrong_late"] += "turn" in pl and pl["turn"] != k
                ta, tk = world(random.Random(ws + 1), n, twin=True)
                t_old = RC.find_turn(n, colour_fn(ta, tk, fl, ws + 1, None))
                t_new = RC.find_turn(n, colour_fn(ta, tk, fl, ws + 1, RC.ABSENT))
                c["twin_same"] += t_old == t_new
                c["twin_wrong"] += "turn" in t_new and t_new["turn"] != tk
            N = WORLDS
            p_new, p_twin = c["new_wrong"] / N, c["twin_wrong"] / N
            se = math.sqrt(p_new * (1 - p_new) / N + p_twin * (1 - p_twin) / N)
            c["H2_bound"] = round(p_twin + 2 * se + 0.005, 4)
            c["new_wrong_rate"] = round(p_new, 4)
            c["pl_wrong_late_rate"] = round(c["pl_wrong_late"] / max(c["late"], 1), 4)
            key = f"n={n},flake={fl}"
            if fl == 0.0:
                if c["new_right"] != N or c["arrived_exact"] != N or c["old_turns"] != 0:
                    fails.append(f"H1 {key}")
                if c["pl_wrong_late_rate"] <= 0.5:
                    fails.append(f"H4 {key}")
            if p_new > c["H2_bound"]:
                fails.append(f"H2 {key}")
            if c["twin_same"] != N:
                fails.append(f"H3 {key}")
            cells[key] = c
    return {"seed": seed, "cells": cells, "fails": fails, "PASS": not fails}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    a = ap.parse_args(argv)
    ok = True
    for s in a.seed or R24["seeds"]["fixed"]:
        v = run(s)
        print(json.dumps({"seed": v["seed"], "fails": v["fails"], "PASS": v["PASS"],
                          "cells": {k: {x: c[x] for x in ("old_turns", "new_right", "new_wrong_rate", "H2_bound",
                                                          "arrived_exact", "pl_wrong_late_rate", "twin_same")}
                                    for k, c in v["cells"].items()}}, sort_keys=True))
        ok &= v["PASS"]
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
