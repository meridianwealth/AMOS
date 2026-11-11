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
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .checkers.grounded import RecordView


@dataclass(frozen=True)
class Unreadable:
    """One line of a row store that is not a row."""
    line: int          #: 1-based line number in the file as read
    kind: str          #: NUL, TORN_TAIL or UNPARSABLE

    def __str__(self) -> str:
        return f"line {self.line} {self.kind}"


@dataclass(frozen=True)
class RowRead:
    """Every row that parsed, and every line that did not, by name."""
    path: str
    exists: bool
    rows: Tuple[dict, ...]
    unreadable: Tuple[Unreadable, ...]

    def describe(self, limit: int = 3) -> str:
        """`path: n unreadable row(s) (line 4 NUL, ...)`, or '' if none."""
        if not self.unreadable:
            return ""
        shown = ", ".join(map(str, self.unreadable[:limit]))
        more = f", +{len(self.unreadable) - limit} more" if len(self.unreadable) > limit else ""
        return f"{self.path}: {len(self.unreadable)} unreadable row(s) ({shown}{more})"


def _scan(path: str) -> Tuple[List[dict], List[Unreadable]]:
    rows: List[dict] = []
    bad: List[Unreadable] = []
    with open(path, "rb") as fh:
        for lineno, raw in enumerate(fh, 1):
            body = raw.strip()
            if not body:
                continue
            if body.startswith(b"\x00") or not body.strip(b"\x00"):
                bad.append(Unreadable(lineno, "NUL"))
                continue
            try:
                obj = json.loads(body)
            except ValueError:            # JSONDecodeError and UnicodeDecodeError
                bad.append(Unreadable(
                    lineno, "TORN_TAIL" if not raw.endswith(b"\n") else "UNPARSABLE"))
                continue
            if isinstance(obj, dict):
                rows.append(obj)
            else:
                bad.append(Unreadable(lineno, "UNPARSABLE"))
    return rows, bad


def read_rows(path: str) -> RowRead:
    """Read a JSON-lines store without ever raising on its content.

    A torn final line is read once more before it is reported: an appender
    may be mid-write. An unreadable file (OSError) is still raised: that is
    not a line of the store, and the caller's step guard names it."""
    if not os.path.exists(path):
        return RowRead(path, False, (), ())
    rows, bad = _scan(path)
    if bad and bad[-1].kind == "TORN_TAIL":
        rows, bad = _scan(path)
    return RowRead(path, True, tuple(rows), tuple(bad))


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
        if rid:
            rows[rid] = row
    return StoreResolver(path, rows, got)
