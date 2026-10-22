"""Replace a small file whole, on Windows, while other processes read it.

**THE GAP, NAMED BEFORE THE BUILD (R3).** F52 / CL-153. The run-room
executor rewrote its heartbeat and its command map every 5 s with
`tmp` + `os.replace`. On Windows `os.replace` is `MoveFileExW`, which by the
file-system spec (A, MS-FSA 2.1.5.14.11, "If ... TargetLink.File.OpenList
contains an Open ... the operation MUST be failed with STATUS_ACCESS_DENIED")
refuses whenever ANY handle is open on the destination, whatever its share
mode. Both files are git-tracked, so every `git status` / `git diff` by any of
the sessions in this tree hashes them: measured here (D,
`scripts/mc_f52_executor_writes.py` arm A) a concurrent `git hash-object`
loop failed 16 of 3,191 replaces (0.5%) with exactly the
`PermissionError(13, 'Access is denied')` the daemon logged. The executor
had no retry, so one collision aborted a whole poll; the log recorded
`repr(exc)`, which drops the path and the WinError, so nobody could say
WHICH file was refused (the cluster's own open question).

**WHAT THIS DOES.**
  1. Renames with POSIX semantics first (`SetFileInformationByHandle`,
     `FileRenameInfoEx`, REPLACE_IF_EXISTS | POSIX_SEMANTICS) — the
     primitive Git adopted in 2024 (B, git commit 391bceae) and Rust std in
     1.85 (B, rust-lang/rust#131072): it replaces a destination held open by
     a reader that shares DELETE, which modern Git does. Falls back to
     `os.replace` where the class is unsupported.
  2. Retries a sharing refusal (WinError 5 or 32, or a bare errno 13) on a
     SHORT FIXED schedule, then raises. `RETRY_DELAYS_S` is Git's own
     0/1/10/20/40 ms (B, git-for-windows compat/mingw.c `delay[]`) extended
     by two doublings to 80 and 160 ms (chosen a priori: the measured worst
     contention window here is 33 ms, D, arm E6 of the gate, so the budget
     is ~10x it and still under a tenth of the 5 s poll).
  3. Names the failure in words: `describe(exc)` keeps the class, the
     WinError and both paths that `repr` throws away.

**THE CONTRARY SOURCE, AND WHY THE RETRY IS BOUNDED.** graceful-fs (B,
commit 90a96bc) deliberately FAILS FAST when the destination exists,
because the refusal may be a real permission fault, not a race; Go's
maintainers declined share-delete-by-default (B, golang/go#32088). So the
retry is short, every retry is COUNTED and returned to the caller, and an
exhausted budget raises `ReplaceRefused` with the path — a genuine denial
still surfaces, it is only no longer confused with a 2 ms race.

**WHAT IT DOES NOT DO.** ~~It does not fsync (crash ordering of rename vs data
is file-system-specific, A, Pillai et al. OSDI 2014 — a different fault).~~
*(Struck 2026-10-20, F98 / CL-336: that different fault is now this module's.
The whole-file writers flush the temp's data before the rename and the
directory after it — see `FSYNC_BEFORE_RENAME`. `replace` itself still only
renames: a caller that fills its own temp owns that temp's flush.)*
It does not make a reader that opens with Python's plain `open()` stop
blocking the POSIX rename (WinError 32): only a reader-side opener with
FILE_SHARE_DELETE does that (B, CPython #90161, eryksun), and the readers
are not this module's. The retry covers them.
*(Dated note 2026-10-22, CL-351: the retry does NOT cover them for a large
file — measured here, one plain read of an 8.6 MB cache CSV holds it 443 ms
against the 311 ms budget. A set whose caller cannot afford to raise and
must not write in place is published with `write_texts(...,
if_refused="defer")`, a redo journal that leaves the set pending until a
later recovery applies it; `holders` names the process a refusal waited on.)*
"""
from __future__ import annotations

import errno
import os
import time
from typing import Callable, Optional

#: Git's schedule (B) + two doublings (a priori, ~10x the measured 33 ms
#: worst window). Seven attempts, 311 ms of sleeping at most.
RETRY_DELAYS_S = (0.0, 0.001, 0.010, 0.020, 0.040, 0.080, 0.160)

