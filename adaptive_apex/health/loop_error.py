"""A standing loop's own record of failure, read from the TAIL of its progress
ledger — F211 / CL-1248 (session A6, 2026-12-18; R-CL1248-1 PROVISIONAL, note
research/R-CL1248-loop-recorded-error.md).

A loop that catches a failure and writes it onto its progress row ("loud,
never fatal" in scripts/loop_fabric.py) wrote it where nothing looked: the
fabric's `presence_refresh_error` stood on 176 cycles from 2026-12-08 while
the loop-stage census read the fabric GREEN, and no page named it; the
tester's seven nested `*_error` fields carried MemoryError on up to 57 cycles.

`error_fields` names a row's non-empty fields called `error`, `errors`,
`*_error` or `*_errors`, at any depth (the writers' own grammar; no list, so a
field added tomorrow is read; never `rc`, a count or a flag). `open_error_run`
reads a progress ledger BACKWARD in blocks and stops at the first clean row,
so an alert poll on creation's 117 MB ledger reads one block. Each line is
parsed through `jsonl_rows.lines`, so a hard stop's NUL residue is read past
and the row a restarted loop appended onto it is kept (CL-544, CL-672).
Consumers: `loop_stages.cap_for_recorded_failure` (GREEN stage4/stage5 read
AMBER over an open run of RUN_FLOOR or more, never RED) and
`alerts.rules.loop_recorded_error` (one P1 per loop episode).

Its own module, not `repeat_failure` where the gap was declared: the alerts
loop imports it, and `repeat_failure` brings `row_integrity`'s raw store
reader into that loop's reach (store_read_census, measured 2026-12-18).
`repeat_failure` re-exports these names.

DECLARED, NOT DETECTED: a loop alternating one clean cycle with one failing
cycle never forms a run, so it is never capped or paged (the duration-reset
objection, SRE Workbook ch. 5; no such pattern is on the record, and the gate
scripts/mc_cl1248_loop_error.py M7 pins it as stated).
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Iterator, List, Optional, Tuple

from adaptive_apex.governance import jsonl_rows as _jsonl_rows

#: Three is the estate's count for "no longer one bad cycle" (the freeze
#: policy's three consecutive ambers), reused by HC.repeat_failure and equal
#: to alerts.rules.STATION_FAILING_N (the gate's M6 pins the equality).
RUN_FLOOR = 3

#: a field whose name says it holds an error (`error`, `errors`, `*_error`,
#: `*_errors`), at any depth. Never `rc`, a count (`error_count`) or a flag.
ERROR_FIELD = re.compile(r"(^error$|^errors$|_error$|_errors$)")
_EMPTY = (None, "", [], {}, 0, False)
_BLOCK = 64 * 1024


def _error_items(obj, path: str = "") -> Iterator[Tuple[str, object]]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}.{k}" if path else str(k)
            if ERROR_FIELD.search(str(k)):
                if v not in _EMPTY:
                    yield p, v
            else:
                yield from _error_items(v, p)
    elif isinstance(obj, list):
        for v in obj:
            yield from _error_items(v, path + "[]")


def error_fields(row) -> Tuple[str, ...]:
    """The dotted paths of `row`'s non-empty error-named fields, sorted."""
    return tuple(sorted({p for p, _ in _error_items(row)}))


@dataclass(frozen=True)
class LoopErrorRun:
    """The run of cycles at the END of a loop's progress ledger on which the
    loop recorded its own failure."""
    loop: str
    ledger: str            #: the ledger's path relative to the repository
    length: int            #: consecutive in-error rows at the tail
    onset_day: Optional[str]   #: the onset row's cycle_on
    onset_offset: int      #: the byte offset where the onset row begins
    fields: Tuple[str, ...]    #: every error field over the run, sorted
    newest_error: str      #: the newest row's first error value, 200 chars
    bytes_read: int


def _pieces(line: bytes, offset: int) -> List[Tuple[int, dict]]:
    """The rows on one line, with the byte offset each begins at. The line
    goes through `jsonl_rows.lines`: a NUL run (a hard stop's zero fill)
    splits it and only object pieces come back. A piece that does not parse,
    or is not an object, is neither a row nor a failure."""
    out: List[Tuple[int, dict]] = []
    at = 0
    for body in _jsonl_rows.lines([line]):
        body = body.strip()
        if not body:
            continue
        try:
            obj = json.loads(body)
        except ValueError:
            continue
        if isinstance(obj, dict):
            at = line.find(body, at)
            out.append((offset + at, obj))
            at += len(body)
    return out


def open_error_run(path: str, *, loop: str, ledger: str,
                   block: int = _BLOCK) -> Optional[LoopErrorRun]:
    """The run of in-error rows at the end of the JSON-lines file `path`, read
    BACKWARD in `block`-byte reads and stopped at the first clean row (or the
    start of the file); None when the newest row is clean or there is none."""
    run: List[Tuple[int, dict, Tuple[str, ...]]] = []      # newest first
    read = 0
    with open(path, "rb") as fh:
        fh.seek(0, 2)
        pos = fh.tell()
        buf = b""
        while True:
            # the line ending at the end of buf starts after the last newline
            # BEFORE its own final byte (which may be its terminator)
            nl = buf.rfind(b"\n", 0, max(len(buf) - 1, 0))
            if nl < 0 and pos > 0:
                step = min(block, pos)
                pos -= step
                fh.seek(pos)
                chunk = fh.read(step)
                read += len(chunk)
                buf = chunk + buf
                continue
            start = nl + 1 if nl >= 0 else 0
            line, buf = buf[start:], buf[:start]
            clean = False
            for off, row in reversed(_pieces(line, pos + start)):
                f = error_fields(row)
                if not f:
                    clean = True
                    break
                run.append((off, row, f))
            if clean or (not buf and pos == 0):
                break
    if not run:
        return None
    onset_off, onset_row, _ = run[-1]
    newest = dict(_error_items(run[0][1]))
    first = newest[sorted(newest)[0]]
    return LoopErrorRun(
        loop=loop, ledger=ledger, length=len(run),
        onset_day=onset_row.get("cycle_on"), onset_offset=onset_off,
        fields=tuple(sorted({x for _, _, f in run for x in f})),
        newest_error=str(first)[:200], bytes_read=read)


def loop_error_runs(root: str, *, n: int = RUN_FLOOR) -> List[LoopErrorRun]:
    """One LoopErrorRun per standing loop (loop_stages.LOOPS order) whose
    progress ledger ends in a run of `n` or more in-error rows."""
    from .loop_stages import LOOPS
    out: List[LoopErrorRun] = []
    for loop, spec in LOOPS.items():
        p = os.path.join(root, spec["progress"])
        try:
            r = open_error_run(p, loop=loop, ledger=spec["progress"])
        except OSError:
            continue
        if r is not None and r.length >= n:
            out.append(r)
    return out
