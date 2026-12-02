"""F6 (ruled by Hussain, 2026-09-22): H33 escalates by the findings' GAP
CLASS as well as by process class, and a class with no process root escalates
with root ``unmapped`` rather than not escalating at all.

WHAT WAS WRONG, measured 2026-09-22. Two things, and the second is the larger:

1. ``learning_health.PROCESS_ROOTS`` is keyed by PROCESS class
   (``stale_locator``, ``chasing_update``, ``schema_assumed_not_sampled`` …)
   while every finding the estate files is keyed by GAP class (G7 capability
   sufficiency 273, G8 capability absence 84, G5 ownership 78, G12
   meta-capability 70 …). No gap class is a process class, so no finding
   could ever reach the recurrence limit through the escalation path.
2. **``escalate_multilevel`` and ``escalation_receipts`` were called from
   nowhere.** Not from the nightly, not from the weekly heavy run, not from
   any script. The ladder H41 built - L2 process fix, L3 architectural
   review, L4 meta-capability - had never run once, which is why the harness
   ledger carries **zero** H33/H41 receipts.

THE RULING, verbatim: *"H33 escalates by the findings' gap class as well as by
process class. A gap class recurring past the limit escalates with root
'unmapped' until a process root is ruled for it; unmapped is a visible state,
never a skip. Gap class G8 maps to process root code_ahead_of_spec. No other
mapping is ruled today."*

G8 is "capability absence", and every G8 finding on the ledger reads
*implementation with no requirement ref* - which is what
``code_ahead_of_spec`` names in the roots table (*"acts not carrying spec,
tests and record together"*). No other gap class has a root in that table and
none is invented here.

The window is the estate's own: findings whose ``run_on`` falls inside
WINDOW_DAYS of the run day. No clock - the day is threaded in.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
from collections import Counter
from typing import Dict, List, Optional, Sequence, Tuple

from adaptive_apex.health.ledger import CheckReceipt
from adaptive_apex.health.learning_health import (PROCESS_ROOTS,
                                                  escalate_multilevel,
                                                  escalation_receipts)

FINDINGS = "data/health/findings.jsonl"
WORK_ORDERS = "data/health/work_orders.jsonl"

#: The window of the H33 recurrence escalation, 28 days: RATIFIED in ledger
#: addendum 257 (Hussain, "confirm", "3-in-28-day"); the H33 block states none (CL-106).
WINDOW_DAYS = 28

#: The one mapping ruled on 2026-09-22. A gap class absent from this map
#: escalates with root "unmapped" - visible, so the map grows by ruling
#: rather than the class hiding.
GAP_TO_PROCESS_ROOT: Dict[str, str] = {
    "G8": "code_ahead_of_spec",
}


def _rows(path: str) -> Optional[list]:
    if not os.path.exists(path):
        return None
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    return out


def _in_window(day: str, run_on: str, window: int) -> bool:
    try:
        d = _dt.date.fromisoformat(str(day)[:10])
        r = _dt.date.fromisoformat(str(run_on)[:10])
    except ValueError:
        return False
    return 0 <= (r - d).days < window


def gap_class_counts(findings: Sequence[dict], run_on: str,
                     window: int = WINDOW_DAYS) -> Dict[str, int]:
    """Gap classes seen in the window, counted. A finding with no gap class
    is not counted under one - it is not silently given a class."""
    c = Counter()
    for f in findings:
        g = f.get("gap_class")
        if g and _in_window(f.get("run_on") or f.get("recorded_on") or "", run_on, window):
            c[str(g)] += 1
    return dict(c)


def component_open_orders(orders: Sequence[dict]) -> Dict[int, int]:
    """Open work orders per originating component - the s44 load trigger."""
    c = Counter()
    for o in orders:
        if str(o.get("status", "")).upper() == "OPEN" and o.get("origin_component_no") is not None:
            try:
                c[int(o["origin_component_no"])] += 1
            except (TypeError, ValueError):
                continue
    return dict(c)


def root_for(gap_class: str) -> Tuple[str, str]:
    """(root, fix) for a gap class. An unmapped class is named as unmapped -
    the ruling's own words - never skipped."""
    mapped = GAP_TO_PROCESS_ROOT.get(gap_class)
    if mapped and mapped in PROCESS_ROOTS:
        return PROCESS_ROOTS[mapped]
    return ("unmapped process root — name it before fixing "
            f"(gap class {gap_class} has no ruled root; ruling 2026-09-22)",
            "rule a process root for this gap class, then fix the process")


def escalations(findings: Sequence[dict], orders: Sequence[dict], run_on: str,
                window: int = WINDOW_DAYS) -> list:
    counts = gap_class_counts(findings, run_on, window)
    return escalate_multilevel(counts, component_open_orders(orders))


def receipts(run_on: str, root: str = ".", window: int = WINDOW_DAYS) -> List[CheckReceipt]:
    """The H41/H33 receipts for one run day. An absent findings store files
    nothing - it is not evidence that nothing recurs."""
    f = _rows(os.path.join(root, FINDINGS))
    if f is None:
        return []
    o = _rows(os.path.join(root, WORK_ORDERS)) or []
    escs = escalations(f, o, run_on, window)
    out = escalation_receipts(run_on, escs)
    # Every L2 receipt states the process root, mapped or unmapped, so the
    # ruling's "visible, never a skip" is on the receipt itself.
    enriched: List[CheckReceipt] = []
    for esc, rec in zip(escs, out):
        if not esc.finding_class.startswith("component:"):
            r, fix = root_for(esc.finding_class)
            rec = CheckReceipt(
                run_on=rec.run_on, checker=rec.checker,
                component_no=rec.component_no, component_label=rec.component_label,
                question_id=rec.question_id, outcome=rec.outcome, seed=rec.seed,
                inputs_note=rec.inputs_note,
                detail=f"{rec.detail} · process root: {r} · {fix}")
        enriched.append(rec)
    return enriched