#: The Win32 errors a concurrent reader produces: ACCESS_DENIED (MoveFileExW
#: onto an open destination) and SHARING_VIOLATION (POSIX rename onto a
#: destination opened without FILE_SHARE_DELETE). Measured, both, here.
SHARING_WINERRORS = (5, 32)


class ReplaceRefused(OSError):
    """The budget ran out. Carries what `repr` loses: the paths, the
    WinError, how many attempts were made."""

    def __init__(self, src: str, dst: str, last: BaseException, attempts: int):
        self.src, self.dst, self.last, self.attempts = src, dst, last, attempts
        super().__init__(getattr(last, "errno", None) or errno.EACCES,
                         f"replace refused after {attempts} attempt(s): "
                         f"{describe(last)}")


def describe(exc: BaseException) -> str:
    """One line that names the failing file. `repr(PermissionError)` is
    `PermissionError(13, 'Access is denied')` — no path, no WinError; this
    keeps both (the defect the executor's log had)."""
    if isinstance(exc, ReplaceRefused):
        return str(exc.args[1]) if len(exc.args) > 1 else str(exc)
    if isinstance(exc, OSError):
        parts = [type(exc).__name__]
        if getattr(exc, "winerror", None) is not None:
            parts.append(f"[WinError {exc.winerror}]")
        elif exc.errno is not None:
            parts.append(f"[Errno {exc.errno}]")
        parts.append(str(exc.strerror or "").strip() or str(exc))
        line = " ".join(parts)
        if exc.filename is not None:
            line += f": {exc.filename!r}"
            if exc.filename2 is not None:
                line += f" -> {exc.filename2!r}"
        return line
    return f"{type(exc).__name__}: {exc}"


def is_sharing_refusal(exc: BaseException) -> bool:
    """A refusal a concurrent reader explains. A WinError outside 5/32 (a
    missing directory, a full disk) is NOT retried."""
    if not isinstance(exc, PermissionError):
        return False
    we = getattr(exc, "winerror", None)
    return we is None or we in SHARING_WINERRORS


# ------------------------------------------------------------- primitive
_POSIX_UNSUPPORTED = (1, 50, 87, 124)   # INVALID_FUNCTION, NOT_SUPPORTED,
                                        # INVALID_PARAMETER, INVALID_LEVEL

if os.name == "nt":                      # pragma: no cover - platform branch
    import ctypes
    import ctypes.wintypes as _w

    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _k32.CreateFileW.restype = _w.HANDLE
    _k32.CreateFileW.argtypes = [_w.LPCWSTR, _w.DWORD, _w.DWORD, _w.LPVOID,
                                 _w.DWORD, _w.DWORD, _w.HANDLE]
    _k32.SetFileInformationByHandle.restype = _w.BOOL
    _k32.SetFileInformationByHandle.argtypes = [_w.HANDLE, ctypes.c_int,
                                                _w.LPVOID, _w.DWORD]
    _k32.CloseHandle.argtypes = [_w.HANDLE]
    _INVALID = _w.HANDLE(-1).value
    _DELETE, _SYNCHRONIZE = 0x00010000, 0x00100000
    _SHARE_ALL = 0x1 | 0x2 | 0x4
    _OPEN_EXISTING = 3
    _FILE_RENAME_INFO_EX = 22
    _REPLACE_IF_EXISTS, _POSIX_SEMANTICS = 0x1, 0x2

    def _posix_rename(src: str, dst: str) -> None:
        """Raise OSError (with winerror) on refusal; NotImplementedError when
        the volume or the build does not support the class."""
        src, dst = os.path.abspath(src), os.path.abspath(dst)
        h = _k32.CreateFileW(src, _DELETE | _SYNCHRONIZE, _SHARE_ALL, None,
                             _OPEN_EXISTING, 0, None)
        if h == _INVALID or h is None:
            err = ctypes.get_last_error()
            raise OSError(None, ctypes.FormatError(err).strip(), src, err, dst)

        class _Info(ctypes.Structure):
            _fields_ = [("Flags", _w.DWORD), ("Root", _w.HANDLE),
                        ("Len", _w.DWORD),
                        ("Name", ctypes.c_wchar * (len(dst) + 1))]

        info = _Info(_REPLACE_IF_EXISTS | _POSIX_SEMANTICS, None,
                     len(dst) * 2, dst)
        try:
            ok = _k32.SetFileInformationByHandle(
                h, _FILE_RENAME_INFO_EX, ctypes.byref(info),
                ctypes.sizeof(info))
            err = 0 if ok else ctypes.get_last_error()
        finally:
            _k32.CloseHandle(h)
        if err in _POSIX_UNSUPPORTED:
            raise NotImplementedError(err)
        if err:
            raise OSError(None, ctypes.FormatError(err).strip(), src, err, dst)
