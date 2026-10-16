"""F25 (charter build order addendum 29): freeze the stores for the duration
of a metamorphic comparison.

WHY. `test_l_metamorphic` builds L twice and compares. It builds against the
LIVE repo, and the three loops write to that repo continuously, so a store that
grows between the two builds makes a key differ for a reason that has nothing
to do with the property under test. Measured: the pair flaked on 2026-09-19
(twice), 2026-09-21 and 2026-09-22 - `failureLearning` once, the trial pool's
`raw` count once - and every time it passed when re-run alone. The successor
note's remedy was "rerun it alone before calling it a regression", which is a
habit, not a fix: a test that needs a habit to be believed is not a pin.

WHAT. A context manager that makes every READ of a file under the repo's
`data/` tree return the bytes it held on first read, and every stat, mtime,
size, existence answer and directory listing the value it held then.
~~One choke point - `builtins.open`, `os.path.getmtime`, `os.path.getsize` -
so it catches every reader the emitter and its projections use, without any
of them knowing.~~ *(Struck 2026-10-16, CL-234, F22 third fold: that was
three names, not one choke point. pathlib looks up `io.open`, `os.stat`,
`os.scandir` and `os.path.exists` by attribute, so `Path.read_text`,
`Path.stat` and `Path.iterdir` were never frozen; and on a real `build_l` the
emitter itself made 84 `os.path.exists` and 2 `os.listdir` calls on `data/`
outside the freeze — measured, research/R-F22-third-fold.md §2.)*

The freeze now replaces every NAME a reader looks the operation up by — the
`unittest.mock` rule, "patch where an object is looked up" — `builtins.open`,
`io.open`, `os.stat`, `os.listdir`, `os.scandir`, `os.path.exists`,
`isfile`, `isdir`, `lexists`, `getmtime` and `getsize`. And the claim that it
catches every reader is no longer made on trust: a PEP 578 TRIPWIRE, armed for
the freeze, records every read-open and every directory listing of a `data/`
path that did not come through the freeze (`os.open`, a C extension, a name
bound before the patch). The context manager yields a `Freeze` whose
`bypassed` list is that record; `tests/test_frozen_stores.py` requires it
empty on a real `build_l`. The tripwire cannot see a stat a C extension makes
— no audit event exists for stat (PEP 578's own list) — and says so.

WHAT IT DOES NOT DO. It does not freeze the clock (the tests thread `now` in
themselves), it does not touch writes, and it does not apply outside `data/`:
code, tests and the charter are read normally.
"""
from __future__ import annotations

import builtins
import contextlib
import io
import os
import sys
import threading

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(REPO, "data") + os.sep

_TL = threading.local()            # set while the freeze itself does real I/O
_TRIP = {"armed": None}            # the active Freeze, or None
_HOOKED = [False]


def _key(path) -> str:
    return os.path.abspath(os.fsdecode(os.fspath(path)))


def _is_store(path) -> bool:
    try:
        k, d = os.path.normcase(_key(path)), os.path.normcase(DATA)
        return k.startswith(d) or k == d.rstrip(os.sep)
    except (TypeError, ValueError):
        return False


class Freeze:
    """What one freeze saw: `bypassed` holds (event, path) for every data/
    read the freeze did not serve."""

    def __init__(self):
        self.bypassed = []


def _trip(event, args):
    fz = _TRIP["armed"]
    if fz is None or getattr(_TL, "inside", False):
        return
    if event == "open":
        path, mode = (tuple(args) + (None, None))[:2]
        if path is None or isinstance(path, int):
            return
        if any(c in str(mode or "r") for c in "wax+"):
            return
    elif event in ("os.listdir", "os.scandir"):
        path = args[0] if args else None
        if path is None or isinstance(path, int):
            return
    else:
        return
    if _is_store(path):
        fz.bypassed.append((event, _key(path)))


@contextlib.contextmanager
def _real():
    prev = getattr(_TL, "inside", False)
    _TL.inside = True
    try:
        yield
    finally:
        _TL.inside = prev


