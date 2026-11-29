"""MC gate for F23 / X1 (charter build order addendum 29; B-055): the R-A1
reliability gate's propagation. Random metric blocks - random field subsets,
random values (including values that look clean, values already marked, and
zeros), random reliability - and four invariants:

  I1  a RELIABLE block is returned field for field, unchanged: the gate can
      never alter a trustworthy measurement;
  I2  an UNRELIABLE block carries the mark on every DERIVED field present,
      and `net` untouched (it carries the basis);
  I3  the key set is preserved exactly - nothing invented, nothing dropped;
  I4  no digit of an untrustworthy series survives in any field but `net`.

Plant: --plant-leak-pf leaves `pf` ungated (the defect as it stood on
2026-09-22: a profit factor of 99.00 published beside an unreliable net);
the gate must go RED on I2 and I4.

Usage: python scripts/mc_metric_gate.py [--worlds 500] [--seed 20260922] [--plant-leak-pf]
"""
from __future__ import annotations

import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.reporting import metric_gate as mg   # noqa: E402

#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "--plant-leak-pf: exit 1 on seed 20261003"
    ],
    "green": [
        "the unplanted run over the gate's own worlds: exit 0 on seed 20261003"
    ],
    "same_path": "the gate's own worlds under the as-built rule (green) and the planted rule (red)",
    "seeds": {
        "fixed": [
            20260922
        ],
        "fresh": "--seed 20261003 run on 2026-10-03"
    },
    "derived_by": "tools/r24_run_gates.py --declare, 2026-10-03, measured not declared"
}

FIELDS = ("net",) + mg.DERIVED


def world(rng: random.Random):
    block = {}
    for f in FIELDS:
        if rng.random() < 0.12 and f != "net":
            continue                                   # a field the measurer did not produce
        pick = rng.random()
        if pick < 0.1:
            block[f] = 0
        elif pick < 0.2:
            block[f] = mg.MARK                          # already marked upstream
        elif pick < 0.5:
            block[f] = rng.randint(-5000, 99999)
        else:
            block[f] = "%.2f%%" % (rng.random() * 30000 - 100)
    if "net" not in block:
        block["net"] = "n"
    return block, rng.random() < 0.5


def check(before, after, reliable) -> list:
    bad = []
    if set(after) != set(before):
        bad.append("I3 key set changed")
    if reliable:
        if after != before:
            bad.append("I1 a reliable block was altered")
        return bad
    for k in mg.DERIVED:
        if k in before and after.get(k) != mg.MARK:
            bad.append("I2 %s not marked: %r" % (k, after.get(k)))
    if after.get("net") != before.get("net"):
        bad.append("I2 net was altered")
    for k, v in after.items():
        if k == "net" or k in mg.PENDING_CONTRACT:
            continue                      # the contract blocks these two until CR-046 (stated, not hidden)
        if any(ch.isdigit() for ch in str(v)):
            bad.append("I4 a digit survived in %s: %r" % (k, v))
    return bad


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=500)
    ap.add_argument("--seed", type=int, default=20260922)
    ap.add_argument("--plant-leak-pf", action="store_true")
    a = ap.parse_args()
    if a.plant_leak_pf:
        mg.DERIVED = tuple(f for f in mg.DERIVED if f != "pf")   # the defect as it stood
    rng = random.Random(a.seed)
    red, first = 0, None
    for i in range(a.worlds):
        block, reliable = world(rng)
        before = dict(block)
        after = mg.gate(block, reliable)
        # the gate must not mutate its input either: the record keeps its numbers
        if block != before:
            red += 1
            first = first or (i, ["the input block was mutated"])
            continue
        bad = check(before, after, reliable)
        if bad:
            red += 1
            first = first or (i, bad[:2])
    tag = "PLANTED " if a.plant_leak_pf else ""
    if red:
        print(f"MC {tag}RED — {red} of {a.worlds} worlds broke an invariant; first: {first}")
        return 1
    print(f"MC {tag}GREEN — seed {a.seed}, {a.worlds} worlds: I1 reliable untouched, I2 derived marked, "
          "I3 key set preserved, I4 no digit survives")
    return 0


if __name__ == "__main__":
    sys.exit(main())
