"""MC gate for F4 (charter build order addendum 21, 2026-09-20): the
allocator's learner analyzer. Random worlds - envelope version days, ALLOC
batch days, paper-book states and n's, an unreadable history sometimes -
and four invariants:

  I1  disciplined is RED iff some version day sits strictly between the
      first and last batch day, is not a batch day and is not a phase
      start; GREEN otherwise; SKIPPED only when the history is unreadable;
  I2  not_frozen is GREEN or AMBER ONLY when evidence is pending (a
      promoted state, or a matured n >= 20); with nothing pending it is
      SKIPPED and names what it waits on - never a vacuous GREEN;
  I3  improving, not_overfitting and forgets_correctly are SKIPPED and
      start "UNMEASURED" while no batch exists;
  I4  exactly six receipts, every id H32.allocator.<q>, component 43.

Plant: --plant-vacuous-green ticks not_frozen GREEN whenever nothing is
pending (the B-053 class); the gate must go RED on I2.

Usage: python scripts/mc_allocator_learning.py [--worlds 300] [--seed 20260920] [--plant-vacuous-green]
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

from adaptive_apex.health import allocator_learning as al   # noqa: E402
from adaptive_apex.prospecting.phase_calendar import phase_started_on   # noqa: E402

#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "--plant-vacuous-green: exit 1 on seed 20261003"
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

STATES = ["REFUSED", "HOLDING_AT_T1", "PROMOTED", "LIVE"]


def _day(rng, base, spread):
    return (base - dt.timedelta(days=rng.randint(0, spread))).isoformat()


def world(rng: random.Random, root: str):
    base = dt.date(2026, rng.randint(1, 12), rng.randint(1, 28))
    versions = None if rng.random() < 0.1 else sorted(_day(rng, base, 300) for _ in range(rng.randint(0, 4)))
    if versions and rng.random() < 0.3:
        versions.append(phase_started_on(versions[-1]))          # a version exactly on a phase start
        versions.sort()
    batches = sorted(_day(rng, base, 300) for _ in range(rng.choice([0, 0, 1, 2, 3])))
    os.makedirs(os.path.join(root, "data", "tester"), exist_ok=True)
    with open(os.path.join(root, al.TELEMETRY), "w") as fh:
        for d in batches:
            fh.write(json.dumps({"shape": "batch", "batch_id": "ALLOC-%s-pin" % d, "decided_on": d,
                                 "candidate_table": [{"x": 1}]}) + "\n")
        if rng.random() < 0.5:
            fh.write(json.dumps({"shape": "batch", "batch_id": "OTHER-1", "decided_on": _day(rng, base, 300)}) + "\n")
    status = {"S%d" % i: {"state": rng.choice(STATES), "why": "n=%d" % rng.choice([0, 1, 5, 19, 20, 40])}
              for i in range(rng.randint(0, 5))}
    with open(os.path.join(root, al.T2_STATUS), "w") as fh:
        json.dump({"status": status}, fh)
    pending = any(v["state"] in ("PROMOTED", "LIVE", "RAMPING") for v in status.values()) or \
        any(int(v["why"][2:]) >= al.MATURED_FLOOR for v in status.values())
    bad = []
    if versions is not None and len(batches) >= 2:
        for v in versions:
            if batches[0] < v < batches[-1] and v not in batches and phase_started_on(v) != v:
                bad.append(v)
    return versions, batches, pending, bad, base.isoformat()


def check(receipts, versions, batches, pending, bad) -> list:
    out = []
    by = {r.question_id.split(".")[-1]: r for r in receipts}
    if len(receipts) != 6 or set(by) != {"disciplined", "improving", "not_overfitting", "not_frozen",
                                         "forgets_correctly", "revocable"}:
        out.append("I4 receipts %s" % sorted(by))
    if any(r.component_no != al.COMPONENT_NO or not r.question_id.startswith("H32.allocator.") for r in receipts):
        out.append("I4 id/component")
    d = by.get("disciplined")
    if d:
        want = "SKIPPED" if versions is None else ("RED" if bad else "GREEN")
        if d.outcome != want:
            out.append("I1 disciplined %s want %s" % (d.outcome, want))
    nf = by.get("not_frozen")
    if nf:
        if not pending and nf.outcome != "SKIPPED":
            out.append("I2 not_frozen %s with nothing pending" % nf.outcome)
        if pending and versions is not None and nf.outcome not in ("GREEN", "AMBER"):
            out.append("I2 not_frozen %s with evidence pending" % nf.outcome)
    if not batches:
        for q in ("improving", "not_overfitting", "forgets_correctly"):
            r = by.get(q)
            if r and (r.outcome != "SKIPPED" or not r.detail.startswith("UNMEASURED")):
                out.append("I3 %s %s" % (q, r.outcome))
    return out


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20260920)
    ap.add_argument("--plant-vacuous-green", action="store_true")
    a = ap.parse_args()
    if a.plant_vacuous_green:
        _orig = al.evidence_pending
        al.evidence_pending = lambda t2: (True, _orig(t2)[1])      # the plant: nothing pending reads as pending
    rng = random.Random(a.seed)
    red, first = 0, None
    for i in range(a.worlds):
        with tempfile.TemporaryDirectory() as root:
            versions, batches, pending, bad, day = world(rng, root)
            al_versions = versions
            orig = al.envelope_versions
            al.envelope_versions = lambda r, v=al_versions: v
            try:
                rs, _ = al.analyze_allocator_learning(day, root)
            finally:
                al.envelope_versions = orig
            problems = check(rs, versions, batches, pending, bad)
            if problems:
                red += 1
                first = first or (i, problems[:2])
    tag = "PLANTED " if a.plant_vacuous_green else ""
    if red:
        print(f"MC {tag}RED — {red} of {a.worlds} worlds broke an invariant; first: {first}")
        return 1
    print(f"MC {tag}GREEN — seed {a.seed}, {a.worlds} worlds: I1 discipline by boundary, I2 frozen only with evidence, "
          "I3 unmeasured named, I4 six receipts on component 43")
    return 0


if __name__ == "__main__":
    sys.exit(main())
