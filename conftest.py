"""Suite-wide pytest configuration.

THE LIVE HEALTH STORE WRITE BOUNDARY — register `I02 HC-BOUNDARY`, 2026-10-02
==============================================================================
**THE GAP, NAMED BEFORE THE BUILD (R3).** Nothing stopped a test writing the
live health stores under `data/health/`. Measured 2026-10-01 (ledger addendum
496): `tests/test_health_third_sweep.py` opened a context on the live root with
a 2027 epoch and recorded into `alive_baselines.json`, so the truth layer's
liveness deadline read 321.66 days; the 2026-09-18 note on addendum 317 records
the suite writing 42 snapshots into the live store by the same route.

**What this does.** For the pytest process only, a `sys.addaudithook` refuses
any open-for-write, rename or remove whose target sits under the live
`data/health/` while a test is running, and records it. The refusal is raised
at the write site, so the store is never touched. Because much of the estate
wraps its writes in a guard that swallows exceptions, the recorded list is
ALSO checked after every test: a swallowed refusal still fails the test that
caused it.

**What it does that the check does not require.** It names the test and the
path, it covers every one of the health package's write sites and any future
one without touching them, and it leaves reads alone — a test may read the
live estate, which several legitimately do.

**Limits, stated.** One test is allowed by name (`LIVE_HEALTH_EXEMPT`, with
its reason beside it). A child process a test spawns carries no hook. Stores
outside `data/health/` are not guarded here. The loops and the watcher are
separate processes and are unaffected, so their writes during a suite run are
neither refused nor blamed on a test.

Basis: hermetic tests "should not rely on a shared database" (Software
Engineering at Google, ch. 11 — practitioner, grade B); the audit hook's cost
was measured on this machine at 23.3-24.1 us per open without it against
23.8-24.9 with (within noise).
"""

from __future__ import annotations

import os
import sys

import pytest

collect_ignore_glob = ["legend/*"]

_LIVE_HEALTH = os.path.normcase(os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "health")))

#: (test id, event, path) for every refused write, in order.
LIVE_HEALTH_WRITES: list = []

_WRITE_FLAGS = (os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT
                | os.O_TRUNC)


#: NAMED EXCEPTIONS — (test node id, store basename). One, and it is another
#: track's check: the charter's F25 proof appends a row to the live watcher
#: cadence store between two builds and then writes the earlier bytes back.
#: Changing a check to fit a build is what R3 forbids, so the test stands and
#: is allowed by name. What it carries is on the register (I32): a restore
#: from earlier bytes loses any row the watcher appended meanwhile, and a
#: killed run leaves the planted row behind. The list may shrink; a second
#: entry fails `tests/test_health_write_boundary.py`.
LIVE_HEALTH_EXEMPT = (
    ("tests/test_l_metamorphic.py::"
     "test_a_loop_writing_between_the_two_builds_cannot_move_a_key",
     "watcher_cadence.jsonl"),
)

#: (test id, event, path) for every write allowed under an exemption.
LIVE_HEALTH_EXEMPTED: list = []


class LiveHealthStoreWrite(RuntimeError):
    """A test tried to write the live health store."""


def _exempt(path) -> bool:
    test = os.environ.get("PYTEST_CURRENT_TEST", "").replace("\\", "/")
    base = os.path.basename(os.fspath(path))
    return any(test.split(" ")[0] == node and base == store
               for node, store in LIVE_HEALTH_EXEMPT)


def _is_live(path) -> bool:
    try:
        p = os.path.normcase(os.path.abspath(os.fspath(path)))
    except TypeError:                  # a file descriptor, not a path
        return False
    return p == _LIVE_HEALTH or p.startswith(_LIVE_HEALTH + os.sep)


def _refuse(event: str, path) -> None:
    test = os.environ.get("PYTEST_CURRENT_TEST", "?")
    if event == "open" and _exempt(path):
        LIVE_HEALTH_EXEMPTED.append((test, event, os.fspath(path)))
        return
    LIVE_HEALTH_WRITES.append((test, event, os.fspath(path)))
    raise LiveHealthStoreWrite(
        f"{event} on the live health store refused during a test: {path!r}. "
        "Give the code a temporary root, or a read-only context "
        "(register I02 HC-BOUNDARY).")


def _live_health_guard(event: str, args) -> None:
    if "PYTEST_CURRENT_TEST" not in os.environ:
        return
    if event == "open":
        path, mode, flags = args[0], args[1], args[2]
        if mode is not None:
            writes = any(c in mode for c in "wax+")
        else:
            writes = bool(flags is not None and flags & _WRITE_FLAGS)
        if writes and _is_live(path):
            _refuse(event, path)
    elif event == "os.rename":
        for p in args[:2]:
            if _is_live(p):
                _refuse(event, p)
    elif event == "os.remove":
        if _is_live(args[0]):
            _refuse(event, args[0])


sys.addaudithook(_live_health_guard)


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "expects_live_health_refusal: the test deliberately provokes the "
        "write-boundary refusal and checks it (I02 HC-BOUNDARY)")


@pytest.fixture(autouse=True)
def _live_health_boundary(request):
    """Fail any test that provoked a refusal, even where the code under test
    swallowed the exception."""
    before = len(LIVE_HEALTH_WRITES)
    yield
    new = LIVE_HEALTH_WRITES[before:]
    if new and request.node.get_closest_marker(
            "expects_live_health_refusal") is None:
        pytest.fail(
            "this test wrote, or tried to write, the live health store: "
            + "; ".join(f"{ev} {p}" for _t, ev, p in new[:5])
            + (f" (+{len(new) - 5} more)" if len(new) > 5 else ""),
            pytrace=False)


# ============================================================================
# CL-358 (F22, 2026-10-23) — THE SUITE NEVER INHERITS A REPOSITORY, AND IS
# WATCHED. Research note `research/R-CL358-git-isolation.md`.
#
# THE GAP, NAMED (R3). A pytest process started with GIT_DIR in its
# environment (a launcher, a hook, a user's shell) handed it to every test and
# every child, and git's own manual says GIT_DIR "turns off the repository
# discovery": each test's scratch `git init` / `git commit` would then write
# whichever repository GIT_DIR named. On 2026-10-22 the launchers named the
# LIVE one (fb81af0 "base").
#
# What this does that no single test requires: at import, the process drops
# every GIT_* variable but git's harness keep-list (`git_env.scrubbed`, git's
# own `t/test-lib.sh` rule), so no test or child can inherit one; and the
# controller fingerprints the live repository before and after the session
# (`repo_watch`, REPORT mode — a SUSPECT verdict is printed and recorded,
# never raised). Limit: a test that SETS a git variable itself is the
# census's business (`tests/test_git_env_census.py`), not this one's.
from adaptive_apex.governance import git_env as _git_env  # noqa: E402

for _k in [k for k in os.environ if k not in _git_env.scrubbed(os.environ)]:
    os.environ.pop(_k, None)

_REPO_WATCH: dict = {}


def pytest_sessionstart(session):
    if hasattr(session.config, "workerinput"):          # an xdist worker: the controller watches
        return
    from adaptive_apex.governance import repo_watch
    _REPO_WATCH.update(repo_watch.start("pytest"))


def pytest_sessionfinish(session, exitstatus):
    if hasattr(session.config, "workerinput") or not _REPO_WATCH:
        return
    from adaptive_apex.governance import repo_watch
    repo_watch.finish(_REPO_WATCH)
