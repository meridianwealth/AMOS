"""Chain receipts for recorded events — idempotent (Builder Track G-03A).

Receipting happens at the EVENT, never at the projection: the emitter
reads the chain, it never writes it. This script is the Phase-A writer —
it walks the event stores and chains anything not yet receipted, keyed
by event identity, so re-running it appends nothing new. It is invoked
from the tester loop's cycle (and runnable by hand); a future live fills
writer receipts at write time and this backfill becomes a no-op.

What gets a receipt, and why exactly these:
  - fills (data/forward/fills_unattributed.jsonl), keyed fill_id — the
    consequence chain the design's `fills.rcp` names (CR-017).
  - lessons (data/forward/lessons.jsonl), keyed lesson_id, ONLY rows of
    kind REAL that carry a response_route — CR-007's learned law needs
    evidence + a named downstream effect; a lesson without a stated
    response has no effect to name, so it is not receipted as learning.
  - drills (data/health/adversarial_runs.jsonl), keyed run_id — G-05's
    drill files a receipt before its result counts (law: receipts
    precede consequences).

Timestamps are threaded from each event's own record — this script
never reads the wall clock (estate determinism rule).

Each event is receipted through `receipts.append_once` (F113 / CL-393,
2026-10-26): the find that decides an event is new and the append that
receipts it hold one lock, so two backfills running at once (the tester
loop and a hand run, or two releases) cannot receipt one event twice.
Before, the find and the append were two unlocked steps.
"""

from __future__ import annotations

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.reporting import receipts
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672


def _rows(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return [json.loads(l) for l in _jsonl_rows.lines(fh) if l.strip()]
    except (OSError, json.JSONDecodeError):
        return []


def _fill_day(f):
    try:
        return time.strftime("%Y-%m-%d",
                             time.localtime(float(f.get("executed_at"))))
    except (TypeError, ValueError):
        return str(f.get("captured_on", "?"))


def run(root: str) -> dict:
    """The backfill. A chain the anchor refuses (CL-404: BEHIND under the
    refuse policy, or DIVERGED) is RETURNED as a refusal with its reason —
    the tester loop swallows exceptions, so a raise would say nothing."""
    try:
        return _run(root)
    except ValueError as exc:
        return {"chained": 0, "posture": "REFUSED", "reason": str(exc)[:300]}


def _run(root: str) -> dict:
    path = receipts.chain_path(root)
    state = receipts.verify(path)
    if state["posture"] not in (receipts.EMPTY, receipts.VALID):
        return {"chained": 0, "posture": state["posture"],
                "reason": state["reason"]}

    chained = 0
    for f in _rows(os.path.join(root, "data/forward/fills_unattributed.jsonl")):
        fid = f.get("fill_id")
        if fid:
            _row, new = receipts.append_once(
                path, t=_fill_day(f), kind="fill", key="fill_id",
                event={"fill_id": fid,
                       "venue": f.get("venue"),
                       "symbol": f.get("symbol"),
                       "side": f.get("side"),
                       "quantity": str(f.get("quantity")),
                       "price": str(f.get("price")),
                       "fee": str(f.get("fee"))})
            chained += new

    for l in _rows(os.path.join(root, "data/forward/lessons.jsonl")):
        lid = l.get("lesson_id")
        if (l.get("kind") == "REAL" and lid
                and str(l.get("response_route") or "").strip()):
            _row, new = receipts.append_once(
                path, t=str(l.get("date", "?")), kind="lesson",
                key="lesson_id",
                event={"lesson_id": lid,
                       "source": l.get("source"),
                       "strategy_id": l.get("strategy_id"),
                       "cause": l.get("cause"),
                       "response_route": l.get("response_route")})
            chained += new

    for d in _rows(os.path.join(root, "data/health/adversarial_runs.jsonl")):
        rid = d.get("run_id")
        if rid:
            _row, new = receipts.append_once(
                path, t=str(d.get("run_on", "?")), kind="drill", key="run_id",
                event={"run_id": rid, "clazz": d.get("clazz"),
                       "mode": d.get("mode"),
                       "outcome": d.get("outcome")})
            chained += new

    final = receipts.verify(path)
    return {"chained": chained, "posture": final["posture"],
            "rows": final["rows"]}


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print(json.dumps(run(root)))
