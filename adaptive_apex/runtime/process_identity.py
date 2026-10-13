"""Which file is a python process RUNNING — read the way the interpreter reads
its own command line (F69 / CL-211, 2026-10-13).

**THE GAP, NAMED BEFORE THE BUILD (R3).** `scripts/daemon_manager.py`
`_unmanaged` called a python process a ghost loop when its command line merely
CONTAINED a loop script's file name anywhere, unanchored. What the system did
in the absence of an identity rule, measured 2026-10-13 by listing only (no
kill): four argv shapes that name a loop file without running one were each
listed as ghosts — a test file argument (`-c ... tests/test_venue_fee_measure.py`,
the row's own case), a string literal inside `-c` code, a loop path passed as
an ARGUMENT after `-c`, and `-k regime_loop.py`. The 5-minute `ensure` kills
what it lists, with no record. And a second vector the row does not name: the
tests that call `ensure` redirect `ROOT` to a temp directory but kept the
real pattern, so a test run could kill another session's processes.

**THE RULE.** A process is loop N's process only when the file the
interpreter will execute as `__main__` IS `ROOT/<N's script>`:

* the interpreter's own grammar (Python docs, "Command line and environment",
  primary): ``python [-bBdEhiIOPqRsSuvVWx?] [-c command | -m module-name |
  script | - ] [args]`` — and *"An interface option terminates the list of
  options consumed by the interpreter, all consecutive arguments will end up
  in sys.argv"*. So everything after the script is DATA, never identity, and
  `-W arg` / `-X opt` / `--check-hash-based-pycs arg` consume the next token
  (a naive "first argument not starting with a dash" reads `-W ignore x.py`'s
  script as ``ignore``);
* ``-m pkg.mod`` resolves from the working directory, which the docs say is
  added to the start of ``sys.path`` — unless ``-P`` or ``-I`` (which implies
  it) removes it;
* a RELATIVE script path means nothing without the process's working
  directory. Where that cannot be read the answer is UNRESOLVED, and an
  unresolved process is never killed (Saltzer & Schroeder 1975, fail-safe
  defaults: *"Base access decisions on permission rather than exclusion"*);
* and the process must be in the loop's STANDING mode: where the manager
  launches a loop with ``--continuous``, a run of the same script without it
  is a one-shot that exits by itself — a session's measurement, not a second
  standing loop. ("a live loop with no PID file" is the manager's own
  definition of a ghost.)

ROOT is part of the identity, so a temp-root manager (the tests) or an estate
copy claims only its own tree's loops, never the live tree's, and the live
manager never claims a copy's.

**TIME OF USE.** A pid listed now may be a different process a moment later;
`same_process` re-reads the pid's identity and create time immediately before
a kill, so the kill acts on what was identified, not on a number.

**CLOCK TRAP, found while measuring:** psutil's create time and the
manager's recorded CIM create time differ by exactly 3600 s on this machine
(the CIM expression subtracts a LOCAL-time epoch). Never compare one with the
other; this module compares psutil with psutil only.

Pure functions first (`interpreter_target`, `loop_of`) so the rule is
testable without a process; enumeration last. No wall-clock read anywhere.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import FrozenSet, Iterable, List, Mapping, Optional, Sequence, Tuple

#: The interpreter image names a loop runs under on Windows (pythonw.exe is the
#: windowless twin from the same install; py.exe is the LAUNCHER, whose child
#: python.exe is the process that runs the script).
PY_IMAGES = ("python.exe", "pythonw.exe", "python", "python3")

#: Short options that take an argument, attached (``-Xutf8``) or as the next
#: token (``-X utf8``). Primary: the Python docs' option list (`-W arg`, `-X`).
_SHORT_WITH_ARG = frozenset("WX")
#: Interface options: they END option parsing and name no script file.
_INTERFACE = frozenset("cm")
#: Long options that take the next token (the docs: ``--check-hash-based-pycs
#: default|always|never``).
_LONG_WITH_ARG = frozenset({"--check-hash-based-pycs"})

#: The flag that marks a STANDING loop in `daemon_manager.LOOPS`.
STANDING_FLAG = "--continuous"


@dataclass(frozen=True)
class Target:
    """What the interpreter will run: kind is script | module | command |
    stdin | interactive; value is the script path or module name."""
    kind: str
    value: Optional[str]
    flags: FrozenSet[str] = frozenset()
    args: Tuple[str, ...] = ()


def interpreter_target(argv: Sequence[str]) -> Target:
    """Parse `argv` (argv[0] the interpreter) by CPython's own grammar."""
    flags = set()
    i = 1
    n = len(argv)
    while i < n:
        a = argv[i]
        if a == "--":                       # end of options: next is the script
            i += 1
            break
        if a == "-":
            return Target("stdin", None, frozenset(flags), tuple(argv[i + 1:]))
        if a.startswith("--"):
            name = a.split("=", 1)[0]
            i += 2 if (name in _LONG_WITH_ARG and "=" not in a) else 1
            continue
        if a.startswith("-") and len(a) > 1:
            j = 1
            consumed_next = False
            while j < len(a):
                ch = a[j]
                if ch in _INTERFACE:
                    if j + 1 < len(a):
                        val, rest = a[j + 1:], argv[i + 1:]
                    else:
                        val = argv[i + 1] if i + 1 < n else None
                        rest = argv[i + 2:]
                    kind = "command" if ch == "c" else "module"
                    return Target(kind, val, frozenset(flags), tuple(rest))
                if ch in _SHORT_WITH_ARG:
                    consumed_next = (j + 1 == len(a))
                    break
                flags.add(ch)
                j += 1
            i += 2 if consumed_next else 1
            continue
        break
    if i >= n:
        return Target("interactive", None, frozenset(flags), ())
    return Target("script", argv[i], frozenset(flags), tuple(argv[i + 1:]))


