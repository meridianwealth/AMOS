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

**Limits, stated.** ~~One test is allowed by name~~ No test is allowed by
name since CL-776 (`LIVE_HEALTH_EXEMPT` is empty; an entry is a deliberate
act with its reason beside it). A child process a test spawns carries no hook. Stores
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
import time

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
#:
#: CL-776 (F96, 2026-11-17): SHRUNK TO NONE. ~~the one entry for
#: test_l_metamorphic's "a loop writing between the two builds" and
#: watcher_cadence.jsonl~~ — since CL-587 (F118) that test writes an estate of
#: its own, so the entry admitted a write nothing makes and would have passed a
#: regression to the live store silently. I32's lost-row window is closed.
LIVE_HEALTH_EXEMPT = ()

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
    config.addinivalue_line(
        "markers",
        "expects_live_store_refusal: the test deliberately provokes the "
        "live-store refusal and checks it (CL-378)")
    config.addinivalue_line(
        "markers",
        "live_state: declared in tests/live_state_tests.json - reads live store "
        "content; runs in the live lane only (CL-378)")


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

# ============================================================================
# CL-1387 (F121, 2026-12-11, session A5) — THE SUITE HOLDS NO CREDENTIAL.
# Research note `research/R-CL1387-suite-credentials.md`.
#
# THE GAP, NAMED (R3). The suite inherited the session's environment whole, live
# keys included, and every child a test started copied it (`env=dict(os.environ)`,
# `git_env.scrubbed`). pytest's long traceback prints each drawn frame's ARGUMENTS
# (`_code/code.py` `repr_args`), so a failing `subprocess.run(..., env=...)` printed
# the environment into the session: the Alpha Vantage key's value reached two
# transcripts that way (measured 2026-12-10). No command-text rule sees output.
#
# What this does that no single test requires: at import, the process drops every
# credential-named variable (`credential_law.withhold`, the rule's own name test),
# so no test and no child of any test holds one; and a value that comes back by
# another road (the live tree's `.env`, re-read by code under test) is replaced by
# `<secret>` in every report before it is shown (`alerts/content.py` `scrub`).
# Limit: a credential under a name the rule does not read as one is neither
# withheld nor scrubbed; processes outside pytest are not covered here.
from adaptive_apex.governance import credential_law as _cred  # noqa: E402

_WITHHELD = _cred.withhold(os.environ)
try:
    from adaptive_apex.alerts import content as _content  # noqa: E402
    _WITHHELD += [v for v in _content.secret_values() if len(v) >= _cred.SCRUB_MIN_LEN]
except Exception:                                            # no `.env`, or a tree without it
    _content = None


def _scrub_report(report) -> None:
    """Replace any withheld value in a report's failure text and captured sections. Never raises."""
    if not _WITHHELD or _content is None:
        return
    try:
        lr = report.longrepr
        if lr is not None and not isinstance(lr, tuple):
            text = str(lr)
            if any(v in text for v in _WITHHELD):
                report.longrepr = _content.scrub(text, _WITHHELD)
        report.sections = [(t, _content.scrub(c, _WITHHELD) if any(v in c for v in _WITHHELD) else c)
                           for t, c in report.sections]
    except Exception:
        pass

# ============================================================================
# CL-664 (F161, 2026-11-13) — THE SUITE'S SCRATCH HAS ONE OWNER.
# Research note `research/R-F161-temp-scratch-litter.md`.
#
# THE GAP, NAMED (R3). 203 `mkdtemp` sites decided for themselves whether to
# clean up, and those that cleaned with `rmtree(ignore_errors=True)` lost on
# git's read-only object files without a word: 146,606 folders in the system
# temp folder on 2026-11-13. What this does that no single test requires: at
# import, the controller makes ONE short root under the system temp folder and
# points this process and every child at it through tempfile's own selection
# order (TMPDIR, TEMP, TMP), so every test's and every child's scratch lands
# inside, whoever wrote the call. The controller removes the root at the end
# (read-only files included); a root whose controller died is swept by the next
# session. xdist workers and nested pytest runs inherit the root and never make
# or remove one. ~~pytest's own base stays where it was (PYTEST_DEBUG_TEMPROOT).~~
# (Struck 2026-11-29, F244 / CL-915, session A15: that kept one shared
# pytest-of-<user> folder, and its pytest-current entry ended runs in a
# PermissionError traceback.) pytest's own base now lives inside the session's
# root, and a nested run takes its own inside it, unless the user set
# PYTEST_DEBUG_TEMPROOT; see `scratch.enter_suite` and
# research/R-CL915-pytest-shared-basetemp.md.
from adaptive_apex.governance import scratch as _scratch  # noqa: E402

