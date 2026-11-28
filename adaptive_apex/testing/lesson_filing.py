"""F20 (charter build order addendum 42, 2026-09-28): a lesson is filed ONCE,
and seen again at most once a day.

THE DEFECT, measured on the live ledger 2026-09-22: ``data/forward/lessons.jsonl``
held **1,023 REAL rows carrying 53 distinct lesson ids**. One of them,
``T0-PARITY-S-BG-7685-2026-09-18``, had been filed **88 times**. Both writers -
the tester's intake halt and the T0 parity check - build a deterministic id and
append it on every cycle for as long as the defect persists, so the ledger grows
about nineteen times faster than the number of things it has to say, and every
count drawn from its rows is a filing count wearing the word "lesson".

F21 fixed the READING side: ``L.lessons`` now counts distinct ids and carries the
filing volume beside them. This fixes the WRITING side, which is where the growth
comes from.

THE RULE.

* The first filing of a lesson id appends the ``REAL`` row, exactly as before.
* A repeat on the SAME day appends nothing at all.
* A repeat on a LATER day appends a small ``SEEN`` row carrying the id and the
  date, and nothing else. That is the ``last_seen`` the build order asks for.

So a lesson costs one row plus one row per day it persists, instead of one row
per cycle - the 88 filings above become at most eleven.

WHY A SEEN ROW RATHER THAN A FIELD. The ledger is append-only and no writer
rewrites a row that is already on it; that is the property F5 relied on when it
put resolutions in their own store rather than back-filling this one. A field
would mean rewriting. A ``SEEN`` row is additive, and every existing reader
filters ``kind == "REAL"``, so none of them sees it unless it asks.

WHAT THIS DOES NOT DO. It does not touch the rows already on the ledger. The
duplicates measured above stay where they are - they are the record of what was
filed - and F21's reader-side dedupe is what makes them harmless.
"""
from __future__ import annotations

import json
import os
from typing import Optional
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

REAL = "REAL"
SEEN = "SEEN"


def _rows(path: str) -> list:
    """Every parseable row, oldest first. An unreadable ledger reads as empty,
    which makes the first filing of the day the honest fallback: filing a
    duplicate is recoverable, losing a lesson is not."""
    out = []
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in _jsonl_rows.lines(fh):
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    except OSError:
        return []
    return out


def last_filed(path: str, lesson_id: str) -> Optional[str]:
    """The newest day this lesson was ACCOUNTED FOR, or None if it never was.

    It reads `filed_on`, not `date`. A lesson's `date` is the date of the thing
    it is about - the T0 parity id embeds the DATA date - so comparing against
    it would let a second cycle on the filing day write a second row, which is
    the defect. Rows written before F20 carry no `filed_on`; for those the
    lesson's own `date` is the best evidence available, and using it means a
    legacy duplicate becomes a SEEN row rather than another REAL one."""
    newest = None
    lid = str(lesson_id)
    for r in _rows(path):
        if str(r.get("lesson_id")) != lid:
            continue
        if r.get("kind") not in (REAL, SEEN):
            continue
        d = str(r.get("filed_on") or r.get("date") or "")
        if d and (newest is None or d > newest):
            newest = d
    return newest


def file_lesson(path: str, row: dict, *, on: str) -> str:
    """Append `row` if this lesson is new, mark it seen if it is not, or do
    nothing if it has already been accounted for today.

    `on` is the day the filing happens - threaded in, never read from a clock,
    because a lesson's own `date` may be the data's date rather than today's
    (the T0 parity id embeds the data date, which is why one lesson could be
    re-filed for weeks).

    Returns "filed", "seen" or "already", so a caller can report what it did.
    """
    lid = str(row.get("lesson_id") or "")
    if not lid:
        raise ValueError("a lesson row without a lesson_id cannot be deduplicated")
    seen_on = last_filed(path, lid)
    if seen_on is not None and seen_on >= str(on):
        return "already"
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    if seen_on is None:
        # `filed_on` is the day the filing happened; `date` stays the lesson's
        # own subject date, which is often earlier and is not a filing record.
        payload = dict(row, filed_on=str(on))
        outcome = "filed"
    else:
        payload = {"lesson_id": lid, "kind": SEEN, "date": str(on),
                   "filed_on": str(on),
                   "strategy_id": row.get("strategy_id"),
                   "cause": row.get("cause"),
                   "source": "lesson_filing (F20): the defect persists; the "
                             "lesson was filed once and is seen again",
                   "first_filed": seen_on}
        outcome = "seen"
    with open_append(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, ensure_ascii=False) + "\n")
    return outcome
