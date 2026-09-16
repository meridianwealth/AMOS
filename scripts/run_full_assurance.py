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
_QUARTER_DAYS = 90     # MX-08: "quarterly" — a priori, the clause's own word


def _maybe_quarterly_kill_drill(run_on: str) -> None:
    import datetime as dt
    import json as _json
    store = os.path.join(_ROOT, "data", "health", "adversarial_runs.jsonl")
    last = None
    try:
        with open(store, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    row = _json.loads(line)
                    if row.get("clazz") == "kill_drill":
                        last = row.get("run_on")
    except OSError:
        pass
    if last is not None:
        try:
            age = (dt.date.fromisoformat(run_on)
                   - dt.date.fromisoformat(last)).days
            if age < _QUARTER_DAYS:
                return
        except ValueError:
            pass                       # unparseable date -> drill anyway
    from run_kill_drill import run_drill
    row = run_drill(_ROOT, run_on=run_on, live=False)
    print(f"quarterly kill drill: {row['outcome']} ({row['rcp']})")


def _run_drift_survey(run_on: str) -> None:
    from run_drift_survey import run_survey
    row = run_survey(_ROOT, run_on=run_on)
    print(f"drift survey: {row['aligned']}/{row['chains']} chains aligned")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", default=None)
    ap.add_argument("--acceptance", action="store_true",
                    help="also execute the twenty planted acceptance cases")
    args = ap.parse_args()

    now = time.time()                      # the one clock read
    run_on = args.run_on or _dt.date.fromtimestamp(now).isoformat()

    # G-05 (2026-09-16): MX-08's quarterly kill drill rides the nightly —
    # a shadow drill fires when the newest drill row is older than 90
    # days (or none exists). Guarded: a drill problem is ITS OWN finding
    # in the adversarial store, never a reason the assurance run dies.
    try:
        _maybe_quarterly_kill_drill(run_on)
    except Exception as exc:
        print(f"kill drill hook error (assurance continues): {exc}")

    # G-18 (2026-09-16): the drift survey becomes RECURRING — one real
    # walk per nightly, appended to its own ledger; drift.surveyed reads
    # the last walk, so the graph's own staleness clock is honest.
    try:
        _run_drift_survey(run_on)
    except Exception as exc:
        print(f"drift survey hook error (assurance continues): {exc}")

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
