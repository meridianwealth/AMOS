"""LOOP — the standing fabric cycle: tick daily, screen hourly, keep the
learning inputs fresh. Operator directive 2026-09-03: "it should always
be running so that it can keep screening, learning and making buckets."

**THE GAP, NAMED BEFORE THE BUILD (R3).** The creation and tester loops
stand; the fabric tick ran by hand — left alone, the targeting table
quietly staled while both other loops kept moving.

WHAT ONE CYCLE DOES (hourly):
1. **Daily tick guard** — if today's data date has no tick recorded, run
   the FULL tick (`run_prospecting --allocate`): sentinel sweep, screen-
   on-touch, index, shadow challenge, stamps, table, P-R36 pre-screener.
   Ticks are once per data day (their ledger entry ids are daily by
   design); extra cycles within the day do step 2 only.
2. **Presence refresh** — re-derive the presence records from the
   daemon's grown cell ledger (the pre-registered recut: zero new
   trials, a derived store) so the coverage matrix and bucket ODDS keep
   learning between boundaries.
3. A progress row to data/prospecting/loop_progress.jsonl.

WHAT IT DELIBERATELY DOES NOT DO: re-cut buckets. P-R33's own clause —
"membership recomputed at batch/phase boundaries (research lane)" — a
daily re-cut would be the churn the anti-chasing cadence exists to stop.
The loop keeps the cut's INPUTS current; the cut itself is a boundary
act.

Scheduling clock lives here, runner-side only (the standing pattern).

Usage: python scripts/loop_fabric.py --run-on 2026-09-03 [--continuous]
                                     [--interval-seconds 3600]
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import pathlib
import subprocess
import sys
import time
from typing import Optional

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

PROGRESS = REPO / "data" / "prospecting" / "loop_progress.jsonl"
#: F14: the LO crew's day series counts THIS store, so the sub-day stamp
#: must cover it and not the cycle ledger.
FABRIC = REPO / "data" / "prospecting" / "fabric_ledger.jsonl"


def _ticked(on: str) -> bool:
    """A day is ticked if this loop ran it OR the fabric ledger already
    carries the day's sentinel rows (a hand-run tick counts — the ledger
    is the truth, this loop's progress file is only its own diary)."""
    from adaptive_apex.governance import jsonl_rows as _jr  # CL-544: a crash's NUL tail is not a row
    for row in _jr.rows(PROGRESS):
        if row.get("cycle_on") == on and row.get("full_tick"):
            return True
    ledger = REPO / "data" / "prospecting" / "fabric_ledger.jsonl"
    if ledger.exists():
        needle = f'"{on}-sentinel'
        for line in ledger.read_text(encoding="utf-8").splitlines():
            if needle in line:
                return True
    return False


def _fabric_lines() -> int:
    """How many rows the fabric ledger holds right now — the mark the delta is
    taken from. Counting lines rather than parsing them: 49,589 rows twice a
    cycle is a cost the stamp does not need to pay."""
    if not FABRIC.exists():
        return 0
    n = 0
    with FABRIC.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.strip():
                n += 1
    return n


def _stamp_fabric_delta(before: int, recorded_at: str) -> Optional[str]:
    """F14: stamp WHEN each fabric act this cycle produced was written.

    **CORRECTED 2026-10-01, the same day it was first wired.** The first
    version stamped one row per loop CYCLE against
    ``loop_progress.jsonl`` — but the crew page's LO day series counts FABRIC
    LEDGER rows (`crew_activity.activity(fabric, "recorded_on", FABRIC)`):
    1,510 of them that day against 6 cycles, so coverage read **0.2% and could
    never have reached the threshold however long it ran**. A wired crew that
    can never draw is worse than an unwired one, because it looks like
    progress. The stamp must cover the SAME population the day series counts.

    Resolution is the RUN, not the individual act: every row a cycle appended
    is stamped with that cycle's single clock read. At hour buckets that is
    exact unless a cycle straddles an hour boundary, which is stated rather
    than hidden — the loop's cadence is five minutes.

    The join is the fabric row's own ``entry_id``, so nothing is duplicated
    here. ``recorded_on`` is NOT read from the row and ``occurred_at`` is never
    touched: it is a declared decoy, the date of the act's SUBJECT (2,810 rows
    carry one before their own recorded_on, one by fourteen months).

    Returns an error string rather than raising: this file's own convention for
    a non-essential write is *"loud, never fatal"*, and the cycle's work must
    not be lost to a stamp. The error lands ON the progress row.
    """
    try:
        from adaptive_apex.health.activity_stamps import stamp_act
        if not FABRIC.exists():
            return None
        new_keys = []
        with FABRIC.open(encoding="utf-8", errors="replace") as fh:
            # CL-672: `before` counts RAW lines (`_fabric_lines`), so the skip
            # is taken on raw lines and only the rest is split on a NUL run
            import itertools
            from adaptive_apex.governance import jsonl_rows as _jsonl_rows
            for line in _jsonl_rows.lines(itertools.islice(fh, before, None)):
                line = line.strip()
                if not line:
                    continue
                try:
                    eid = json.loads(line).get("entry_id")
                except ValueError:
                    continue
                if eid:
                    new_keys.append(str(eid))
        for eid in new_keys:
            stamp_act(str(REPO), crew="LO",
                      store="data/prospecting/fabric_ledger.jsonl",
                      row_key=eid, recorded_at=recorded_at)
        return None
    except Exception as exc:
        return f"{type(exc).__name__}: {exc}"[:200]


