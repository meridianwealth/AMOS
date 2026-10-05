"""One line, appended whole, by one process at a time — the append the
estate's append-only stores have been assuming and not getting.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `I53 HC-APPEND-ATOMIC` / CL-100.
Every append-only store in the estate writes with `open(path, "a")` and one
`write()`. Measured 2026-10-05 (`scripts/mc_two_log_register.py`, attack A1):
four processes appending single-write rows to ONE file on this machine tore
32–59 lines and LOST up to ~400 of 1,600 rows on 4 of 5 seeds; one file per
writer lost nothing. The reason, graded: POSIX (A, The Open Group Base
Specifications, `write()`) requires that with O_APPEND "the file offset shall
be set to the end of the file prior to each write", but makes no atomicity
promise for regular files beyond that; the Microsoft C runtime (B, vendor
documentation for `_open` / `_O_APPEND`) emulates append by seeking to the end
before each write — two processes can seek to the same end and the second
write lands on the first. The 2026-10-03 hardening of the ledger helpers
removed the read-whole/write-whole clobber; it did not touch this.
**Contrary, read:** "appends of small writes are atomic in practice" (a
widely repeated practitioner claim, C) — refuted on this machine by A1.

**WHAT THIS DOES.** `append_line(path, text)` takes an exclusive OS lock on a
sidecar `<path>.lock` (Windows `msvcrt.locking`; POSIX `fcntl.flock`),
re-opens the target in binary append, writes the whole line in one call,
flushes, and releases. Every writer that goes through it is serialised; a
writer that does not is the exposure, and `CL-100`'s row names the stores
that still have one.

**WHAT IT DOES NOT DO.** It does not make two writers safe if one bypasses it.
It does not fsync (a power cut can still lose the newest line — a different
fault, stated). It refuses a line containing a newline: one call, one row.
The wait for the lock is bounded (`timeout`), and a timeout RAISES — never a
silent unlocked write.
"""
from __future__ import annotations

import os
import time

if os.name == "nt":                      # pragma: no cover - platform branch
    import msvcrt

    def _lock(fh):
        fh.seek(0)
        msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)

    def _unlock(fh):
        fh.seek(0)
        msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
else:                                    # pragma: no cover - platform branch
    import fcntl

    def _lock(fh):
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _unlock(fh):
        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


class AppendLockTimeout(TimeoutError):
    """The lock was not obtained in time; nothing was written."""


def append_line(path, text: str, *, timeout: float = 30.0, poll: float = 0.002) -> None:
    """Append ``text`` plus a newline to ``path`` as one whole row.

    Raises ValueError on an embedded newline and AppendLockTimeout when the
    lock is not obtained within ``timeout`` seconds."""
    if "\n" in text or "\r" in text:
        raise ValueError("one call appends one row; a line with a newline in it would be two")
    path = os.fspath(path)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    data = (text + "\n").encode("utf-8")
    deadline = time.monotonic() + timeout
    with open(path + ".lock", "a+b") as lk:
        while True:
            try:
                _lock(lk)
                break
            except OSError:
                if time.monotonic() > deadline:
                    raise AppendLockTimeout(f"no append lock on {path} within {timeout}s; nothing written")
                time.sleep(poll)
        try:
            with open(path, "ab") as fh:
                fh.write(data)
                fh.flush()
        finally:
            _unlock(lk)
