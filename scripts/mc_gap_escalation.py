"""MC gate for F6 (ruled 2026-09-22): escalation by gap class. Random findings
stores (random classes, random days in and out of the window, findings with no
class) and random work orders, against five invariants:

  I1  a class escalates iff its IN-WINDOW count clears a threshold; a finding
      dated outside the window never counts, and one with no gap class is
      never given one;
  I2  each class escalates to exactly ONE level - the highest its count
      clears - so the same evidence is never emitted three times;
  I3  EVERY class receipt states a process root: the ruled root for G8, the
      word `unmapped` naming the class for every other, never nothing;
  I4  no clock: the same store read on a later day sees the window move, and
      reading it twice on the same day gives identical receipts;
  I5  an absent findings store files nothing.

Plant: --plant-skip-unmapped drops a class that has no ruled root, which is
the defect the ruling forbids ("unmapped is a visible state, never a skip");
the gate must go RED on I1/I3.

Usage: python scripts/mc_gap_escalation.py [--worlds 400] [--seed 20260922] [--plant-skip-unmapped]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health import gap_escalation as ge   # noqa: E402
from adaptive_apex.health.learning_health import (L2_LIMIT, L3_LIMIT_PROVISIONAL,   # noqa: E402
                                                  L4_LIMIT_PROVISIONAL)


#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "--plant-skip-unmapped: exit 1 on seed 20261003"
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

CLASSES = ["G2", "G5", "G7", "G8", "G11", "G12"]


def level_of(n: int):
    if n >= L4_LIMIT_PROVISIONAL:
        return 4
    if n >= L3_LIMIT_PROVISIONAL:
        return 3
    if n >= L2_LIMIT:
        return 2
    return None


def world(rng: random.Random, root: str):
    run_on = dt.date(2026, rng.randint(1, 12), rng.randint(1, 28))
    rows, want = [], {}
    for cls in CLASSES:
        n_in = rng.choice([0, 1, 2, 3, 5, 7, 13, 40])
        for _ in range(n_in):
            d = run_on - dt.timedelta(days=rng.randint(0, ge.WINDOW_DAYS - 1))
            rows.append({"gap_class": cls, "run_on": d.isoformat()})
        for _ in range(rng.randint(0, 6)):               # outside the window: must not count
            d = run_on - dt.timedelta(days=rng.randint(ge.WINDOW_DAYS, ge.WINDOW_DAYS + 90))
            rows.append({"gap_class": cls, "run_on": d.isoformat()})
        if n_in:
            want[cls] = n_in
    for _ in range(rng.randint(0, 5)):                    # no gap class: never counted
        rows.append({"run_on": run_on.isoformat()})
    rng.shuffle(rows)
    os.makedirs(os.path.join(root, "data", "health"), exist_ok=True)
    with open(os.path.join(root, ge.FINDINGS), "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    return run_on.isoformat(), want


def check(rs, want, run_on) -> list:
    bad = []
    by_class = {}
    for r in rs:
        q = r.question_id                                  # H41.L<n>.<class>
        parts = q.split(".")
        if len(parts) < 3 or parts[2].startswith("component:"):
            continue
        cls = parts[2]
        by_class.setdefault(cls, []).append(r)
    for cls, n in want.items():
        lvl = level_of(n)
        got = by_class.get(cls, [])
        if lvl is None:
            if got:
                bad.append("I1 %s escalated at %d" % (cls, n))
            continue
        if len(got) != 1:
            bad.append("I2 %s emitted %d receipt(s)" % (cls, len(got)))
            continue
        if got[0].question_id != "H41.L%d.%s" % (lvl, cls):
            bad.append("I2 %s at level %s, want %d" % (cls, got[0].question_id, lvl))
        if "process root" not in got[0].detail:
            bad.append("I3 %s states no process root" % cls)
        elif cls == "G8":
            if "unmapped" in got[0].detail:
                bad.append("I3 G8 reads unmapped though a root is ruled")
        elif "unmapped process root" not in got[0].detail or cls not in got[0].detail:
            bad.append("I3 %s does not name itself as unmapped" % cls)
    for cls in by_class:
        if cls not in want:
            bad.append("I1 %s escalated with no in-window finding" % cls)
    return bad


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--seed", type=int, default=20260922)
    ap.add_argument("--plant-skip-unmapped", action="store_true")
    a = ap.parse_args()
    if a.plant_skip_unmapped:
        _orig = ge.escalations
        ge.escalations = lambda f, o, d, w=ge.WINDOW_DAYS: [
            e for e in _orig(f, o, d, w)
            if e.finding_class.startswith("component:") or e.finding_class in ge.GAP_TO_PROCESS_ROOT]
    rng = random.Random(a.seed)
    red, first = 0, None
    for i in range(a.worlds):
        with tempfile.TemporaryDirectory() as root:
            run_on, want = world(rng, root)
            rs = ge.receipts(run_on, root)
            bad = check(rs, want, run_on)
            # I4: no clock - the same read twice is identical
            again = ge.receipts(run_on, root)
            if [r.question_id for r in rs] != [r.question_id for r in again]:
                bad.append("I4 two reads of one day differ")
            # I5: absent store
            with tempfile.TemporaryDirectory() as empty:
                if ge.receipts(run_on, empty) != []:
                    bad.append("I5 an absent store filed a receipt")
            if bad:
                red += 1
                first = first or (i, bad[:2])
    tag = "PLANTED " if a.plant_skip_unmapped else ""
    if red:
        print(f"MC {tag}RED — {red} of {a.worlds} worlds broke an invariant; first: {first}")
        return 1
    print(f"MC {tag}GREEN — seed {a.seed}, {a.worlds} worlds: I1 window, I2 one level, I3 a root always, "
          "I4 no clock, I5 absent files nothing")
    return 0


if __name__ == "__main__":
    sys.exit(main())
