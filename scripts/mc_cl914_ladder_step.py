"""R-CL914-1 gate: when does the authority ladder step? Simulated as pre-registered in
research/R-CL914-authority-ladder-boundary-four-steps.md ("5. Step 4a — pre-registration", commit
e8424bd1). Written after that commit; committed alone before any scored run. Nothing here is built in
the estate: each stepping rule is a thin wrapper in this script over the SHIPPED
`authority.SuiteRecord` (record_run, record_false_alarm, eligible_for_red, step_at_boundary) and
`prospecting.phase_calendar.is_boundary`.

Rules:  S0  never step (shipped)
        S1  step_at_boundary every night (shipped function, nightly)
        S5  quarantine ends after W clean runs (recall 1.0); promotion and demotion looked at nightly
        S7  one step a night (guarded by stepped_on); demotion immediate; quarantine ends after W
            clean runs; promotion only when is_boundary(night, the suite's last stepped night)

Fixed here BEFORE any run, where the pre-registration left it to this file:
  * The clean-run count is maintained beside the record (the gate cannot add a field to the shipped
    record); it is 0 on a night with any false alarm and +1 on a clean run night, exactly as the
    build must keep it.
  * A carried world's history nights are recorded and NOT stepped (as the estate ran before the
    build). The first quarantine may fall in the history; "within 120 nights" counts from it.
  * Common random numbers: a world's base and repaired alarm sequences share one uniform and one
    burst size per night, so the repaired sequence is the base one thinned.
  * Leg L reads the live stores strictly before 2026-12-03, so its exact counts do not move with
    later nights.

Run:  py -3.14 scripts/mc_cl914_ladder_step.py --root <live tree>            # fixed seeds
      py -3.14 scripts/mc_cl914_ladder_step.py --root <live tree> --seed N   # a fresh seed
      ... --plant-nightly-promotion | --plant-no-guard | --plant-window-from-state
Prints one JSON line per seed and PASS or FAIL. Writes nothing.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from adaptive_apex.health.authority import (AMBER_ONLY, FALSE_ALARM_FLOOR, QUARANTINED,  # noqa: E402
                                            RED_TRIGGER, SuiteRecord)
from adaptive_apex.prospecting.phase_calendar import is_boundary                         # noqa: E402

R24 = {
    "red": [
        "--plant-nightly-promotion: S7 looks at promotion every night; I1 must fail",
        "--plant-no-guard: S7 keeps no stepped_on and reads the boundary from the calendar day; "
        "I6 must fail",
        "--plant-window-from-state: the clean-run count starts at zero instead of from the ledgers; "
        "I4 must fail",
    ],
    "green": ["no plant: I1 to I6 hold on every seed and arm; I7 is reported and is not a bar"],
    "same_path": "the shipped SuiteRecord and phase_calendar.is_boundary over the same drawn world "
                 "(common random numbers) for every rule",
    "seeds": {"fixed": [914, 20261202], "fresh": "--seed"},
}
WORLDS, NIGHTS = 2000, 730
START = _dt.date(2027, 1, 1)
W = 28                                   # CL-270's ruled window, reused (PROVISIONAL)
LIFT_HORIZON = 120                       # chosen a priori (pre-registration)
RATE_LO, RATE_HI = 1 / 1000.0, 1 / 10.0  # chosen a priori (A14's range)
BURST_LO, BURST_HI = 2, 16               # 16: PRODUCTIVE's largest night
CARRY_LO, CARRY_HI = 60, 80
REPAIR_FACTOR = 10.0
RULES = ("S0", "S1", "S5", "S7")
AS_OF = "2026-12-03"
EXPECTED_CLEAN = {"ALIVE": 13, "ARCHITECTURE": 48, "CORRECT": 2, "DOUBLE_LOOP": 26,
                  "GROUNDED": 15, "PRODUCTIVE": 5}
CHECKER_SUITE = {"ALIVE": "alive.deadlines", "ARCHITECTURE": "architecture.append_only",
                 "CORRECT": "correct.mutation_drill", "DOUBLE_LOOP": "double_loop.reask",
                 "GROUNDED": "grounded.deterministic", "PRODUCTIVE": "productive.charts"}


def _day(d: _dt.date) -> str:
    return d.isoformat()


def _prev_day(on: str) -> str:
    return _day(_dt.date.fromisoformat(on) - _dt.timedelta(days=1))


def step(rule, s, on, last, clean, plant):
    """One night's stepping under `rule`. Returns the new last-stepped night."""
    if rule == "S0":
        return last
    if rule == "S1":
        s.step_at_boundary()
        return on
    exit_ready = (s.mutation_recall == 1.0 and s.consecutive_false_alarms == 0 and clean >= W)
    if rule == "S5":
        if s.rung == QUARANTINED:
            if exit_ready:
                s.rung, s.quarantine_note = AMBER_ONLY, None
        else:
            s.step_at_boundary()
        return on
    # S7
    if not plant.get("no_guard") and last == on:
        return last                                      # one step a night
    ok, _ = s.eligible_for_red()
    if plant.get("no_guard"):
        boundary = is_boundary(on, _prev_day(on))
    else:
        boundary = last is not None and is_boundary(on, last)
    if plant.get("nightly_promotion"):
        boundary = True
    if s.rung == RED_TRIGGER and not ok:
        s.rung = AMBER_ONLY
    elif s.rung == QUARANTINED:
        if exit_ready:
            s.rung, s.quarantine_note = AMBER_ONLY, None
    elif s.rung == AMBER_ONLY and boundary and ok:
        s.rung = RED_TRIGGER
    return on


