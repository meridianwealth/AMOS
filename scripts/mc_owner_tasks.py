"""MC gate for F2 / Q1 (charter build order addendum 21, 2026-09-20): the
input tasks from the closure chain. Random chains (orders with several rows
each, random fix classes I/D/R/C/G, random states) and random work orders
(OPEN / CLOSED / BLOCKED), three invariants:

  I1  a task exists for an order iff its NEWEST chain row is class I and the
      order is OPEN - never for another class, never for a non-open order;
  I2  every task is the contract triple {do, wy, t} and names its order;
  I3  an absent store yields no task.

Plant: --plant-any-class emits a task for every OPEN order whatever its
class (a queue that reads "yours" over the operator's and Claude Code's
work); the gate must go RED on I1.

Usage: python scripts/mc_owner_tasks.py [--worlds 300] [--seed 20260920] [--plant-any-class]
"""
from __future__ import annotations

import argparse
import random
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.reporting import owner_tasks as ot   # noqa: E402

#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "--plant-any-class: exit 1 on seed 20261003"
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

CLASSES = ["I", "D", "R", "C", "G"]
STATES = ["OPEN", "OPEN", "CLOSED", "BLOCKED_STALE_LOCATOR"]


def world(rng: random.Random):
    n = rng.randint(0, 12)
    chain, orders, want = [], [], set()
    newest = {}
    for i in range(n):
        oid = "WO-%d" % i
        for _ in range(rng.randint(1, 3)):
            cls = rng.choice(CLASSES)
            chain.append({"order_id": oid, "fix_class": cls, "finding_id": "F-%d" % i,
                          "state": "DIAGNOSED", "history": [{"to": "DETECTED", "evidence": "finding F: e%d" % i}]})
            newest[oid] = cls
        st = rng.choice(STATES)
        if rng.random() < 0.9:
            orders.append({"order_id": oid, "status": st})
            if newest[oid] == "I" and st == "OPEN":
                want.add(oid)
    absent = rng.random() < 0.1
    return (None if absent else chain), (None if absent and rng.random() < 0.5 else orders), want, absent


def check(tasks, want, absent):
    bad = []
    got = set()
    for t in tasks:
        if set(t) != {"do", "wy", "t"}:
            bad.append("I2 shape %s" % sorted(t))
        oid = t["do"].split(" — ")[0].replace("Give your input on ", "")
        got.add(oid)
    if absent and tasks:
        bad.append("I3 tasks from an absent store")
    if not absent and got != want:
        bad.append("I1 got %s want %s" % (sorted(got), sorted(want)))
    return bad


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20260920)
    ap.add_argument("--plant-any-class", action="store_true")
    a = ap.parse_args()
    if a.plant_any_class:
        ot.INPUT_CLASS = None      # the plant: class no longer gates
        _orig = ot.input_tasks

        def planted(chain, orders):
            if chain is None or orders is None:
                return []
            open_ids = {str(o.get("order_id")) for o in orders if o.get("status") == "OPEN"}
            return [{"do": "Give your input on %s — x" % oid, "wy": "w", "t": "a ruling"}
                    for oid in sorted(ot.newest_by_order(chain)) if oid in open_ids]
        ot.input_tasks = planted
    rng = random.Random(a.seed)
    red, first = 0, None
    for i in range(a.worlds):
        chain, orders, want, absent = world(rng)
        bad = check(ot.input_tasks(chain, orders), want, absent and (chain is None or orders is None))
        if bad:
            red += 1
            first = first or (i, bad[:2])
    tag = "PLANTED " if a.plant_any_class else ""
    if red:
        print(f"MC {tag}RED — {red} of {a.worlds} worlds broke an invariant; first: {first}")
        return 1
    print(f"MC {tag}GREEN — seed {a.seed}, {a.worlds} worlds: I1 class-I-and-open only, I2 triple, I3 absent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
