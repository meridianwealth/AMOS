"""Read a JSON-lines row store the way a crash leaves it — F98 / CL-544.

**THE GAP, NAMED BEFORE THE BUILD (R3).** A hard machine stop leaves a run of
NUL bytes where the last appended rows were: NTFS records a file's size
before its data reaches the disk and zero-fills from the valid data length to
the end of file after the crash (OSR, *Maintaining Valid Data Length*, 2015;
Pillai et al., OSDI 2014, call it a size-atomicity violation and found
recovery code in eleven applications that did not expect it). This estate
measured it twice: 2026-11-04 (seven stores, 455 to 6,720 bytes) and
2026-11-05 (two stores). Every reader that parsed each line raised
`JSONDecodeError` at the first NUL, so the creation loop died at startup and
stayed dead for about 22 hours until a person cut the tail (ledger addendum
1069). Nothing in the loops read such a store as a crash leaves it.

**WHAT THIS DOES.** `read_rows(path)` reads the file in binary and returns
every row that parses and every piece that does not, NAMED by line and kind:

  NUL         a line holding a run of NUL bytes (a hard stop's zero-filled
              region); a fragment on that line that the run cut off is part
              of it
  TORN_TAIL   a final piece with no line ending that does not parse; read a
              second time first, because a writer may be mid-append
  NOT_OBJECT  valid JSON that is not an object
  UNPARSABLE  a whole line, newline-ended and touching no NUL, that is not
              JSON. A crash does not leave that, so `rows()` still RAISES on
              it by default (RFC 9413's intolerance, which CL-50 relies on);
              `read_rows` only names it

A line is split on NUL runs before it is parsed. JSON text cannot contain a
raw NUL (RFC 8259 §7: control characters must be escaped), so a NUL is never
inside a row and the split never cuts one. That matters after a restart: the
loop appends its next row straight after the NUL run, with no line ending
between them, so the line reads NULs-then-row. A reader that drops the whole
line (record_resolvers' first form) loses that row, which was written whole
after the crash. Here it is kept, and the NUL run is named.

Only a JSON OBJECT is a row. A proper suffix of an object's text never parses
as one, because the final closing brace has no opening brace to match, so a
fragment left by a NUL run that began mid-row is never read as a row: it is
counted in that line's NUL. The simulation `scripts/mc_cl544_nul_tail_readers.py` checks
both claims on drawn rows, with braces and escapes inside strings.

**THE LIMITS, CARRIED.**
* It REPAIRS NOTHING and writes nothing. Whatever the NUL run replaced is gone.
  A person still decides whether to cut the residue out of the store: that
  rewrites an append-only store, a HALT class. The nightly `row_integrity`
  names the damaged line every night until then.
* A row torn by a killed multi-call append and then glued to the next append
  reads as one UNPARSABLE line. The write census (`store_write_census.py`)
  keeps multi-call appends out of the loops, so this reader does not try to
  recover it.
* `rows()` tells a person about unreadable pieces on stderr, once per path and
  damage per process. The loop's log is where that lands. The nightly is the
  receipt.

DETERMINISM: no clock, no randomness. The module names no store and no script,
so importing it moves no loop's derived store reads.
"""
from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass
from typing import Iterable, Iterator, List, Optional, Set, Tuple

NUL = "NUL"
TORN_TAIL = "TORN_TAIL"
UNPARSABLE = "UNPARSABLE"
NOT_OBJECT = "NOT_OBJECT"

_NUL_RUN = re.compile(rb"\x00+")


@dataclass(frozen=True)
class Unreadable:
    """One piece of a row store that is not a row."""
    line: int          #: 1-based line number in the file as read
    kind: str          #: NUL, TORN_TAIL or UNPARSABLE

    def __str__(self) -> str:
        return f"line {self.line} {self.kind}"


@dataclass(frozen=True)
class RowRead:
    """Every row that parsed, in file order, and every piece that did not."""
    path: str
    exists: bool
    rows: Tuple[dict, ...]
    unreadable: Tuple[Unreadable, ...]

    def describe(self, limit: int = 3) -> str:
        """`path: n unreadable row(s) (line 4 NUL, ...)`, or '' if none."""
        if not self.unreadable:
            return ""
        shown = ", ".join(map(str, self.unreadable[:limit]))
        more = (f", +{len(self.unreadable) - limit} more"
                if len(self.unreadable) > limit else "")
        return f"{self.path}: {len(self.unreadable)} unreadable row(s) ({shown}{more})"


def parse_lines(data: bytes, path: str = "<bytes>") -> RowRead:
    """Every row in `data` (a whole JSON-lines text) and every piece that is
    not one. A final piece with no line ending that does not parse is a
    TORN_TAIL; the caller decides whether to read again."""
    rows: List[dict] = []
    bad: List[Unreadable] = []
    lines = data.split(b"\n")
    last = len(lines)
    for lineno, raw in enumerate(lines, 1):
        if lineno == last and raw == b"":
            break                                   # the text ended with a newline
        pieces = _NUL_RUN.split(raw)
        residue = len(pieces) > 1
        if residue:
            bad.append(Unreadable(lineno, NUL))
        for i, piece in enumerate(pieces):
            body = piece.strip()
            if not body:
                continue
            try:
                obj = json.loads(body)
            except ValueError:                      # JSONDecodeError, UnicodeDecodeError
                if residue:
                    continue                        # a fragment the NUL run cut: the line is named NUL
                torn = lineno == last and i == len(pieces) - 1
                bad.append(Unreadable(lineno, TORN_TAIL if torn else UNPARSABLE))
                continue
            if isinstance(obj, dict):
                rows.append(obj)
            else:
                bad.append(Unreadable(lineno, NOT_OBJECT))
    return RowRead(path, True, tuple(rows), tuple(bad))