def one_cycle(on: str, recorded_at: Optional[str] = None) -> dict:
    """The cycle's independent tasks run in PARALLEL (operator directive
    2026-09-04): the daily tick (its own subprocess, its own files) and
    the presence refresh (reads the daemon's ledger, writes its own
    store) share nothing, so they run simultaneously; each still commits
    to its own file deterministically."""
    from concurrent.futures import ThreadPoolExecutor
    from adaptive_apex.governance.live_root import release_id_here
    row = {"cycle_on": on, "full_tick": False, "release": release_id_here()}  # CL-244, addendum 717 ruling 1: every record row carries the release id
    # F14: the mark the fabric delta is measured from, taken BEFORE any work.
    fabric_before = _fabric_lines() if recorded_at else 0

    def _tick():
        if _ticked(on):
            return None
        return subprocess.run(
            [sys.executable, str(REPO / "scripts" / "run_prospecting.py"),
             "--as-of", on, "--allocate"],
            capture_output=True, text=True, cwd=str(REPO))

    def _presence():
        from adaptive_apex.prospecting.presence import save_records
        from adaptive_apex.prospecting.presence_seeding import (
            documented_from_inventory, recut_from_bg_progress)
        # F333 / CL-1414: the KC4 pool names the screen trial of an attempt
        # whose row does not (`presence_seeding.join_screen_trial`).
        recut = recut_from_bg_progress(
            REPO / "data" / "loop_state" / "bg_progress.jsonl", recut_on=on,
            pool_path=REPO / "data" / "trials" / "kc4_pool.jsonl")
        doc = documented_from_inventory(recorded_on=on)
        return save_records(list(recut) + list(doc),
                            REPO / "data" / "prospecting" /
                            "presence_records.json")

    with ThreadPoolExecutor(max_workers=2) as pool:
        tick_f = pool.submit(_tick)
        presence_f = pool.submit(_presence)
        proc = tick_f.result()
        if proc is not None:
            row["full_tick"] = proc.returncode == 0
            row["tick_rc"] = proc.returncode
            row["tick_tail"] = (proc.stdout or proc.stderr)[-300:]
        try:
            row["presence_records"] = presence_f.result()
        except Exception as exc:  # refresh failure is loud, never fatal
            row["presence_refresh_error"] = \
                f"{type(exc).__name__}: {exc}"[:200]
    # F14: stamp BEFORE the row is written, so a stamp failure can be carried
    # ON the row rather than discovered nowhere. Unstamped when the caller
    # supplies no time — this file reads the clock in main() and nowhere else.
    if recorded_at:
        err = _stamp_fabric_delta(fabric_before, recorded_at)
        if err:
            row["stamp_error"] = err
    PROGRESS.parent.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.governance.locked_append import open_append
    with open_append(PROGRESS, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def main(reach_root: Optional[str] = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--continuous", action="store_true")
    ap.add_argument("--interval-seconds", type=int, default=3600)
    args = ap.parse_args()
    on = args.run_on
    # RUNTIME REACH (R-9, overturned 2026-10-06): what this standing entry
    # point actually EXECUTES, per cycle. -1.4% measured, FAIL-OPEN — a
    # watcher fault cannot stop this loop. NOTE this loop dispatches its real
    # work to `scripts/run_prospecting.py` in a SUBPROCESS, so what is
    # recorded here is the loop's own closure; the child's reach is the
    # child's to record. That asymmetry is why `loop_fabric` once read as
    # having no freeze gate when the gate was in the child all along.
    # RUNTIME REACH is OPT-IN BY THE CALLER, and that is a regression fix.
    # The watcher was armed unconditionally inside main(), and
    # tests/test_activity_stamps.py calls main() directly - so the flush
    # tried to write the LIVE health store from a test and the I02 boundary
    # guard recorded it at teardown. `cycle_done` swallows the refusal, which
    # is exactly the shape tests/test_health_write_boundary.py warns about:
    # *"Much of the estate guards its writes with a bare except. The refusal
    # must not vanish with the exception."* So the root is passed by the
    # entry point instead of sniffed for pytest: None means record nothing.
    _reach = bool(reach_root)
    if _reach:
        from adaptive_apex.health.runtime_reach import arm, cycle_done
        arm("prospecting", f"prospecting-{int(time.time())}")
    while True:
        # ONE clock read per cycle, here and nowhere else, threaded into the
        # cycle (F14). `one_cycle` and every module it calls stay clock-free,
        # which is why the stamp has to be supplied rather than filled.
        recorded_at = _dt.datetime.now().replace(microsecond=0).isoformat(
            timespec="seconds")
        row = one_cycle(on, recorded_at=recorded_at)
        if _reach:
            cycle_done(on, reach_root)
        print(json.dumps({k: row[k] for k in row if k != "tick_tail"},
                         ensure_ascii=False))
        if not args.continuous:
            return 0
        time.sleep(args.interval_seconds)
        on = _dt.date.today().isoformat()


from adaptive_apex.health import HEALTH_DATA_DIR

if __name__ == "__main__":
    # F107 / CL-1238: one process per loop per store, held by the OS for this process's life;
    # a second process of this loop exits 75 and writes nothing (adaptive_apex/runtime/loop_lock.py)
    from adaptive_apex.runtime.loop_lock import hold_for
    hold_for("fabric", __file__)
    raise SystemExit(main(reach_root=HEALTH_DATA_DIR))