def _canon(path: str) -> str:
    return os.path.normcase(os.path.realpath(os.path.normpath(path)))


@dataclass(frozen=True)
class Identity:
    """verdict: LOOP (positively identified), UNRESOLVED (could be one, the
    evidence to decide is unreadable — never killed), or NOT_LOOP."""
    verdict: str
    loop: Optional[str] = None
    reason: str = ""


LOOP, UNRESOLVED, NOT_LOOP = "LOOP", "UNRESOLVED", "NOT_LOOP"


def loop_of(argv: Optional[Sequence[str]], cwd: Optional[str], root: str,
            loops: Mapping[str, Sequence[str]]) -> Identity:
    """Which managed loop (if any) this process IS. `loops` maps a loop name
    to its managed argv (script path relative to `root` first)."""
    if not argv:
        return Identity(UNRESOLVED if argv is None else NOT_LOOP,
                        reason="command line unreadable" if argv is None
                        else "empty command line")
    t = interpreter_target(argv)
    by_base = {}
    for name, largv in loops.items():
        by_base.setdefault(os.path.basename(largv[0]).lower(), []).append(name)

    if t.kind == "script":
        path = t.value or ""
        if not os.path.isabs(path):
            if cwd is None:
                if os.path.basename(path).lower() in by_base:
                    return Identity(UNRESOLVED, by_base[os.path.basename(path).lower()][0],
                                    "relative script path and the working "
                                    "directory is unreadable")
                return Identity(NOT_LOOP, reason="script is not a loop file")
            path = os.path.join(cwd, path)
    elif t.kind == "module":
        mod = t.value or ""
        leaf = mod.rsplit(".", 1)[-1].lower() + ".py"
        if leaf not in by_base:
            return Identity(NOT_LOOP, reason=f"-m {mod} is not a loop module")
        if t.flags & {"P", "I"}:
            return Identity(NOT_LOOP, reason="-m with -P/-I: the working "
                            "directory is not on sys.path")
        if cwd is None:
            return Identity(UNRESOLVED, by_base[leaf][0],
                            "-m and the working directory is unreadable")
        path = os.path.join(cwd, *mod.split(".")) + ".py"
    else:
        return Identity(NOT_LOOP, reason=f"interface {t.kind}: runs no script file")

    key = _canon(path)
    for name, largv in loops.items():
        if key != _canon(os.path.join(root, largv[0])):
            continue
        if STANDING_FLAG in largv and STANDING_FLAG not in t.args:
            return Identity(NOT_LOOP, name, "a one-shot run of the loop's "
                            "script (no --continuous): not a standing loop")
        return Identity(LOOP, name, "runs the loop's script under this root")
    return Identity(NOT_LOOP, reason="script is not this root's loop file")


