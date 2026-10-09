"""A WRITE FENCE for a harness that runs production code on planted inputs:
while armed, every Python-level write outside a declared allowlist of roots is
REFUSED at its site and RECORDED — CL-85 (F22 `HARNESS-HYGIENE`, 2026-10-09).

**THE GAP, NAMED BEFORE THE BUILD (R3).** `loop_sandbox.redirect_loop_paths`
(I06, 2026-10-03) moves every path the LOOP MODULE binds into a scratch
folder, and it works: a planted `judge_survivor` traced end to end through
every door to PASSED made 18 writes, all inside the scratch (measured
2026-10-09, `scripts/mc_f22_harness_hygiene.py`, arm TRACE). But it is a
DENYLIST BY NAME — it can only move what the loop module's namespace holds.
A path any OTHER module binds, or builds inside a function, is written live
and nothing says so; the harness then contaminates the store it measures,
which is CL-85's mechanism, with no record. Nothing proved a planted run
hermetic; the sandbox's own docstring says "a path the loop builds inside a
function from a literal ... is not seen".

**WHAT THIS DOES.** `arm(roots)` installs, once per process, a PEP 578 audit
hook that refuses — raises `PermissionError` at the write site — every
write-capable `open`, `os.rename`/`os.replace` destination, `os.remove`,
`os.rmdir`, `os.mkdir`, `os.truncate` and `shutil` copy/move/rmtree target
outside the allowed roots, and records it. Default-deny: Saltzer & Schroeder's
fail-safe defaults (A, 1975), "base access decisions on permission rather
than exclusion". A refusal the code under test SWALLOWS (the loop wraps its
live regime-lag write in `except Exception: pass`) is still on the record, so
`disarm()` returns every refusal and the harness marks that verdict
non-hermetic. Planted on the real judge: a leak from a non-loop module, a
leak swallowed by a bare except, and an `os.replace` into the live tree were
each refused and recorded with no live file created; the honest run was
refused nothing and its verdict did not move.

**WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE.** It covers every module, not
the one CL-85 named; it records the refused path and event; it counts the
child processes it cannot see; and any harness can arm it.

**THE CONTRARY SOURCE, CARRIED AS LIMITS.** PEP 578 (A, normative) states
audit hooks are NOT a sandbox: C code that writes without raising an event,
`ctypes`, and CHILD PROCESSES are not mediated. So `subprocesses` is counted
and returned — a run that launched one cannot claim hermeticity for it — and
the fence is a tripwire on Python-level writes, never a security boundary.
PolDet (Gyori et al., ISSTA 2015, A) found 194 of 324 flagged polluting tests
relevant: a refusal is a LEAD to read, not a confirmed defect.

**ONE NAMED EXEMPTION.** A `.pyc` written into a `__pycache__` folder is the
interpreter caching bytecode for a changed module, not estate state; CPython
ignores a failed cache write, but refusing it would put a false lead on the
record of every run after any code change. It is allowed and counted.

`pool_witness` (CL-88) guards ONE file — the live trial pool — by identity in
the re-judge workers; this is its allowlist complement and reuses its
write-mode test. Both hooks can be installed in one process; each is
irremovable once added (PEP 578), so this one is armed and disarmed by state.
Determinism: no clock, no randomness.
"""

from __future__ import annotations

import os
import sys
import threading
from typing import Dict, Iterable, List, Tuple

from adaptive_apex.research.pool_witness import _allowed_child, _argv, _writes

_LOCK = threading.Lock()
_STATE: Dict[str, object] = {
    "installed": False, "armed": False, "roots": (),
    "refused": [], "allowed": 0, "bytecode": 0,
    "read_only_children": 0, "unmediated": [],
}

_DEVICES = {os.path.normcase(os.devnull), os.path.normcase("\\\\.\\nul")}


def _norm(path) -> str:
    """Absolute, case-normalised, with the PARENT's links resolved (the file
    itself may not exist yet)."""
    p = os.fsdecode(os.fspath(path))
    parent, name = os.path.split(os.path.abspath(p))
    try:
        parent = os.path.realpath(parent)
    except OSError:
        pass
    return os.path.normcase(os.path.join(parent, name))


def _inside(p: str, roots: Tuple[str, ...]) -> bool:
    return any(p == r or p.startswith(r.rstrip(os.sep) + os.sep) for r in roots)


def _target(event: str, args) -> object:
    if event == "open":
        path, mode, flags = (tuple(args) + (None, None, None))[:3]
        if path is None or isinstance(path, int) or not _writes(mode, flags):
            return None
        return path
    if event in ("os.rename", "os.replace", "shutil.copyfile", "shutil.move",
                 "shutil.copytree"):
        return args[1]
    if event in ("os.remove", "os.rmdir", "os.mkdir", "os.truncate",
                 "shutil.rmtree"):
        return args[0]
    return None


def _hook(event: str, args) -> None:
    if not _STATE["armed"]:
        return
    if event == "subprocess.Popen":
        # A child is NOT mediated (PEP 578). One on `pool_witness`'s measured
        # read-only list (`git rev-parse`, which the judge stamps its code
        # hash with) is counted; any other voids the hermetic claim by argv.
        argv = args[1] if len(args) > 1 else args[0]
        with _LOCK:
            if _allowed_child(argv):
                _STATE["read_only_children"] += 1
            else:
                try:
                    _STATE["unmediated"].append(" ".join(_argv(argv))[:200])
                except (TypeError, ValueError):
                    _STATE["unmediated"].append(repr(argv)[:200])
        return
    target = _target(event, args)
    if target is None or isinstance(target, int):
        return
    try:
        p = _norm(target)
    except (TypeError, ValueError):
        return
    if p in _DEVICES or _inside(p, _STATE["roots"]):
        _STATE["allowed"] += 1
        return
    if p.endswith(".pyc") and os.path.basename(os.path.dirname(p)) == "__pycache__":
        _STATE["bytecode"] += 1
        return
    with _LOCK:
        _STATE["refused"].append((event, p))
    raise PermissionError(f"write fence (CL-85): {event} outside the allowed "
                          f"roots refused: {p}")


def arm(roots: Iterable) -> None:
    """Refuse every write outside `roots` until `disarm()`. Resets the
    record. The hook is installed once per process and stays."""
    roots = tuple(_norm(r) for r in roots)
    if not roots:
        raise ValueError("a write fence needs at least one allowed root")
    with _LOCK:
        if not _STATE["installed"]:
            sys.addaudithook(_hook)
            _STATE["installed"] = True
        _STATE.update(roots=roots, refused=[], allowed=0, bytecode=0,
                      read_only_children=0, unmediated=[], armed=True)


def disarm() -> Dict[str, object]:
    """Stop refusing and return the record: `refused` [(event, path)],
    `unmediated` [argv of each child not on the read-only list], counts of
    `allowed` writes, `bytecode` cache writes and `read_only_children`, and
    `hermetic` — True only when nothing was refused AND no unmediated child
    ran."""
    with _LOCK:
        _STATE["armed"] = False
        refused: List[Tuple[str, str]] = list(_STATE["refused"])
        unmediated: List[str] = list(_STATE["unmediated"])
        return {"refused": refused, "unmediated": unmediated,
                "allowed": _STATE["allowed"], "bytecode": _STATE["bytecode"],
                "read_only_children": _STATE["read_only_children"],
                "hermetic": not refused and not unmediated}


def armed() -> bool:
    return bool(_STATE["armed"])
