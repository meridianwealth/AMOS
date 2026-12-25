"""The phase ledger's nightly job (F08 / CL-77, R-CL77-2 W1b, PROVISIONAL).

    py -3.14 scripts/run_phase_ledger.py --on 2027-01-02
    py -3.14 scripts/run_phase_ledger.py --on 2027-01-02 --budget-draws 20000000
    py -3.14 scripts/run_phase_ledger.py --run-on 2027-01-02 --continuous --interval-seconds 86400

Closes every ended phase still open (BHY over all its looks, capped looks topped
up to `draws_needed(m)`, written to `data/loop_state/phase_end_control.jsonl`),
then continues the current phase's capped snapshots toward
`look_ledger.continuation_cap`, and appends its report to
`data/loop_state/phase_continuation.jsonl`. RECORD-ONLY: no spawn and no
promotion reads either store.

`--on` is required (S8: the run date is a parameter, never the clock). The
budget is in DRAWS and is reported, not enforced, unless given (R-CL77-2's
provisional default). The CPU seconds are reported beside it and decide nothing.

F08 / CL-1555 (2026-12-23, session A9; research/R-CL1555-phase-ledger-scheduled.md):
the job is the standing loop `phase_ledger` in `scripts/daemon_manager.py` LOOPS.

* `--continuous` runs one cycle, sleeps `--interval-seconds`, then reads the
  date from the clock at the I/O boundary for the next cycle (orchestration,
  as `venue_fee_measure.py` does; `phase_ledger` itself never reads a clock).
  A missed day is closed by the next cycle (`phase_ledger.open_phases`).
* ONE JOB AT A TIME. A cycle holds an exclusive lock (`JOB_LOCK`, through
  `locked_append.pair_lock`) for its whole run, because `close_phase` checks
  for a close and then appends one, and two jobs on a boundary day would both
  pass the check. A second job is REFUSED and records a `refused` row: a
  skipped day is caught up, a double close cannot be struck from an
  append-only record (Davidovic, SRE ch. 24: "we favor skipping launches
  rather than risking double launches"). `LOCK_TIMEOUT_S` = 1.0 s is chosen a
  priori: a cycle holds the lock for minutes to hours, so waiting longer buys
  nothing, and the OS frees a killed job's lock (LockFileEx documentation).
* A cycle that raises writes an `error` row and the loop goes on: a failure
  is a record, never a silent crash-loop.
* Every row carries the release id that wrote it (`live_root.stamp_row`).
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import pathlib
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance.live_root import stamp_row  # noqa: E402
from adaptive_apex.governance.locked_append import (  # noqa: E402
    AppendLockTimeout, append_line, pair_lock)
from adaptive_apex.research import phase_ledger as PL  # noqa: E402

STATE = REPO / "data" / "loop_state"
#: the lock's anchor; `pair_lock` holds the sidecar `<this>.rwlock`
JOB_LOCK = "phase_ledger_job"
#: chosen a priori (module docstring): refuse a second job at once
LOCK_TIMEOUT_S = 1.0


def run_cycle(state, on: str, budget_draws=None, *, lock_timeout: float = LOCK_TIMEOUT_S) -> dict:
    """One cycle under the job lock. Always appends exactly one report row,
    release-stamped, and returns it: the nightly's report, a `refused` row when
    another job holds the lock, or an `error` row when the cycle raised."""
    state = pathlib.Path(state)
    t0 = time.process_time()            # reported only; decides nothing
    try:
        with pair_lock(state / JOB_LOCK, timeout=lock_timeout):
            report = PL.nightly(state, on=on, budget_draws=budget_draws)
    except AppendLockTimeout:
        report = {"on": on, "refused": "another phase-ledger job holds the lock; "
                                       "nothing continued and nothing closed"}
    except Exception as exc:            # a failed cycle is a record, the loop goes on
        report = {"on": on, "error": f"{type(exc).__name__}: {exc}"[:400]}
    report["cpu_seconds"] = round(time.process_time() - t0, 3)
    report = stamp_row(report)
    append_line(state / PL.CONTINUATION_BASENAME, json.dumps(report, sort_keys=True))
    return report


def _say(report: dict) -> None:
    if "refused" in report or "error" in report:
        print(f"phase ledger {report['on']}: "
              f"{'REFUSED ' + report['refused'] if 'refused' in report else 'ERROR ' + report['error']}",
              flush=True)
        return
    for s in report.get("closed", []):
        print(s)
    print(f"phase {report['phase']}: cap {report.get('cap')}, "
          f"{report.get('draws_spent', 0)} draws in {report['cpu_seconds']}s CPU, "
          f"{len(report.get('still_capped', []))} still capped, "
          f"{len(report.get('lost', []))} lost", flush=True)


def _today() -> str:
    return _dt.date.today().isoformat()


def main(argv=None, *, sleep=time.sleep, today=_today, cycles=None) -> int:
    """`sleep`, `today` and `cycles` are the continuous loop's edges, threaded in
    so a test runs the shipped loop without a clock (S8)."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--on", "--run-on", dest="on", required=True,
                    help="the run date, YYYY-MM-DD (the first cycle's, with --continuous)")
    ap.add_argument("--state", default=str(STATE))
    ap.add_argument("--budget-draws", type=int, default=None)
    ap.add_argument("--continuous", action="store_true")
    ap.add_argument("--interval-seconds", type=int, default=24 * 3600)
    a = ap.parse_args(argv)
    if not a.continuous:
        report = run_cycle(a.state, a.on, a.budget_draws)
        _say(report)
        return 1 if ("refused" in report or "error" in report) else 0
    on, n = a.on, 0
    while True:
        report = run_cycle(a.state, on, a.budget_draws)
        _say(report)
        n += 1
        if cycles is not None and n >= cycles:
            return 0
        sleep(a.interval_seconds)
        on = today()


if __name__ == "__main__":
    # F107 / CL-1238: one process per loop per store, held by the OS for this process's life;
    # a second process of this loop exits 75 and writes nothing (adaptive_apex/runtime/loop_lock.py)
    from adaptive_apex.runtime.loop_lock import hold_for
    hold_for("phase_ledger", __file__)
    # F20 / CL-1339: record what this process runs, for the nightly's runtime reach check. Armed
    # here and never in main(), so a test driving main() never claims this root; fail-open.
    try:
        from adaptive_apex.health.runtime_reach import arm_process
        arm_process("phase_ledger")
    except Exception:
        pass
    raise SystemExit(main())