def _read_bytes(path: str) -> bytes:
    with open(path, "rb") as fh:
        return fh.read()


def read_rows(path, *, retry_torn: bool = True) -> RowRead:
    """Read a JSON-lines store without raising on its content.

    A missing file reads as no rows (`exists` False). A torn final piece is
    read once more before it is reported, since an appender may be mid-write.
    An unreadable FILE (OSError) still raises: that is not a line of the
    store."""
    path = os.fspath(path)
    if not os.path.exists(path):
        return RowRead(path, False, (), ())
    got = parse_lines(_read_bytes(path), path)
    if retry_torn and got.unreadable and got.unreadable[-1].kind == TORN_TAIL:
        got = parse_lines(_read_bytes(path), path)
    return got


_TOLD: Set[Tuple[str, Tuple[Unreadable, ...]]] = set()


def tell(got: RowRead, stream=None) -> None:
    """Say on stderr, once per path and damage per process, that a store has
    pieces that are not rows. Silence about damage is the harm RFC 9413 §4.2
    names; a loop's stderr is its log."""
    if not got.unreadable:
        return
    key = (got.path, got.unreadable)
    if key in _TOLD:
        return
    _TOLD.add(key)
    try:
        print(f"jsonl_rows: {got.describe()}", file=stream or sys.stderr, flush=True)
    except (OSError, ValueError):                   # a closed stream must not stop a reader
        pass


class UnparsableRow(json.JSONDecodeError):
    """A whole line, newline-ended and touching no NUL run, that is not JSON.
    A crash does not leave that, so a strict reader still raises it as
    `json.loads` did: RFC 9413's case for intolerance (CL-50 reads a broken
    pool as RAISED)."""


def _settle(got: RowRead, strict: bool) -> List[dict]:
    tell(got)
    if strict:
        for u in got.unreadable:
            if u.kind == UNPARSABLE:
                raise UnparsableRow(f"{got.path}: line {u.line} is not JSON "
                                    "and is not crash residue", got.path, 0)
    return list(got.rows)


def rows(path, *, strict: bool = True, retry_torn: bool = True) -> List[dict]:
    """Every row of the store as a list, saying on stderr what it skipped.
    The drop-in for `[json.loads(l) for l in open(path) if l.strip()]`. Crash
    residue (a NUL run, a fragment it cut, a torn final line) and a JSON value
    that is not an object are skipped and named. A whole line that is not JSON
    still raises `UnparsableRow`, a JSONDecodeError, unless `strict=False`. A
    missing file reads as an empty list."""
    return _settle(read_rows(path, retry_torn=retry_torn), strict)


def rows_from_text(text, path: str = "<text>", *, strict: bool = True) -> List[dict]:
    """`rows` over text already in hand (str or bytes)."""
    data = text.encode("utf-8") if isinstance(text, str) else bytes(text)
    return _settle(parse_lines(data, path), strict)


_NUL_RUN_STR = re.compile("\x00+")
_TOLD_LINES: Set[str] = set()


def lines(source: Iterable, path: Optional[str] = None) -> Iterator:
    """The lines of a JSON-lines store with a hard stop's NUL residue split
    off, for a reader that parses each line itself — F98 / CL-672.

    A line holding no NUL is yielded UNCHANGED, so on an undamaged store this
    is the identity and the reader behaves exactly as before. A line holding a
    NUL run is split on it (`parse_lines`' own rule: JSON text never holds a
    raw NUL, RFC 8259 §7) and only the pieces that parse as a JSON OBJECT are
    yielded, stripped. The piece kept is the row a restarted loop appended
    straight onto the NUL run; a reader that skipped the whole line in a
    `try` lost it (CL-544's `--plant-drop-line`). A fragment the run cut is
    dropped, as the reader's own `try` dropped the whole line before.

    Garbage on a line with no NUL is passed through for the reader's own
    handling: that is not crash residue, and each reader keeps its policy.
    Yields the type it is given (str or bytes). With `path`, the first
    residue met is named on stderr once per path per process; the nightly
    `row_integrity` names it every night regardless."""
    for raw in source:
        if isinstance(raw, (bytes, bytearray)):
            if b"\x00" not in raw:
                yield raw
                continue
            pieces = _NUL_RUN.split(bytes(raw))
        else:
            if "\x00" not in raw:
                yield raw
                continue
            pieces = _NUL_RUN_STR.split(raw)
        if path is not None and path not in _TOLD_LINES:
            _TOLD_LINES.add(path)
            try:
                print(f"jsonl_rows: {path}: NUL residue read past (a hard stop's "
                      "zero-filled region)", file=sys.stderr, flush=True)
            except (OSError, ValueError):
                pass
        for piece in pieces:
            body = piece.strip()
            if not body:
                continue
            try:
                obj = json.loads(body)
            except ValueError:                      # a fragment the NUL run cut
                continue
            if isinstance(obj, dict):
                yield body


def rows_from_lines(lines: Iterable, path: str = "<lines>", *,
                    strict: bool = True) -> List[dict]:
    """`rows` over an iterable of lines (an open file, a list of strings)."""
    parts = []
    for ln in lines:
        b = ln.encode("utf-8") if isinstance(ln, str) else bytes(ln)
        parts.append(b if b.endswith(b"\n") else b + b"\n")
    return rows_from_text(b"".join(parts), path, strict=strict)
