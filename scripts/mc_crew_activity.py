"""MC gate for C10 (charter build order, 2026-09-20): the crew page's
activity projection. Random stores under a temp root - ledgers with random
day spreads (some far in the past), random events and outcomes, random WATCH
alarms and drill receipts, a random authority ladder, random absences - and
five invariants:

  I1  NO CLOCK: no date anywhere in the projection is later than the
      newest date written to any store (a projection that ends a window
      at today, or stamps a row with today, breaks this on a world dated
      last year);
  I2  the activity counts equal the per-day row counts of the store and
      the window's last day is that store's own newest day;
  I3  an absent store puts its part under `absent` and draws nothing (no
      stat, no log row, no activity from a store that is not there);
  I4  the incident is the newest AMBER/RED WATCH receipt in ledger order,
      and reads "none on record" only when the ledger holds none;
  I5  the drill is the newest drill receipt in ledger order and its count
      is the ledger's count.

Plant: --plant-clock-day ends every activity window at the machine's today
(the fixture's random pasts make that visible); the gate must go RED on
I1/I2.

Usage: python scripts/mc_crew_activity.py [--worlds 300] [--seed 20260920]
       [--plant-clock-day]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import sys
import tempfile
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.reporting import crew_activity as ca   # noqa: E402

#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "--plant-clock-day: exit 1 on seed 20261003"
    ],
    "green": [
        "the unplanted run over the gate's own worlds: exit 0 on seed 20261003"
    ],
    "same_path": "the gate's own worlds under the as-built rule (green) and the planted rule (red)",
    "seeds": {
        "fixed": [
            20260920
        ],
        "fresh": "--seed 20261003 run on 2026-10-03"
    },
    "derived_by": "tools/r24_run_gates.py --declare, 2026-10-03, measured not declared"
}

EVENTS = ["LOOK", "ACQUISITION_FETCH", "FOCUS_DECISION", "SHADOW_CHALLENGE"]
DOORS = ["sample_sufficiency", "kc3_fragility", "cost_speed_limit"]
OUTCOMES = ["GREEN", "GREEN", "AMBER", "RED", "SKIPPED"]


def _w(root, rel, rows, jsonl=True):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        if rel.endswith(".log"):
            fh.write("\n".join(rows) + "\n")
        elif jsonl:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        else:
            json.dump(rows, fh)


def _days(rng: random.Random, base: dt.date, n: int, spread: int):
    """n random ISO days within `spread` days before `base` (sorted, so the
    ledger is in date order like the real ones)."""
    return sorted((base - dt.timedelta(days=rng.randint(0, spread))).isoformat() for _ in range(n))


def world(rng: random.Random, root: str) -> dict:
    facts = {"present": set(), "max_day": "0000-00-00", "per_day": {}}
    base = dt.date(rng.choice([2024, 2025, 2026]), rng.randint(1, 12), rng.randint(1, 28))

    def note(days):
        if days:
            facts["max_day"] = max(facts["max_day"], max(days))

    if rng.random() < 0.85:
        days = _days(rng, base, rng.randint(1, 60), rng.randint(0, 20))
        rows = [{"event": rng.choice(EVENTS), "recorded_on": d, "occurred_at": d,
                 "findings": "f%d" % i} for i, d in enumerate(days)]
        if rng.random() < 0.3:
            rows.append({"event": "LOOK", "findings": "undated row"})
        _w(root, ca.FABRIC, rows)
        facts["present"].add("LO")
        facts["per_day"]["LO"] = Counter(days)
        note(days)
    if rng.random() < 0.85:
        days = _days(rng, base, rng.randint(1, 40), rng.randint(0, 20))
        rows = [{"run_on": d + rng.choice(["", " 11:00", " 13:15"]), "strategy_id": "S%d" % i,
                 "family": "f", "instrument": "i", "interval": "1d",
                 "g1_state": rng.choice(["FAILED", "PASSED"]),
                 "g1_doors": {x: rng.choice(["FAILED", "PASSED"]) for x in DOORS},
                 "final_pass": rng.random() < 0.1} for i, d in enumerate(days)]
        k = rng.randint(0, len(rows))
        _w(root, ca.BG_FAILURES, rows[:k])
        if rng.random() < 0.8:
            _w(root, ca.BG_PASSES, rows[k:])
            facts["per_day"]["MA"] = Counter(days)
        else:
            facts["per_day"]["MA"] = Counter(days[:k])
        facts["present"].add("MA")      # bg_failures is always written above
        note(list(facts["per_day"]["MA"].elements()) or [])
        if rng.random() < 0.7:
            _w(root, ca.HUNT_PLANS, [{"kind": "plan", "run_on": max(days)}])
    if rng.random() < 0.85:
        days = _days(rng, base, rng.randint(1, 50), rng.randint(0, 20))
        rows = [{"cycle_on": d, "intake": {"admitted": ["x"] * rng.randint(0, 2)},
                 "t0_rc": 0, "t1_rc": 0, "t2_rc": rng.choice([0, 1])} for d in days]
        _w(root, ca.TESTER_PROGRESS, rows)
        facts["present"].add("PR")
        facts["per_day"]["PR"] = Counter(days)
        note(days)
        if rng.random() < 0.7:
            _w(root, ca.T2_STATUS, {"as_of": max(days),
                                    "status": {"S%d" % i: {"state": rng.choice(["REFUSED", "HOLDING_AT_T1"])}
                                               for i in range(rng.randint(0, 5))}}, jsonl=False)
    if rng.random() < 0.85:
        days = _days(rng, base, rng.randint(1, 80), rng.randint(0, 20))
        rows = []
        for i, d in enumerate(days):
            kind = rng.random()
            if kind < 0.1:
                rows.append({"question_id": "WATCH.funnel", "run_on": d,
                             "outcome": rng.choice(["GREEN", "AMBER", "RED"]), "detail": "w%d" % i})
            elif kind < 0.2:
                rows.append({"question_id": "Q17.C1.drill", "run_on": d,
                             "outcome": rng.choice(["GREEN", "RED"]), "detail": "d%d" % i})
            else:
                rows.append({"question_id": "Q%d.C1" % i, "run_on": d, "outcome": rng.choice(OUTCOMES),
                             "detail": "r%d" % i, "checker": "ALIVE", "component_label": "c"})
        _w(root, ca.HARNESS_LEDGER, rows)
        facts["present"].add("HE")
        facts["per_day"]["HE"] = Counter(days)
        note(days)
        alarms = [r for r in rows if r["question_id"].startswith("WATCH.") and r["outcome"] in ("AMBER", "RED")]
        facts["alarm_last"] = alarms[-1] if alarms else None
        facts["alarms"] = len(alarms)
        drills = [r for r in rows if "drill" in r["question_id"]]
        facts["drill_last"] = drills[-1] if drills else None
        facts["drills"] = len(drills)
        if rng.random() < 0.7:
            _w(root, ca.ASSURANCE_REPORT, {"run_on": max(days), "receipts_graded": len(rows),
                                           "checker_words": {"ALIVE": rng.choice(["fine", "watch", "failing"])}},
               jsonl=False)
        if rng.random() < 0.7:
            _w(root, ca.WORK_ORDERS, [{"status": rng.choice(["OPEN", "CLOSED"])} for _ in range(rng.randint(0, 9))])
    if rng.random() < 0.7:
        _w(root, ca.AUTHORITY_LADDER,
           {"s%d" % i: {"rung": rng.choice(["AMBER_ONLY", "QUARANTINED"]), "false_alarms": rng.randint(0, 3),
                        "quarantine_note": None} for i in range(rng.randint(0, 4))}, jsonl=False)
    if rng.random() < 0.6:
        _w(root, ca.DAEMON_STARTS, ["%sT01:00:00 loop_x: STARTED headless" % base.isoformat()])
    return facts


def _all_dates(obj) -> list:
    """Every ISO day literal in the projection (scanned from its JSON)."""
    import re
    return re.findall(r"\b(\d{4}-\d{2}-\d{2})\b", json.dumps(obj))


def check(obj: dict, facts: dict, plant: bool) -> list:
    bad = []
    # I1: boundaries are the one place a date later than a store date is
    # ruled (next Sunday / next phase start) - excluded from the scan.
    core = dict(obj)
    core.pop("boundaries", None)
    later = [d for d in _all_dates(core) if d > facts["max_day"]]
    if later:
        bad.append("I1 a projected date is later than any store date: %s > %s" % (later[:3], facts["max_day"]))
    for crew, per in facts["per_day"].items():
        c = obj["crews"].get(crew)
        if c is None or c.get("activity") is None:
            if per:
                bad.append("I2 %s has rows but no activity" % crew)
            continue
        a = c["activity"]
        if a["days"][-1] != max(per):
            bad.append("I2 %s window ends %s, store newest %s" % (crew, a["days"][-1], max(per)))
        for d, n in zip(a["days"], a["counts"]):
            if per.get(d, 0) != n:
                bad.append("I2 %s count on %s: %d vs store %d" % (crew, d, n, per.get(d, 0)))
                break
    for crew in ca.CREWS:
        if crew not in facts["present"]:
            if crew in obj["crews"] and (obj["crews"][crew]["stats"] or obj["crews"][crew]["log"]
                                         or obj["crews"][crew]["activity"]):
                bad.append("I3 %s drawn from an absent store" % crew)
    if "HE" in facts["present"]:
        inc = obj["incident"]
        if facts["alarm_last"] is None:
            if inc["last"] != "none on record" or inc["alarms"] != 0:
                bad.append("I4 incident invented: %s" % inc["last"])
        else:
            want = facts["alarm_last"]
            if not inc["last"].startswith("%s · %s WATCH" % (want["run_on"], want["outcome"])) or inc["alarms"] != facts["alarms"]:
                bad.append("I4 incident is not the newest alarm: %s" % inc["last"])
        dr = obj["drill"]
        if facts["drill_last"] is None:
            if dr["count"] != 0 or dr["outcome"] != "none on record":
                bad.append("I5 drill invented")
        elif dr["on"] != facts["drill_last"]["run_on"] or dr["outcome"] != facts["drill_last"]["outcome"] \
                or dr["count"] != facts["drills"]:
            bad.append("I5 drill is not the newest receipt")
    return bad


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20260920)
    ap.add_argument("--plant-clock-day", action="store_true")
    a = ap.parse_args()
    if a.plant_clock_day:
        # the plant: a window that ends at the machine's today, not the store's day
        _orig = ca.activity

        def planted(rows, field, src):
            out = _orig(rows, field, src)
            if out:
                out["days"] = ca.window_days(dt.date.today().isoformat())
            return out
        ca.activity = planted
    rng = random.Random(a.seed)
    red = 0
    first = None
    for i in range(a.worlds):
        with tempfile.TemporaryDirectory() as root:
            facts = world(rng, root)
            obj = ca.project(root)
            bad = check(obj, facts, a.plant_clock_day)
            if bad:
                red += 1
                first = first or (i, bad[:3])
    tag = "PLANTED " if a.plant_clock_day else ""
    if red:
        print(f"MC {tag}RED — {red} of {a.worlds} worlds broke an invariant; first: {first}")
        return 1
    print(f"MC {tag}GREEN — seed {a.seed}, {a.worlds} worlds: I1 no clock, I2 counts and window, "
          "I3 absent never drawn, I4 incident newest, I5 drill newest")
    return 0


if __name__ == "__main__":
    sys.exit(main())
