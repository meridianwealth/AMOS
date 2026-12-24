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

F119 / CL-1302 (session A15, 2026-12-23; R-CL1302-1 RULED by Hussain,
addendum 1863, "ys": O5'' with its wording, adopt unchanged; note
research/R-CL1302-1-staged-adoption.md sections 4, 7 and 9). `attribute`
joins an open run to an adoption on the `release` field every loop's rows
carry: the run is the loop's FIRST error episode on release R when its onset
row is on R, R is the release of the loop's newest row, and no earlier run's
onset row is on R. An event, never a window: no number decides it. The
release named is always the onset row's, so a fault that crosses an adopt
names the release it began on and is not attributed. `adoption_line` is the
one wording both consumers print: "first error episode on release X (adopted
D)", never "caused by X", because a release's first episode is named whatever
its cause (B5g, measured in planted worlds only). It points at
HC.release.rollback's readiness; it reads no rollback state itself. It
depends on R-CL1248-1 (PROVISIONAL) and goes with it if that is reverted.
Rows with no `release` are never attributed (unread is never read as a
release). The backward read past the run stops at the first row on another
release, so it reads at most the newest release's span of the ledger.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, replace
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
    #: CL-1302: the onset row's and the newest row's `release` (None: not written)
    onset_release: Optional[str] = None
    newest_release: Optional[str] = None
    #: CL-1302: set by `attribute` when this run is the loop's first error
    #: episode on its onset release (O5''), else None
    adoption: Optional["Adoption"] = None


@dataclass(frozen=True)
class Adoption:
    """CL-1302 (O5''): the release an open run is the first error episode on."""
    release: str
    #: the day the release record says R was adopted (its newest adopt or
    #: rollback act naming R), None when the record is absent or silent
    adopted_on: Optional[str]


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


def _rows_backward(fh, block: int, count: List[int]) -> Iterator[Tuple[int, dict]]:
    """(offset, row) newest first from the open binary file `fh`, read in
    `block`-byte reads from its end; each read's size is added to count[0].
    A caller that stops early has read only the blocks it reached."""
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
            count[0] += len(chunk)
            buf = chunk + buf
            continue
        start = nl + 1 if nl >= 0 else 0
        line, buf = buf[start:], buf[:start]
        for off, row in reversed(_pieces(line, pos + start)):
            yield off, row
        if not buf and pos == 0:
            return


def open_error_run(path: str, *, loop: str, ledger: str,
                   block: int = _BLOCK) -> Optional[LoopErrorRun]:
    """The run of in-error rows at the end of the JSON-lines file `path`, read
    BACKWARD in `block`-byte reads and stopped at the first clean row (or the
    start of the file); None when the newest row is clean or there is none."""
    run: List[Tuple[int, dict, Tuple[str, ...]]] = []      # newest first
    read = [0]
    with open(path, "rb") as fh:
        for off, row in _rows_backward(fh, block, read):
            f = error_fields(row)
            if not f:
                break
            run.append((off, row, f))
    if not run:
        return None
    onset_off, onset_row, _ = run[-1]
    newest = dict(_error_items(run[0][1]))
    first = newest[sorted(newest)[0]]
    return LoopErrorRun(
        loop=loop, ledger=ledger, length=len(run),
        onset_day=onset_row.get("cycle_on"), onset_offset=onset_off,
        fields=tuple(sorted({x for _, _, f in run for x in f})),
        newest_error=str(first)[:200], bytes_read=read[0],
        onset_release=_release_of(onset_row), newest_release=_release_of(run[0][1]))


def _release_of(row: dict) -> Optional[str]:
    r = row.get("release")
    return r if isinstance(r, str) and r else None


def first_on_release(path: str, run: LoopErrorRun, *, block: int = _BLOCK) -> bool:
    """CL-1302 (O5''): True when `run` (an open run read from `path`) is the
    loop's first error episode on its onset release R: R is written, R is the
    newest row's release, and no earlier run's onset row is on R. Read
    backward from the run's onset through the rows on R; it stops at the first
    row on another release (or unwritten), or at an earlier episode. An earlier
    run that began on another release and crossed into R is not an episode ON
    R (its onset is the other release's), so it does not take the first place."""
    r = run.onset_release
    if r is None or r != run.newest_release:
        return False
    in_err = False                     # inside an earlier run, read backward
    with open(path, "rb") as fh:
        for off, row in _rows_backward(fh, block, [0]):
            if off >= run.onset_offset:
                continue
            err = bool(error_fields(row))
            if _release_of(row) == r:
                if in_err and not err:
                    return False       # that run's onset is the row after this: on R
                in_err = err
                continue
            # the first row on another release: an earlier run reaching back
            # to here began on R only if this row is clean
            return not (in_err and not err)
    return not in_err                  # the file's first row was on R, in error


def adopted_on(root: str, release: str) -> Optional[str]:
    """The day the release record (`live_root.STATE_REL`) says `release` was
    adopted: its newest adopt or rollback act naming it, as
    `rollback_drill.adopted_on` reads the current one. None when the record is
    absent, unreadable or silent: unread is never read as a day."""
    from adaptive_apex.governance import live_root as _LR   # stdlib only
    try:
        state = _LR.release_state(root)
    except (OSError, ValueError):
        return None
    for act in reversed(state.get("history") or []):
        if act.get("act") in ("adopt", "rollback") and act.get("release_id") == release:
            return act.get("on") or None
    return None


def attribute(path: str, run: Optional[LoopErrorRun], *, root: str,
              block: int = _BLOCK) -> Optional[LoopErrorRun]:
    """`run` with `adoption` set when it is the loop's first error episode on
    its onset release (`first_on_release`), else `run` unchanged. IO: reads
    `path` backward and the release record under `root`."""
    if run is None or not first_on_release(path, run, block=block):
        return run
    return replace(run, adoption=Adoption(run.onset_release, adopted_on(root, run.onset_release)))


#: the check whose readiness an attributed run points at (release_promotion.QUESTION_ROLLBACK)
ROLLBACK_CHECK = "HC.release.rollback"


def adoption_line(run: Optional[LoopErrorRun]) -> str:
    """The one wording for an attributed run (R-CL1302-1, B5g), "" for any
    other: the first error episode on the onset row's release, never a cause."""
    a = None if run is None else run.adoption
    if a is None:
        return ""
    day = (f"adopted {a.adopted_on}" if a.adopted_on
           else "its adoption day is not on the release record")
    return (f"first error episode on release {a.release} ({day}); "
            f"rollback readiness: {ROLLBACK_CHECK}")


def loop_error_runs(root: str, *, n: int = RUN_FLOOR) -> List[LoopErrorRun]:
    """One LoopErrorRun per standing loop (loop_stages.LOOPS order) whose
    progress ledger ends in a run of `n` or more in-error rows, attributed
    (CL-1302) when it is the loop's first error episode on its release."""
    from .loop_stages import LOOPS
    out: List[LoopErrorRun] = []
    for loop, spec in LOOPS.items():
        p = os.path.join(root, spec["progress"])
        try:
            r = open_error_run(p, loop=loop, ledger=spec["progress"])
            if r is not None and r.length >= n:
                out.append(attribute(p, r, root=root))     # CL-1302
        except OSError:
            continue
    return out
