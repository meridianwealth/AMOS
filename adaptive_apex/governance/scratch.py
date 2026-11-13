"""Scratch roots a run OWNS, and a removal that does not fail silently (CL-664, F161).

THE GAP (R3). 203 `tempfile.mkdtemp` sites in 151 files each decided for
themselves whether to clean up. Those that never did, and those that did with
`shutil.rmtree(..., ignore_errors=True)`, which on Windows leaves git's
read-only object files and says nothing, left 146,606 folders in the system temp
folder by 2026-11-13 (research/R-F161-temp-scratch-litter.md section 1).

WHAT THIS DOES. A run that spawns children (a gate under `release_gates`, a
pytest session under `conftest.py`) makes ONE short root directly under the
system temp folder, records its owner (pid and create time), and hands the root
to its children through the documented selection order of `tempfile.gettempdir`
(TMPDIR, then TEMP, then TMP). Every `mkdtemp` a child makes lands inside, so
the 203 sites need no edit and a site written tomorrow is covered. When the run
ends the root is removed by `remove_tree`, which clears the read-only bit and
retries (the recipe in Python's own `shutil` documentation) and RETURNS what it
could not remove. A root whose owner died before it could remove it is collected
by the next run's `sweep`, which removes only a root whose owner is DEFINITELY
dead (`loop_record.process_alive` reads pid and create time; an unknown reading
sweeps nothing).

What it does not do: delete anything it did not make. The folders already in the
temp folder are reported, never removed, by `tools/scratch_sweep.py` until
Hussain's word.
"""

from __future__ import annotations

import json
import os
import shutil
import stat
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Callable, Dict, Iterator, List, Mapping, Optional

#: The three variables `tempfile.gettempdir` reads, in its own order.
ENV_KEYS = ("TMPDIR", "TEMP", "TMP")
#: Root name prefixes: short, so a deep git tree inside stays under Windows'
#: path limit (a deep `--basetemp` has made git tests fail "Filename too long").
GATE_PREFIX = "ag-"
SUITE_PREFIX = "as-"
#: The owner record inside each root.
OWNER_FILE = ".scratch-owner.json"
#: Set in a pytest session's environment: a process that inherits it is a
#: worker or a nested run of that session and neither makes nor removes a root.
ENV_SUITE = "AMOS_SUITE_SCRATCH"


def _writable(func, path, _exc):
    """Clear the read-only bit and retry: git marks its object files read-only,
    and Windows refuses to delete a read-only file."""
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except FileNotFoundError:
        pass
    except OSError:
        pass                     # reported by `remove_tree`'s own re-read


def remove_tree(path) -> List[str]:
    """Remove `path` and everything under it. Returns the paths still present
    afterwards (empty when the removal finished): never raises, never silent.
    A missing path is already removed."""
    p = Path(path)
    if not os.path.lexists(p):
        return []
    try:
        shutil.rmtree(p, onexc=_writable)
    except FileNotFoundError:
        pass
    except OSError:
        pass
    if not os.path.lexists(p):
        return []
    left = []
    for r, ds, fs in os.walk(p):
        left.extend(os.path.join(r, f) for f in fs)
    return left or [str(p)]


def _create_time(pid: int) -> Optional[float]:
    try:
        import psutil
        return float(psutil.Process(pid).create_time())
    except Exception:                                   # noqa: BLE001 - recorded as unknown
        return None


def make_root(prefix: str, base=None) -> Path:
    """A fresh root under `base` (the system temp folder by default), with its
    owner record written before anything else is put in it."""
    base = Path(base) if base is not None else Path(tempfile.gettempdir())
    root = Path(tempfile.mkdtemp(prefix=prefix, dir=str(base)))
    pid = os.getpid()
    (root / OWNER_FILE).write_text(
        json.dumps({"pid": pid, "create_time": _create_time(pid), "made": time.time()}),
        encoding="utf-8")
    return root


