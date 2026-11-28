"""The BUILD SANDBOX's seal: run a process at Windows LOW integrity (F149 / CL-616, RP-BUILD-1).

THE GAP (R3). RP-BUILD-1 replays a real fix with a model that holds write and shell tools. Permission rules cannot
seal that: a shell runs Python, and Python writes anywhere the user can. Hussain ruled the sandbox first,
break-tested, "so a model with write and shell tools cannot touch the live tree" (dated note under addendum 1174).

THE SEAL. Windows Mandatory Integrity Control (Microsoft's documentation of its own OS: "Mandatory Integrity
Control", "Designing Applications to Run at a Low Integrity Level"): every object carries an integrity label, an
unlabeled object is treated as MEDIUM with No-Write-Up, and a process at LOW integrity cannot write to an object
above its own level, whatever the object's ACL grants. The user's files, the live tree and the vault are MEDIUM.
So a LOW process, and every child it starts (a token's level is inherited), can write only where an object is
labelled LOW: the sandbox folder this module labels, and the profile's AppData\\LocalLow.

`label_low` labels a folder LOW (an owner may lower a label without admin). `run_low` starts a command at LOW
integrity from a duplicate of this process's own token (CreateProcessAsUserW, the documented route for a medium
process; no privilege needed for a token derived from one's own), waits for it, and returns its exit code and output.
Output goes through files in the sandbox, which a LOW process can write.

Windows only. Nothing here is imported by a standing loop. The break test is scripts/mc_build_sandbox.py.
"""
from __future__ import annotations

import ctypes
import os
import subprocess
from ctypes import wintypes
from typing import Dict, Optional, Sequence

LOW_SID = "S-1-16-4096"

_TOKEN_DUPLICATE = 0x0002
_TOKEN_QUERY = 0x0008
_TOKEN_ASSIGN_PRIMARY = 0x0001
_TOKEN_ADJUST_DEFAULT = 0x0080
_TOKEN_ADJUST_SESSIONID = 0x0100
_MAXIMUM_ALLOWED = 0x02000000
_SecurityImpersonation = 2
_TokenPrimary = 1
_TokenIntegrityLevel = 25
_SE_GROUP_INTEGRITY = 0x00000020
_CREATE_NO_WINDOW = 0x08000000
_CREATE_UNICODE_ENVIRONMENT = 0x00000400
_STARTF_USESTDHANDLES = 0x00000100
_INFINITE = 0xFFFFFFFF


class _SID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", wintypes.DWORD)]


class _TOKEN_MANDATORY_LABEL(ctypes.Structure):
    _fields_ = [("Label", _SID_AND_ATTRIBUTES)]


