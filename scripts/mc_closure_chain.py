"""MC V-gate / BREAK-TEST for the closure chain's MEASURED states (build
order line 15, item 4). Seed 20260916. The distribution here is the
flake: a mechanical probe that reads GREEN by chance on a night the
fault is alive. Tests the SHIPPED rule (closure_chain.green_days_after
with RESOLVED_GREEN_DAYS) — one implementation.

ARMS, PRE-REGISTERED (written before the first run):
  A. FALSE RESOLUTION ON A LIVE FAULT. A probe that reads GREEN with
     probability p on each night while the fault is alive, p in P_GRID.
     Single-night rule: the failure reads RESOLVED with probability p.
     The shipped rule (RESOLVED_GREEN_DAYS distinct GREEN nights after
     the apply): the FIRST resolution over an N_NIGHTS horizon — the
     rate at which the rule declares a live fault resolved at any point
     in the horizon. GREEN iff the shipped rule's false-resolution rate
     within HORIZON nights is below the single-night rule's in every p,
     AND at p <= 0.2 it is below P_MAX_FALSE (a priori, UNRULED: one
     false resolution in twenty faults over a fortnight).
  B. THE H39 RE-PROBE AT CLOSE IS A FOURTH INDEPENDENT NIGHT: with the
     close act filed at once, P(false close) = P(resolved) x p. GREEN
     iff the measured product matches within 3 sd.
  C. A TRUE FIX IS NOT DELAYED BEYOND THE RULE: with p_green = 1 after a
     real fix, RESOLVED lands on exactly the RESOLVED_GREEN_DAYS-th
     night in 100% of worlds — deterministic, pinned.
  D. A MISSING RECEIPT IS NOT GREEN: nights where the question has no
     receipt (the checker did not run) are never counted, so a run of
     silent nights never resolves anything. GREEN iff 0 resolutions on
     N_WORLDS silent worlds.
GREEN iff A-D hold. Exit 1 on RED. Artifact: artifacts/mc_closure_chain.json.

RESULT ON THE RECORD, 2026-09-19: run 1 was RED on A and B against the
first cut of the rule ("any RESOLVED_GREEN_DAYS green run days after the
apply"): at p = 0.05 / 0.1 / 0.2 / 0.3 / 0.5 the shipped rule read a
live fault RESOLVED inside the horizon in 3.0% / 16.0% / 55.6% / 83.9%
/ 99.4% of worlds — above the single-night rule from p = 0.1 up, because
a longer watch is more chances. The RULE was changed (three green run
days with NO non-green run day after the apply; a non-green run day
reopens the order) — the criteria were not. Run 2 is the record in the
artifact.
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health import closure_chain as cc      # noqa: E402

#: R-24 (addendum 549): the two directions this gate tests, read from its
#: recorded run of 2026-10-03 (its plants are internal), not invented.
R24 = {
    "red": [
        "arm A: a probe that reads GREEN by chance on a LIVE fault — the shipped rule's false-resolution rate must stay under the pre-registered bar",
        "arm D: a question with NO receipt on a night is not GREEN — silent nights must resolve nothing (0 resolutions)"
    ],
    "green": [
        "arm C: a true fix (p_green = 1 after the apply) resolves within RESOLVED_GREEN_DAYS of the rule",
        "arm B: the H39 re-probe at close counts as a fourth independent night"
    ],
    "same_path": "closure_chain.green_days_after with RESOLVED_GREEN_DAYS over the same simulated nights; live-fault worlds vs true-fix worlds",
    "seeds": {
        "fixed": [
            20260916
        ],
        "fresh": "takes no --seed: fixed only (stated); SEED is a module constant"
    },
    "derived_by": "read from the gate's own pre-registered arms and its recorded verdict GREEN of 2026-10-03 (artifacts/r24_gate_runs.json)"
}

SEED = 20260916
N_WORLDS = 20000
P_GRID = (0.05, 0.1, 0.2, 0.3, 0.5)
HORIZON = 14
P_MAX_FALSE = 0.05
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Q = ["Q34.C1"]


def _days_from(outcomes) -> dict:
    """outcomes: list of 'GREEN'/'RED'/None per night after the apply."""
    d = {}
    for i, o in enumerate(outcomes, start=1):
        day = f"2026-10-{i:02d}"
        d[day] = {} if o is None else {Q[0]: o}
    return d


def _first_resolution_night(outcomes) -> int | None:
    """The night (1-based) the shipped rule first reads RESOLVED, or None
    (a RETURNED verdict reopens the order: no resolution in this horizon
    without a new apply act, which the MC world does not file)."""
    d = _days_from(outcomes)
    for n in range(1, len(outcomes) + 1):
        part = {k: v for k, v in d.items() if k <= f"2026-10-{n:02d}"}
        verdict, _, _ = cc.resolution(part, Q, "2026-09-30")
        if verdict == "RESOLVED":
            return n
        if verdict == "RETURNED":
            return None
    return None


def arm_a_b(rng: np.random.Generator) -> dict:
    cells, ok_a, ok_b = [], True, True
    for p in P_GRID:
        draws = rng.random((N_WORLDS, HORIZON)) < p
        resolved = 0
        false_close = 0
        for w in range(N_WORLDS):
            outs = ["GREEN" if g else "RED" for g in draws[w]]
            n = _first_resolution_night(outs)
            if n is not None:
                resolved += 1
                # the close act is filed at once; the re-probe is the NEXT night
                if n < HORIZON and draws[w][n]:
                    false_close += 1
        rate = resolved / N_WORLDS
        close_rate = false_close / N_WORLDS
        expected_close = rate * p
        sd = math.sqrt(max(expected_close * (1 - expected_close), 1e-9) / N_WORLDS)
        cells.append({"p": p, "single_night": p, "shipped_within_horizon": rate,
                      "false_close": close_rate, "expected_false_close": expected_close,
                      "sd": sd})
        ok_a &= rate < p
        if p <= 0.2:
            ok_a &= rate < P_MAX_FALSE
        ok_b &= abs(close_rate - expected_close) <= 3 * sd + 1e-9
    return {"ok_a": bool(ok_a), "ok_b": bool(ok_b), "cells": cells}


def arm_c() -> dict:
    n = _first_resolution_night(["GREEN"] * HORIZON)
    return {"ok": n == cc.RESOLVED_GREEN_DAYS, "resolved_on_night": n}


def arm_d() -> dict:
    n = _first_resolution_night([None] * HORIZON)
    mixed = _first_resolution_night([None, "GREEN", None, "GREEN", None, None, "GREEN", None] + [None] * 6)
    return {"ok": n is None and mixed == 7, "silent": n, "sparse_greens_resolve_on": mixed}


def main() -> int:
    rng = np.random.default_rng(SEED)
    rep = {"seed": SEED, "worlds": N_WORLDS, "horizon": HORIZON,
           "resolved_green_days": cc.RESOLVED_GREEN_DAYS}
    ab = arm_a_b(rng)
    rep["A"] = {"ok": ab["ok_a"], "cells": ab["cells"]}
    rep["B"] = {"ok": ab["ok_b"]}
    rep["C"] = arm_c()
    rep["D"] = arm_d()
    rep["verdict"] = "GREEN" if all(rep[a]["ok"] for a in "ABCD") else "RED"
    out = os.path.join(ROOT, "artifacts", "mc_closure_chain.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, indent=1, default=float)
    print(json.dumps(rep, indent=1, default=float))
    return 0 if rep["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
