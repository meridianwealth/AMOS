"""Remove what is not an observation of the estate from the liveness baselines.

    py -3.14 scripts/purge_baseline_nonobservations.py            # say what would go
    py -3.14 scripts/purge_baseline_nonobservations.py --apply    # do it, on the record

Register `I04 HC-BASELINE-PURGE`. The rules are not here: they are
`adaptive_apex/health/baseline_integrity.py`, which the nightly also asks
every night. This script is the one-time ACT, and it is recorded:

* the baselines file and its last-recorded-day file are copied, byte for
  byte, into the output folder BEFORE anything is written;
* a purge record beside them names every stage touched, how many samples
  went, the rule that removed them, and each stage's deadline before and
  after;
* the new file is written whole and swapped in, never edited in place.

Run with nothing to remove it changes nothing and says so. The wall clock is
read once, here, for the default run day.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import shutil
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health import HEALTH_DATA_DIR                    # noqa: E402
from adaptive_apex.health import baseline_integrity as bi          # noqa: E402
from adaptive_apex.health.checkers.alive import (                  # noqa: E402
    BASELINE_BASENAME, PROVISIONAL_FLOOR, XMR_CONSTANT)

LAST_ON_BASENAME = "alive_last_on.json"


def deadline(xs) -> object:
    """The same limit `AliveBaselines.deadline` computes, for the record."""
    if len(xs) < PROVISIONAL_FLOOR:
        return None
    mrs = [abs(b - a) for a, b in zip(xs, xs[1:])]
    mr_bar = statistics.fmean(mrs) if mrs else 0.0
    if mr_bar == 0:
        return None
    return round(statistics.fmean(xs) + XMR_CONSTANT * mr_bar, 4)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--run-on", default=None)
    ap.add_argument("--out", default=None,
                    help="where the originals and the record are kept")
    args = ap.parse_args()
    run_on = args.run_on or _dt.date.fromtimestamp(time.time()).isoformat()
    out = args.out or os.path.join("artifacts",
                                   f"health_baseline_purge_{run_on}")

    path = os.path.join(HEALTH_DATA_DIR, BASELINE_BASENAME)
    last_path = os.path.join(HEALTH_DATA_DIR, LAST_ON_BASENAME)
    with open(path, encoding="utf-8") as fh:
        samples = json.load(fh)
    last_on = {}
    if os.path.exists(last_path):
        with open(last_path, encoding="utf-8") as fh:
            last_on = json.load(fh)

    problems = bi.audit(samples, run_on, bi.wiring_store_of("."))
    if not problems:
        print(f"{len(samples)} stages, {sum(map(len, samples.values()))} "
              "samples: nothing to remove")
        return 0
    after = bi.purged(samples, problems)
    record = {"run_on": run_on, "rules": "adaptive_apex/health/baseline_integrity.py",
              "samples_before": sum(map(len, samples.values())),
              "samples_after": sum(map(len, after.values())), "stages": []}
    new_last = dict(last_on)
    for p in problems:
        stage = p["stage"]
        gone = [samples[stage][i] for i in p["indexes"]]
        last_was_removed = (len(samples[stage]) - 1) in p["indexes"]
        if stage not in after or last_was_removed:
            # the day on file was the non-observation's own; the next
            # nightly records afresh
            new_last.pop(stage, None)
        record["stages"].append({
            "stage": stage, "kind": p["kind"], "why": p["why"],
            "removed": len(gone), "kept": len(after.get(stage, [])),
            "removed_min": min(gone), "removed_max": max(gone),
            "deadline_before": deadline(samples[stage]),
            "deadline_after": deadline(after.get(stage, [])),
            "last_on_before": last_on.get(stage),
            "last_on_after": new_last.get(stage)})
        print(f"{stage}: {len(gone)} removed ({p['kind']}), "
              f"{len(after.get(stage, []))} kept; deadline "
              f"{deadline(samples[stage])} -> {deadline(after.get(stage, []))}")
    print(f"samples {record['samples_before']} -> {record['samples_after']}")
    if not args.apply:
        print("dry run: nothing written (pass --apply)")
        return 0

    os.makedirs(out, exist_ok=True)
    for src, name in ((path, "alive_baselines.before.json"),
                      (last_path, "alive_last_on.before.json")):
        dst = os.path.join(out, name)
        if os.path.exists(dst):
            print(f"refusing to overwrite the kept original {dst}")
            return 2
        if os.path.exists(src):
            shutil.copyfile(src, dst)
    with open(os.path.join(out, "purge_record.json"), "w",
              encoding="utf-8") as fh:
        json.dump(record, fh, indent=1, sort_keys=True)
    for target, obj in ((path, after), (last_path, new_last)):
        tmp = target + ".purge_tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, sort_keys=True)
        os.replace(tmp, target)
    print(f"applied; originals and the record are in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
