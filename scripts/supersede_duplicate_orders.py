"""Supersede work orders that are the same condition filed again under a dated id.

    py -3.14 scripts/supersede_duplicate_orders.py            # say what would change
    py -3.14 scripts/supersede_duplicate_orders.py --apply    # do it, on the record

Register `I25 HC-DUPLICATE-ORDERS`. Until HC-39a (2026-09-25) a finding's id
carried the run day, so the same condition was a new finding every night and
a new work order every night: measured 2026-10-03, **704 open orders, 108
distinct conditions**, one condition filed 121 times. The ids are stable
now and nothing new is duplicated; the pile stands.

WHAT THIS DOES. Two orders are the same CONDITION when their finding ids
match once the old run-day prefix (`F-YYYY-MM-DD-`) is removed, and their
lenses match. For each condition with more than one OPEN order (the store's
last row per order id is its state), the NEWEST order is kept and each
other is SUPERSEDED: a new row is appended naming the kept order. Nothing is
deleted; the store is append-only and every reader takes the last row.

The originals are not copied — nothing is overwritten — and the record of
what was superseded by what is written to the output folder. Idempotent: a
second run finds nothing to do. The wall clock is read once, for the default
run day.

F55 / CL-158 (2026-10-08): the rule is now `work_orders.admit_one_per_condition`,
applied by the nightly queue at every admission; this script is the same rule
run on demand. It read OPEN only, so the 90 BLOCKED orders of 2026-10-03 stood
outside it and came back as 80 duplicates when I24 re-opened them.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
import time
from typing import Dict, List, Tuple  # noqa: F401

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.health import HEALTH_DATA_DIR                    # noqa: E402
from adaptive_apex.health.work_orders import (WORK_ORDERS_BASENAME,  # noqa: E402
                                              admit_one_per_condition,
                                              order_condition)


def condition_of(order: dict) -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    """F55 / CL-158: the ONE definition, `work_orders.order_condition`."""
    return order_condition(order)


def latest_orders(path: str) -> Dict[str, dict]:
    out: Dict[str, dict] = {}
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                out[str(r.get("order_id"))] = r
    return out


def plan(path: str) -> List[Tuple[dict, str]]:
    """[(order to supersede, order id that stands for the condition)].

    F55 / CL-158: the queue's own admission rule over the LIVE set (OPEN and
    BLOCKED_STALE_LOCATOR). The first form read OPEN only and skipped the 90
    blocked orders that I24's freshness rule later re-opened as 80
    duplicates. All standing, so the newest stands, as before."""
    return sorted(admit_one_per_condition(latest_orders(path).values()),
                  key=lambda t: str(t[0].get("order_id")))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--run-on", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    run_on = args.run_on or _dt.date.fromtimestamp(time.time()).isoformat()
    out = args.out or os.path.join("artifacts", f"health_order_supersession_{run_on}")
    path = os.path.join(HEALTH_DATA_DIR, WORK_ORDERS_BASENAME)
    latest = latest_orders(path)
    open_before = sum(1 for r in latest.values() if r.get("status") == "OPEN")
    todo = plan(path)
    conditions = len({condition_of(r) for r in latest.values()
                      if r.get("status") in ("OPEN", "BLOCKED_STALE_LOCATOR")})
    print(f"open orders {open_before}, distinct conditions {conditions}, "
          f"to supersede {len(todo)}")
    if not todo:
        print("nothing to do")
        return 0
    if not args.apply:
        print("dry run: nothing written (pass --apply)")
        return 0
    os.makedirs(out, exist_ok=True)
    record = [{"superseded": r["order_id"], "by": keep,
               "condition": list(condition_of(r)[0])} for r, keep in todo]
    with open(os.path.join(out, "supersession_record.json"), "w",
              encoding="utf-8") as fh:
        json.dump({"run_on": run_on, "open_before": open_before,
                   "open_after": open_before - len(todo),
                   "conditions": conditions, "rows": record}, fh, indent=1)
    # F55 / CL-158: one locked row per append (I53, CL-100) — the nightly
    # filer writes this store too.
    from adaptive_apex.governance.locked_append import append_line
    for r, keep in todo:
        append_line(path, json.dumps({**r, "status": "SUPERSEDED",
                                      "closed_by": f"superseded by {keep} — the same "
                                                   f"condition under a dated id (I25 act "
                                                   f"{run_on})"}, sort_keys=True))
    print(f"applied: {len(todo)} superseded; open {open_before} -> "
          f"{open_before - len(todo)}; record in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
