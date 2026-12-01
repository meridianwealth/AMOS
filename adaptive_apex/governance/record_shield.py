"""A gate RUN never replaces a record: its writes over an existing record go to
scratch — CL-1010 (F22 `HARNESS-HYGIENE`, 2026-12-01).

**THE GAP, NAMED BEFORE THE BUILD (R3).** `gate_report.write_record` keeps a
record from being replaced, but only for a gate that calls it: 124 tracked
`scripts/mc_*.py` gates still write their record in place
(`gate_report.in_place_writers`, measured 2026-12-01), and a RUNNER executes
them as they are. `scripts/mc_meta_plants_fire.py` runs every gate clean and
once per plant inside the tree it runs from, and
`release_gates._default_runner` runs a gate in whatever root its caller
names. Measured 2026-12-01 (session A6, the vault row of CL-1010): ONE solo
sweep in a worktree rewrote 9 tracked records under `artifacts/` (643
insertions, 1,866 deletions) and left 4 untracked. The promotion and the
release build already run gates in a HERMETIC estate copy with `artifacts/`
copied (`tools/release.py`, `tools/promote.py`), so the live tree is safe on
those paths by its CALLERS' topology, and nothing in the runner itself keeps
a record; a session tree, or any caller that hands the runner a junctioned
root, gets its committed records rewritten. `artifacts/` is append-only by
standing rule S6.

**WHAT THIS DOES.** Armed in a process (and, through a generated
`sitecustomize`, in every Python descendant of a runner), it keeps
`write_record`'s rule for every gate, migrated or not: a write-capable open,
`os.open`, or the destination of `os.replace`/`os.rename`, whose target is an
EXISTING file under a guarded root, that this run did not itself create, is
REDIRECTED to a scratch copy of that file. The record keeps its bytes; the
gate writes, re-reads and appends to its own copy and reaches its verdict as
before. A NEW record is written where the gate wrote it (the release model's
own reason for linking `artifacts/` whole, R-CL244-2, is untouched). The run's
creations and redirections are shared through two list files in the scratch,
so a gate's child process reads its parent's copy and may rewrite its
parent's new record.

**WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE.** It covers the 124 gates of
the backlog and every gate written after, with no write site touched; it
covers every descendant process; it guards `data/runs/` too, where two gates
keep tracked run records (`mc_f52_executor_writes`, `mc_executor`); it says on
stderr, per process, which records it kept and where that run's bytes went;
and an audit hook records every write it did NOT redirect (an escape) for the
same stderr line.

**LIMITS, STATED (the contrary source carried as limits).** PEP 578 (A,
normative): audit hooks are "not a sandbox"; the redirect is a Python-level
wrapper over `open`, `io.open`, `os.open`, `os.replace` and `os.rename`, and
C code that writes without calling them (an extension's own `fopen`) is not
redirected. The audit hook names such a write as an escape, it does not stop
it. A deletion (`os.remove`, `shutil.rmtree`) of a guarded record is named as
an escape and not prevented: refusing it would turn the gate RED for its
harness, not its subject. A module that bound `open` before arming (`from io
import open` at import time) keeps the unwrapped one; arming in
`sitecustomize` runs before any gate import.

Standard library only, and loadable by file path, so a runner can arm it in a
child that imports nothing from the tree. Determinism: no clock, no randomness.
"""
from __future__ import annotations

import atexit
import builtins
import hashlib
import io
import os
import shutil
import sys
import threading

ENV_ROOTS = "AMOS_RECORD_SHIELD_ROOTS"      # os.pathsep-joined guarded roots
ENV_SCRATCH = "AMOS_RECORD_SHIELD_SCRATCH"  # this run's scratch folder
ENV_MODULE = "AMOS_RECORD_SHIELD"           # this file's path, for sitecustomize
#: The folders a gate run guards, relative to the root the gate runs in.
GUARDED_DIRS = ("artifacts", "data/runs")
_OWN = "own.list"
_REDIRECTS = "redirects.list"
_STATE_ATTR = "_amos_record_shield"         # one state per process, on `sys`

_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC

_ORIG = {"open": io.open, "os.open": os.open, "os.replace": os.replace,
         "os.rename": os.rename}


_LOCAL = threading.local()               # re-entry guard, per thread


def _busy() -> bool:
    return getattr(_LOCAL, "busy", False)


def _key(path) -> str:
    return os.path.normcase(os.path.realpath(os.fspath(path)))


def state() -> dict:
    return getattr(sys, _STATE_ATTR, None) or {}


