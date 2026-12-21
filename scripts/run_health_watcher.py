"""One watcher cycle — invoked every 5 minutes by the scheduled task
"AMOS Health Watcher". Token-free: pure local Python, no LLM anywhere.

Usage: python scripts/run_health_watcher.py [--day YYYY-MM-DD]
The clock is read ONCE, here at the edge. Quiet cycles append nothing to
the ledger; the heartbeat file always updates and the nightly runner
alarms if it goes stale.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health.ledger import HarnessLedger
from adaptive_apex.health.watcher import (
    backfill_funnel_history, run_cycle, write_heartbeat)


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default=None)
    args = ap.parse_args()

    now = time.time()                       # the one clock read
    day = args.day or _dt.date.fromtimestamp(now).isoformat()

    seeded = backfill_funnel_history()      # idempotent
    receipts, heartbeat = run_cycle(day, now)

    ledger = HarnessLedger()
    for r in receipts:
        ledger.append(r)

    # F20 / CL-1378: kill-safe (temp then replace). The truncating write left an empty file
    # when the cycle was killed mid-write, and the nightly's read of it raised out of main().
    write_heartbeat("data/health", heartbeat)
    # F20 / CL-1265 (R-CL1265-1 RULED, addendum 1710): the off-machine dead-man. Pinged here, after the
    # cycle COMPLETED and its heartbeat is written, and only while the notifier is fresh; UNCONFIGURED
    # (named, nothing sent) until the receiver's URL is in .env. Never breaks the cycle; never logs the URL.
    try:
        from adaptive_apex.health.deadman import cycle as _deadman_cycle
        _deadman_cycle(".", now)
    except Exception:
        pass
    # C4 (2026-09-19): the cadence history the alive tile reads — one row
    # per cycle, append-only (the heartbeat above is overwritten).
    try:
        from adaptive_apex.health.watcher import append_cadence
        append_cadence("data/health", heartbeat)
    except Exception:            # reporting never breaks the cycle
        pass
    # F120 / CL-434 (C) (2026-10-28, addendum 954): record the health
    # nightly's last COMPLETED run and its scheduler result while the task is
    # idle — the nightly cannot read it itself, because tonight's start
    # overwrites it. Once per run; never breaks the cycle.
    try:
        from adaptive_apex.health.nightly_task import watcher_record
        watcher_record(".", _dt.datetime.fromtimestamp(now).isoformat(timespec="seconds"))
    except Exception:
        pass
    # F120 / CL-1476 (R-CL1476-1, PROVISIONAL): record the last emit's wall time (L.json's mtime minus its
    # emitted_at), once per seq, with the release the loops run. CMD-006 runs the same emit under a 120 s limit,
    # so this is the button's duration measured all day without the button. Never breaks the cycle.
    try:
        from adaptive_apex.health.command_headroom import sample_emit
        from adaptive_apex.reporting.l_emitter import CHARTER_ROOT
        sample_emit(".", CHARTER_ROOT, _dt.datetime.fromtimestamp(now).isoformat(timespec="seconds"))
    except Exception:
        pass

    # F257 / CL-946 (R-CL946-6 PROVISIONAL, section 41): launch the batched-close shadow DETACHED only in the
    # promotion's free window: no attempt running, outside the 02:30-06:00Z quiet hours, and no batch already running.
    # The batch re-checks before every probe; it closes nothing. Live tree only; never breaks the cycle.
    try:
        from adaptive_apex.governance import live_tree as _LT
        if _LT.is_live_tree("."):
            import subprocess as _sp
            from adaptive_apex.governance import batch_close as _BC
            from adaptive_apex.governance import gate_slots as _GS
            from adaptive_apex.governance import promotion as _P
            _hm = _dt.datetime.fromtimestamp(now, _dt.timezone.utc).strftime("%H:%M")
            _recs = []
            if os.path.exists("data/governance/batch_close.jsonl"):
                with open("data/governance/batch_close.jsonl", encoding="utf-8", errors="replace") as _fh:
                    for _ln in _fh:
                        try:
                            _recs.append(json.loads(_ln))
                        except ValueError:
                            pass
            if (_BC.window_stop(_hm, _P.running_attempt(".")) is None
                    and _BC.running_batch(_recs, lambda pid: _GS._pid_alive(pid)) is None):
                from adaptive_apex.health.release_promotion import _DETACHED
                _blog = os.path.join("data", "governance", "batch_close_runs", f"{day}.log")
                os.makedirs(os.path.dirname(_blog), exist_ok=True)
                _bfh = open(_blog, "a", encoding="utf-8")
                _bkw = {"cwd": ".", "stdout": _bfh, "stderr": _sp.STDOUT, "stdin": _sp.DEVNULL,
                        "env": dict(os.environ, PYTHONIOENCODING="utf-8")}
                _bargv = [sys.executable, os.path.join("tools", "batch_close.py"), "--window"]
                if os.name == "nt":
                    try:
                        _sp.Popen(_bargv, creationflags=_DETACHED, **_bkw)
                    except OSError:
                        _sp.Popen(_bargv, creationflags=_DETACHED & ~0x01000000, **_bkw)
                else:
                    _sp.Popen(_bargv, start_new_session=True, **_bkw)
    except Exception:                # the shadow never breaks the watcher's cycle
        pass

    if receipts or seeded:
        print(f"{day}: watcher cycle — {len(receipts)} alarm(s)"
              + (f", funnel history seeded {seeded} day(s)" if seeded
                 else ""))
        for r in receipts:
            print(f"  {r.outcome} {r.question_id}: {r.detail[:140]}")
    if receipts:
        # Immediate L emit on filed alarms — the estate's nearest thing to
        # the charter's receipt.filed/kill.engaged bus events (D2). Guarded;
        # the watcher's own work is already durably written above.
        try:
            from adaptive_apex.reporting.l_emitter import render_l
            render_l()
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    # F20 / CL-1339: record what this process runs, for the nightly's runtime reach check. Armed
    # here and never in main(), so a test driving main() never claims this root; fail-open.
    try:
        from adaptive_apex.health.runtime_reach import arm_process
        arm_process("watcher")
    except Exception:
        pass
    sys.exit(main())
