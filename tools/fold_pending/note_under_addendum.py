"""Insert a dated NOTE at the END OF ADDENDUM N's OWN BLOCK, under the estate's
append lock.

WHY THIS EXISTS, and why appending was not enough. `append_note.py` appends to
the end of the file and refuses unless N is still the newest heading — correct,
because a note appended after a later heading reads as belonging to that
heading. But a note is sometimes OWED to a block that is already closed: the
seam tests parse PER ADDENDUM, so a missing `RULINGS:`/`FILES:` line in
addendum 601 cannot be repaired by a new addendum 604. The lines have to land
inside 601.

This is the standing rule's *"Correct in place ... append a dated note saying
what was checked and how"*, and NOT the *"rewrite wholesale"* it forbids:
nothing is struck, nothing is removed, and the script proves every pre-existing
line byte-identical before it writes.

Concurrency: the read-modify-write happens INSIDE the same lock
`append_addendum.py` and `locked_append` take, so a concurrent append cannot
interleave. The insertion point is re-derived inside the lock, never passed in.

CL-438 (F98, 2026-10-29) — THE WRITE IS KILL-SAFE. Inserting inside a block
means writing the whole file, and this tool used to do that IN PLACE
(`write_text` on the live ledger: truncate, then write ~7 MB). A kill, a full
disk or an error after the open left a TRUNCATED ledger, and the working copy
routinely carries other sessions' uncommitted addenda that no commit holds, so
they could not be restored from git. The proofs above ran on the bytes BEFORE
the write and could not see it. Now:
  * the new bytes go to a temp private to this process beside the ledger and
    are renamed over it by `adaptive_apex/runtime/durable_replace.py` — until
    the rename the live ledger is untouched, and a failure removes the temp;
  * line endings are carried through unchanged (read and written with
    `newline=""`), so the only bytes that differ are the inserted ones;
  * a rename a reader refuses (Windows: a reader that does not share delete)
    is retried as a whole, still inside the lock, and on a spent budget NOTHING
    is written — never a fall-back to writing in place;
  * AFTER the rename the ledger is read back and must equal the bytes built,
    so the write itself is proven, not only its inputs.

    py -3.14 tools/fold_pending/note_under_addendum.py <note.md> <N>
"""
from __future__ import annotations

import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from adaptive_apex.governance.locked_append import (            # noqa: E402
    AppendLockTimeout, _lock, _unlock)
from adaptive_apex.runtime import durable_replace as DR          # noqa: E402
from adaptive_apex.governance.safe_commit import byte_change  # noqa: E402

LEDGER = Path(__file__).resolve().parents[2] / "MILESTONE_LEDGER.md"
HEAD = re.compile(r"^## Addendum (\d+)\b")

#: Whole-write attempts after `durable_replace.replace`'s own ~311 ms budget is
#: spent, and the pause before each — chosen a priori: the ledger's readers are
#: suites and tools that hold it for milliseconds, so ~6 s more covers a burst
#: of them while the lock still bounds how long appenders wait.
REFUSED_RETRY_PAUSES_S = (0.25, 0.5, 1.0, 1.5, 2.5)


class NoteRefused(Exception):
    """Nothing was written; the message says why."""


def _read_exact(path: Path) -> str:
    with open(path, "r", encoding="utf-8", newline="") as fh:
        return fh.read()


