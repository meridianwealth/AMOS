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

`open_append(path, mode, encoding=...)` (F200 / CL-100, 2026-11-19) is the
same lock around a caller's own append HANDLE, for a record written through a
handle (the bytes stay the ones a bare text append wrote). See its section.

**WHAT IT DOES NOT DO.** It does not make two writers safe if one bypasses it.
It does not fsync (a power cut can still lose the newest line — a different
fault, stated). It refuses a line containing a newline: one call, one row.
The wait for the lock is bounded (`timeout`), and a timeout RAISES — never a
silent unlocked write.
"""
from __future__ import annotations

import contextlib
import os
import threading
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


def append_line(path, text: str, *, timeout: float = 30.0, poll: float = 0.002) -> int:
    """Append ``text`` plus a newline to ``path`` as one whole row, and return
    the BYTE OFFSET the row starts at.

    The offset is read under the lock, after opening in append mode, so it is
    exact even with other writers interleaving: F107 (CL-377) attributes a row
    to the run that wrote it by this offset, never by a key on the row
    (`governance/run_identity.py`). Before 2026-10-23 this returned None and no
    caller read it.

    Raises ValueError on an embedded newline and AppendLockTimeout when the
    lock is not obtained within ``timeout`` seconds."""
    if "\n" in text or "\r" in text:
        raise ValueError("one call appends one row; a line with a newline in it would be two")
    path = os.fspath(path)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    data = (text + "\n").encode("utf-8")
    with _append_lock(path, timeout, poll):
        with open(path, "ab") as fh:
            fh.seek(0, os.SEEK_END)
            start = fh.tell()
            fh.write(data)
            fh.flush()
    return start


# ------------------------------------------------------- the APPEND BLOCK lock
#
# F200 / CL-100 (2026-11-19). `append_line` serialises one ROW. The estate's
# other ~150 append sites write through a handle — `with p.open("a",
# encoding="utf-8") as fh: fh.write(...)` — in text mode (so on Windows each
# "\n" lands as CRLF), sometimes several writes per record. Moving them to
# `append_line` would change every store's bytes (CRLF to LF) and split their
# multi-write records. `open_append` is the drop-in: the SAME `<path>.lock`
# sidecar as `append_line` (so the two serialise against each other on one
# store), the caller's own mode, encoding and newline (so the bytes written are
# the bytes the bare open wrote), and the lock held until the handle is CLOSED
# — a buffered text handle flushes at close, so releasing before it would
# publish the write unlocked. `append_census.py` is what keeps a new bare
# append out.
#
# RE-ENTRANT PER THREAD, as `pair_lock` is and for the same reason: a writer
# inside `open_append(p)` that calls a helper which appends to `p` again would
# otherwise take the same byte range on a second handle and wait out its own
# timeout. Two threads still serialise.

_APPEND_HELD = threading.local()


@contextlib.contextmanager
def _append_lock(path: str, timeout: float, poll: float):
    key = os.path.abspath(path)
    depth = getattr(_APPEND_HELD, "depth", None)
    if depth is None:
        depth = _APPEND_HELD.depth = {}
    if depth.get(key):
        depth[key] += 1
        try:
            yield
        finally:
            depth[key] -= 1
        return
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
        depth[key] = 1
        try:
            yield
        finally:
            depth[key] = 0
            _unlock(lk)


@contextlib.contextmanager
def open_append(path, mode: str = "a", *, encoding=None, newline=None,
                timeout: float = 30.0, poll: float = 0.002):
    """``open(path, mode, encoding=, newline=)`` for APPENDING, under the same
    OS lock as `append_line`, held until the handle is closed.

    ``mode`` must be an append mode without ``+`` (``"a"``, ``"ab"``,
    ``"at"``): a reading handle under a write lock is a different contract.
    Raises AppendLockTimeout when the lock is not obtained within ``timeout``
    seconds, before anything is opened or written. Never yields an unlocked
    handle."""
    if "a" not in mode or "+" in mode or any(c in mode for c in "rwx"):
        raise ValueError(f"open_append takes an append mode, not {mode!r}")
    path = os.fspath(path)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    # The mode is spelled as a literal in each branch, so a static census of
    # writes (F98's `store_write_census`) reads an APPEND, never a variable
    # mode it must assume truncates.
    with _append_lock(path, timeout, poll):
        if "b" in mode:
            with open(path, "ab") as fh:
                yield fh
        else:
            with open(path, "a", encoding=encoding, newline=newline) as fh:
                yield fh


# --------------------------------------------------------------- the PAIR lock
#
# L06 `CR-CACHE-PAIR-WRITE` (2026-10-05; fault CL-61). `append_line` above
# serialises one APPEND. This serialises a whole-file READ-OR-WRITE, which is
# the other shape the estate has: `data_vendors/market_data.py` rewrites a
# series cache CSV and its `.provenance.json` sidecar with two `write_text`
# calls while two other daemons read the same files.
#
# WHY A LOCK AND NOT tmp + `os.replace`, which is what CL-61 itself prescribes
# and what `data_vendors/storage.py` already does: MEASURED on this machine
# (`scripts/mc_cache_pair_write.py`, research note
# `research/R-CL61-cache-pair-write.md` §4), the replace fails 99.4% of writes
# with `PermissionError: [WinError 5]`. Microsoft's `CreateFileW` reference says
# why — "You cannot request a sharing mode that conflicts with the access mode
# that is specified in an existing request that has an open handle. CreateFile
# would fail and the GetLastError function would return
# ERROR_SHARING_VIOLATION" — and a replace needs delete access the reader's
# handle denies, because CPython's `open()` does not request
# `FILE_SHARE_DELETE`. POSIX `rename()` is atomic and this would be
# unnecessary there; this estate runs Windows 11.
#
# IT IS RE-ENTRANT PER THREAD, and that is load-bearing rather than tidy.
# `market_data.get_bars` DELEGATES — its `1d` branch returns `get_daily(...)`
# and its intraday branch returns `_eodhd_intraday(...)` — so a lock taken in
# both caller and callee would take the same byte range on a second handle and
# SELF-DEADLOCK until the timeout. A per-thread held set makes nesting safe by
# construction instead of by a comment nobody reads.

#: paths this THREAD already holds, and how deep. Thread-local, never global:
#: two threads must still serialise against each other.
_HELD = threading.local()


def _held() -> dict:
    d = getattr(_HELD, "depth", None)
    if d is None:
        d = _HELD.depth = {}
    return d


@contextlib.contextmanager
def pair_lock(path, *, timeout: float = 30.0, poll: float = 0.002):
    """Hold an exclusive advisory lock on ``path``'s sidecar for a read or a
    write. Re-entrant within one thread; serialising across threads and
    processes.

    The lock file is ``<path>.rwlock`` beside the thing it guards, so a cache
    the estate rules DISPOSABLE (ledger addendum 132 — "delete the directory
    wholesale and everything refetches on demand") stays deletable: the lock
    files are inside the directory being deleted.

    Raises AppendLockTimeout if the lock is not obtained in ``timeout``
    seconds. It never proceeds unlocked — that would be the fault with extra
    steps.
    """
    key = os.path.abspath(os.fspath(path))
    depth = _held()
    if depth.get(key):
        # already ours: nest without re-acquiring, and do not release on exit
        depth[key] += 1
        try:
            yield
        finally:
            depth[key] -= 1
        return
    lock_path = key + ".rwlock"
    os.makedirs(os.path.dirname(lock_path) or ".", exist_ok=True)
    deadline = time.monotonic() + timeout
    with open(lock_path, "a+b") as lk:
        while True:
            try:
                _lock(lk)
                break
            except OSError:
                if time.monotonic() > deadline:
                    raise AppendLockTimeout(
                        f"no pair lock on {key} within {timeout}s; nothing read "
                        f"or written")
                time.sleep(poll)
        depth[key] = 1
        try:
            yield
        finally:
            depth[key] = 0
            _unlock(lk)