def draw_world(rng, w):
    p = math.exp(rng.uniform(math.log(RATE_LO), math.log(RATE_HI)))
    clustered = w % 2 == 1
    carried = (w // 2) % 2 == 1
    hist = rng.randint(CARRY_LO, CARRY_HI) if carried else 0
    repair = rng.random() < 0.5
    us, ms = [], []
    for _ in range(hist + NIGHTS):
        us.append(rng.random())
        ms.append(rng.randint(BURST_LO, BURST_HI) if clustered else 1)

    def alarms(i, rate):
        if not clustered:
            return 1 if us[i] < rate else 0
        return ms[i] if us[i] < rate / ms[i] else 0

    return {"p": p, "clustered": clustered, "carried": carried, "hist": hist, "repair": repair,
            "alarms": alarms}


def run_world(world, rule, plant):
    hist, p = world["hist"], world["p"]
    s = SuiteRecord(suite="sim.suite", mutation_recall=1.0)
    clean, last = 0, None
    first_q = None
    lifted_within = False
    q_nights = 0
    false_promo = False
    days = [_day(START + _dt.timedelta(days=i - hist)) for i in range(hist + NIGHTS)]
    for i, on in enumerate(days):
        repaired = world["repair"] and first_q is not None and i > first_q
        rate = p / REPAIR_FACTOR if repaired else p
        k = world["alarms"](i, rate)
        s.record_run(false_alarm=k > 0, run_on=on)
        for _ in range(k - 1):
            s.record_false_alarm(on)
        clean = 0 if k else clean + 1
        if first_q is None and s.rung == QUARANTINED:
            first_q = i
        if i >= hist:
            before = s.rung
            last = step(rule, s, on, last, clean, plant)
            if plant.get("double_call"):
                last = step(rule, s, on, last, clean, plant)
            if (before == QUARANTINED and s.rung != QUARANTINED and first_q is not None
                    and i - first_q <= LIFT_HORIZON):
                lifted_within = True
            q_nights += s.rung == QUARANTINED
            if s.rung == RED_TRIGGER and rate > FALSE_ALARM_FLOOR:
                false_promo = True
    return {"false_promo": false_promo, "quarantined": first_q is not None, "lifted": lifted_within,
            "q_nights": q_nights, "final": s.rung}


def i6_planted(plant):
    """A suite eligible once lifted and exit-ready, QUARANTINED on a phase-boundary night, stepped
    twice that night. One step a night must leave it AMBER_ONLY."""
    s = SuiteRecord(suite="planted.i6", rung=QUARANTINED, runs=400, false_alarms=0,
                    consecutive_false_alarms=0, mutation_recall=1.0)
    on, last = "2027-01-01", "2026-12-31"
    last = step("S7", s, on, last, 400, plant)
    step("S7", s, on, last, 400, plant)
    return s.rung


def _rows(path):
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip().strip("\x00")
            if line:
                try:
                    yield json.loads(line)
                except ValueError:
                    pass


def leg_l(root, plant):
    health = os.path.join(root, "data", "health")
    days = {c: set() for c in CHECKER_SUITE}
    for r in _rows(os.path.join(health, "harness_ledger.jsonl")):
        c = r.get("checker")
        d = str(r.get("run_on"))[:10]
        if c in days and d < AS_OF:
            days[c].add(d)
    fa = {c: {} for c in CHECKER_SUITE}
    for r in _rows(os.path.join(health, "false_alarms.jsonl")):
        c = r.get("checker")
        d = str(r.get("recorded_on"))[:10]
        if c in fa and d < AS_OF:
            fa[c][d] = fa[c].get(d, 0) + 1

    def derive(c):
        """The clean-run count from the two ledgers: the checker's run days replayed with its false
        alarms by checker, as false_alarms.carried_record replays them."""
        if plant.get("window_from_state"):
            return 0
        clean = 0
        for d in sorted(days[c] | set(fa[c])):
            if fa[c].get(d, 0):
                clean = 0
            elif d in days[c]:
                clean += 1
        return clean

    counts = [{c: derive(c) for c in CHECKER_SUITE} for _ in range(2)]
    trig = {}
    for c in CHECKER_SUITE:
        s = SuiteRecord(suite=f"replay.{c}", mutation_recall=1.0)   # unbarred: not a live suite name
        clean, last, n = 0, None, 0
        for d in sorted(days[c] | set(fa[c])):
            k = fa[c].get(d, 0)
            if d in days[c]:
                s.record_run(false_alarm=k > 0, run_on=d)
                k -= 1
            for _ in range(max(k, 0)):
                s.record_false_alarm(d)
            clean = 0 if fa[c].get(d, 0) else (clean + 1 if d in days[c] else clean)
            if d in days[c]:
                last = step("S7", s, d, last, clean, plant)
                n += s.rung == RED_TRIGGER
        trig[c] = n
    return {"clean_counts": counts[0], "identical_twice": counts[0] == counts[1], "red_trigger_nights": trig}


def share(xs):
    return round(sum(xs) / len(xs), 4) if xs else None


def run_seed(seed, root, plant):
    rng = random.Random(seed)
    res = {r: [] for r in RULES}
    meta = []
    for w in range(WORLDS):
        world = draw_world(rng, w)
        meta.append(world)
        for r in RULES:
            res[r].append(run_world(world, r, plant))
    arms = {"independent": [i for i, m in enumerate(meta) if not m["clustered"]],
            "clustered": [i for i, m in enumerate(meta) if m["clustered"]]}
    out = {"seed": seed, "arms": {}}
    ok = True
    for arm, idx in arms.items():
        new = [i for i in idx if not meta[i]["carried"]]
        fp = {r: share([res[r][i]["false_promo"] for i in new]) for r in RULES}
        fp_carried = {r: share([res[r][i]["false_promo"] for i in idx if meta[i]["carried"]]) for r in RULES}
        lift = {}
        for r in RULES:
            q = [i for i in idx if res[r][i]["quarantined"]]
            rep = [res[r][i]["lifted"] for i in q if meta[i]["repair"]]
            unr = [res[r][i]["lifted"] for i in q if not meta[i]["repair"]]
            qn = sorted(res[r][i]["q_nights"] for i in q)
            lift[r] = {"repaired": share(rep), "unrepaired": share(unr), "n_rep": len(rep), "n_unr": len(unr),
                       "median_q_nights": qn[len(qn) // 2] if qn else None}
        i1 = fp["S7"] is not None and fp["S5"] is not None and fp["S7"] < fp["S5"]
        d7 = (lift["S7"]["repaired"] or 0) - (lift["S7"]["unrepaired"] or 0)
        i2 = d7 >= 0.10
        i3 = (all(not res["S0"][i]["false_promo"] for i in idx)
              and all(res["S0"][i]["lifted"] is False for i in idx))
        out["arms"][arm] = {"I1": i1, "I2": i2, "I3": i3, "fp_new": fp, "fp_carried": fp_carried,
                            "lift_diff_S7": round(d7, 4), "lift": lift, "n_new": len(new)}
        ok = ok and i1 and i2 and i3
    l = leg_l(root, plant)
    i4 = l["identical_twice"] and l["clean_counts"] == EXPECTED_CLEAN
    i5 = all(v == 0 for v in l["red_trigger_nights"].values())
    i6 = i6_planted(plant) == AMBER_ONLY
    out.update({"I4": i4, "I5": i5, "I6": i6, "leg_l": l})
    out["verdict"] = "PASS" if ok and i4 and i5 and i6 else "FAIL"
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--plant-nightly-promotion", action="store_true")
    ap.add_argument("--plant-no-guard", action="store_true")
    ap.add_argument("--plant-window-from-state", action="store_true")
    a = ap.parse_args()
    plant = {"nightly_promotion": a.plant_nightly_promotion, "no_guard": a.plant_no_guard,
             "window_from_state": a.plant_window_from_state}
    verdicts = []
    for s in ([a.seed] if a.seed is not None else R24["seeds"]["fixed"]):
        r = run_seed(s, a.root, plant)
        print(json.dumps(r, sort_keys=True), flush=True)
        verdicts.append(r["verdict"])
    print("PASS" if all(v == "PASS" for v in verdicts) else "FAIL")


if __name__ == "__main__":
    main()
