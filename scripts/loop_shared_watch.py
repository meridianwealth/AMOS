"""The SHARED-FILE WATCHER loop (F150 / CL-621).

    py -3.14 scripts/loop_shared_watch.py --once
    py -3.14 scripts/loop_shared_watch.py --continuous          # under daemon_manager

Each poll reads the clock ONCE at the edge and hands the stamp to
`adaptive_apex/governance/shared_watch.py` `Watcher.step`, which copies every
new content of the ledger and the vault registers into the live tree's
`data/governance/shared_watch/` and records a loss event when one of them
empties or loses lines. The alerts loop pages on an open event
(`adaptive_apex/alerts/rules.py` `shared_file_loss`); the daemon manager pages
P0 if this loop stops. Reads go through `durable_replace.read_shared_bytes`, so
a poll never blocks a writer's replace.
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
import time
import traceback
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.governance import live_root, shared_watch as SW  # noqa: E402
from adaptive_apex.runtime import durable_replace  # noqa: E402

#: Polls between heartbeats. Chosen a priori: thirty seconds at POLL_S = 1.
HEARTBEAT_EVERY = 30


def _stamp() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--once", action="store_true")
    g.add_argument("--continuous", action="store_true")
    ap.add_argument("--root", default=None, help="the live tree (default: the one resolver's)")
    ap.add_argument("--interval-seconds", type=float, default=SW.POLL_S)
    a = ap.parse_args(argv)
    root = a.root or str(live_root.live_root(ROOT))
    w = SW.Watcher(root, SW.watched_files(root), durable_replace.read_shared_bytes)
    polls = 0
    while True:
        stamp = _stamp()
        try:
            for e in w.step(stamp):
                print(f"{stamp} {e['kind']} {e['file']} {e['lines_before']} -> {e['lines_after']} "
                      f"lines; copy before: {e['copy_before']}", flush=True)
            if polls % HEARTBEAT_EVERY == 0:
                SW.write_heartbeat(root, stamp=stamp, files=w.files, polls=polls)
        except Exception:                        # noqa: BLE001 - one bad poll never stops the watch
            print(f"{stamp} poll failed:\n{traceback.format_exc()}", flush=True)
        polls += 1
        if a.once:
            return 0
        time.sleep(a.interval_seconds)


if __name__ == "__main__":
    # F107 / CL-1238: one process per loop per store, held by the OS for this process's life;
    # a second process of this loop exits 75 and writes nothing (adaptive_apex/runtime/loop_lock.py)
    from adaptive_apex.runtime.loop_lock import hold_for
    hold_for("shared_watch", __file__)
    # F20 / CL-1339: record what this process runs, for the nightly's runtime reach check. Armed
    # here and never in main(), so a test driving main() never claims this root; fail-open.
    try:
        from adaptive_apex.health.runtime_reach import arm_process
        arm_process("shared_watch")
    except Exception:
        pass
    sys.exit(main())
