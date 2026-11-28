"""MC gate for C9 (charter build order, 2026-09-19): the failure-learning
lines. Random stores - hunt plans with random looks/finds, fabric ledgers
with random challenges and promotions, lessons with random resolved flags,
work orders with random states, findings, data-gate records, frontiers -
and four invariants:

  I1  a line is `learned` only when its effect is MEASURED from a store
      field (allocator: a find on either arm; shadow: a challenge ran;
      lessons: a resolved row; findings: a closed order; data gate: a
      chosen route; frontier: credits routed) - never from a count alone;
  I2  zero resolved lessons => the lessons line is never `learned`, and
      zero closed orders => the findings line is never `learned`;
  I3  an absent store yields no line and its key under `absent`;
  I4  counts sum to the lines and every status is one of the three words.

Plant: --plant-recorded-as-learned promotes recorded_only to learned; the
gate must go RED on I1/I2.

Usage: python scripts/mc_failure_learning.py [--worlds 300] [--seed 20260919]
       [--plant-recorded-as-learned]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.reporting import failure_learning as fl   # noqa: E402

#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "--plant-recorded-as-learned: exit 1 on seed 20261003"
    ],
    "green": [
        "the unplanted run over the gate's own worlds: exit 0 on seed 20261003"
    ],
    "same_path": "the gate's own worlds under the as-built rule (green) and the planted rule (red)",
    "seeds": {
        "fixed": [
            20260919
        ],
        "fresh": "--seed 20261003 run on 2026-10-03"
    },
    "derived_by": "tools/r24_run_gates.py --declare, 2026-10-03, measured not declared"
}

ARMS = ["equity@1d", "forex@1d", "crypto@15m", "crypto@1h"]


def _w(root, rel, rows, jsonl=True):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        if jsonl:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        else:
            json.dump(rows, fh)


def world(rng: random.Random, root: str) -> dict:
    """Write random stores; return the facts the invariants need."""
    facts = {"present": set()}
    if rng.random() < 0.85:
        arms = {a: {"looks": rng.choice([0, 500, 5000, 40000]),
                    "finds": rng.choice([0, 0, 0, 3]), "index": rng.random()} for a in ARMS}
        focus = rng.sample(ARMS, rng.randint(0, 2))
        shadow = [a for a in ARMS if a not in focus]
        plans = [{"kind": "plan", "run_on": "2026-09-19", "phase": "2026-Q3",
                  "tier_split": {"KK": .5}, "focus": focus,
                  "shadow": {"slice": 0.1, "arms": shadow}, "arms": arms}
                 for _ in range(rng.randint(1, 3))]
        _w(root, "data/loop_state/bg_hunt_allocation.jsonl", plans)
        facts["present"] |= {"allocator", "tier_budget"}
        facts["any_find"] = any(arms[a]["finds"] for a in focus + shadow)
    if rng.random() < 0.85:
        n_ch = rng.randint(0, 12)
        fab = [{"event": "SHADOW_CHALLENGE", "occurred_at": "2026-09-10"}] * n_ch
        n_pr = rng.randint(0, n_ch) if n_ch else 0
        fab += [{"event": "SHADOW_PROMOTION", "occurred_at": "2026-09-11",
                 "patch_id": "P", "displaced_patch_id": "Q"}] * n_pr
        fab += [{"event": "LOOK"}] * rng.randint(0, 5)
        _w(root, "data/prospecting/fabric_ledger.jsonl", fab)
        facts["present"].add("shadow"); facts["challenges"] = n_ch
    if rng.random() < 0.85:
        cr = rng.choice([None, None, 4])
        _w(root, "data/prospecting/frontier.json",
           {"as_of": "2026-09-19", "entry_count": rng.randint(0, 40), "entries": [],
            **({"credits_routed": cr} if cr else {})}, jsonl=False)
        facts["present"].add("frontier"); facts["credits"] = bool(cr)
    if rng.random() < 0.85:
        whole = rng.random() < 0.2
        fails = [{"run_on": "2026-09-18", "g1_doors": {"a": "FAILED"},
                  "family_fade": {"scored": rng.choice([0, 2]), "whole_family_fade": whole},
                  "regime_weights_forward": {"weights": {}}} for _ in range(rng.randint(1, 20))]
        _w(root, "data/loop_state/bg_failures.jsonl", fails)
        facts["present"].add("judge"); facts["whole"] = whole
    if rng.random() < 0.85:
        chosen = rng.random() < 0.3
        rec = {f"I{i}": {"ready": rng.random() < 0.8, "hard_fails": ["tradeable"],
                         "untestable_cells": 3, **({"route_chosen": 4} if chosen else {})}
               for i in range(rng.randint(1, 10))}
        _w(root, "data/loop_state/bg_data_gate.json", {"run_on": "2026-09-19", "records": rec}, jsonl=False)
        facts["present"].add("data_gate")
        facts["chosen"] = chosen and any(not v["ready"] for v in rec.values())
    if rng.random() < 0.85:
        n_res = rng.choice([0, 0, 0, 2])
        rows = [{"kind": "REAL", "cause": "c", "date": "2026-09-18", "resolved": i < n_res}
                for i in range(rng.randint(1, 30))]
        _w(root, "data/forward/lessons.jsonl", rows)
        facts["present"].add("lessons"); facts["resolved"] = min(n_res, len(rows))
    if rng.random() < 0.85:
        closed = rng.choice([0, 0, 1])
        _w(root, "data/health/findings.jsonl", [{"gap_class": "G7", "run_on": "2026-09-19"}] * rng.randint(1, 9))
        _w(root, "data/health/work_orders.jsonl",
           [{"status": "OPEN"}] * rng.randint(0, 9) + [{"status": "VERIFIED_CLOSED"}] * closed)
        facts["present"].add("findings"); facts["closed"] = closed
    return facts


def check(obj: dict, facts: dict):
    keys = {ln["key"] for ln in obj["lines"]}
    assert keys == facts["present"], f"I3 lines {keys} vs stores {facts['present']}"
    assert set(obj["absent"]) == set(fl.lines.__defaults__ and []) | (
        {"allocator", "tier_budget", "judge", "data_gate", "shadow", "frontier", "lessons", "findings"} - keys), "I3 absent"
    for ln in obj["lines"]:
        assert ln["status"] in fl.STATUSES, "I4 status word"
        k, learned = ln["key"], ln["status"] == "learned"
        if k == "allocator":
            assert learned == facts["any_find"], f"I1 allocator {ln['status']} any_find={facts['any_find']}"
        elif k == "shadow":
            assert learned == (facts["challenges"] > 0), "I1 shadow"
        elif k == "frontier":
            assert learned == facts["credits"], "I1 frontier"
        elif k == "lessons":
            assert learned == (facts["resolved"] > 0), f"I2 lessons {ln['status']} resolved={facts['resolved']}"
        elif k == "findings":
            assert learned == (facts["closed"] > 0), f"I2 findings {ln['status']} closed={facts['closed']}"
        elif k == "data_gate":
            assert learned == bool(facts["chosen"]), "I1 data gate"
        elif k == "judge":
            assert learned == bool(facts["whole"]), "I1 judge"
        elif k == "tier_budget":
            assert ln["status"] == "waiting", "I1 tier budget waits for a boundary"
    assert sum(obj["counts"].values()) == len(obj["lines"]), "I4 counts"


def planted(obj: dict) -> dict:
    for ln in obj["lines"]:
        if ln["status"] == "recorded_only":
            ln["status"] = "learned"
    obj["counts"] = {s: sum(1 for ln in obj["lines"] if ln["status"] == s) for s in fl.STATUSES}
    return obj


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20260919)
    ap.add_argument("--plant-recorded-as-learned", action="store_true")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    fails = []
    with tempfile.TemporaryDirectory() as tmp:
        for w in range(a.worlds):
            root = os.path.join(tmp, f"w{w}")
            facts = world(rng, root)
            obj = fl.lines(root)
            if a.plant_recorded_as_learned:
                obj = planted(obj)
            try:
                check(obj, facts)
            except AssertionError as ex:
                fails.append((w, str(ex)))
    if fails:
        for w, m in fails[:8]:
            print(f"world {w}: {m}")
        print(f"MC RED - {len(fails)} of {a.worlds} worlds violate an invariant "
              f"(seed {a.seed}{', planted' if a.plant_recorded_as_learned else ''})")
        return 1
    print(f"MC GREEN - seed {a.seed}, {a.worlds} worlds: I1 learned-only-when-measured, "
          "I2 unresolved-never-learned, I3 absent-listed, I4 counts hold")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
