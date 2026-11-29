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
    HEARTBEAT_BASENAME, backfill_funnel_history, run_cycle)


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

    os.makedirs("data/health", exist_ok=True)
    with open(os.path.join("data/health", HEARTBEAT_BASENAME), "w",
              encoding="utf-8") as fh:
        json.dump(heartbeat, fh)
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
    sys.exit(main())
