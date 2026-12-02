"""OCCASION READERS — has a deferred row's occasion ARRIVED, read from the store that records it?

F72 / CL-1017, PROVISIONAL R-CL1017-1 (session A13, 2026-12-02). Research note
`research/R-CL1017-waiting-carrier.md`; gate `scripts/mc_cl1017_occasion_reader.py`.

THE GAP, NAMED (R3). CL-703 (addendum 1189) built DEFERRED: a row whose question his ruling holds to a named
later occasion is not asked and not handed, and `tools/rulings_tickets.py` lists it with its occasion. Its
LEFTOVER said what it left out: *"no reader of an occasion's arrival; the watch lists it and the assistant
raises it ... occasions are free text"*. Where an occasion is a fact in one store, that leaves the event
silent until a person reads the list. CL-1017 is such a row. Register item Z02 (`M14-E24`) waits on the
first measurable live or probe execution in the execution record, and then E2-4 is re-scored.

WHAT THIS DOES. Each entry in `READERS` is one row whose occasion is a store event. It gives the store and
the predicate in words. `reading(row)` returns one `Reading`:
  ARRIVED     the store holds at least one qualifying row; the evidence gives the count and the newest
              `recorded_on`;
  NOT_YET     the store was read and holds none (an absent store is an empty one);
  UNREADABLE  the store could not be read. This is said and never folded into NOT_YET, because a fill
              hidden behind an unreadable file is the silent state this exists to end;
  NO_READER   no entry for the row: its occasion is free text (CL-221 today).

WHAT IT DOES NOT DO. It edits no cell, lifts no deferral and hands no cluster. Lifting a deferral is his act
(CL-703), and the assistant raises it. It reads no clock (S8): arrival is dated by the store's own
`recorded_on`. A reader on a row that is not (yet) DEFERRED still reads; the caller says so.

THE EXECUTION-RECORD PREDICATE (`qualifies`). A row counts only if it is measurable (it carries its quote)
AND its source is one of `QUALIFYING_SOURCES` (`live`, `probe`). It never counts a `history` row or one of
section 32's `HISTORICAL` legs (`read_executions` drops a duplicate of those). ARRIVED means "re-score E2-4
now", not "Z02 is done": the done-when (*"a consistent divergence"*) stays E2-4's to judge.
"""
from __future__ import annotations

from collections import namedtuple
from pathlib import Path
from typing import Dict, Optional

ARRIVED, NOT_YET, UNREADABLE, NO_READER = "ARRIVED", "NOT_YET", "UNREADABLE", "NO_READER"

#: state, the count of qualifying rows (None where unread), and the evidence in words
Reading = namedtuple("Reading", "state count evidence")

#: who measured a row that may count as the event (`execution_record.SOURCES` less "history")
QUALIFYING_SOURCES = ("live", "probe")


def qualifies(execution, source: str) -> bool:
    """A row counts as the event: measurable (quoted) and measured live or by a probe."""
    return bool(getattr(execution, "measurable", False)) and source in QUALIFYING_SOURCES


def read_execution_record(path=None) -> Reading:
    """The execution record's reading. `path` defaults to the code root's store."""
    from adaptive_apex.runtime import execution_record as ER
    p = Path(path) if path is not None else ER.default_path()
    try:
        if p.exists() and not p.is_file():
            # `read_rows` reads any non-file as an absent store; one that exists and is not a file is unreadable
            raise IsADirectoryError(f"{p} exists and is not a file")
        rows = ER.read_rows(p)
        held = {ER._key(e.venue, e.order_id, e.side) for e in ER.HISTORICAL}
        hits, newest = 0, ""
        for row in rows:
            ex = ER.from_row(row)
            k = ER._key(ex.venue, ex.order_id, ex.side)
            if k in held:
                continue                                   # the first record stands, as read_executions keeps it
            held.add(k)
            if qualifies(ex, str(row.get("source", ""))):
                hits += 1
                newest = max(newest, str(row.get("recorded_on", "")))
    except Exception as exc:                               # said, never folded into NOT_YET
        return Reading(UNREADABLE, None, f"{p}: {type(exc).__name__}: {exc}")
    if hits:
        return Reading(ARRIVED, hits, f"{hits} measurable live/probe execution(s) in {p}, newest recorded "
                                      f"{newest}: re-score E2-4")
    return Reading(NOT_YET, 0, f"{p}: no measurable live or probe execution "
                               f"({'absent' if not p.exists() else f'{len(rows)} row(s) read'})")


#: row id -> (the store and predicate in words, the reader). One entry per row whose occasion is a store event.
READERS: Dict[str, tuple] = {
    "CL-1017": ("the first measurable live or probe execution in data/forward/execution_quotes.jsonl "
                "(register Z02, M14-E24); then E2-4 is re-scored", "read_execution_record"),
}


def reading(row: str, root=None) -> Reading:
    """The occasion reading for `row` ("CL-1017"); `root` is the tree whose store is read."""
    entry = READERS.get(row)
    if entry is None:
        return Reading(NO_READER, None, "no reader: the occasion is free text")
    fn = globals()[entry[1]]
    if root is None:
        return fn()
    from adaptive_apex.runtime import execution_record as ER
    return fn(ER.default_path(root))


def line(row: str, reading_: Reading, deferred: Optional[bool] = None) -> str:
    """One printable line for the watch."""
    tag = "" if deferred is None or deferred else " (reader registered; the row is not DEFERRED)"
    return f"{row} occasion {reading_.state}{tag}: {reading_.evidence}"