class _Listing(list):
    """A frozen scandir: iterable and a context manager, like the real one."""

    def __enter__(self):
        return iter(self)

    def __exit__(self, *exc):
        return False

    def close(self):
        pass


@contextlib.contextmanager
def frozen_stores():
    """Every store read inside this block sees the state of its first read."""
    real = {"open": builtins.open, "io_open": io.open, "stat": os.stat,
            "listdir": os.listdir, "scandir": os.scandir,
            "exists": os.path.exists, "isfile": os.path.isfile,
            "isdir": os.path.isdir, "lexists": os.path.lexists,
            "mtime": os.path.getmtime, "size": os.path.getsize}
    blobs, stats, answers, listings, entries = {}, {}, {}, {}, {}
    fz = Freeze()

    def _blob(path):
        key = _key(path)
        if key not in blobs:
            with _real(), real["open"](key, "rb") as fh:
                blobs[key] = fh.read()
        return blobs[key]

    def fake_open(file, mode="r", *args, **kwargs):
        if (not isinstance(file, int) and _is_store(file) and "r" in mode
                and not any(c in mode for c in "+wax")):
            try:
                data = _blob(file)
            except OSError:
                with _real():
                    return real["open"](file, mode, *args, **kwargs)
            if "b" in mode:
                return io.BytesIO(data)
            enc = kwargs.get("encoding") or (args[1] if len(args) > 1 else None) or "utf-8"
            errs = kwargs.get("errors") or "strict"
            return io.StringIO(data.decode(enc, errs))
        return real["open"](file, mode, *args, **kwargs)

    def _frozen(store, fn, path, *a, **k):
        """First answer (or first exception) per path, served thereafter."""
        if isinstance(path, int) or not _is_store(path):
            return fn(path, *a, **k)
        key = (_key(path), a, tuple(sorted(k.items())))
        if key not in store:
            try:
                with _real():
                    store[key] = (True, fn(path, *a, **k))
            except OSError as exc:
                store[key] = (False, exc)
        ok, val = store[key]
        if not ok:
            raise val
        return val

    def fake_stat(path, *a, **k):
        return _frozen(stats, real["stat"], path, *a, **k)

    def fake_listdir(path="."):
        return list(_frozen(listings, real["listdir"], path))

    def fake_scandir(path="."):
        if isinstance(path, int) or not _is_store(path):
            return real["scandir"](path)

        def _list(p):
            with real["scandir"](p) as it:
                return list(it)
        return _Listing(_frozen(entries, _list, path))

    def _answer(name):
        def f(path):
            return _frozen(answers, lambda p: real[name](p), path) \
                if not isinstance(path, int) and _is_store(path) else real[name](path)
        return f

    def fake_mtime(path):
        return fake_stat(path).st_mtime if _is_store(path) else real["mtime"](path)

    def fake_size(path):
        return len(_blob(path)) if _is_store(path) else real["size"](path)

    if not _HOOKED[0]:
        sys.addaudithook(_trip)          # irremovable (PEP 578): armed by state
        _HOOKED[0] = True
    patched = [(builtins, "open", fake_open), (io, "open", fake_open),
               (os, "stat", fake_stat), (os, "listdir", fake_listdir),
               (os, "scandir", fake_scandir),
               (os.path, "exists", _answer("exists")),
               (os.path, "isfile", _answer("isfile")),
               (os.path, "isdir", _answer("isdir")),
               (os.path, "lexists", _answer("lexists")),
               (os.path, "getmtime", fake_mtime), (os.path, "getsize", fake_size)]
    saved = [(mod, name, getattr(mod, name)) for mod, name, _ in patched]
    for mod, name, fn in patched:
        setattr(mod, name, fn)
    _TRIP["armed"] = fz
    try:
        yield fz
    finally:
        _TRIP["armed"] = None
        for mod, name, fn in saved:
            setattr(mod, name, fn)