_SCRATCH_ROOT = _scratch.enter_suite()


def pytest_unconfigure(config):
    if _SCRATCH_ROOT is not None:
        left = _scratch.leave_suite(_SCRATCH_ROOT)
        if left:
            print(f"\nCL-664: the suite's scratch root kept {len(left)} path(s), "
                  f"e.g. {left[0]}; the next session's sweep retries")


_REPO_WATCH: dict = {}
#: F139 / CL-554: the controller's per-test timing (`governance/test_durations.py`).
#: Under xdist the reports reach the controller interleaved, summed by node id.
_DURATIONS: dict = {}


def pytest_sessionstart(session):
    if hasattr(session.config, "workerinput"):          # an xdist worker: the controller watches
        return
    from adaptive_apex.governance import repo_watch, test_durations
    _REPO_WATCH.update(repo_watch.start("pytest"))
    _DURATIONS.update(collector=test_durations.Collector(), t0=time.time(),
                      workers=session.config.getoption("numprocesses", None),
                      config=session.config)     # CL-706 part 3: read for `whole_files` at the finish


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_logreport(report):
    _scrub_report(report)                       # CL-1387: before any reporter keeps the text
    c = _DURATIONS.get("collector")
    if c is not None:
        # CL-706 part 3: the outcome too, so the row is a baseline of its commit
        c.add(report.nodeid, report.duration, failed=report.failed)


def _write_durations() -> None:
    """Never raises, and a session that ran no test writes no row."""
    c = _DURATIONS.get("collector")
    if c is None or not c.seconds:
        return
    from adaptive_apex.governance import test_durations
    now = time.time()
    cfg = _DURATIONS.get("config")
    try:                     # CL-706 part 3: was the run whole files, and was the tree its commit?
        whole = test_durations.whole_files(
            cfg.args, keyword=cfg.getoption("keyword", None), markexpr=cfg.getoption("markexpr", None),
            deselect=cfg.getoption("deselect", None), lf=bool(cfg.getoption("lf", False)))
    except Exception:                                   # noqa: BLE001
        whole = None
    test_durations.write(c.row(t=now, wall_s=now - _DURATIONS["t0"],
                               commit=test_durations.head_commit(),
                               workers=_DURATIONS.get("workers"),
                               lane=os.environ.get("AMOS_SUITE_LANE"),
                               clean=test_durations.tree_clean(test_durations.porcelain_now()),
                               whole_files=whole))


def pytest_sessionfinish(session, exitstatus):
    _cl378_record_exempted(session)       # CL-378, below: every process, workers included
    if hasattr(session.config, "workerinput") or not _REPO_WATCH:
        return
    from adaptive_apex.governance import repo_watch
    repo_watch.finish(_REPO_WATCH)
    _write_durations()


# ============================================================================
# CL-378 (F106, 2026-10-23) — THE LIVE STORE BOUNDARY AND THE TWO LANES.
# Research note `research/R-CL378-sealed-suite.md`.
#
# THE GAP, NAMED (R3). I02 above guards `data/health/` only; every other live
# store under `data/` and `artifacts/` could be written by a test, and the
# release gate runs the suite in a release whose `data/` and `artifacts/` are
# junctions onto the live tree. And nothing said which tests check CODE and
# which check LIVE STATE: on tracked fixtures alone 121 tests fail or skip that
# pass on live content (measured at a77951a, two sealed roots).
#
# What this does that no single test requires:
#   - `suite_store_guard` refuses a test's write under the live `data/` and
#     `artifacts/` (both spellings of a junction), records it, and fails the
#     test that provoked it even when the code swallowed the refusal; I02 keeps
#     `data/health/`;
#   - `tests/live_state_tests.json` declares the live-state tests (each with
#     the store it reads and why) and `suite_lanes` assigns every collected
#     test to exactly one lane: AMOS_SUITE_LANE=hermetic deselects the declared
#     ones BY NAME, =live runs only them, unset runs everything as before;
#   - the collection before any deselection is recorded on the config (the
#     manifest census reads it) and, when AMOS_SUITE_LANE_REPORT names a file,
#     written there with what each lane kept, so a sealed run's record states
#     what it did not run.
# Limits: a child process is guarded only when it is armed through the
# sealed runner's `sitecustomize`; the manifest is as complete as its last
# two-root measurement (`scripts/mc_cl378_sealed_suite.py`).
from adaptive_apex.governance import suite_lanes as _lanes  # noqa: E402
from adaptive_apex.governance import suite_store_guard as _store_guard  # noqa: E402

_ROOT = os.path.dirname(os.path.abspath(__file__))