def armed() -> bool:
    return bool(state())


def _under(st: dict, key: str) -> bool:
    return any(key == r or key.startswith(r + os.sep) for r in st["roots"])


def _read_list(st: dict, name: str) -> list:
    try:
        with _ORIG["open"](os.path.join(st["scratch"], name), "r", encoding="utf-8") as fh:
            return [line.rstrip("\n") for line in fh if line.strip()]
    except OSError:
        return []


def _append_list(st: dict, name: str, line: str) -> None:
    with _ORIG["open"](os.path.join(st["scratch"], name), "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def _redirect_of(st: dict, key: str):
    if key in st["redirects"]:
        return st["redirects"][key]
    for line in _read_list(st, _REDIRECTS):
        k, _, s = line.partition("\t")
        st["redirects"].setdefault(k, s)
    return st["redirects"].get(key)


def _is_own(st: dict, key: str) -> bool:
    if key in st["own"]:
        return True
    st["own"].update(_read_list(st, _OWN))
    return key in st["own"]


def _claim_new(st: dict, key: str) -> None:
    st["own"].add(key)
    _append_list(st, _OWN, key)


def _scratch_copy(st: dict, key: str, src: str, copy: bool) -> str:
    """The scratch path that stands for the record `key`, made once per run."""
    # a short folder per record (the full key could pass Windows' 260-character path limit)
    dest = os.path.join(st["scratch"], "records",
                        hashlib.sha1(key.encode("utf-8")).hexdigest()[:16], os.path.basename(src))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if copy:
        shutil.copyfile(src, dest)
    else:                                 # truncating: the stand-in starts empty, and exists
        _ORIG["open"](dest, "wb").close()
    st["redirects"][key] = dest
    _append_list(st, _REDIRECTS, f"{key}\t{dest}")
    st["kept"].append(src)
    return dest


def _route(path, writing: bool, truncating: bool):
    """The path this open should use: the record's scratch stand-in, or `path`."""
    st = state()
    if not st or _busy() or isinstance(path, int):
        return path
    try:
        raw = os.fsdecode(os.fspath(path))
    except TypeError:
        return path
    _LOCAL.busy = True
    try:
        key = _key(raw)
        if not _under(st, key):
            return path
        red = _redirect_of(st, key)
        if red is not None:
            return red
        if not writing:
            return path
        if not os.path.exists(raw):
            _claim_new(st, key)
            return path
        if _is_own(st, key):
            return path
        return _scratch_copy(st, key, raw, copy=not truncating)
    finally:
        _LOCAL.busy = False


def _note_created(path) -> None:
    """A file this process just created exclusively is its own to rewrite."""
    st = state()
    if not st or _busy() or isinstance(path, int):
        return
    _LOCAL.busy = True
    try:
        key = _key(os.fsdecode(os.fspath(path)))
        if _under(st, key):
            _claim_new(st, key)
    except (TypeError, ValueError, OSError):
        pass
    finally:
        _LOCAL.busy = False


def _mode_writes(mode: str) -> bool:
    return any(c in mode for c in "wa+x")


def _open(file, mode="r", *args, **kwargs):
    if "x" in mode:                       # exclusive create refuses an existing record by itself
        target = _route(file, writing=False, truncating=False)
        fh = _ORIG["open"](target, mode, *args, **kwargs)
        if target is file:
            _note_created(file)
        return fh
    return _ORIG["open"](_route(file, _mode_writes(mode), "w" in mode), mode, *args, **kwargs)


def _os_open(path, flags, *args, **kwargs):
    if flags & os.O_EXCL:
        fd = _ORIG["os.open"](path, flags, *args, **kwargs)
        _note_created(path)
        return fd
    writing = bool(flags & _WRITE_FLAGS)
    return _ORIG["os.open"](_route(path, writing, bool(flags & os.O_TRUNC)), flags, *args, **kwargs)


def _move(name: str):
    def mover(src, dst, *args, **kwargs):
        return _ORIG[name](src, _route(dst, True, True), *args, **kwargs)
    return mover


_DELETES = ("os.remove", "os.rmdir", "shutil.rmtree", "os.truncate")


def _hook(event: str, args) -> None:
    """The tripwire: a write or a deletion on a guarded record that the
    wrappers did not route (C code, a pre-bound `open`)."""
    st = state()
    if not st or _busy():
        return
    if event == "open":
        path, mode, flags = (tuple(args) + (None, None, None))[:3]
        writes = (_mode_writes(mode) if isinstance(mode, str)
                  else bool((flags or 0) & _WRITE_FLAGS))
        if isinstance(path, int) or not writes:
            return
    elif event in _DELETES:
        path = args[0]
    else:
        return
    _LOCAL.busy = True
    try:
        try:
            key = _key(os.fsdecode(os.fspath(path)))
        except (TypeError, ValueError, OSError):
            return
        if (_under(st, key) and os.path.exists(key) and not _is_own(st, key)
                and _redirect_of(st, key) is None):
            st["escapes"].append(f"{event} {path}")
    finally:
        _LOCAL.busy = False


def _report() -> None:
    st = state()
    if not st:
        return
    if st["kept"]:
        print(f"[record_shield] {len(st['kept'])} existing record(s) kept in place; this "
              f"run's bytes are under {os.path.join(st['scratch'], 'records')} (CL-1010): "
              + ", ".join(st["kept"][:5]), file=sys.stderr)
    if st["escapes"]:
        print(f"[record_shield] {len(st['escapes'])} write(s) on a record NOT redirected "
              "(C-level or pre-bound): " + "; ".join(st["escapes"][:5]), file=sys.stderr)


def arm(roots, scratch) -> dict:
    """Arm in this process. `roots`: the guarded folders; `scratch`: this
    run's scratch folder (shared by every process of the run). Idempotent."""
    if armed():
        return state()
    os.makedirs(scratch, exist_ok=True)
    st = {"roots": tuple(sorted({_key(r) for r in roots if r})), "scratch": str(scratch),
          "own": set(), "redirects": {}, "kept": [], "escapes": []}
    setattr(sys, _STATE_ATTR, st)
    builtins.open = _open
    io.open = _open
    os.open = _os_open
    os.replace = _move("os.replace")
    os.rename = _move("os.rename")
    sys.addaudithook(_hook)
    atexit.register(_report)
    return st


def arm_from_env() -> bool:
    roots = [r for r in os.environ.get(ENV_ROOTS, "").split(os.pathsep) if r]
    scratch = os.environ.get(ENV_SCRATCH)
    if not roots or not scratch:
        return False
    arm(roots, scratch)
    return True


SITECUSTOMIZE = '''\
# Generated by adaptive_apex/governance/record_shield.py (CL-1010): arm the
# record shield in this process, then hand on to any other sitecustomize.
import importlib.util as _u, os as _o, sys as _s
_p = _o.environ.get("{module}")
if _p:
    try:
        _sp = _u.spec_from_file_location("_amos_record_shield", _p)
        _m = _u.module_from_spec(_sp)
        _sp.loader.exec_module(_m)
        _m.arm_from_env()
    except Exception as _e:
        print(f"[record_shield] not armed: {{type(_e).__name__}}: {{_e}}", file=_s.stderr)
_here = _o.path.dirname(_o.path.abspath(__file__))
for _d in _o.environ.get("PYTHONPATH", "").split(_o.pathsep):
    if _d and _o.path.abspath(_d) != _here and _o.path.isfile(_o.path.join(_d, "sitecustomize.py")):
        _sp = _u.spec_from_file_location("_amos_chained_sitecustomize", _o.path.join(_d, "sitecustomize.py"))
        _sp.loader.exec_module(_u.module_from_spec(_sp))
        break
'''


def child_env(env, scratch, tree, dirs=GUARDED_DIRS) -> dict:
    """`env` with the shield armed for every Python process started under it:
    the guarded folders are `dirs` under `tree`, the run's scratch is
    `scratch`, and a generated `sitecustomize` there is put first on
    PYTHONPATH (any earlier one is chained, never shadowed)."""
    boot = os.path.join(str(scratch), "boot")
    os.makedirs(boot, exist_ok=True)
    with _ORIG["open"](os.path.join(boot, "sitecustomize.py"), "w", encoding="utf-8") as fh:
        fh.write(SITECUSTOMIZE.format(module=ENV_MODULE))
    out = dict(env)
    out[ENV_MODULE] = os.path.abspath(__file__)
    out[ENV_SCRATCH] = os.path.join(str(scratch), "run")
    out[ENV_ROOTS] = os.pathsep.join(os.path.join(str(tree), *d.split("/")) for d in dirs)
    prior = out.get("PYTHONPATH", "")
    out["PYTHONPATH"] = boot + (os.pathsep + prior if prior else "")
    return out


def kept_in(scratch) -> list:
    """The records a finished run kept in place (read from its scratch)."""
    return [line.partition("\t")[0] for line in
            _read_list({"scratch": os.path.join(str(scratch), "run")}, _REDIRECTS)]