else:                                    # pragma: no cover - platform branch
    def _posix_rename(src: str, dst: str) -> None:
        os.replace(src, dst)             # rename(2) is POSIX already


_posix_ok = [os.name == "nt"]


def _rename_once(src: str, dst: str) -> None:
    if _posix_ok[0]:
        try:
            _posix_rename(src, dst)
            return
        except NotImplementedError:
            _posix_ok[0] = False         # remembered: never re-probed
    os.replace(src, dst)


def replace(src: str, dst: str, *,
            delays: tuple = RETRY_DELAYS_S,
            sleep: Callable[[float], None] = time.sleep,
            rename: Optional[Callable[[str, str], None]] = None) -> int:
    """Move `src` over `dst`. Returns the number of RETRIES it took (0 on
    the first try). A sharing refusal is retried on `delays`; anything else
    raises at once; an exhausted budget raises `ReplaceRefused`."""
    rename = rename or _rename_once
    last: Optional[BaseException] = None
    for i, d in enumerate(delays):
        if d:
            sleep(d)
        try:
            rename(src, dst)
            return i
        except OSError as exc:
            if not is_sharing_refusal(exc):
                raise
            last = exc
    raise ReplaceRefused(src, dst, last, len(delays))


def open_shared(path: str, encoding: str = "utf-8", *, newline=None,
                binary: bool = False, errors=None):
    """Open `path` for READING with FILE_SHARE_DELETE, so a writer's POSIX
    rename can replace it mid-read (the reader keeps the old content; B,
    CPython #90161, eryksun's recipe: CreateFileW + msvcrt.open_osfhandle;
    Mercurial's posixfile does the same). Python's plain `open()` cannot ask
    for that share (B, CPython #59449, open since 2012), and MEASURED here a
    plain-open reader looping at full duty lost 35 of 42 writes even with
    the retry (gate arm C, first run) — retry cannot outwait a reader that
    never lets go; sharing delete removes the conflict instead. Raises
    FileNotFoundError / OSError like `open`.

    `newline`, `errors` and `binary` (CL-351, 2026-10-22) carry `open`'s own meaning,
    so a reader moved here reads exactly the text or bytes it read before:
    `newline=""` for a `csv` reader that asked for it, `binary=True` for
    `read_bytes`."""
    if os.name != "nt":                  # pragma: no cover - platform branch
        if binary:
            return open(path, "rb")
        return open(path, encoding=encoding, newline=newline, errors=errors)
    import msvcrt
    h = _k32.CreateFileW(os.path.abspath(path), 0x80000000, _SHARE_ALL, None,
                         _OPEN_EXISTING, 0, None)
    if h == _INVALID or h is None:
        err = ctypes.get_last_error()
        if err in (2, 3):
            raise FileNotFoundError(errno.ENOENT, "No such file", path)
        raise OSError(None, ctypes.FormatError(err).strip(), path, err)
    try:
        fd = msvcrt.open_osfhandle(h, os.O_RDONLY | (os.O_BINARY if binary else 0))
    except Exception:
        _k32.CloseHandle(h)
        raise
    if binary:
        return open(fd, "rb")
    return open(fd, encoding=encoding, newline=newline, errors=errors)



def read_shared_text(path, encoding: str = "utf-8", *, newline=None) -> str:
    """`Path(path).read_text(encoding=...)` through `open_shared` — the same
    text, without blocking a writer's rename while it reads (CL-351)."""
    with open_shared(os.fspath(path), encoding, newline=newline) as fh:
        return fh.read()


def read_shared_bytes(path) -> bytes:
    """`Path(path).read_bytes()` through `open_shared` (CL-351)."""
    with open_shared(os.fspath(path), binary=True) as fh:
        return fh.read()


