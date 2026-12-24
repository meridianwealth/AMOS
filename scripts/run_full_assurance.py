"""RUN FULL ASSURANCE — the one-touch command (H44, build step 22).

Usage:
    python scripts/run_full_assurance.py [--run-on YYYY-MM-DD] [--acceptance]

Reads the wall clock ONCE, here at the edge (or takes --run-on), and
threads the value down — the determinism rule, same as the nightly runner.
Writes only under data/health/. --acceptance also executes the twenty
planted acceptance cases (each a real pytest node; slower).

The report: per-checker words on top, per-domain percentages beneath as
reporting only, NO overall number (ruled 2026-09-08; H19 upheld), honest
limitation lines where a capability could not run (degraded mode).
"""

from __future__ import annotations

import argparse
import datetime as _dt
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health.full_assurance import (
    REPORT_BASENAME, REPORT_PAGE_BASENAME, run_full_assurance)
from adaptive_apex.health import HEALTH_DATA_DIR

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# F268 / CL-1301 (2026-12-23): the drill's due rule (MX-08 "quarterly", 90
# days, a priori) and both hooks moved to adaptive_apex.health.scheduled_drills,
# which the nightly now calls too; one copy, so the two callers cannot drift.


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", default=None)
    ap.add_argument("--acceptance", action="store_true",
                    help="also execute the twenty planted acceptance cases")
    args = ap.parse_args()

    now = time.time()                      # the one clock read
    run_on = args.run_on or _dt.date.fromtimestamp(now).isoformat()

    # G-05 / G-18 (2026-09-16): the quarterly kill drill (SHADOW, when due) and
    # the recurring drift survey, through the same hooks the nightly calls
    # (F268 / CL-1301); guarded inside, never a reason the assurance run dies.
    from adaptive_apex.health.scheduled_drills import run_nightly_hooks
    for line in run_nightly_hooks(run_on, _ROOT):
        print(line)

    report = run_full_assurance(run_on, with_acceptance=args.acceptance)
    page = os.path.join(HEALTH_DATA_DIR, REPORT_PAGE_BASENAME)
    with open(page, encoding="utf-8") as fh:
        print(fh.read())
    if args.acceptance:
        acc = report.get("acceptance_matrix", {})
        fails = [k for k, v in acc.items() if v["result"] == "FAIL"]
        print(f"acceptance: {sum(1 for v in acc.values() if v['result'] == 'PASS')}"
              f"/{len(acc)} pass; fails={fails or 'none'}")
        return 1 if fails else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