class _STARTUPINFO(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("lpReserved", wintypes.LPWSTR), ("lpDesktop", wintypes.LPWSTR),
                ("lpTitle", wintypes.LPWSTR), ("dwX", wintypes.DWORD), ("dwY", wintypes.DWORD),
                ("dwXSize", wintypes.DWORD), ("dwYSize", wintypes.DWORD), ("dwXCountChars", wintypes.DWORD),
                ("dwYCountChars", wintypes.DWORD), ("dwFillAttribute", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("wShowWindow", wintypes.WORD), ("cbReserved2", wintypes.WORD),
                ("lpReserved2", ctypes.c_void_p), ("hStdInput", wintypes.HANDLE),
                ("hStdOutput", wintypes.HANDLE), ("hStdError", wintypes.HANDLE)]


class _PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [("hProcess", wintypes.HANDLE), ("hThread", wintypes.HANDLE),
                ("dwProcessId", wintypes.DWORD), ("dwThreadId", wintypes.DWORD)]


class SandboxError(RuntimeError):
    """The sandbox could not be set up; nothing was run."""


def label_low(path: str) -> None:
    """Label `path` (a folder, inherited by everything under it) LOW, so a LOW process may write there."""
    r = subprocess.run(["icacls", path, "/setintegritylevel", "(OI)(CI)low"], capture_output=True, text=True)
    if r.returncode != 0:
        raise SandboxError(f"icacls could not label {path} low: {r.stdout.strip()} {r.stderr.strip()}")


def _env_block(env: Dict[str, str]) -> ctypes.Array:
    s = "".join(f"{k}={v}\0" for k, v in sorted(env.items())) + "\0"
    return ctypes.create_unicode_buffer(s, len(s))


def run_low(argv: Sequence[str], *, cwd: str, out_dir: str, env: Optional[Dict[str, str]] = None,
            timeout_s: int = 3600) -> dict:
    """Run `argv` at LOW integrity in `cwd`. stdout and stderr go to files under `out_dir` (which must be labelled
    LOW). Returns {"returncode", "stdout", "stderr"}. Raises SandboxError when the LOW process cannot be made."""
    if os.name != "nt":                                       # pragma: no cover
        raise SandboxError("the LOW integrity seal is Windows only")
    k32, adv = ctypes.WinDLL("kernel32", use_last_error=True), ctypes.WinDLL("advapi32", use_last_error=True)
    H, D, B, P = wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL, ctypes.c_void_p
    k32.GetCurrentProcess.restype = H
    k32.CreateFileW.restype = H
    k32.CreateFileW.argtypes = [wintypes.LPCWSTR, D, D, P, D, D, H]
    k32.SetHandleInformation.argtypes = [H, D, D]
    k32.CloseHandle.argtypes = [H]
    k32.LocalFree.argtypes = [P]
    k32.WaitForSingleObject.argtypes = [H, D]
    k32.GetExitCodeProcess.argtypes = [H, ctypes.POINTER(D)]
    k32.TerminateProcess.argtypes = [H, ctypes.c_uint]
    adv.OpenProcessToken.argtypes = [H, D, ctypes.POINTER(H)]
    adv.OpenProcessToken.restype = B
    adv.DuplicateTokenEx.argtypes = [H, D, P, ctypes.c_int, ctypes.c_int, ctypes.POINTER(H)]
    adv.ConvertStringSidToSidW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(P)]
    adv.GetLengthSid.argtypes = [P]
    adv.SetTokenInformation.argtypes = [H, ctypes.c_int, P, D]
    adv.CreateProcessAsUserW.argtypes = [H, wintypes.LPCWSTR, wintypes.LPWSTR, P, P, B, D, P, wintypes.LPCWSTR,
                                         P, P]
    tok, dup = wintypes.HANDLE(), wintypes.HANDLE()
    if not adv.OpenProcessToken(k32.GetCurrentProcess(), _TOKEN_DUPLICATE | _TOKEN_QUERY | _TOKEN_ASSIGN_PRIMARY
                                | _TOKEN_ADJUST_DEFAULT, ctypes.byref(tok)):
        raise SandboxError(f"OpenProcessToken failed ({ctypes.get_last_error()})")
    try:
        if not adv.DuplicateTokenEx(tok, _MAXIMUM_ALLOWED, None, _SecurityImpersonation, _TokenPrimary,
                                    ctypes.byref(dup)):
            raise SandboxError(f"DuplicateTokenEx failed ({ctypes.get_last_error()})")
        sid = ctypes.c_void_p()
        if not adv.ConvertStringSidToSidW(LOW_SID, ctypes.byref(sid)):
            raise SandboxError(f"ConvertStringSidToSidW failed ({ctypes.get_last_error()})")
        tml = _TOKEN_MANDATORY_LABEL()
        tml.Label.Sid, tml.Label.Attributes = sid, _SE_GROUP_INTEGRITY
        size = ctypes.sizeof(tml) + adv.GetLengthSid(sid)
        if not adv.SetTokenInformation(dup, _TokenIntegrityLevel, ctypes.byref(tml), size):
            raise SandboxError(f"SetTokenInformation(LOW) failed ({ctypes.get_last_error()})")
        k32.LocalFree(sid)
        out_path, err_path = os.path.join(out_dir, "stdout.txt"), os.path.join(out_dir, "stderr.txt")
        sa = ctypes.c_void_p()
        hout = k32.CreateFileW(out_path, 0x40000000, 0x3, None, 2, 0x80, None)
        herr = k32.CreateFileW(err_path, 0x40000000, 0x3, None, 2, 0x80, None)
        for h in (hout, herr):
            k32.SetHandleInformation(h, 1, 1)                 # HANDLE_FLAG_INHERIT
        si = _STARTUPINFO()
        si.cb = ctypes.sizeof(si)
        si.dwFlags = _STARTF_USESTDHANDLES
        si.hStdOutput, si.hStdError, si.hStdInput = hout, herr, None
        pi = _PROCESS_INFORMATION()
        cmd = ctypes.create_unicode_buffer(subprocess.list2cmdline(list(argv)))
        block = _env_block(env if env is not None else dict(os.environ))
        if not adv.CreateProcessAsUserW(dup, None, cmd, None, None, True,
                                        _CREATE_NO_WINDOW | _CREATE_UNICODE_ENVIRONMENT, block, cwd,
                                        ctypes.byref(si), ctypes.byref(pi)):
            err = ctypes.get_last_error()
            k32.CloseHandle(hout), k32.CloseHandle(herr)
            raise SandboxError(f"CreateProcessAsUserW failed ({err})")
        k32.WaitForSingleObject(pi.hProcess, timeout_s * 1000 if timeout_s else _INFINITE)
        code = wintypes.DWORD()
        k32.GetExitCodeProcess(pi.hProcess, ctypes.byref(code))
        if code.value == 259:                                 # STILL_ACTIVE: the timeout fired
            k32.TerminateProcess(pi.hProcess, 1)
        for h in (pi.hProcess, pi.hThread, hout, herr):
            k32.CloseHandle(h)
        read = lambda p: open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""
        return {"returncode": int(code.value), "stdout": read(out_path), "stderr": read(err_path)}
    finally:
        k32.CloseHandle(tok)
        if dup:
            k32.CloseHandle(dup)