# ---------------------------------------------------- whole-file writes
# F98 / CL-336 (2026-10-20). Every whole-file store write a standing loop
# makes goes through ONE of the three writers below, so a restart's tree kill
# (`scripts/daemon_manager.py` `_kill`, `taskkill /PID /T /F`), a crash or a
# power loss leaves the OLD store or the NEW one, never a torn or empty one.
#
# MEASURED on this machine (`scripts/mc_f98_store_writes.py`, real processes,
# the manager's own kill): an in-place `open(p, "w")` + `json.dump` killed
# after its open reads EMPTY and killed before its close reads TORN; a
# `Path.write_text` of a string built in full beforehand, killed after its
# open, reads EMPTY — `open` truncates before the first byte is written, so
# "the string is pre-built" does not make an in-place write kill-safe; the
# temp-then-rename writer read OLD before its rename and NEW after it at
# every kill point and in every timed trial.
#
# DURABILITY, NOT ONLY ATOMICITY (R-F98-1, self-resolved, PROVISIONAL). A
# rename is atomic, but on a journaling file system the data written before
# it is not ordered before it (A, Pillai et al., OSDI 2014, "All File
# Systems Are Not Created Equal"); NTFS journals metadata only and documents
# no data-before-rename ordering (A, Microsoft). So the temp's data is
# flushed (`os.fsync`, which is `FlushFileBuffers` on Windows) BEFORE the
# rename, as python-atomicwrites and rust-atomicwrites do (B), and the
# directory is flushed after it, best-effort (`_flush_dir`). Whether the
# directory flush is NEEDED on NTFS is unknown without a power-cut rig
# (experiment E2 of the research note); it costs about 0.1 ms, so it is done.
# Measured cost of the data flush here: about 1 ms a small file.
#: Whether whole-file writes flush data before the rename. One switch, so the
#: provisional R-F98-1 reverts in one word if it is ruled against.
FSYNC_BEFORE_RENAME = True


def _flush_dir(directory: str) -> bool:
    """Flush a directory's metadata (the rename) to disk. Windows: open the
    directory with GENERIC_WRITE and FILE_FLAG_BACKUP_SEMANTICS and call
    FlushFileBuffers (works without elevation, measured); POSIX: fsync the
    directory's descriptor. BEST-EFFORT: a refusal returns False and the
    write stands — the rename has already happened, and a durable-name
    failure must not turn a completed write into a raised one."""
    try:
        if os.name == "nt":                  # pragma: no cover - platform branch
            h = _k32.CreateFileW(os.path.abspath(directory or "."),
                                 0x40000000, _SHARE_ALL, None, _OPEN_EXISTING,
                                 0x02000000, None)
            if h == _INVALID or h is None:
                return False
            try:
                _k32.FlushFileBuffers.argtypes = [_w.HANDLE]
                return bool(_k32.FlushFileBuffers(h))
            finally:
                _k32.CloseHandle(h)
        fd = os.open(directory or ".", os.O_RDONLY)
        try:
            os.fsync(fd)
            return True
        finally:
            os.close(fd)
    except OSError:
        return False


#: `_write_whole`'s return when `if_refused="in_place"` had to write in place.
FELL_BACK_IN_PLACE = -1


def _write_whole(path: str, fill, *, binary: bool, encoding: str = "utf-8",
                 newline=None, fsync: Optional[bool] = None,
                 if_refused: str = "raise", **kw) -> int:
    """The one whole-file route: a temp PRIVATE to this process (two writers
    sharing one `.tmp` was the 2026-09-19 'Permission denied' line —
    reproduced, F52 gate arm E5) in the destination's own directory, filled
    by `fill(fh)`, flushed, renamed by `replace`, the directory flushed.
    Any failure removes the temp and raises; the destination is untouched
    until the rename. Returns the rename's retries.

    `if_refused="in_place"` (R-F98-2, self-resolved, PROVISIONAL): for a
    writer whose FAILURE to write is worse than a torn write — a kill switch
    being set — a rename still refused after the whole retry budget (a
    reader holding the file open past ~311 ms) writes the destination in
    place instead, exactly as before F98, and returns `FELL_BACK_IN_PLACE`.
    Every other writer raises `ReplaceRefused` and leaves the old store."""
    if if_refused not in ("raise", "in_place"):
        raise ValueError(f"if_refused={if_refused!r}")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    do_sync = FSYNC_BEFORE_RENAME if fsync is None else fsync

    def _open(p):
        return open(p, "wb") if binary else open(p, "w", encoding=encoding, newline=newline)

    try:
        with _open(tmp) as fh:
            fill(fh)
            if do_sync:
                fh.flush()
                os.fsync(fh.fileno())
        try:
            retries = replace(tmp, path, **kw)
        except ReplaceRefused:
            if if_refused != "in_place":
                raise
            with _open(path) as fh:
                fill(fh)
                if do_sync:
                    fh.flush()
                    os.fsync(fh.fileno())
            os.remove(tmp)
            return FELL_BACK_IN_PLACE
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    if do_sync:
        _flush_dir(os.path.dirname(os.path.abspath(path)))
    return retries


