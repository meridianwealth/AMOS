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

**WHAT IT DOES NOT DO.** It does not fsync (crash ordering of rename vs data
is file-system-specific, A, Pillai et al. OSDI 2014 — a different fault).
It does not make a reader that opens with Python's plain `open()` stop
blocking the POSIX rename (WinError 32): only a reader-side opener with
FILE_SHARE_DELETE does that (B, CPython #90161, eryksun), and the readers
are not this module's. The retry covers them.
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


def open_shared(path: str, encoding: str = "utf-8"):
    """Open `path` for READING with FILE_SHARE_DELETE, so a writer's POSIX
    rename can replace it mid-read (the reader keeps the old content; B,
    CPython #90161, eryksun's recipe: CreateFileW + msvcrt.open_osfhandle;
    Mercurial's posixfile does the same). Python's plain `open()` cannot ask
    for that share (B, CPython #59449, open since 2012), and MEASURED here a
    plain-open reader looping at full duty lost 35 of 42 writes even with
    the retry (gate arm C, first run) — retry cannot outwait a reader that
    never lets go; sharing delete removes the conflict instead. Raises
    FileNotFoundError / OSError like `open`."""
    if os.name != "nt":                  # pragma: no cover - platform branch
        return open(path, encoding=encoding)
    import msvcrt
    h = _k32.CreateFileW(os.path.abspath(path), 0x80000000, _SHARE_ALL, None,
                         _OPEN_EXISTING, 0, None)
    if h == _INVALID or h is None:
        err = ctypes.get_last_error()
        if err in (2, 3):
            raise FileNotFoundError(errno.ENOENT, "No such file", path)
        raise OSError(None, ctypes.FormatError(err).strip(), path, err)
    try:
        fd = msvcrt.open_osfhandle(h, os.O_RDONLY)
    except Exception:
        _k32.CloseHandle(h)
        raise
    return open(fd, encoding=encoding)


def write_json(path: str, obj, *, indent=None, ensure_ascii=True,
               **kw) -> int:
    """Write `obj` to `path` whole: a temp file PRIVATE to this process
    (two writers sharing one `.tmp` was the 2026-09-19 'Permission denied'
    line — reproduced, gate arm E5), then `replace`. Returns retries."""
    import json
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, indent=indent, ensure_ascii=ensure_ascii)
        return replace(tmp, path, **kw)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
