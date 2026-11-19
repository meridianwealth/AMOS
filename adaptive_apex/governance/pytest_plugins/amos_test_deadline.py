"""The per-test deadline hook. Its basis, rules and history are in `adaptive_apex/governance/test_deadline.py`.

Self-contained by design: it is loaded with `-p amos_test_deadline` from this folder on the child's
PYTHONPATH, in trees that cannot import `adaptive_apex`."""
from __future__ import annotations

import faulthandler
import os
import sys

import pytest

DEADLINE_S = 3600
ENV = "AMOS_TEST_DEADLINE_S"


def _real_stderr():
    """F118 / CL-860: a duplicate of fd 2 taken when `-p` imports this module, BEFORE pytest's fd capture
    starts. The capture points fd 2 at a temporary file while a test runs, and the deadline's `_exit`
    discards it, so a dump written to `sys.__stderr__` never reached the run's own stderr (measured: a
    serial run cut at 5 s printed no stack). None where fd 2 cannot be duplicated; the dump then falls
    back to `sys.__stderr__`."""
    try:
        return os.fdopen(os.dup(2), "w", buffering=1, encoding="utf-8", errors="replace")
    except (OSError, ValueError):
        return None


_STDERR = _real_stderr()


def deadline_s() -> int:
    raw = os.environ.get(ENV, "").strip()
    try:
        return int(raw) if raw else DEADLINE_S
    except ValueError:
        return DEADLINE_S


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item, nextitem):
    limit = deadline_s()
    if limit > 0:
        faulthandler.dump_traceback_later(limit, exit=True, file=_STDERR or sys.__stderr__)
    try:
        yield
    finally:
        if limit > 0:
            faulthandler.cancel_dump_traceback_later()
