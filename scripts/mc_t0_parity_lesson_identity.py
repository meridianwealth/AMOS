"""MC gate for F32b (ledger addendum 483, 2026-10-01): one data revision
is ONE lesson, forever, and the lesson's DATE is when the estate learned
rather than when the data flipped.

Random worlds - a strategy's recorded parity history over a random span,
a random set of flipped dates (sometimes none, sometimes discovered very
late), and a random schedule of later cycles that re-derive the same
flips - and five invariants:

  I1  the number of distinct lesson ids equals the number of distinct
      FLIPPED DATES, whatever the number of cycles (keyed on the run day
      it was the number of cycles: measured 427 rows across 15 ids on the
      real ledger for ONE flip);
  I2  exactly one REAL row per id and every repeat a SEEN row (F20's
      dedupe, which only works because the id is now stable);
  I3  every id ends in its own flipped date and in none of the days the
      check ran;
  I4  a lesson is NOT resolved while its flip persists - including when
      PARITY_OK rows exist dated AFTER the flip, which is the stale
      evidence a flip-dated lesson would close on;
  I5  a clean run files no lesson at all.

Plants, each removing ONE mechanism:
  --plant-rundate-key           key the id on the detection date, as
                                shipped before F32b   -> RED on I1/I3
  --plant-flipdate-lesson-date  date the lesson at the flip rather than
                                at the detection      -> RED on I4

Usage: python scripts/mc_t0_parity_lesson_identity.py [--worlds 300]
       [--seed 20261001] [--plant-...]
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

from adaptive_apex.testing import lesson_filing as LF       # noqa: E402
from adaptive_apex.testing import lesson_resolution as LR    # noqa: E402
from adaptive_apex.testing.t0_parity import run_parity       # noqa: E402

SID = "S-MC"
PARITY = "data/tester/t0_parity.jsonl"
LESSONS = "data/forward/lessons.jsonl"


def _rows(p):
    if not os.path.exists(p):
        return []
    return [json.loads(l) for l in
            open(p, encoding="utf-8").read().splitlines() if l.strip()]


def world(rng):
    span = rng.randint(10, 26)
    days = [(dt.date(2026, 7, 1) + dt.timedelta(days=i)).isoformat()
            for i in range(span)]
    n_flips = rng.choice([0, 1, 1, 1, 2, 3])
    # a flip may be discovered very late: pick from the EARLY part of the
    # span so PARITY_OK rows dated after it already exist
    pool = days[:max(1, span - 4)]
    flips = set(rng.sample(pool, min(n_flips, len(pool))))
    first_cycle = rng.randint(max(6, span - 6), span)
    cycles = sorted({rng.randint(first_cycle, span)
                     for _ in range(rng.randint(1, 9))})
    return dict(days=days, flips=flips, cycles=cycles, span=span)


def run(root, w):
    parity = os.path.join(root, PARITY)
    lessons = os.path.join(root, LESSONS)
    frozen = os.path.join(root, "data/tester/frozen.jsonl")
    os.makedirs(os.path.dirname(parity), exist_ok=True)
    # The recorded history runs up to the FIRST cycle's data date and no
    # further. Seeding the whole span put PARITY_OK rows in the FUTURE of
    # every later cycle, which cannot happen — rows are appended as days
    # pass — and it made the clean gate go RED on I4 in 52 of 80 worlds.
    # That was the world being wrong, not the code, and the gate said so.
    recorded = w["days"][:w["cycles"][0]]
    with open(parity, "w", encoding="utf-8") as fh:
        for d in recorded:
            fh.write(json.dumps({
                "strategy_id": SID, "data_date": d,
                "signal": 0 if d in w["flips"] else 1, "spec_hash": "h",
                "verdict": "PARITY_OK", "flips": []}) + "\n")
    data_dates = []
    for k, upto in enumerate(w["cycles"]):
        r = run_parity(parity, frozen, strategy_id=SID,
                       family="buy_and_hold", instrument="X.US", params={},
                       spec_hash="h",
                       series=[(d, 100.0 + i) for i, d in
                               enumerate(w["days"][:upto])],
                       lessons_path=lessons,
                       run_on=(dt.date(2026, 10, 1) +
                               dt.timedelta(days=k)).isoformat())
        data_dates.append(r["data_date"])
    return data_dates


def check(rng, w):
    bad = []
    with tempfile.TemporaryDirectory() as root:
        data_dates = run(root, w)
        les = [r for r in _rows(os.path.join(root, LESSONS))
               if r.get("cause") == "data_revision"]

        # which flips were actually INSIDE the window on some cycle
        seen_flips = {r.get("flipped_on") for r in les if r.get("flipped_on")}
        ids = {r["lesson_id"] for r in les}

        # ---- I5: a clean run files nothing --------------------------
        if not w["flips"] and les:
            bad.append(f"I5 {len(les)} lessons filed with no flip")

        # ---- I1: one id per flipped date, not per cycle --------------
        if len(ids) != len(seen_flips):
            bad.append(f"I1 {len(ids)} ids for {len(seen_flips)} flipped "
                       f"dates over {len(w['cycles'])} cycles")
        if len(ids) > len(w["flips"]):
            bad.append(f"I1 {len(ids)} ids exceed the {len(w['flips'])} "
                       f"flipped dates in the world")

        # ---- I2: one REAL per id, the rest SEEN ----------------------
        for lid in ids:
            g = [r for r in les if r["lesson_id"] == lid]
            n_real = sum(1 for r in g if r["kind"] == LF.REAL)
            if n_real != 1:
                bad.append(f"I2 {lid} has {n_real} REAL rows")
            if any(r["kind"] not in (LF.REAL, LF.SEEN) for r in g):
                bad.append(f"I2 {lid} carries a row that is neither "
                           "REAL nor SEEN")

        # ---- I3: the id names its flip and no run day ----------------
        for r in les:
            if r["kind"] != LF.REAL:
                continue
            if not r["lesson_id"].endswith(str(r.get("flipped_on"))):
                bad.append(f"I3 {r['lesson_id']} does not end in its flip "
                           f"{r.get('flipped_on')}")
            for d in data_dates:
                if d != r.get("flipped_on") and r["lesson_id"].endswith(d):
                    bad.append(f"I3 {r['lesson_id']} ends in a run day {d}")

        # ---- I4: not resolved while the flip persists ----------------
        if les:
            LR.append_resolutions(root, "2026-11-01")
            resolved = {x["lesson_id"] for x in
                        _rows(os.path.join(root, LR.RESOLUTIONS))}
            still_bad = resolved & ids
            if still_bad:
                # only a defect if the flip is genuinely still there, which
                # it is: no re-base is written in any world
                bad.append(f"I4 {sorted(still_bad)[:2]} resolved while the "
                           "flip persists (stale PARITY_OK evidence)")
    return bad


def _plant(a):
    _orig = LF.file_lesson
    if a.plant_rundate_key:
        def shipped(path, row, *, on):
            # the pre-F32b id: keyed on the detection date
            row = dict(row)
            row["lesson_id"] = f"T0-PARITY-{row.get('strategy_id')}-" \
                               f"{row.get('date')}"
            return _orig(path, row, on=on)
        LF.file_lesson = shipped
    if a.plant_flipdate_lesson_date:
        def flipdated(path, row, *, on):
            row = dict(row)
            if row.get("flipped_on"):
                row["date"] = row["flipped_on"]
            return _orig(path, row, on=on)
        LF.file_lesson = flipdated


PLANTS = ("rundate_key", "flipdate_lesson_date")


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20261001)
    for f in PLANTS:
        ap.add_argument(f"--plant-{f.replace('_', '-')}", action="store_true")
    a = ap.parse_args()
    planted = [f for f in PLANTS if getattr(a, f"plant_{f}")]
    _plant(a)
    rng = random.Random(a.seed)
    red, first, invs = 0, None, {}
    for i in range(a.worlds):
        w = world(rng)
        try:
            bad = check(rng, w)
        except Exception as exc:
            bad = [f"raised {type(exc).__name__}: {exc}"]
        if bad:
            red += 1
            for b in bad:
                invs[b.split()[0]] = invs.get(b.split()[0], 0) + 1
            if first is None:
                first = (i, bad[:2])
    tag = "PLANTED " if planted else ""
    if red:
        print(f"MC {tag}RED — {red} of {a.worlds} worlds broke an "
              f"invariant {sorted(invs.items())}; first: {first}")
        return 1
    print(f"MC {tag}GREEN — seed {a.seed}, {a.worlds} worlds: I1 one id per "
          f"flipped date not per cycle, I2 one REAL then SEEN, I3 the id "
          f"names its flip and no run day, I4 unresolved while the flip "
          f"persists despite stale PARITY_OK rows, I5 a clean run files "
          f"nothing")
    return 0


if __name__ == "__main__":
    sys.exit(main())
