"""Rebuild the liveness baselines as SPACING BETWEEN WRITES, from the record.

    py -3.14 scripts/rebase_alive_baselines_to_spacing.py            # say what would change
    py -3.14 scripts/rebase_alive_baselines_to_spacing.py --apply    # do it, on the record

Register `I08 HC-ALIVE-ORDER`. Until 2026-10-02 the nightly appended each
store's AGE at the moment of the run into the baseline. The baseline now
holds the spacing between writes (`AliveBaselines.observe`), and a list of
ages is the wrong quantity to carry forward: on a store written every day it
gives a deadline of about an hour.

The history is not lost, because the nightly ATTESTED every age it saw: each
night's liveness receipt carries the run day and the age. For two looks on
days d1 and d2 with ages a1 and a2, the store was last written at d1 - a1 and
d2 - a2; where the second is later a write happened between the looks, and
the difference is the spacing between the two writes. That is what this
script computes, per stage, from `data/health/harness_ledger.jsonl`.

What it assumes, stated: every nightly looked at the same time of day (the
scheduled task; a receipt carries a day, not a time), and ages are read at
the two decimals the receipts print — so a spacing is good to about 0.01 day
plus whatever the run's start drifted by. A move of the last-write smaller
than twice the printed precision is not counted as a write (0.02 day at two
decimals; 0.2 day for a snapshot store, whose receipts print one). The first
receipt of a day is used; a later same-day run is ignored, as the live
recorder ignored it. The looks since the last seen write are carried over
too, so a store never seen written keeps saying so.

One correction the first application needed (2026-10-02, same day). A
last-write rebuilt from a rounded age is off by up to the rounding, and the
next live look reads the file's exact time — so a store that had NOT been
written since looked written, by seconds, and its quiet count reset. Where
the file's own time agrees with the rebuilt one to within the print's
precision, the file's own time is what is kept.

The originals are copied byte for byte into the output folder BEFORE anything
is written, and a record beside them gives each stage's samples and deadline
before and after. The wall clock is read once, for the default run day.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health import HEALTH_DATA_DIR                    # noqa: E402
from adaptive_apex.health.checkers.alive import (                  # noqa: E402
    BASELINE_BASENAME, LAST_WRITE_BASENAME, AliveBaselines)
from adaptive_apex.health.monitors import WIRINGS                  # noqa: E402

LAST_ON_BASENAME = "alive_last_on.json"
#: The nightly's scheduled start, local time (the Windows task).
NIGHTLY_AT = (2, 30)
#: A last-write must move by more than this, in days, to count as a write:
#: twice the printed precision of the ages in the difference.
MOVE_FLOOR_DAYS = 0.02


def _move_floor(text: str) -> float:
    decimals = len(text.split(".")[1]) if "." in text else 0
    return max(MOVE_FLOOR_DAYS, 2.0 * 10.0 ** -decimals)

_AGE_DETAIL = re.compile(r"age (\d+(?:\.\d+)?)d")
_AGE_NOTE = re.compile(r"\bage=([0-9.eE+-]+)")


def attested_ages(ledger_path: str) -> dict:
    """stage -> [(run day, age in days, move floor)], the first look of
    each day."""
    stage_of = {}
    for no, w in WIRINGS.items():
        if w.artifact:
            stage_of[f"Q{no}.A1"] = f"c{no:02d}.{os.path.basename(w.artifact)}"
    out: dict = {}
    with open(ledger_path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("checker") != "ALIVE":
                continue
            qid = str(r.get("question_id"))
            if qid in stage_of:
                stage, m = stage_of[qid], _AGE_DETAIL.search(r.get("detail") or "")
            elif qid.endswith(".loop.A1"):
                stage, m = qid[:-3], _AGE_NOTE.search(r.get("inputs_note") or "")
            else:
                continue
            if not m:
                continue
            days = out.setdefault(stage, {})
            days.setdefault(str(r.get("run_on")),
                            (float(m.group(1)), _move_floor(m.group(1))))
    return {s: [(day, age, floor) for day, (age, floor) in sorted(d.items())]
            for s, d in out.items()}


def spacings(looks) -> tuple:
    """(spacings between the last-writes seen at consecutive looks, looks
    since the last seen write)."""
    out, prev, quiet = [], None, 0
    for day, age, floor in looks:
        last_write = _dt.date.fromisoformat(day).toordinal() - age
        if prev is None:
            prev = last_write
        elif last_write > prev + floor:
            out.append(round(last_write - prev, 4))
            prev, quiet = last_write, 0
        else:
            quiet += 1
    return out, quiet


def _store_paths() -> dict:
    """stage -> the file it watches, for the exact last-write time."""
    from adaptive_apex.health.monitors import MonitorContext

    ctx = MonitorContext("1970-01-01", 0.0, read_only=True)
    out = {f"c{no:02d}.{os.path.basename(w.artifact)}": ctx.path(w.artifact)
           for no, w in WIRINGS.items() if w.artifact}
    out.update({"prospecting.loop": "data/prospecting/loop_progress.jsonl",
                "tester.loop": "data/tester/loop_progress.jsonl",
                "creation.loop": "data/loop_state/bg_progress.jsonl"})
    return out


def _deadline(xs) -> object:
    b = AliveBaselines.__new__(AliveBaselines)
    b.samples = {"s": list(xs)}
    d = AliveBaselines.deadline(b, "s")
    return None if d is None else round(d, 4)


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--run-on", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    run_on = args.run_on or _dt.date.fromtimestamp(time.time()).isoformat()
    out = args.out or os.path.join("artifacts", f"health_alive_rebase_{run_on}")

    path = os.path.join(HEALTH_DATA_DIR, BASELINE_BASENAME)
    last_on_path = os.path.join(HEALTH_DATA_DIR, LAST_ON_BASENAME)
    last_write_path = os.path.join(HEALTH_DATA_DIR, LAST_WRITE_BASENAME)
    if os.path.exists(last_write_path):
        print("the baselines already carry last-write times — they are in the "
              "new statistic; nothing to do")
        return 0
    with open(path, encoding="utf-8") as fh:
        before = json.load(fh)
    looks = attested_ages(os.path.join(HEALTH_DATA_DIR, "harness_ledger.jsonl"))

    after, last_on, last_write, record = {}, {}, {}, []
    paths = _store_paths()
    for stage in sorted(set(before) | set(looks)):
        seen = looks.get(stage, [])
        spans, quiet = spacings(seen)
        if spans:
            after[stage] = spans
        if seen:
            day, age, floor = seen[-1]
            y, m, d = map(int, day.split("-"))
            looked = _dt.datetime(y, m, d, *NIGHTLY_AT).timestamp()
            last_on[stage] = day
            t = looked - age * 86400.0
            p = paths.get(stage)
            if p and os.path.exists(p):
                exact = os.path.getmtime(p)
                if abs(exact - t) <= floor * 86400.0:
                    t = exact          # not written since: keep its own time
            last_write[stage] = {"t": t, "quiet": quiet}
        record.append({
            "stage": stage, "looks": len(seen),
            "samples_before": len(before.get(stage, [])),
            "spacings_after": len(spans),
            "deadline_before": _deadline(before.get(stage, [])),
            "deadline_after": _deadline(spans),
            "quiet_looks": quiet,
            "last_look": list(seen[-1][:2]) if seen else None})
        print(f"{stage:40s} looks {len(seen):3d}  samples "
              f"{len(before.get(stage, [])):3d} -> {len(spans):3d}  quiet "
              f"{quiet:2d}  deadline {_deadline(before.get(stage, []))} -> "
              f"{_deadline(spans)}")
    if not args.apply:
        print("dry run: nothing written (pass --apply)")
        return 0

    os.makedirs(out, exist_ok=True)
    for src, name in ((path, "alive_baselines.before.json"),
                      (last_on_path, "alive_last_on.before.json")):
        dst = os.path.join(out, name)
        if os.path.exists(dst):
            print(f"refusing to overwrite the kept original {dst}")
            return 2
        if os.path.exists(src):
            shutil.copyfile(src, dst)
    with open(os.path.join(out, "rebase_record.json"), "w",
              encoding="utf-8") as fh:
        json.dump({"run_on": run_on, "nightly_at": list(NIGHTLY_AT),
                   "move_floor_days": MOVE_FLOOR_DAYS, "stages": record},
                  fh, indent=1, sort_keys=True)
    for target, obj in ((path, after), (last_on_path, last_on),
                        (last_write_path, last_write)):
        tmp = target + ".rebase_tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, sort_keys=True)
        os.replace(tmp, target)
    print(f"applied; originals and the record are in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
