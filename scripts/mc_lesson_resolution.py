"""MC gate for F5 (charter build order addendum 21, 2026-09-20): lesson
resolution. Random worlds - lessons with random causes, strategies and
days; registry rows, admissions and parity rows with random days and
verdicts; absent stores sometimes - and four invariants:

  I1  a lesson resolves ONLY by its cause's rule on a record dated on/after
      it (registry) or strictly after it (admission, parity); a record
      dated before the lesson resolves nothing; an absent store resolves
      nothing of its kind;
  I2  resolved_on is a record's own date (never later than the newest
      record, never today unless a record carries today);
  I3  the append is idempotent (a second pass appends nothing) and the
      lessons ledger's bytes are unchanged;
  I4  every unruled cause among the open lessons is listed.

Plant: --plant-any-date resolves an intake lesson on ANY registry row for
the strategy whatever its date (a row from before the halt reads as the
regeneration the halt asked for); the gate must go RED on I1.

Usage: python scripts/mc_lesson_resolution.py [--worlds 300] [--seed 20260920] [--plant-any-date]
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

from adaptive_apex.testing import lesson_resolution as lr   # noqa: E402

#: R-24 (addendum 549): the two directions this gate tests, MEASURED by
#: tools/r24_run_gates.py and written here from the run, not by hand.
R24 = {
    "red": [
        "--plant-any-date: exit 1 on seed 20261003",
        "--plant-duplicate-rows: exit 1 on seed 20261003"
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

CAUSES = ["intake_mismatch", "intake_mismatch", "data_revision", "drawdown outside envelope"]
SIDS = ["S1", "S2", "S3", "S4"]


def _day(rng, base, spread):
    return (base - dt.timedelta(days=rng.randint(0, spread))).isoformat()


def _w(root, rel, rows):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def world(rng, root):
    base = dt.date(2026, rng.randint(1, 12), rng.randint(1, 28))
    lessons = [{"lesson_id": "L%d" % i, "kind": rng.choice(["REAL"] * 9 + ["PLACEHOLDER"]),
                "cause": rng.choice(CAUSES), "strategy_id": rng.choice(SIDS), "date": _day(rng, base, 30)}
               for i in range(rng.randint(0, 25))]
    # RE-FILED LESSONS, which the real ledger is full of: 427 data_revision
    # rows across 15 ids, one of them filed 88 times. Every id here was
    # UNIQUE until 2026-10-02, so the world could not exercise a repeat at
    # all and `--plant-duplicate-rows` went GREEN as a no-op — the world was
    # the blind spot, not the check. Repeats are EXACT copies, as a
    # re-filing is, so the oracle stays unambiguous.
    if lessons and rng.random() < 0.6:
        for _ in range(rng.randint(1, 6)):
            lessons.append(dict(rng.choice(lessons)))
    reg = None if rng.random() < 0.15 else [{"strategy_id": rng.choice(SIDS), "verified_on": _day(rng, base, 40)}
                                            for _ in range(rng.randint(0, 5))]
    prog = None if rng.random() < 0.15 else [{"cycle_on": _day(rng, base, 40), "intake": {"admitted": rng.sample(SIDS, rng.randint(0, 2))}}
                                             for _ in range(rng.randint(0, 5))]
    par = None if rng.random() < 0.15 else [{"strategy_id": rng.choice(SIDS), "data_date": _day(rng, base, 40),
                                             "verdict": rng.choice(["PARITY_OK", "DEFECT_DATA_REVISION"])}
                                            for _ in range(rng.randint(0, 8))]
    _w(root, lr.LESSONS, lessons)
    if reg is not None:
        _w(root, lr.REGISTRY, reg)
    if prog is not None:
        _w(root, lr.TESTER_PROGRESS, prog)
    if par is not None:
        _w(root, lr.T0_PARITY, par)
    # the oracle
    want = {}
    unruled = set()
    for les in lessons:
        if les["kind"] != "REAL":
            continue
        sid, filed, c = les["strategy_id"], les["date"], les["cause"]
        if c == "intake_mismatch":
            cand = sorted(r["verified_on"] for r in (reg or []) if r["strategy_id"] == sid and r["verified_on"] >= filed)
            if cand:
                want[les["lesson_id"]] = cand[0]
                continue
            cand = sorted(p["cycle_on"] for p in (prog or []) if sid in p["intake"]["admitted"] and p["cycle_on"] > filed)
            if cand:
                want[les["lesson_id"]] = cand[0]
        elif c == "data_revision":
            cand = sorted(p["data_date"] for p in (par or []) if p["strategy_id"] == sid and p["verdict"] == "PARITY_OK" and p["data_date"] > filed)
            if cand:
                want[les["lesson_id"]] = cand[0]
        else:
            unruled.add(c)
    all_days = [r["verified_on"] for r in (reg or [])] + [p["cycle_on"] for p in (prog or [])] + [p["data_date"] for p in (par or [])]
    return want, unruled, max(all_days) if all_days else None


def check(root, want, unruled, newest):
    bad = []
    before = open(os.path.join(root, lr.LESSONS), "rb").read()
    r1 = lr.append_resolutions(root, "2026-12-31")
    r2 = lr.append_resolutions(root, "2027-01-01")
    rows = [json.loads(l) for l in open(os.path.join(root, lr.RESOLUTIONS), encoding="utf-8")] if os.path.exists(os.path.join(root, lr.RESOLUTIONS)) else []
    got = {r["lesson_id"]: r["resolved_on"] for r in rows}
    # I5 (2026-10-02): ONE ROW PER LESSON. The dict comprehension above
    # collapses duplicates, so this gate was blind to the real defect by
    # construction — `resolve()` emitted one row per lesson ROW and 400
    # worlds a night never saw it (measured: 424 rows for 15 lessons).
    if len(rows) != len(got):
        dupes = len(rows) - len(got)
        bad.append(f"I5 {len(rows)} resolution rows for {len(got)} lessons "
                   f"({dupes} duplicate): a lesson resolves ONCE")
    if got != want:
        bad.append("I1 resolved %s want %s" % (sorted(got.items())[:3], sorted(want.items())[:3]))
    if newest and any(v > newest for v in got.values()):
        bad.append("I2 a resolved_on later than any record")
    if r2["appended"] != 0 or len(rows) != len(want):
        bad.append("I3 not idempotent")
    if open(os.path.join(root, lr.LESSONS), "rb").read() != before:
        bad.append("I3 the lessons ledger changed")
    if set(r1["unruled"]) != unruled and want is not None and len(unruled - set(r1["unruled"])):
        bad.append("I4 unruled cause missing")
    return bad


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20260920)
    ap.add_argument("--plant-any-date", action="store_true")
    ap.add_argument("--plant-duplicate-rows", action="store_true")
    a = ap.parse_args()
    if a.plant_duplicate_rows:
        # the shipped defect: one resolution per lesson ROW, so a lesson
        # filed N times resolves N times. I5 must go RED.
        _res = lr.resolve

        def dup(lessons, *args, **kw):
            out = _res(lessons, *args, **kw)
            counts = {}
            for les in lessons:
                if les.get("kind") == "REAL":
                    k = str(les.get("lesson_id"))
                    counts[k] = counts.get(k, 0) + 1
            out["resolved"] = [r for r in out["resolved"]
                               for _ in range(counts.get(str(r["lesson_id"]), 1))]
            return out
        lr.resolve = dup
    if a.plant_any_date:
        _orig = lr.registry_days
        # the plant: any registry row counts whatever its date - the rule then sees a day >= every lesson
        lr.registry_days = lambda reg: {k: ["9999-99-99"] for k in _orig(reg)}
    rng = random.Random(a.seed)
    red, first = 0, None
    for i in range(a.worlds):
        with tempfile.TemporaryDirectory() as root:
            want, unruled, newest = world(rng, root)
            bad = check(root, want, unruled, newest)
            if bad:
                red += 1
                first = first or (i, bad[:2])
    tag = ("PLANTED " if (a.plant_any_date or a.plant_duplicate_rows)
           else "")
    if red:
        print(f"MC {tag}RED — {red} of {a.worlds} worlds broke an invariant; first: {first}")
        return 1
    print(f"MC {tag}GREEN — seed {a.seed}, {a.worlds} worlds: I1 rule-and-date, I2 evidence-dated, I3 idempotent and the ledger untouched, I4 unruled listed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