def write_text(path, text: str, *, encoding: str = "utf-8", newline=None,
               fsync: Optional[bool] = None, **kw) -> int:
    """`Path(path).write_text(text, encoding=...)`, kill-safe. The temp is
    opened in TEXT mode with the same `newline` handling, so the bytes on
    disk are those `write_text` would have written (on Windows a newline is
    written as CRLF either way) — pinned by test."""
    return _write_whole(os.fspath(path), lambda fh: fh.write(text),
                        binary=False, encoding=encoding, newline=newline,
                        fsync=fsync, **kw)


def write_texts(items, *, encoding: str = "utf-8", newline=None,
                fsync: Optional[bool] = None, if_refused: str = "raise",
                **kw) -> int:
    """Publish SEVERAL text files as nearly one act: every temp is written
    and flushed FIRST, then the renames run back to back in the order given.
    `items` is a sequence of (path, text). Returns the total retries, or
    `FELL_BACK_IN_PLACE` if any file had to be written in place.

    No file system offers an atomic rename of two files, so a kill BETWEEN
    the renames leaves the earlier files new and the later ones old — each
    file whole, the set mixed. Building every temp first shrinks that window
    from the time to write a file to the time between two renames (measured
    by the F98 gate's pause arm); a caller that must detect a mixed set
    carries a digest of the first file in the last (the cache sidecar's
    `content_digest` does). On any failure before the first rename every
    temp is removed and nothing is published.

    `if_refused="defer"` (CL-351, R-CL351-1, self-resolved, PROVISIONAL) never
    writes in place: the set goes through a redo journal and a refused rename
    leaves it COMMITTED and pending, returning `DEFERRED` — see the block
    above `_write_texts_deferred`. The caller must hold the set's lock."""
    if if_refused == "defer":
        return _write_texts_deferred(items, encoding=encoding, newline=newline,
                                     fsync=fsync, **kw)
    if if_refused not in ("raise", "in_place"):
        raise ValueError(f"if_refused={if_refused!r}")
    do_sync = FSYNC_BEFORE_RENAME if fsync is None else fsync
    staged = []
    try:
        for path, text in items:
            path = os.fspath(path)
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            tmp = f"{path}.{os.getpid()}.tmp"
            staged.append((path, tmp, text))
            with open(tmp, "w", encoding=encoding, newline=newline) as fh:
                fh.write(text)
                if do_sync:
                    fh.flush()
                    os.fsync(fh.fileno())
    except BaseException:
        for _, tmp, _ in staged:
            try:
                os.remove(tmp)
            except OSError:
                pass
        raise
    total, fell_back = 0, False
    for i, (path, tmp, text) in enumerate(staged):
        try:
            total += replace(tmp, path, **kw)
        except ReplaceRefused:
            if if_refused != "in_place":
                for _, t, _ in staged[i:]:
                    try:
                        os.remove(t)
                    except OSError:
                        pass
                raise
            with open(path, "w", encoding=encoding, newline=newline) as fh:
                fh.write(text)
                if do_sync:
                    fh.flush()
                    os.fsync(fh.fileno())
            os.remove(tmp)
            fell_back = True
        except BaseException:
            for _, t, _ in staged[i:]:
                try:
                    os.remove(t)
                except OSError:
                    pass
            raise
    if do_sync:
        for d in sorted({os.path.dirname(os.path.abspath(p)) for p, _, _ in staged}):
            _flush_dir(d)
    return FELL_BACK_IN_PLACE if fell_back else total


def write_bytes(path, data: bytes, *, fsync: Optional[bool] = None,
                **kw) -> int:
    """`Path(path).write_bytes(data)`, kill-safe."""
    return _write_whole(os.fspath(path), lambda fh: fh.write(data),
                        binary=True, fsync=fsync, **kw)