# ─────────────────────────────────────────────────────────── enumeration ────

@dataclass(frozen=True)
class Proc:
    pid: int
    name: str
    argv: Optional[Tuple[str, ...]]          # None: unreadable
    cwd: Optional[str]                       # None: unreadable
    create_time: Optional[float]             # psutil clock only; None: unknown
    source: str = "psutil"


def _psutil():
    try:
        import psutil                        # declared in requirements.txt
        return psutil
    except Exception:
        return None


def available() -> bool:
    """True when the working directory can be read (psutil importable)."""
    return _psutil() is not None


def _read(p, attr):
    try:
        return getattr(p, attr)()
    except Exception:
        return None


def snapshot(pid: int) -> Optional[Proc]:
    """The process now at `pid`, read through psutil; None if gone."""
    ps = _psutil()
    if ps is None:
        return None
    try:
        p = ps.Process(int(pid))
        name = p.name()
        ct = p.create_time()
    except Exception:
        return None
    argv = _read(p, "cmdline")
    return Proc(int(pid), name, tuple(argv) if argv else (() if argv == [] else None),
                _read(p, "cwd"), ct)


def python_processes() -> Optional[List[Proc]]:
    """Every live interpreter process, through psutil; None when psutil is
    absent (the caller falls back to its own enumeration)."""
    ps = _psutil()
    if ps is None:
        return None
    out = []
    for p in ps.process_iter(["pid", "name"]):
        name = (p.info.get("name") or "").lower()
        if name not in PY_IMAGES:
            continue
        snap = snapshot(p.info["pid"])
        if snap is not None:
            out.append(snap)
    return out


def same_process(before: Proc, now: Optional[Proc]) -> Tuple[bool, str]:
    """Is the process at `before.pid` still the one identified? Compared on
    the command line and, where both carry one, the psutil create time."""
    if now is None:
        return False, "gone before the kill"
    if before.create_time is not None and now.create_time is not None \
            and abs(before.create_time - now.create_time) > 1e-3:
        return False, "pid reused: create time changed"
    if before.argv != now.argv:
        return False, "pid reused: command line changed"
    return True, "same process"


def split_windows_cmdline(cmdline: str) -> Optional[Tuple[str, ...]]:
    """A CIM CommandLine split by Windows' own rules (`CommandLineToArgvW`,
    the function psutil reads argv through); None off Windows or on failure."""
    if os.name != "nt" or not cmdline:
        return None
    try:
        import ctypes
        from ctypes import wintypes
        f = ctypes.windll.shell32.CommandLineToArgvW
        f.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_int)]
        f.restype = ctypes.POINTER(wintypes.LPWSTR)
        n = ctypes.c_int(0)
        arr = f(cmdline, ctypes.byref(n))
        if not arr:
            return None
        try:
            return tuple(arr[i] for i in range(n.value))
        finally:
            ctypes.windll.kernel32.LocalFree(arr)
    except Exception:
        return None


def classify(procs: Iterable[Proc], root: str,
             loops: Mapping[str, Sequence[str]]) -> List[Tuple[Proc, Identity]]:
    """Each process with its identity; LOOP, and UNRESOLVED where a loop is
    named (an unreadable command line names nothing and is not reported —
    the elevated daemons read that way from an unelevated shell)."""
    out = []
    for pr in procs:
        ident = loop_of(pr.argv, pr.cwd, root, loops)
        if ident.verdict == LOOP or (ident.verdict == UNRESOLVED and ident.loop):
            out.append((pr, ident))
    return out
