"""The nightly replay of judged rows (F01 / CL-1294 component 6; PROVISIONAL,
research/R-CL1294-testing-components-unreached.md s5, s10 item 2, s12).

    py -3.14 scripts/replay_nightly.py --on 2026-12-24
    py -3.14 scripts/replay_nightly.py --on 2026-12-24 --rows 1
    py -3.14 scripts/replay_nightly.py --run-on 2026-12-24 --continuous --interval-seconds 86400
    py -3.14 scripts/replay_nightly.py --reading

Each cycle replays up to `replay_record.NIGHTLY_ROWS` judged rows that carry an
inputs manifest, newest first, none already replayed against today's release,
through `scripts/replay_judged_row.replay` (its three fenced arms and its
ladder), and appends one row per replay plus one job row to
`data/loop_state/replay_nightly.jsonl` under the live root. `--reading` prints
the declared reader, `replay_record.reading`: the agreement rate per release.

RECORDED ONLY (`replay_record.GATES` is False): no door, promotion, retirement or
verdict reads the record. A replay disagreement is a finding for a person, never
a verdict reversal (the note's s5 STOP line).

The job's shape is `scripts/run_phase_ledger.py`'s (F08 / CL-1555):
* `--on` is required (S8: the date is a parameter); `--continuous` reads the
  clock only at the edge, for the next cycle's date.
* ONE JOB AT A TIME: a cycle holds `JOB_LOCK` through `locked_append.pair_lock`,
  and a second job is REFUSED and recorded (two jobs would replay the same
  rows: a waste, and a doubled row in an append-only record).
* A replay that raises is a row with its error; a cycle that raises is an
  `error` job row; the loop goes on.
* Every row carries the release id that wrote it (`live_root.stamp_row`).
* The seconds each replay took are reported and decide nothing.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import pathlib
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
for _p in (str(REPO), str(REPO / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from adaptive_apex.governance.live_root import live_root, stamp_row  # noqa: E402
from adaptive_apex.governance.locked_append import (  # noqa: E402
    AppendLockTimeout, append_line, pair_lock)
from adaptive_apex.research import replay_record as RR  # noqa: E402

#: the lock's anchor; `pair_lock` holds the sidecar `<this>.rwlock`
JOB_LOCK = "replay_nightly_job"
#: chosen a priori, as run_phase_ledger's: refuse a second job at once
LOCK_TIMEOUT_S = 1.0


def today_release(live) -> str:
    """The release id of `releases/current` beside the live root, or
    "unreleased" where none is current (the identity the night's replays are
    keyed by, so an adopt starts the walk again)."""
    p = pathlib.Path(live).parent / "releases" / "current" / "RELEASE.json"
    try:
        return json.loads(p.read_text(encoding="utf-8")).get("release_id") or "unreleased"
    except (OSError, ValueError):
        return "unreleased"


def run_cycle(live, on: str, rows: int = RR.NIGHTLY_ROWS, *, replay=None,
              release=None, lock_timeout: float = LOCK_TIMEOUT_S,
              clock=time.monotonic) -> dict:
    """One cycle under the job lock. Appends one row per replay and then one
    job row, each release-stamped, and returns the job row. `replay` is
    `replay_judged_row.replay` unless a test hands one; `release` is
    `today_release(live)` unless given."""
    live = pathlib.Path(live)
    store = live / "data" / "loop_state" / RR.BASENAME
    job = {"on": on, "job": True, "gates": RR.GATES}
    try:
        with pair_lock(live / "data" / "loop_state" / JOB_LOCK, timeout=lock_timeout):
            if replay is None:
                import replay_judged_row as RJ
                replay = RJ.replay
            rel = release or today_release(live)
            chosen = RR.select(RR.manifest_rows(live), RR.read(store), rel, rows)
            job.update({"today_release": rel, "chosen": [r["strategy_id"] for r in chosen]})
            done = []
            for r in chosen:
                t0 = clock()
                try:
                    res = replay(r["strategy_id"], live)
                    if "refused" in res:
                        res = {"strategy_id": r["strategy_id"],
                               "attribution": {"cause": "UNREPLAYABLE",
                                               "reason": res["refused"]}}
                except Exception as exc:     # one row's failure is its record
                    res = {"strategy_id": r["strategy_id"],
                           "attribution": {"cause": "UNREPLAYABLE",
                                           "reason": f"{type(exc).__name__}: {exc}"[:400]}}
                row = RR.row_for(res, on=on, today_release=rel,
                                 seconds=round(clock() - t0, 1))
                append_line(store, json.dumps(stamp_row(row), sort_keys=True, default=str))
                done.append(row)
            job["replayed"] = len(done)
            job["reading"] = RR.reading(RR.read(store))["per_release"].get(rel)
    except AppendLockTimeout:
        job["refused"] = "another replay job holds the lock; nothing replayed"
    except Exception as exc:             # a failed cycle is a record, the loop goes on
        job["error"] = f"{type(exc).__name__}: {exc}"[:400]
    job = stamp_row(job)
    append_line(store, json.dumps(job, sort_keys=True, default=str))
    return job


def _say(job: dict) -> None:
    if "refused" in job or "error" in job:
        print(f"replay nightly {job['on']}: "
              + ("REFUSED " + job["refused"] if "refused" in job else "ERROR " + job["error"]),
              flush=True)
        return
    rd = job.get("reading") or {}
    print(f"replay nightly {job['on']} on {job.get('today_release')}: "
          f"{job.get('replayed', 0)} replayed {job.get('chosen')}; on this release "
          f"{rd.get('agreed', 0)}/{rd.get('compared', 0)} agree on the verdict, "
          f"{rd.get('values_reproduced', 0)} reproduce the values, "
          f"{rd.get('unreplayable', 0)} unreplayable", flush=True)


def _today() -> str:
    return _dt.date.today().isoformat()


def main(argv=None, *, sleep=time.sleep, today=_today, cycles=None, replay=None) -> int:
    """`sleep`, `today`, `cycles` and `replay` are the loop's edges, threaded in
    so a test runs the shipped loop without a clock or a subprocess (S8)."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--on", "--run-on", dest="on")
    ap.add_argument("--live", default=None, help="the live root (default: live_root)")
    ap.add_argument("--rows", type=int, default=RR.NIGHTLY_ROWS)
    ap.add_argument("--continuous", action="store_true")
    ap.add_argument("--interval-seconds", type=int, default=24 * 3600)
    ap.add_argument("--reading", action="store_true")
    a = ap.parse_args(argv)
    live = pathlib.Path(a.live) if a.live else pathlib.Path(live_root(REPO))
    if a.reading:
        print(json.dumps(RR.reading(RR.read(live / "data" / "loop_state" / RR.BASENAME)),
                         indent=1, default=str))
        return 0
    if not a.on:
        ap.error("--on is required (S8: the run date is a parameter)")
    if not a.continuous:
        job = run_cycle(live, a.on, a.rows, replay=replay)
        _say(job)
        return 1 if ("refused" in job or "error" in job) else 0
    on, n = a.on, 0
    while True:
        _say(run_cycle(live, on, a.rows, replay=replay))
        n += 1
        if cycles is not None and n >= cycles:
            return 0
        sleep(a.interval_seconds)
        on = today()


if __name__ == "__main__":
    # F107 / CL-1238: one process per loop per store, held by the OS for this process's life;
    # a second process of this loop exits 75 and writes nothing (adaptive_apex/runtime/loop_lock.py)
    from adaptive_apex.runtime.loop_lock import hold_for
    hold_for("replay_nightly", __file__)
    # F20 / CL-1339: record what this process runs (fail-open), as run_phase_ledger does.
    try:
        from adaptive_apex.health.runtime_reach import arm_process
        arm_process("replay_nightly")
    except Exception:
        pass
    raise SystemExit(main())
