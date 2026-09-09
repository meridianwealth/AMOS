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

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

PROGRESS = REPO / "data" / "prospecting" / "loop_progress.jsonl"


def _ticked(on: str) -> bool:
    """A day is ticked if this loop ran it OR the fabric ledger already
    carries the day's sentinel rows (a hand-run tick counts — the ledger
    is the truth, this loop's progress file is only its own diary)."""
    if PROGRESS.exists():
        for line in PROGRESS.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                if row.get("cycle_on") == on and row.get("full_tick"):
                    return True
    ledger = REPO / "data" / "prospecting" / "fabric_ledger.jsonl"
    if ledger.exists():
        needle = f'"{on}-sentinel'
        for line in ledger.read_text(encoding="utf-8").splitlines():
            if needle in line:
                return True
    return False


def one_cycle(on: str) -> dict:
    """The cycle's independent tasks run in PARALLEL (operator directive
    2026-09-04): the daily tick (its own subprocess, its own files) and
    the presence refresh (reads the daemon's ledger, writes its own
    store) share nothing, so they run simultaneously; each still commits
    to its own file deterministically."""
    from concurrent.futures import ThreadPoolExecutor
    row = {"cycle_on": on, "full_tick": False}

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
        recut = recut_from_bg_progress(
            REPO / "data" / "loop_state" / "bg_progress.jsonl", recut_on=on)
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
    PROGRESS.parent.mkdir(parents=True, exist_ok=True)
    with PROGRESS.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    ap.add_argument("--continuous", action="store_true")
    ap.add_argument("--interval-seconds", type=int, default=3600)
    args = ap.parse_args()
    on = args.run_on
    while True:
        row = one_cycle(on)
        print(json.dumps({k: row[k] for k in row if k != "tick_tail"},
                         ensure_ascii=False))
        if not args.continuous:
            return 0
        time.sleep(args.interval_seconds)
        on = _dt.date.today().isoformat()


if __name__ == "__main__":
    raise SystemExit(main())