def owner(root) -> Optional[dict]:
    try:
        rec = json.loads((Path(root) / OWNER_FILE).read_text(encoding="utf-8"))
        return rec if isinstance(rec, dict) else None
    except (OSError, ValueError):
        return None


def _alive(rec: Mapping) -> Optional[bool]:
    from adaptive_apex.research.loop_record import process_alive
    return process_alive(rec)


def sweep(base=None, prefix: str = GATE_PREFIX, *,
          alive: Callable[[Mapping], Optional[bool]] = _alive) -> Dict[str, list]:
    """Remove every `prefix` root under `base` whose owner is DEFINITELY dead.
    A root with no readable owner record, or whose owner's liveness cannot be
    told, is kept and listed: it may be a root being made right now."""
    base = Path(base) if base is not None else Path(tempfile.gettempdir())
    out = {"removed": [], "live": [], "unknown": [], "left": []}
    try:
        entries = [e for e in os.scandir(base)
                   if e.name.startswith(prefix) and e.is_dir(follow_symlinks=False)]
    except OSError:
        return out
    for e in entries:
        rec = owner(e.path)
        state = alive(rec) if rec is not None else None
        if state is False:
            left = remove_tree(e.path)
            (out["left"] if left else out["removed"]).append(e.path)
        elif state is True:
            out["live"].append(e.path)
        else:
            out["unknown"].append(e.path)
    return out


def child_env(env: Mapping[str, str], root) -> Dict[str, str]:
    """`env` with the three temp variables pointing at `root`."""
    out = dict(env)
    for k in ENV_KEYS:
        out[k] = str(root)
    return out


@contextmanager
def scoped_root(prefix: str = GATE_PREFIX, base=None) -> Iterator[Path]:
    """Sweep dead roots, make one, yield it, remove it. The removal's leftovers
    are on `scoped_root.last_left` for a caller that wants to report them."""
    sweep(base, prefix)
    root = make_root(prefix, base)
    try:
        yield root
    finally:
        scoped_root.last_left = remove_tree(root)


scoped_root.last_left = []


# ------------------------------------------------------------------ the suite

#: The temp variables as they were before `enter_suite`, restored by `leave_suite`.
_PRIOR: Dict[str, Optional[str]] = {}

def enter_suite(environ=None) -> Optional[Path]:
    """At a pytest session's start (conftest import): make the session's root
    and point this process, and every process it spawns, at it. Returns the
    root, or None when this process inherited one (an xdist worker or a nested
    pytest run), which then neither makes nor removes anything.

    `tempfile.tempdir` is reset so this process re-reads the variables: the
    documented selection order, at the one moment before any test runs.
    pytest's own base stays where it was (`PYTEST_DEBUG_TEMPROOT`), so its
    retention of the last three runs is unchanged."""
    environ = os.environ if environ is None else environ
    if environ.get(ENV_SUITE):
        return None
    base = Path(tempfile.gettempdir())
    _PRIOR.clear()
    _PRIOR.update({k: environ.get(k) for k in ENV_KEYS})
    environ.setdefault("PYTEST_DEBUG_TEMPROOT", str(base))
    sweep(base, SUITE_PREFIX)
    root = make_root(SUITE_PREFIX, base)
    environ[ENV_SUITE] = str(root)
    for k in ENV_KEYS:
        environ[k] = str(root)
    tempfile.tempdir = None
    return root


def leave_suite(root, environ=None) -> List[str]:
    """At the session's end, in the process that made the root."""
    if root is None:
        return []
    environ = os.environ if environ is None else environ
    rec = owner(root)
    if rec is not None and rec.get("pid") != os.getpid():
        return []
    for k, v in _PRIOR.items():
        if v is None:
            environ.pop(k, None)
        else:
            environ[k] = v
    environ.pop(ENV_SUITE, None)
    tempfile.tempdir = None
    return remove_tree(root)
