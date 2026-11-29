"""MC gate for F3 / Q2 (charter build order addendum 21, 2026-09-20): the
part-coverage measurement. Random censuses (parts across crews with random
health), random capability matrices (rows referencing random parts, some
refs to paths outside the census, backslashed paths), random ledgers
(several days; CAPABILITY receipts keyed by module or by capability name;
other checkers using CAP-shaped ids), random absences - and four invariants:

  I1  the counts PARTITION: named + unnamed = total, per-crew columns sum
      to the totals, every ladder <= total;
  I2  a part is named iff its exact path is an implementation ref of some
      row (a name that merely contains another's is not named);
  I3  receipted counts only module-keyed CAPABILITY receipts of the NEWEST
      day (an older day's receipt, or another checker's, never counts);
  I4  an absent matrix / ledger reads None on its ladder, never 0.

Plant: --plant-substring names a part when any ref CONTAINS its name; the
gate must go RED on I2 (and I1 where the double-count shows).

Usage: python scripts/mc_part_coverage.py [--worlds 300] [--seed 20260920] [--plant-substring]
"""
from __future__ import annotations

import argparse
import random
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.reporting import part_coverage as pc   # noqa: E402

#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "--plant-substring: exit 1 on seed 20261003"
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

CREWS = ["Look", "Make", "Prove", "Health"]
DAYS = ["2026-09-18", "2026-09-19", "2026-09-20"]


def world(rng: random.Random):
    n = rng.randint(0, 25)
    names = ["m%d/x%d.py" % (rng.randint(0, 3), i) for i in range(n)]
    if n and rng.random() < 0.5:
        names.append(names[0][:-3] + "_extra.py")       # a name containing another's
    reg = [[nm, "d", rng.choice(CREWS), rng.choice(["fine", "watch"]), 0] for nm in names]
    named = set()
    matrix = None
    if rng.random() < 0.85:
        rows = []
        for _ in range(rng.randint(0, 8)):
            refs = []
            for nm in rng.sample(names, min(len(names), rng.randint(0, 3))):
                p = "adaptive_apex/" + nm
                refs.append(p.replace("/", "\\") if rng.random() < 0.2 else p)
                named.add(nm)
            if rng.random() < 0.3:
                refs.append("adaptive_apex/scenarios/z%d.py" % rng.randint(0, 9))
            rows.append({"implementation_refs": refs})
        matrix = {"rows": rows}
    ledger = None
    receipted = set()
    if rng.random() < 0.85:
        ledger = []
        for _ in range(rng.randint(0, 30)):
            day = rng.choice(DAYS)
            nm = rng.choice(names) if names else "none.py"
            kind = rng.random()
            if kind < 0.5:
                ledger.append({"run_on": day, "checker": "CAPABILITY",
                               "question_id": "CAP.G8.adaptive_apex/" + nm, "outcome": "AMBER"})
            elif kind < 0.7:
                ledger.append({"run_on": day, "checker": "CAPABILITY",
                               "question_id": "CAP.G5.cap_%d" % rng.randint(0, 5), "outcome": "GREEN"})
            else:
                ledger.append({"run_on": day, "checker": "ALIVE",
                               "question_id": "CAP.G8.adaptive_apex/" + nm, "outcome": "GREEN"})
        newest = max((r["run_on"] for r in ledger), default="")
        for r in ledger:
            if r["run_on"] == newest and r["checker"] == "CAPABILITY" and r["question_id"].startswith("CAP.G8.adaptive_apex/"):
                receipted.add(r["question_id"][len("CAP.G8.adaptive_apex/"):])
    return reg, matrix, ledger, named, receipted


def check(c: dict, reg, matrix, ledger, named, receipted) -> list:
    bad = []
    total = len(reg)
    if c["total"] != total:
        bad.append("I1 total")
    if matrix is None:
        if c["named"] is not None or c["unnamed"] is not None:
            bad.append("I4 named/unnamed not None with the matrix absent")
    else:
        want = sum(1 for r in reg if r[0] in named)
        if c["named"] != want:
            bad.append("I2 named %s want %s" % (c["named"], want))
        if c["named"] + c["unnamed"] != total:
            bad.append("I1 named+unnamed != total")
        if sum(v[2] for v in c["per_crew"].values()) != c["named"]:
            bad.append("I1 per-crew named sum")
    if ledger is None:
        if c["receipted"] is not None:
            bad.append("I4 receipted not None with the ledger absent")
    else:
        want = sum(1 for r in reg if r[0] in receipted)
        if c["receipted"] != want:
            bad.append("I3 receipted %s want %s" % (c["receipted"], want))
    if sum(v[0] for v in c["per_crew"].values()) != total or sum(v[1] for v in c["per_crew"].values()) != c["tested"]:
        bad.append("I1 per-crew totals")
    return bad


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20260920)
    ap.add_argument("--plant-substring", action="store_true")
    a = ap.parse_args()
    if a.plant_substring:
        _orig = pc.named_by_matrix

        class Sub(set):
            def __contains__(self, item):
                # the plant: a ref that STARTS with the part's stem names it
                # ('x1' names 'x10.py' and 'x1_extra.py' - a name match, not a ref)
                stem = str(item)[:-3] if str(item).endswith(".py") else str(item)
                return any(r.startswith(stem) for r in self)
        pc.named_by_matrix = lambda m: (None if m is None else Sub(_orig(m)))
    rng = random.Random(a.seed)
    red, first = 0, None
    for i in range(a.worlds):
        reg, matrix, ledger, named, receipted = world(rng)
        bad = check(pc.coverage(reg, matrix, ledger), reg, matrix, ledger, named, receipted)
        if bad:
            red += 1
            first = first or (i, bad[:2])
    tag = "PLANTED " if a.plant_substring else ""
    if red:
        print(f"MC {tag}RED — {red} of {a.worlds} worlds broke an invariant; first: {first}")
        return 1
    print(f"MC {tag}GREEN — seed {a.seed}, {a.worlds} worlds: I1 partition, I2 exact ref, I3 newest-day module receipts, I4 absent is None")
    return 0


if __name__ == "__main__":
    sys.exit(main())
