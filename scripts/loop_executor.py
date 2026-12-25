"""The executor loop — MX-04's standing runner (charter build order C1).

    python scripts/loop_executor.py --once
    python scripts/loop_executor.py --continuous [--interval-seconds 5]

Polls the charter's append-only inputs ledger for signed `command`
envelopes and walks each through the design's lifecycle (queued ->
executing -> executed -> verified | failed | expired), writing one event
row per state to data/runs/runs.jsonl and emitting L after every state
change so the page sees it within its own poll. Managed by
scripts/daemon_manager.py under the name `executor` — the ONE lifecycle
for standing loops (R-DAEMON); never started by hand beside it.

The wall clock is read ONCE per poll, here at the edge, and threaded down
(the determinism rule). On start, runs left EXECUTING by a previous pid
are closed FAILED with "outcome unknown" — never left looking alive.
"""

from __future__ import annotations

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.runtime import command_executor as cx   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _emit():
    """Guarded: reporting never breaks the loop (the tester's own pattern)."""
    try:
        from adaptive_apex.reporting.l_emitter import render_l
        render_l()
    except Exception:
        pass


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--continuous", action="store_true")
    ap.add_argument("--interval-seconds", type=int,
                    default=cx.POLL_INTERVAL_S)
    ap.add_argument("--charter-root", default=None,
                    help="override APEX_CHARTER_ROOT (tests)")
    args = ap.parse_args()
    charter = args.charter_root or os.environ.get("APEX_CHARTER_ROOT")
    if charter is None:
        from adaptive_apex.reporting.l_emitter import CHARTER_ROOT
        charter = CHARTER_ROOT
    pid = os.getpid()
    now = time.time()
    closed = cx.reconcile_after_restart(ROOT, pid=pid, now=now,
                                        clock=time.time,
                                        charter_root=charter, emit=_emit)
    if closed:
        print(f"closed {len(closed)} run(s) left executing by a previous "
              f"executor", flush=True)
    seen = cx.ledger_signature(charter)
    while True:
        now = time.time()                      # the one edge read per poll
        s = cx.poll_once(ROOT, charter, now=now, clock=time.time, pid=pid,
                         emit=_emit, interval_s=args.interval_seconds)
        # B-036: any change to the inputs ledger (a plan, a ruling, a
        # preference) is emitted at once — the executor is the ledger's
        # watcher; commands were already emitted per state above.
        sig = cx.ledger_signature(charter)
        if sig != seen and not s["executed"]:
            _emit()
        seen = sig
        if s["executed"] or s["error"] or s["torn_ledger"]:
            print(cx._iso(now), {k: (v if k != "executed" else
                                     [(r["id"], r["state"]) for r in v])
                                 for k, v in s.items()}, flush=True)
        if not args.continuous:
            return 0 if not s["error"] else 1
        time.sleep(max(1, args.interval_seconds))


if __name__ == "__main__":
    # F107 / CL-1238: one process per loop per store, held by the OS for this process's life;
    # a second process of this loop exits 75 and writes nothing (adaptive_apex/runtime/loop_lock.py)
    from adaptive_apex.runtime.loop_lock import hold_for
    hold_for("executor", __file__)
    sys.exit(main())