#: NAMED EXCEPTIONS to the live-store boundary, read from
#: `tests/live_store_exemptions.json`: (test node id, store fragment), each
#: entry citing the logged fault that will remove it. MEASURED 2026-10-23: 59
#: tests in three families wrote a store on both sealed roots (CL-386 the
#: paper-test decision log, CL-333 the vintage ledger, CL-387 the creation
#: loop's data-gate state). An exempted write is ALLOWED and recorded; any
#: other store write is refused. The list may only shrink
#: (`tests/test_suite_store_guard.py`); a fix deletes its entries.
def _load_exemptions() -> tuple:
    import json as _json
    p = os.path.join(_ROOT, "tests", "live_store_exemptions.json")
    if not os.path.isfile(p):
        return ()
    with open(p, encoding="utf-8") as fh:
        tests = _json.load(fh).get("tests") or {}
    return tuple((node, frag) for node, e in sorted(tests.items()) for frag in e.get("stores") or ())


LIVE_STORE_EXEMPT: tuple = _load_exemptions()

# ARCH-06 §28.F (v1.7, addendum 932; F119 / CL-428): in a LINKED worktree the
# control records resolve to the MAIN tree (`live_root.main_tree_of`), so the
# guard covers the main tree's stores as well as the worktree's own, and the
# suite defaults to its hermetic lane — the live lane runs only through the
# sealed suite's export. An explicit AMOS_SUITE_LANE is always obeyed.
from adaptive_apex.governance import live_root as _live_root  # noqa: E402
_MAIN_TREE = _live_root.main_tree_of(_ROOT)
_GUARD_ROOTS = _store_guard.default_roots(_ROOT) + (
    _store_guard.default_roots(str(_MAIN_TREE)) if _MAIN_TREE is not None else [])
if _MAIN_TREE is not None and not os.environ.get(_lanes.ENV_LANE, "").strip():
    os.environ[_lanes.ENV_LANE] = _lanes.HERMETIC

_STORE_STATE = _store_guard.install(base=_ROOT, roots=_GUARD_ROOTS,
                                    exempt=LIVE_STORE_EXEMPT)
_STORE_STATE["owner"] = "conftest"          # this file's fixture fails the test, once


@pytest.fixture(autouse=True)
def _live_store_boundary(request):
    """Fail any test that provoked a live-store refusal, even where the code
    under test swallowed the exception (CL-378)."""
    before = _store_guard.refused_count()
    yield
    new = _store_guard.boundary_failures(before)
    if new and request.node.get_closest_marker("expects_live_store_refusal") is None:
        pytest.fail(
            "this test wrote, or tried to write, a live store: "
            + "; ".join(f"{ev} {p}" for _t, ev, p in new[:5])
            + (f" (+{len(new) - 5} more)" if len(new) > 5 else ""),
            pytrace=False)


def pytest_collection_modifyitems(session, config, items):
    lane = _lanes.requested_lane()
    manifest = _lanes.load(_ROOT)
    ids = [it.nodeid for it in items]
    config._amos_collected_ids = list(ids)
    for it in items:
        if _lanes.lane_of(it.nodeid, manifest) == _lanes.LIVE:
            it.add_marker(_lanes.MARKER)
    kept, dropped = _lanes.partition(ids, manifest, lane)
    if dropped:
        drop = set(dropped)
        config.hook.pytest_deselected(items=[it for it in items if it.nodeid in drop])
        items[:] = [it for it in items if it.nodeid not in drop]
    report = os.environ.get("AMOS_SUITE_LANE_REPORT")
    if report and os.environ.get("PYTEST_XDIST_WORKER", "gw0") == "gw0":
        _lanes.write_report(report, {"lane": lane, "collected_names": ids, "kept_names": kept,
                                     "deselected_names": dropped,
                                     "manifest_entries": len(manifest)})


def _cl378_record_exempted(session) -> None:
    """Every exempted write this process allowed, by test, beside the lane
    report: the sealed run reads them back to name an exemption whose test no
    longer writes (stale) — the list may only shrink, never go quietly dead."""
    report = os.environ.get("AMOS_SUITE_LANE_REPORT")
    if not report:
        return
    hits = sorted({t.split(" ")[0].replace("\\", "/") for t, _e, _p in _STORE_STATE.get("exempted", [])})
    worker = os.environ.get("PYTEST_XDIST_WORKER", "main")
    _lanes.write_report(f"{report}.exempted.{worker}.json",
                        {"worker": worker, "hit": hits,
                         "coordinated": _STORE_STATE.get("coordinated", 0),
                         "bytecode": _STORE_STATE.get("bytecode", 0)})
