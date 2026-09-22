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
`data/` tree return the bytes it held on first read, and every mtime and size
the value it held then. One choke point - `builtins.open`, `os.path.getmtime`,
`os.path.getsize` - so it catches every reader the emitter and its projections
use, without any of them knowing.

WHAT IT DOES NOT DO. It does not freeze the clock (the tests thread `now` in
themselves), it does not touch writes, and it does not apply outside `data/`:
code, tests and the charter are read normally.
"""
from __future__ import annotations

import builtins
import contextlib
import io
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(REPO, "data") + os.sep


def _is_store(path) -> bool:
    try:
        return os.path.abspath(str(path)).startswith(DATA)
    except (TypeError, ValueError):
        return False


@contextlib.contextmanager
def frozen_stores():
    """Every store read inside this block sees the bytes of its first read."""
    real_open, real_mtime, real_size = builtins.open, os.path.getmtime, os.path.getsize
    blobs, stamps, sizes = {}, {}, {}

    def _blob(path):
        key = os.path.abspath(str(path))
        if key not in blobs:
            with real_open(key, "rb") as fh:
                blobs[key] = fh.read()
        return blobs[key]

    def fake_open(file, mode="r", *args, **kwargs):
        if _is_store(file) and "r" in mode and "+" not in mode and "w" not in mode and "a" not in mode:
            try:
                data = _blob(file)
            except OSError:
                return real_open(file, mode, *args, **kwargs)
            if "b" in mode:
                return io.BytesIO(data)
            enc = kwargs.get("encoding") or "utf-8"
            errs = kwargs.get("errors") or "strict"
            return io.StringIO(data.decode(enc, errs))
        return real_open(file, mode, *args, **kwargs)

    def fake_mtime(path):
        if _is_store(path):
            key = os.path.abspath(str(path))
            if key not in stamps:
                stamps[key] = real_mtime(path)
            return stamps[key]
        return real_mtime(path)

    def fake_size(path):
        if _is_store(path):
            key = os.path.abspath(str(path))
            if key not in sizes:
                sizes[key] = len(_blob(path))
            return sizes[key]
        return real_size(path)

    builtins.open, os.path.getmtime, os.path.getsize = fake_open, fake_mtime, fake_size
    try:
        yield
    finally:
        builtins.open, os.path.getmtime, os.path.getsize = real_open, real_mtime, real_size
