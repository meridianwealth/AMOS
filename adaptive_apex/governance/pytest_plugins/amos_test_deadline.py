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
        faulthandler.dump_traceback_later(limit, exit=True, file=sys.__stderr__)
    try:
        yield
    finally:
        if limit > 0:
            faulthandler.cancel_dump_traceback_later()
