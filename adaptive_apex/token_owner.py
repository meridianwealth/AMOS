"""Own what this process makes as its USER, not as BUILTIN\\Administrators (F274 / CL-1049).

THE GAP (R3). Five scheduled tasks run the estate (Loop Manager, Health Checker Nightly, Health Watcher, Nightly
Backup, Bridge), each `user=info logon=S4U runlevel=Limited`. Their processes own every object they make as
BUILTIN\\Administrators (S-1-5-32-544): measured 2026-12-03 on the newest 3,000 files under the live tree's `data/`,
2,979 owned by Administrators and the 21 an interactive session wrote owned by `info`. Python's `tempfile.mkdtemp`
(CPython >= 3.13, `os.mkdir(path, 0o700)`) gives a folder the protected DACL SYSTEM, Administrators, OWNER RIGHTS
and no ACE for the user, so a folder those processes make opens only for a token in which Administrators is ENABLED.
An ordinary session holds Administrators deny-only, so it can neither list, query nor remove such a folder: 13,521
were measured in the temp folder on 2026-12-03 (`tools/scratch_sweep.py`, CL-1041), and CL-664's sweep, which runs in
whichever process starts next, leaves every one it cannot read.

WHAT THIS DOES. `own_as_user` sets this process's default owner (the token's TokenOwner, the SID Windows writes as
the owner of every new object) to the token's own user SID, when it is anything else. Windows lets a token take its
own user SID as owner without privilege. A child process started afterwards gets a copy of this token, so it owns as
the user too (pinned by `tests/test_cl1049_token_owner.py`, on the real token, on every run including the nightly's).
It runs once, at `import adaptive_apex` (the package `__init__`), so every entry point a task starts, and one written
tomorrow, is covered without an edit to it; the result is on `LAST` and `adaptive_apex.TOKEN_OWNER`.

WHAT IT DOES NOT DO. It never raises: a refused or unreadable token is recorded (`refused`, `unknown`) and the
process carries on as before. It changes no ACL, no privilege, no integrity level, and nothing already made: the
folders already in the temp folder stay for the operator's elevated `scratch_sweep --apply`. It does nothing off
Windows (`unsupported`).
"""
from __future__ import annotations

import os
from typing import Callable, Dict, Optional

#: The result of the one call made at package import (`adaptive_apex/__init__.py`).
LAST: Dict[str, object] = {"state": "not-run"}

_TokenUser = 1
_TokenOwner = 4
_TOKEN_QUERY = 0x0008
_TOKEN_ADJUST_DEFAULT = 0x0080


def _api():
    import ctypes
    from ctypes import wintypes as W
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    a = ctypes.WinDLL("advapi32", use_last_error=True)
    k.GetCurrentProcess.restype = W.HANDLE
    k.CloseHandle.argtypes = [W.HANDLE]
    a.OpenProcessToken.argtypes = [W.HANDLE, W.DWORD, ctypes.POINTER(W.HANDLE)]
    a.OpenProcessToken.restype = W.BOOL
    a.GetTokenInformation.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD, ctypes.POINTER(W.DWORD)]
    a.GetTokenInformation.restype = W.BOOL
    a.SetTokenInformation.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD]
    a.SetTokenInformation.restype = W.BOOL
    a.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p, ctypes.POINTER(W.LPWSTR)]
    a.ConvertSidToStringSidW.restype = W.BOOL
    a.ConvertStringSidToSidW.argtypes = [W.LPCWSTR, ctypes.POINTER(ctypes.c_void_p)]
    a.ConvertStringSidToSidW.restype = W.BOOL
    a.GetNamedSecurityInfoW.argtypes = [W.LPCWSTR, ctypes.c_int, W.DWORD, ctypes.POINTER(ctypes.c_void_p),
                                        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                        ctypes.POINTER(ctypes.c_void_p)]
    a.GetNamedSecurityInfoW.restype = W.DWORD
    k.LocalFree.argtypes = [ctypes.c_void_p]
    return ctypes, W, k, a


def _sid_text(ctypes, W, k, a, psid) -> str:
    s = W.LPWSTR()
    if not a.ConvertSidToStringSidW(psid, ctypes.byref(s)):
        raise OSError(ctypes.get_last_error(), "ConvertSidToStringSidW")
    try:
        return s.value
    finally:
        k.LocalFree(s)


