"""Resolvers: GROUNDED's window onto the estate's REAL record stores.

Each resolver answers "does this record exist, what does it hold, when" for
one store. Read-only by construction — they open files and never write.

Stores wired at build (2026-09-04), chosen because they are the money/ruling
paths GROUNDED must cover in full (H17):
* screening verdicts — data/prospecting/screen_buckets.json (a Sharia
  eligibility claim that cites a verdict which does not exist is a
  compliance hallucination, the worst kind);
* the KC4 trial pool — data/trials/kc4_pool.jsonl (a deflated score citing
  an unregistered trial is the uncounted-trial defect).
Other stores join by writing a resolver here; the seam is the Resolver
callable, not this list.

CL-556 (F20, 2026-11-11): AN UNREADABLE LINE IS NAMED, NEVER RAISED AND
NEVER SKIPPED IN SILENCE. The KC4 resolver parsed every line unguarded, so
the NUL tail the 2026-11-04 machine stop left on the pool (6,720 bytes,
ledger addendum 1069) raised JSONDecodeError at char 0 and ended the
nightly's GROUNDED step and every step after it. `read_rows` reads every
line, keeps every row that parses, and names each one that does not, by line
and kind: NUL (a hard stop's zero-filled tail; Pillai et al., OSDI 2014,
measured crash residue of exactly this kind), TORN_TAIL (a final line with no
line ending, read a second time first in case a writer is mid-append, the
rule `row_integrity.py` already uses) and UNPARSABLE. Continuing past a bad
text and reporting it is RFC 7464 §2.1/§2.3's rule for record sequences; not
staying silent about it is RFC 9413 §4.2/§5.1's. Whether a missing record is
missing or merely unreadable is the CONSUMER's question (`grounded_live`),
so the resolver carries `unreadable` and decides nothing.
"""

from __future__ import annotations

import json
import os
from typing import Dict, Optional, Tuple

from .checkers.grounded import RecordView


# CL-544 (F98, 2026-11-11): ONE reader of a row store, shared with the
# standing loops. It splits a line on NUL runs, so a row a restarted loop
# appended straight after a hard stop's NUL tail is kept, not dropped with the
# NULs. Same names, same fields, same kinds as the CL-556 reader it replaces.
from adaptive_apex.governance.jsonl_rows import (  # noqa: E402,F401
    RowRead, Unreadable, read_rows)


class StoreResolver:
    """A Resolver (record id -> RecordView) that also says what it could not
    read. Callable exactly as the plain closures were."""

    def __init__(self, path: str, index: Dict[str, dict],
                 read: Optional[RowRead] = None):
        self.path = path
        self._index = index
        self.read = read

    @property
    def unreadable(self) -> Tuple[Unreadable, ...]:
        return self.read.unreadable if self.read is not None else ()

    def describe(self) -> str:
        return self.read.describe() if self.read is not None else ""

    def __call__(self, record_id: str) -> RecordView:
        row = self._index.get(record_id)
        if row is None:
            return RecordView(exists=False)
        return RecordView(exists=True, fields=dict(row), record_ts=None)


def screen_verdict_resolver(path: str = "data/prospecting/screen_buckets.json"):
    """Record id = instrument (e.g. 'BTC-USD'). Timestamps are dates mapped
    to ordinals by the caller's convention (ISO date string order is the
    record's own ordering; we expose the raw date and no clock is read)."""
    verdicts: Dict[str, dict] = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        for v in data.get("verdicts", []):
            verdicts[v["instrument"]] = v
    # One JSON document, not rows: a torn document cannot be read in part, so
    # it still raises, and the nightly's step guard names it (CL-556).
    return StoreResolver(path, verdicts)


def kc4_pool_resolver(path: str = "data/trials/kc4_pool.jsonl"):
    """Record id = the trial's id field. One row per registered trial; the
    newest row for an id wins (a RESOLVED row after its REGISTERED one).
    Lines that are not rows are carried on ``.unreadable`` (CL-556)."""
    got = read_rows(path)
    rows: Dict[str, dict] = {}
    for row in got.rows:
        rid = str(row.get("trial_id") or row.get("id")
                  or row.get("strategy_id") or "")
        if not rid:
            continue
        if row.get("event") == "CORRECTED" and rid in rows:
            # F06 / CL-1479: a dated correction fills one slot of the trial;
            # it is not the trial's newest EVENT. The newest event row stays
            # (a RESOLVED cited as RESOLVED still reads RESOLVED), with the
            # corrected slot filled.
            slot = row.get("correction_slot")
            if slot and row.get(slot) is not None:
                rows[rid] = {**rows[rid], slot: row[slot]}
            continue
        rows[rid] = row
    return StoreResolver(path, rows, got)
