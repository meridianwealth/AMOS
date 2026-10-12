"""F2 / Q1 (charter build order addendum 21, 2026-09-20; B-026): what waits
on Hussain's INPUT, from the health estate's own closure chain.

The diagnosis (charter research/R-Q1-tasks.md): ``L.tasks`` was never
"always empty" - its only source was the charter's unsigned CR drafts, so it
was empty exactly when change control had nothing awaiting a signature
(2026-09-18: every CR signed two days earlier) and carries one row today
(the twelve draft CRs). What it could NOT say was that a work order whose
runbook fix class is **I - input from Hussain (envelope, pin, ruling,
sign-off)** was open on the closure chain: on 2026-09-20 one such order
(WO-2026-09-09-0003, REVIEW DEBT: 358 instruments admitted pending review)
had waited eleven days on nobody's list.

Read side only; no clock. A task is emitted for an order when:

* the closure chain's NEWEST row for that order carries ``fix_class == "I"``
  (the runbook's class; D / R are page-resolvable acts, C / G are Claude
  Code's - the v10 master's ``fix_classes``), and
* the work order is OPEN (a closed order waits on nobody).

The contract shape is the closed CR-013 triple ``{do, wy, t}``
(``additionalProperties: false``), so the record's source and ids travel in
the words; a richer shape is a CR, not this act.
"""
from __future__ import annotations

import os
from typing import Dict, List, Optional

from adaptive_apex.reporting.crew_projection import _read_rows

CLOSURE_CHAIN = "data/health/closure_chain.jsonl"
WORK_ORDERS = "data/health/work_orders.jsonl"

#: The runbook fix class that names Hussain as the actor (v10 master,
#: runbooks.fix_classes). D and R are resolvable from the page by the
#: operator; C and G go to Claude Code - none of those is HIS input.
INPUT_CLASS = "I"
#: How much of the finding's own evidence line a task carries (a priori:
#: a card line; the record is in the chain).
EVIDENCE_CHARS = 160


def newest_by_order(chain: List[dict]) -> Dict[str, dict]:
    """The newest closure-chain row per order id, in ledger order."""
    out: Dict[str, dict] = {}
    for r in chain:
        oid = r.get("order_id")
        if oid:
            out[str(oid)] = r
    return out


def input_tasks(chain: Optional[list], orders: Optional[list]) -> List[dict]:
    """Tasks for OPEN work orders whose newest closure row is fix class I.
    Either store absent -> no task (nothing is invented; the CR tasks the
    emitter composes beside these are untouched)."""
    if chain is None or orders is None:
        return []
    open_ids = {str(o.get("order_id")) for o in orders
                if str(o.get("status", "")).upper() == "OPEN"}
    out = []
    for oid, r in sorted(newest_by_order(chain).items()):
        if r.get("fix_class") != INPUT_CLASS or oid not in open_ids:
            continue
        hist = r.get("history") or []
        first = str((hist[0] if hist else {}).get("evidence") or "").strip()
        words = first.split(": ", 1)[1] if ": " in first else first
        out.append({
            "do": (f"Give your input on {oid} — {r.get('finding_id')}: "
                   f"{words[:EVIDENCE_CHARS] or 'the chain row carries no evidence line'}"),
            "wy": ("runbook fix class I — input from Hussain (envelope, pin, "
                   "ruling, sign-off); the order is OPEN and its newest closure "
                   f"row reads {r.get('state') or (hist[-1] if hist else {}).get('to', '?')}. "
                   f"Source: {CLOSURE_CHAIN} + {WORK_ORDERS}"),
            "t": "a ruling",
        })
    return out


def screening_tasks(rows: Optional[list]) -> List[dict]:
    """F03 (CL-39 sub-ruling 2, addendum 665): a creation pass on an
    unscreened instrument WAITS ON SCREENING, and its request is fix class I
    — input from Hussain. One task per instrument, read from the tester's own
    request store (`testing/forward_holds.py`); an absent store is no task."""
    out = []
    for r in rows or []:
        if r.get("fix_class") != INPUT_CLASS or not r.get("instrument"):
            continue
        out.append({
            "do": str(r.get("ask") or f"Screen {r['instrument']}")[:EVIDENCE_CHARS + 80],
            "wy": ("runbook fix class I — a screening is input from Hussain; "
                   f"requested {r.get('requested_on')}, status {r.get('status')}. "
                   "Source: data/tester/screening_requests.jsonl"),
            "t": "a screening",
        })
    return out


def project(root: str = ".") -> List[dict]:
    from adaptive_apex.testing.forward_holds import SCREENING_REQUESTS
    return (input_tasks(_read_rows(os.path.join(root, CLOSURE_CHAIN)),
                        _read_rows(os.path.join(root, WORK_ORDERS)))
            + screening_tasks(_read_rows(os.path.join(root, SCREENING_REQUESTS))))