def build(before: str, note: str, target: int) -> tuple[str, int, int]:
    """The ledger with `note` inside Addendum `target`'s block, proven: removing
    exactly the inserted lines gives `before` back, and the heading sequence is
    unchanged. Returns (after, 0-based insertion line, inserted line count).

    CL-852: each inserted line ends as its NEIGHBOUR does, not as the file's
    majority: the note's lines as the block's last non-blank line, and the
    separating blank as the blank line it sits beside. The ledger is mostly
    CRLF while every block its appenders wrote since ~1290 is LF, so the
    majority ending put CRLF lines into LF blocks. And the result is read with
    the commit route's own guard (`safe_commit.byte_change`) before it is
    returned: a ledger the route would refuse is refused here, not written."""
    if note.lstrip("\r\n").startswith("## "):
        raise NoteRefused("a note is not a heading")
    lines = before.split("\n")
    note_lines = note.replace("\r\n", "\n").strip("\n").split("\n")

    starts = [(n, int(m.group(1)))
              for n, l in enumerate(lines) if (m := HEAD.match(l))]
    mine = [n for n, num in starts if num == target]
    if len(mine) != 1:
        raise NoteRefused(f"{len(mine)} headings for Addendum {target}")
    start = mine[0]
    later = [n for n, _num in starts if n > start]
    end = later[0] if later else len(lines)   # first line NOT in the block

    # insert after the block's last non-blank line, so the note sits inside
    # the block and the next heading keeps its blank-line separation
    at = end
    while at > start + 1 and lines[at - 1].strip() == "":
        at -= 1
    if at <= start + 1:
        raise NoteRefused(f"Addendum {target}'s block looks empty")

    eol = _eol_after(lines, at)
    sep = (_eol_after(lines, at + 1)
           if at < len(lines) - 1 and lines[at].rstrip("\r") == "" else eol)
    block = [("\r" if sep == "\r\n" else "")] +         [l + ("\r" if eol == "\r\n" else "") for l in note_lines]
    after_lines = lines[:at] + block + lines[at:]
    after = "\n".join(after_lines)

    # PROOF: removing exactly the inserted lines restores the file byte for byte
    rest = [l for k, l in enumerate(after_lines)
            if not (at <= k < at + len(block))]
    if "\n".join(rest) != before:
        raise NoteRefused("a line other than the inserted ones changed")
    # PROOF: no heading moved relative to its own number
    after_starts = [int(m.group(1))
                    for l in after_lines if (m := HEAD.match(l))]
    if after_starts != [num for _n, num in starts]:
        raise NoteRefused("the heading sequence changed")
    # PROOF (CL-852): the commit route would land it, no kept line re-terminated
    ch = byte_change(before.encode("utf-8"), after.encode("utf-8"))
    if ch.eol_lines:
        raise NoteRefused(f"the route would refuse it: it re-terminates "
                          f"{ch.eol_lines} kept line(s), e.g. {ch.example}")
    return after, at, len(block)


def _eol_after(lines: list[str], k: int) -> str:
    """The ending of `lines[k - 1]` (the text split on LF), or of the nearest
    TERMINATED line before it when that one is the file's unterminated last
    piece; LF when there is none."""
    k = min(k, len(lines))
    while k > 0:
        if k - 1 < len(lines) - 1:
            return "\r\n" if lines[k - 1].endswith("\r") else "\n"
        k -= 1
    return "\n"


def _publish(ledger: Path, after: str, *, write, sleep) -> None:
    """Rename `after` over the ledger, kill-safe; retry a refused rename as a
    whole; never write in place. Raises NoteRefused when the budget is spent."""
    for pause in (0.0, *REFUSED_RETRY_PAUSES_S):
        if pause:
            sleep(pause)
        try:
            write(ledger, after)
            return
        except DR.ReplaceRefused as exc:
            last = exc
    raise NoteRefused(f"a reader held the ledger through every retry "
                      f"({DR.describe(last)}); the ledger is as it was")


def _durable(ledger: Path, text: str) -> None:
    DR.write_text(ledger, text, encoding="utf-8", newline="")


def insert_note(ledger: Path, note: str, target: int, *,
                lock_timeout_s: float = 60.0, write=_durable,
                sleep=time.sleep) -> tuple[int, int]:
    """Insert `note` inside Addendum `target`'s block of `ledger`, under the
    ledger's append lock. Returns (1-based line, inserted lines). Raises
    NoteRefused (nothing written) or AppendLockTimeout."""
    deadline = time.monotonic() + lock_timeout_s
    with open(str(ledger) + ".lock", "a+b") as lk:
        while True:
            try:
                _lock(lk)
                break
            except OSError:
                if time.monotonic() > deadline:
                    raise AppendLockTimeout(
                        f"no ledger append lock in {lock_timeout_s:g}s; nothing written")
                time.sleep(0.005)
        try:
            before = _read_exact(ledger)
            after, at, n = build(before, note, target)
            _publish(ledger, after, write=write, sleep=sleep)
            # PROOF OF THE WRITE: the ledger now holds exactly the bytes built
            # (CL-438: the proofs above see only the inputs)
            on_disk = DR.read_shared_bytes(str(ledger))
            if on_disk != after.encode("utf-8"):
                raise SystemExit(
                    f"WRITE NOT PROVEN: the ledger holds {len(on_disk)} bytes, "
                    f"{len(after.encode('utf-8'))} were built. Do NOT write again; "
                    f"compare it with `git show HEAD:{ledger.name}` and report it.")
        finally:
            _unlock(lk)
    return at + 1, n


def main(argv: list[str]) -> int:
    note_path, target = Path(argv[1]), int(argv[2])
    note = note_path.read_text(encoding="utf-8")
    try:
        line, n = insert_note(LEDGER, note, target)
    except NoteRefused as exc:
        print(f"ABORTED inside the lock: {exc}. Nothing written.", file=sys.stderr)
        return 1
    print(f"inserted a dated note INSIDE Addendum {target}'s block at line {line} "
          f"({n - 1} lines); every pre-existing line byte-identical, the heading "
          f"sequence unchanged, and the write read back byte for byte")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