def write_json(path: str, obj, *, indent=None, ensure_ascii=True,
               fsync: Optional[bool] = None, **kw) -> int:
    """Write `obj` to `path` whole, kill-safe (see `_write_whole`). Returns
    retries. The bytes are those of `json.dump(obj, open(path, "w"))` with
    the same arguments — the tester's stations' identity is pinned by
    `tests/test_f97_book_retired.py`."""
    import json
    return _write_whole(os.fspath(path),
                        lambda fh: json.dump(obj, fh, indent=indent,
                                             ensure_ascii=ensure_ascii),
                        binary=False, fsync=fsync, **kw)


# ------------------------------------------------- a deferred set (CL-351)
# F98's second row, CL-351 (2026-10-22). `write_texts` with
# `if_refused="in_place"` (R-F98-2) wrote the cache pair IN PLACE whenever a
# reader held the CSV past the retry budget — and MEASURED here a single plain
# read of the largest cache file holds it 443 ms against a 311 ms budget, so
# the fallback is reached in normal running, not only under the gate's stress
# arm, and an in-place write is exactly what a restart's kill tears.
#
# `if_refused="defer"` never writes in place. It is a small REDO JOURNAL:
#   1. every earlier pending of the set is removed (it is superseded);
#   2. each file is staged WHOLE under `<file>.pending`, in the order given,
#      by the kill-safe writer above (temp, flush, rename) — so a pending
#      file is never torn: it exists whole or not at all;
#   3. the pendings are renamed over their files in the same order. A rename
#      still refused after the budget STOPS there: that pending and every
#      later one stay, and the call returns `DEFERRED`.
# THE COMMIT RECORD IS THE LAST FILE'S PENDING. Staging runs in order and
# applying runs in order, so the pendings present after any kill are a
# PREFIX of the set (staging was cut: uncommitted, nothing live has moved)
# or a SUFFIX ending at the last file (applying was cut: committed). The two
# overlap only when all are present, which is committed. `recover_set`
# reads that and applies or discards (A: Prabhakaran et al., SOSP 2005, and
# Chidambaram et al., SOSP 2013 — a transaction is replayed only once its
# commit record is whole; SQLite's own corruption guide, A, is why the
# journal is never the ONLY guard: the cache's caller checks the sidecar's
# digest against the CSV as well, so a deleted journal is detected, not
# trusted).
#
# The caller MUST hold a lock that serialises every writer and every
# recovering reader of the set (the cache's `pair_lock`): the pending names
# are deterministic, which is safe only under that lock.
DEFERRED = -2
PENDING_SUFFIX = ".pending"


def pending_path(path) -> str:
    """Where a deferred set stages `path`."""
    return os.fspath(path) + PENDING_SUFFIX


def _remove_quiet(p: str) -> bool:
    try:
        os.remove(p)
        return True
    except FileNotFoundError:
        return False


def pending_state(paths) -> str:
    """CLEAN (no pending), COMMITTED (the last file's pending exists) or
    UNCOMMITTED (some earlier pending exists without it)."""
    paths = [os.fspath(p) for p in paths]
    have = [os.path.exists(pending_path(p)) for p in paths]
    if not any(have):
        return "CLEAN"
    return "COMMITTED" if have[-1] else "UNCOMMITTED"


def recover_set(paths, **kw) -> dict:
    """Finish or discard a set a kill or a refusal left pending. Returns
    {"state", "applied", "discarded", "refused"}: an UNCOMMITTED set's
    pendings are removed (nothing live had moved); a COMMITTED set's are
    renamed over their files in order, stopping at a rename still refused
    (`refused` names it; the pendings stay, for the next recovery)."""
    paths = [os.fspath(p) for p in paths]
    state = pending_state(paths)
    out = {"state": state, "applied": [], "discarded": [], "refused": None}
    if state == "UNCOMMITTED":
        for p in paths:
            if _remove_quiet(pending_path(p)):
                out["discarded"].append(p)
    elif state == "COMMITTED":
        for p in paths:
            pp = pending_path(p)
            if not os.path.exists(pp):
                continue
            try:
                replace(pp, p, **kw)
            except ReplaceRefused as exc:
                out["refused"] = {"path": p, "error": describe(exc)}
                break
            out["applied"].append(p)
        if out["applied"]:
            for d in sorted({os.path.dirname(os.path.abspath(p)) for p in out["applied"]}):
                _flush_dir(d)
    return out


