"""R-CL114-1 gate: the enrolment options for ARCHITECTURE and DOUBLE_LOOP, simulated
as pre-registered in research/R-CL114-freeze-board-unread.md ("STEP 4 —
PRE-REGISTRATION", commit 4d3ce8c5). Written after that commit; committed alone
before any scored run. Nothing here is built in the estate: an option is a thin
wrapper in this script over the SHIPPED `authority.SuiteRecord`,
`authority_gate.effective_outcomes` and `freeze_board.build_board`.

Options (layer 1):  C   neither checker has a suite
                    A'  both have one, the record carried in
                    B'  ARCHITECTURE only, the record carried in
                    E   both, record carried in, NOT ELIGIBLE for RED
                    A0  both, started at ZERO (the option as first written; for I5)
Stepping (layer 2): never / nightly / on a documented change.

Two things the pre-registration left to this file, fixed here BEFORE any run:
  * I5 is evaluated under each of the three stepping rules and must hold under all.
  * I6 and I7 count checker-units (two per world), and "a clean first 60 nights"
    means nights 1 to 60 of the simulated record, not the carried history.
  * Leg L reads the live stores as of 2026-11-20 (run days up to that date), so
    the exact counts of I4 do not move with later nights.

Run:  py -3.14 scripts/mc_cl114_1_enrolment.py --root <live tree>            # fixed seeds
      py -3.14 scripts/mc_cl114_1_enrolment.py --root <live tree> --seed N   # a fresh seed
      ... --plant-eligible | --plant-no-step | --plant-wrong-carry
Prints one JSON line per seed and PASS or FAIL. Writes nothing.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from adaptive_apex.health import authority_gate as AG                      # noqa: E402
from adaptive_apex.health.authority import AuthorityLadder, SuiteRecord   # noqa: E402
from adaptive_apex.health.false_alarms import SUITES_PENDING_RULING       # noqa: E402
from adaptive_apex.health.freeze_board import build_board                 # noqa: E402
from adaptive_apex.health.ledger import CheckReceipt                      # noqa: E402

R24 = {
    "red": [
        "--plant-eligible: (E)'s not-eligible set emptied; I1 must fail",
        "--plant-no-step: nightly stepping removed from (A'); I2 must fail",
        "--plant-wrong-carry: the carry counts the estate's run days, not the checker's own; "
        "I4 must fail",
    ],
    "green": ["no plant: I1 to I6 hold on every seed; I7 is reported and is not a bar"],
    "same_path": "the shipped SuiteRecord, effective_outcomes and build_board over the same "
                 "drawn world, for every option and stepping rule",
    "seeds": {"fixed": [1141, 20261120], "fresh": "--seed"},
}
WORLDS, NIGHTS = 2000, 400
COMPONENT = {"ARCHITECTURE": 48, "DOUBLE_LOOP": 23}       # CROSS-CUTTING; CREATION LOOP
RATE_LO, RATE_HI = 1 / 1000.0, 1 / 10.0                   # chosen a priori (pre-registration)
BURST_LO, BURST_HI = 2, 16                                # 16: PRODUCTIVE's largest night
RED_NIGHT_P = 1 / 12.0                                    # DOUBLE_LOOP: 5 RED nights in 62
CARRY_LO, CARRY_HI = 60, 80                               # the checkers' 62 and 70 run days
OPTIONS = ("C", "A'", "B'", "E", "A0")
RULES = ("never", "nightly", "on_change")
AS_OF = "2026-11-20"
EXPECTED_CARRY = {"ARCHITECTURE": (70, 2), "DOUBLE_LOOP": (62, 3)}


class Suite(SuiteRecord):
    """The shipped record, with (E)'s one condition in front of H12's gate."""
    not_eligible = False

    def eligible_for_red(self):
        if self.not_eligible:
            return False, "not eligible for RED until CL-914 is ruled (option E)"
        return super().eligible_for_red()


def ladder_of(suites):
    lad = object.__new__(AuthorityLadder)          # no file is read or written
    lad.root, lad.path, lad.suites, lad.week_false_alarms = "", "", suites, 0
    return lad


def draw_counts(rng, p, clustered, n):
    """False alarms charged on each of n nights, expected p a night either way."""
    out = []
    mean_burst = (BURST_LO + BURST_HI) / 2.0
    for _ in range(n):
        if clustered:
            out.append(rng.randint(BURST_LO, BURST_HI) if rng.random() < p / mean_burst else 0)
        else:
            out.append(1 if rng.random() < p else 0)
    return out


def charge(s, k, day):
    s.record_run(false_alarm=k > 0, run_on=day)
    for _ in range(k - 1):
        s.record_false_alarm(day)


def world(rng):
    clustered = rng.random() < 0.5
    w = {"clustered": clustered, "change_night": rng.randrange(NIGHTS) if rng.random() < 0.25 else None,
         "checkers": {}}
    for c in COMPONENT:
        p = math.exp(rng.uniform(math.log(RATE_LO), math.log(RATE_HI)))
        w["checkers"][c] = {
            "p": p,
            "carried": draw_counts(rng, p, clustered, rng.randint(CARRY_LO, CARRY_HI)),
            "nights": draw_counts(rng, p, clustered, NIGHTS),
            "red": [rng.random() < RED_NIGHT_P for _ in range(NIGHTS)]}
    return w


def run_option(w, option, rule, plant):
    enrolled = {"C": (), "A'": ("ARCHITECTURE", "DOUBLE_LOOP"), "B'": ("ARCHITECTURE",),
                "E": ("ARCHITECTURE", "DOUBLE_LOOP"), "A0": ("ARCHITECTURE", "DOUBLE_LOOP")}[option]
    suites = {}
    for c in enrolled:
        s = Suite(suite=SUITES_PENDING_RULING[c], mutation_recall=1.0)
        s.not_eligible = option == "E" and plant != "eligible"
        if option != "A0":
            for i, k in enumerate(w["checkers"][c]["carried"]):
                charge(s, k, f"carried-{i}")
        suites[s.suite] = s
    lad = ladder_of(suites)
    AG.SUITE_OF_CHECKER = {c: SUITES_PENDING_RULING[c] for c in enrolled}
    step_rule = "never" if (plant == "no-step" and option == "A'") else rule
    res = {"effective_red": 0, "freeze_spawn": 0, "freezes": 0, "unscoped": 0,
           "ever_eligible": {c: False for c in enrolled}}
    for n in range(NIGHTS):
        day = f"n{n:03d}"
        for c in enrolled:
            s = suites[SUITES_PENDING_RULING[c]]
            charge(s, w["checkers"][c]["nights"][n], day)
            if step_rule == "nightly" or (step_rule == "on_change" and n == w["change_night"]):
                s.step_at_boundary()
            # eligibility as the shipped gate computes it (no not-eligible set): what COULD act
            if SuiteRecord.eligible_for_red(s)[0]:
                res["ever_eligible"][c] = True
        tonight = [CheckReceipt(run_on=day, checker=c, component_no=COMPONENT[c],
                                component_label="mc", question_id=f"MC.{c}", outcome="RED",
                                seed=None, inputs_note="mc", detail="mc")
                   for c in COMPONENT if w["checkers"][c]["red"][n]]
        if not tonight:
            continue
        eff = AG.effective_outcomes(tonight, [], lad, day)
        board = build_board(day, eff)
        res["effective_red"] += sum(1 for v in eff.values() if v["effective"] == "RED")
        res["freezes"] += len(board["freezes"])
        res["freeze_spawn"] += sum(1 for f in board["freezes"] if f["act"] == "spawn_and_judge")
        res["unscoped"] += len(board["unscoped_effective_red"])
    return res


def leg_l(root, plant):
    """The carry, read-only, on the live stores as of AS_OF: (runs, false alarms) per checker."""
    from adaptive_apex.governance import jsonl_rows as JR
    health = os.path.join(root, "data", "health")
    days = {c: set() for c in COMPONENT}
    estate = set()
    for r in JR.rows(os.path.join(health, "harness_ledger.jsonl")):
        d = str(r.get("run_on"))[:10]
        if d <= AS_OF:
            estate.add(d)
            if r.get("checker") in days:
                days[r["checker"]].add(d)
    fa = {c: 0 for c in COMPONENT}
    for r in JR.rows(os.path.join(health, "false_alarms.jsonl")):
        if r.get("checker") in fa and str(r.get("recorded_on"))[:10] <= AS_OF:
            fa[r["checker"]] += 1
    return {c: (len(estate) if plant == "wrong-carry" else len(days[c]), fa[c]) for c in COMPONENT}


def run(seed, root, plant):
    rng = random.Random(seed)
    saved = AG.SUITE_OF_CHECKER
    tally = {(o, r): {"worlds_eff_red": 0, "worlds_freeze_spawn": 0, "worlds_freeze": 0,
                      "worlds_unscoped": 0, "units_eligible": 0, "units": 0}
             for o in OPTIONS for r in RULES}
    clean = {False: [0, 0], True: [0, 0]}            # clustered -> [clean first 60, units in band]
    try:
        for _ in range(WORLDS):
            w = world(rng)
            for c, cw in w["checkers"].items():
                if 1 / 120.0 <= cw["p"] <= 1 / 80.0:
                    clean[w["clustered"]][1] += 1
                    clean[w["clustered"]][0] += not any(cw["nights"][:60])
            for o in OPTIONS:
                for r in RULES:
                    res = run_option(w, o, r, plant)
                    t = tally[(o, r)]
                    t["worlds_eff_red"] += res["effective_red"] > 0
                    t["worlds_freeze_spawn"] += res["freeze_spawn"] > 0
                    t["worlds_freeze"] += res["freezes"] > 0
                    t["worlds_unscoped"] += res["unscoped"] > 0
                    t["units"] += len(res["ever_eligible"])
                    t["units_eligible"] += sum(res["ever_eligible"].values())
    finally:
        AG.SUITE_OF_CHECKER = saved
    share = lambda o, r: (tally[(o, r)]["units_eligible"] / tally[(o, r)]["units"]      # noqa: E731
                          if tally[(o, r)]["units"] else None)
    first, second = leg_l(root, plant), leg_l(root, plant)
    i6 = clean[False][0] / clean[False][1] if clean[False][1] else None
    inv = {
        "I1_E_no_effective_red": all(tally[("E", r)]["worlds_eff_red"] == 0 for r in RULES),
        "I2_A_nightly_freezes_spawn": tally[("A'", "nightly")]["worlds_freeze_spawn"] > 0,
        "I3_B_no_freeze_and_unscoped": (all(tally[("B'", r)]["worlds_freeze"] == 0 for r in RULES)
                                        and tally[("B'", "nightly")]["worlds_unscoped"] > 0),
        "I4_carry_exact_twice": first == second == EXPECTED_CARRY,
        "I5_zero_start_more_eligible": all(share("A0", r) > share("A'", r) for r in RULES),
        "I6_clean_60_in_band": i6 is not None and 0.45 <= i6 <= 0.65,
    }
    return {"seed": seed, "plant": plant, "worlds": WORLDS, "nights": NIGHTS, "invariants": inv,
            "I1": {r: tally[("E", r)]["worlds_eff_red"] for r in RULES},
            "I2": tally[("A'", "nightly")]["worlds_freeze_spawn"],
            "I3": {"freeze_worlds": {r: tally[("B'", r)]["worlds_freeze"] for r in RULES},
                   "unscoped_worlds_nightly": tally[("B'", "nightly")]["worlds_unscoped"]},
            "I4": {"first": first, "second": second, "expected": EXPECTED_CARRY},
            "I5": {r: {"zero_start": round(share("A0", r), 4), "carried": round(share("A'", r), 4)}
                   for r in RULES},
            "I6": {"share": None if i6 is None else round(i6, 4), "units": clean[False][1]},
            "I7_reported": {
                "clean_60_clustered": {"share": (round(clean[True][0] / clean[True][1], 4)
                                                 if clean[True][1] else None), "units": clean[True][1]},
                "ever_eligible": {f"{o} {r}": (None if share(o, r) is None else round(share(o, r), 4))
                                  for o in OPTIONS for r in RULES},
                "worlds_freeze_spawn": {f"{o} {r}": tally[(o, r)]["worlds_freeze_spawn"]
                                        for o in OPTIONS for r in RULES}}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="the live tree, read-only, for leg L")
    ap.add_argument("--seed", type=int)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plant-eligible", action="store_true")
    g.add_argument("--plant-no-step", action="store_true")
    g.add_argument("--plant-wrong-carry", action="store_true")
    a = ap.parse_args(argv)
    plant = ("eligible" if a.plant_eligible else "no-step" if a.plant_no_step
             else "wrong-carry" if a.plant_wrong_carry else None)
    bad = False
    for s in ([a.seed] if a.seed is not None else R24["seeds"]["fixed"]):
        res = run(s, a.root, plant)
        print(json.dumps(res))
        bad |= not all(res["invariants"].values())
    print("FAIL" if bad else "PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