def _open_token(access: int):
    ctypes, W, k, a = _api()
    tok = W.HANDLE()
    if not a.OpenProcessToken(k.GetCurrentProcess(), access, ctypes.byref(tok)):
        raise OSError(ctypes.get_last_error(), "OpenProcessToken")
    return tok


def _info_sid(tok, cls: int) -> str:
    ctypes, W, k, a = _api()
    n = W.DWORD()
    a.GetTokenInformation(tok, cls, None, 0, ctypes.byref(n))
    buf = ctypes.create_string_buffer(max(n.value, 16))
    if not a.GetTokenInformation(tok, cls, buf, n, ctypes.byref(n)):
        raise OSError(ctypes.get_last_error(), "GetTokenInformation")
    # TOKEN_USER and TOKEN_OWNER both begin with the SID pointer.
    psid = ctypes.cast(buf, ctypes.POINTER(ctypes.c_void_p))[0]
    return _sid_text(ctypes, W, k, a, ctypes.c_void_p(psid))


def read_token() -> Dict[str, str]:
    """This process's token: its user SID and its default owner SID, as strings."""
    ctypes, W, k, a = _api()
    tok = _open_token(_TOKEN_QUERY)
    try:
        return {"user": _info_sid(tok, _TokenUser), "owner": _info_sid(tok, _TokenOwner)}
    finally:
        k.CloseHandle(tok)


def set_owner(sid: str) -> int:
    """Set this process's default owner to `sid`. Returns 0, or the Windows error code."""
    ctypes, W, k, a = _api()
    psid = ctypes.c_void_p()
    if not a.ConvertStringSidToSidW(sid, ctypes.byref(psid)):
        return ctypes.get_last_error()
    try:
        tok = _open_token(_TOKEN_QUERY | _TOKEN_ADJUST_DEFAULT)
    except OSError as e:
        k.LocalFree(psid)
        return e.errno or -1
    try:
        holder = ctypes.c_void_p(psid.value)          # TOKEN_OWNER { PSID Owner; }
        if not a.SetTokenInformation(tok, _TokenOwner, ctypes.byref(holder), ctypes.sizeof(holder)):
            return ctypes.get_last_error()
        return 0
    finally:
        k.CloseHandle(tok)
        k.LocalFree(psid)


def path_owner(path) -> str:
    """The owner SID of a file or folder (READ_CONTROL on it is needed)."""
    ctypes, W, k, a = _api()
    po, sd = ctypes.c_void_p(), ctypes.c_void_p()
    r = a.GetNamedSecurityInfoW(str(path), 1, 0x1, ctypes.byref(po), None, None, None, ctypes.byref(sd))
    if r:
        raise OSError(r, "GetNamedSecurityInfoW", str(path))
    try:
        return _sid_text(ctypes, W, k, a, po)
    finally:
        k.LocalFree(sd)


def own_as_user(*, read: Optional[Callable[[], Dict[str, str]]] = None,
                set_owner: Optional[Callable[[str], int]] = None) -> Dict[str, object]:
    """Make this process own what it makes as its user. Never raises. Returns, and stores on `LAST`:
    `unsupported` (not Windows), `unknown` (the token could not be read), `unchanged` (already the user),
    `set` (changed, with `was`), or `refused` (with the Windows `error`). Only a call on the real token is stored."""
    global LAST
    injected = read is not None
    if not injected and os.name != "nt":
        res: Dict[str, object] = {"state": "unsupported"}
    else:
        read = read or read_token
        set_owner = set_owner or globals()["set_owner"]
        try:
            t = read()
        except Exception as e:                       # noqa: BLE001 - recorded, never raised
            res = {"state": "unknown", "error": repr(e)}
        else:
            if t["owner"] == t["user"]:
                res = {"state": "unchanged", "now": t["owner"]}
            else:
                try:
                    err = set_owner(t["user"])
                except Exception as e:               # noqa: BLE001 - recorded, never raised
                    err = repr(e)
                if err == 0:
                    try:
                        now = read()["owner"]
                    except Exception:                # noqa: BLE001
                        now = t["user"]
                    res = {"state": "set" if now == t["user"] else "refused", "was": t["owner"], "now": now}
                    if now != t["user"]:
                        res["error"] = "owner unchanged after a successful set"
                else:
                    res = {"state": "refused", "was": t["owner"], "now": t["owner"], "error": err}
    if not injected:
        LAST = res                                    # a planted reading never overwrites the real record
    return res