def _write_texts_deferred(items, *, encoding, newline, fsync, **kw) -> int:
    """`write_texts(..., if_refused="defer")` — see the block comment above."""
    items = [(os.fspath(p), t) for p, t in items]
    paths = [p for p, _ in items]
    # 1. a set left pending by an earlier call is finished where it can be
    # (so the live files are never left mixed by THIS call's clean-up), then
    # whatever is left of it is removed LAST FILE FIRST: removing the commit
    # record first makes the rest UNCOMMITTED, so a kill mid-clean-up can
    # never leave a stale commit record that a recovery would apply.
    recover_set(paths, **kw)
    for p in reversed(paths):
        _remove_quiet(pending_path(p))
    # 2. stage, in order; each pending whole or absent
    try:
        for p, text in items:
            _write_whole(pending_path(p), lambda fh, t=text: fh.write(t),
                         binary=False, encoding=encoding, newline=newline,
                         fsync=fsync)
    except BaseException:
        for p in reversed(paths):
            _remove_quiet(pending_path(p))
        raise
    # 3. apply, in order; a refusal leaves the committed suffix pending
    total = 0
    applied = []
    for p in paths:
        try:
            total += replace(pending_path(p), p, **kw)
        except ReplaceRefused:
            for d in sorted({os.path.dirname(os.path.abspath(a)) for a in applied}):
                _flush_dir(d)
            return DEFERRED
        applied.append(p)
    do_sync = FSYNC_BEFORE_RENAME if fsync is None else fsync
    if do_sync:
        for d in sorted({os.path.dirname(os.path.abspath(p)) for p in paths}):
            _flush_dir(d)
    return total


def holders(path) -> list:
    """Which processes hold `path` open, by the Windows Restart Manager
    (`RmStartSession`, `RmRegisterResources`, `RmGetList`, `RmEndSession`;
    A, Microsoft documentation — the API built to answer exactly "who has
    this file open"). One {"pid", "app"} per holder. BEST-EFFORT: [] where
    the API is unavailable or refuses, never raises — it names a refusal's
    cause for the record and decides nothing."""
    if os.name != "nt":                      # pragma: no cover - platform branch
        return []
    try:
        rm = ctypes.WinDLL("rstrtmgr", use_last_error=True)

        class _FT(ctypes.Structure):
            _fields_ = [("lo", _w.DWORD), ("hi", _w.DWORD)]

        class _UP(ctypes.Structure):
            _fields_ = [("dwProcessId", _w.DWORD), ("ProcessStartTime", _FT)]

        class _PI(ctypes.Structure):
            _fields_ = [("Process", _UP), ("strAppName", ctypes.c_wchar * 256),
                        ("strServiceShortName", ctypes.c_wchar * 64),
                        ("ApplicationType", ctypes.c_int), ("AppStatus", _w.ULONG),
                        ("TSSessionId", _w.DWORD), ("bRestartable", _w.BOOL)]

        sess = _w.DWORD()
        key = ctypes.create_unicode_buffer(64)
        if rm.RmStartSession(ctypes.byref(sess), 0, key):
            return []
        try:
            files = (ctypes.c_wchar_p * 1)(os.path.abspath(os.fspath(path)))
            if rm.RmRegisterResources(sess, 1, files, 0, None, 0, None):
                return []
            need, have, reasons = _w.UINT(0), _w.UINT(0), _w.DWORD()
            rc = rm.RmGetList(sess, ctypes.byref(need), ctypes.byref(have), None,
                              ctypes.byref(reasons))
            if rc not in (0, 234) or not need.value:     # 234: ERROR_MORE_DATA
                return []
            buf = (_PI * need.value)()
            have.value = need.value
            if rm.RmGetList(sess, ctypes.byref(need), ctypes.byref(have), buf,
                            ctypes.byref(reasons)):
                return []
            return [{"pid": int(buf[i].Process.dwProcessId), "app": buf[i].strAppName}
                    for i in range(have.value)]
        finally:
            rm.RmEndSession(sess)
    except Exception:                        # noqa: BLE001 - best-effort record
        return []
