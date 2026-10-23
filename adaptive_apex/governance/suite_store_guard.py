"""The suite's LIVE STORE write boundary — CL-378 (F106 `SEALED-SUITE`, 2026-10-23).

**THE GAP, NAMED BEFORE THE BUILD (R3).** The root `conftest.py` refused test
writes under `data/health/` only (I02 HC-BOUNDARY, 2026-10-02). Every other
live store — `data/tester/`, `data/loop_state/`, `data/trials/`, the order
journal, `artifacts/` — could be written by a test, and the release gate runs
the suite inside a candidate release whose `data/` and `artifacts/` are
JUNCTIONS onto the live tree (`tools/release.py` `run_suite`; CL-370's
`suite_compare.run_compared` does the same for both sides). So a gate run
could write the stores the loops were writing at the same moment, and nothing
said so. Measured 2026-10-22 (`research/SPLIT-breaktest.md` §5): a write through
a junction lands in the target, and `Path.resolve()` ESCAPES the junction to
the live path, so a guard that compares lexical paths only misses it.

**WHAT THIS DOES.** `install()` arms, once per process, a PEP 578 audit hook
that refuses (raises `LiveStoreWrite`, a `PermissionError`, at the write site)
every write-capable `open`, `os.rename`/`os.replace` (either end),
`os.remove`, `os.rmdir`, `os.truncate` and `shutil.rmtree` whose target lies
under a guarded root (creating a folder is counted, never refused), while a
test is running (`PYTEST_CURRENT_TEST` is set). Each root is guarded under
BOTH spellings — its lexical absolute path and its real path — so a junction
is covered whichever way the code reaches it, with no per-open `realpath`.
Every refusal is recorded; `boundary_failures()` lets a fixture fail the test
that provoked it even where the code under test swallowed the exception (the
estate wraps many writes in `except Exception: pass`).

**WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE.** It covers every store under
`data/` and `artifacts/` and any future one without touching a write site; it
names the test, the event and the path; it is self-contained (standard library
only, `pytest` imported lazily) so the release gate can load it with `-p` into
an OLDER base commit that predates it — CL-370's plugin route — and record
that it did; and with `AMOS_SUITE_STORE_GUARD=1` in a child's environment the
same file armed as `sitecustomize` covers child Python processes too.

**WHAT IT LEAVES ALONE.** Reads: a test may read the live estate (the live
lane does, by declaration). `data/health/` stays I02's (`conftest.py`), with
I02's own named exemption, so this guard carves it out rather than govern it
twice. A `.pyc` under `__pycache__` is the interpreter's cache, not estate
state, and a `.rwlock` pair-lock sidecar opened for locking changes no
content: both are allowed and COUNTED, by `research/write_fence.py`'s own two
rules (CL-289 bytecode, CL-233 coordination), restated here because this file
may import nothing from the tree.

**LIMITS, STATED (the contrary source carried as limits).** PEP 578 (A,
normative): audit hooks are "not a sandbox" — C code that writes without an
event, `ctypes`, and a non-Python child are not mediated. This is a tripwire on
Python-level writes. Writes made OUTSIDE a test (collection, session hooks)
are not refused: `repo_watch` records its own session row by design.

Basis: Gruber et al., *An Empirical Study of Flaky Tests in Python* (ICST 2021,
A): a "polluter" test changes shared state another reads; Gyori et al., PolDet
(ISSTA 2015, A): "324 polluting tests ... 194 are relevant" — a refusal is a
lead to read, not a confirmed defect.
"""
from __future__ import annotations

import os
import sys

ENV_ROOTS = "AMOS_SUITE_STORE_ROOTS"      # os.pathsep-joined roots; default <cwd>/data, <cwd>/artifacts
ENV_CHILD = "AMOS_SUITE_STORE_GUARD"      # "1": a child armed through sitecustomize
STORE_DIRS = ("data", "artifacts")
#: Carved out: governed by conftest's I02 boundary, with its own exemption.
CARVE_OUT = ("data/health",)
#: The process-wide state, on `sys`, so two copies of this file (the tree's
#: module and a `-p` plugin written from its source) share ONE hook and ONE record.
_STATE_ATTR = "_amos_suite_store_guard"
_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC


class LiveStoreWrite(PermissionError):
    """A test tried to write a live store."""


def _norm(p) -> str:
    raw = os.fsdecode(p)
    if raw.startswith("\\\\?\\"):
        raw = raw[4:]
    return os.path.normcase(os.path.abspath(raw))


def _spellings(path) -> list:
    """A root's lexical absolute path and its real path (a junction's target)."""
    lex = _norm(path)
    out = [lex]
    try:
        real = os.path.normcase(os.path.realpath(lex))
        if real != lex:
            out.append(real)
    except OSError:
        pass
    return out


def default_roots(base=None) -> list:
    b = os.path.abspath(base or os.getcwd())
    return [os.path.join(b, d) for d in STORE_DIRS]


def state() -> dict:
    """The armed state, or {} when no copy of this guard is armed."""
    return getattr(sys, _STATE_ATTR, None) or {}


def _under(p: str, roots) -> bool:
    return any(p == r or p.startswith(r + os.sep) for r in roots)


def _guarded(st: dict, path) -> bool:
    try:
        p = _norm(path)
    except (TypeError, ValueError):            # a file descriptor, not a path
        return False
    if not _under(p, st["roots"]) or _under(p, st["carve"]):
        return False
    return True


def _bytecode(event: str, p: str) -> bool:
    """`write_fence._bytecode_write`'s rule (CL-289), restated because this
    file may import nothing from the tree: a `.pyc`, CPython's `.pyc.<id>`
    temporary, or the mkdir of a missing `__pycache__`."""
    if os.path.basename(p) == "__pycache__":
        return event == "os.mkdir"
    if os.path.basename(os.path.dirname(p)) != "__pycache__":
        return False
    tail = p.rsplit(".pyc", 1)
    return p.endswith(".pyc") or (len(tail) == 2 and tail[1][:1] == "." and tail[1][1:].isdigit())


def _coordination(event: str, args, p: str) -> bool:
    """`write_fence._coordination_write`'s rule (CL-233), restated and
    widened by measurement: a lock sidecar opened for locking changes no
    estate content — `pair_lock`'s `.rwlock` and `locked_append`'s `.lock`
    (`adaptive_apex/governance/locked_append.py`, `open(path + ".lock", "a+b")`)
    — and so does creating an empty FOLDER, every content write inside which is
    still guarded. Measured 2026-10-23: refusing a missing folder's creation made
    outcomes depend on TEST ORDER in a fixtures-only root (whichever test ran first
    in a worker owned the creation; 67 refusals across 56 tests, none a content
    write), which is the order dependence (Gruber et al., ICST 2021) a boundary
    must not manufacture."""
    if event == "os.mkdir":
        return True
    if event != "open":
        return False
    mode = (tuple(args) + (None, None))[1]
    return p.endswith((".rwlock", ".lock")) and str(mode or "") in ("a+", "a+b", "ab+")


def _exempt_match(node: str, p: str, entry_node: str, frag: str) -> bool:
    """An exemption names a TEST (a function id covers its parameters; a bare
    file covers its every test, for a family whose writer depends on order) and a
    STORE: a bare file name matches that basename; a fragment with a slash
    matches anywhere in the path (`data/cache/vintages/` covers every
    symbol's ledger, `data/loop_state/x.json` covers its `.<pid>.tmp`)."""
    if not (node == entry_node or node.split("[", 1)[0] == entry_node
            or ("::" not in entry_node and node.startswith(entry_node + "::"))):
        return False
    posix = p.replace(os.sep, "/")
    f = os.path.normcase(frag).replace(os.sep, "/")
    if "/" not in f:
        return posix.rsplit("/", 1)[-1] == f
    return ("/" + f) in posix or posix.startswith(f)


def _refuse(st: dict, event: str, path, args=()) -> None:
    p = _norm(path)
    if _bytecode(event, p):
        st["bytecode"] += 1
        return
    if _coordination(event, args, p):
        st["coordinated"] += 1
        return
    test = os.environ.get("PYTEST_CURRENT_TEST", "?")
    node = test.split(" ")[0].replace("\\", "/")
    if any(_exempt_match(node, p, n, frag) for n, frag in st["exempt"]):
        st["exempted"].append((test, event, os.fsdecode(path)))
        return
    st["refused"].append((test, event, os.fsdecode(path)))
    raise LiveStoreWrite(
        f"{event} on a live store refused during a test: {os.fsdecode(path)!r}. "
        "Give the code a temporary root (tmp_path), or declare the test "
        "live-state and keep it read-only (CL-378, suite_store_guard).")


def _hook(event, args):
    st = getattr(sys, _STATE_ATTR, None)
    if not st or st["busy"][0] or "PYTEST_CURRENT_TEST" not in os.environ:
        return
    st["busy"][0] = True
    try:
        if event == "open":
            path, mode, flags = args[0], args[1], args[2]
            if path is None or isinstance(path, int):
                return
            if mode is not None:
                writes = any(c in str(mode) for c in "wax+")
            else:
                writes = bool(isinstance(flags, int) and flags & _WRITE_FLAGS)
            if writes and _guarded(st, path):
                _refuse(st, event, path, args)
        elif event in ("os.rename", "os.replace", "os.link", "os.symlink"):
            for p in args[:2]:
                if p is not None and not isinstance(p, int) and _guarded(st, p):
                    _refuse(st, event, p)
        elif event in ("os.remove", "os.rmdir", "os.truncate", "shutil.rmtree"):
            p = args[0]
            if p is not None and not isinstance(p, int) and _guarded(st, p):
                _refuse(st, event, p)
        elif event == "os.mkdir":
            p = args[0]
            # a folder carries no content; counted, never refused (`_coordination`)
            if not isinstance(p, int) and _guarded(st, p):
                _refuse(st, event, p)
    finally:
        st["busy"][0] = False


def install(roots=None, *, exempt=(), carve_out=None, base=None) -> dict:
    """Arm the guard once per process and return its state.

    `roots` defaults to `AMOS_SUITE_STORE_ROOTS`, else `<base or cwd>/data` and
    `/artifacts`; `carve_out` defaults to `CARVE_OUT` under the same base.
    A second call (another copy of this file) ADDS its roots and exemptions to
    the armed state and never adds a second hook."""
    b = os.path.abspath(base or os.getcwd())
    if roots is None:
        env = os.environ.get(ENV_ROOTS, "")
        roots = [r for r in env.split(os.pathsep) if r] or default_roots(b)
    carve = [os.path.join(b, *c.split("/")) for c in (CARVE_OUT if carve_out is None else carve_out)]
    st = getattr(sys, _STATE_ATTR, None)
    if not st:
        st = {"roots": [], "carve": [], "exempt": [], "refused": [], "exempted": [],
              "busy": [False], "owner": None, "armed_by": [],
              "bytecode": 0, "coordinated": 0}
        setattr(sys, _STATE_ATTR, st)
        sys.addaudithook(_hook)
    for r in roots:
        for s in _spellings(r):
            if s not in st["roots"]:
                st["roots"].append(s)
    for c in carve:
        for s in _spellings(c):
            if s not in st["carve"]:
                st["carve"].append(s)
    for e in exempt:
        if tuple(e) not in st["exempt"]:
            st["exempt"].append(tuple(e))
    st["armed_by"].append(__name__)
    return st


def armed() -> bool:
    return bool(state())


def boundary_failures(since: int) -> list:
    return list(state().get("refused", [])[since:])


def refused_count() -> int:
    return len(state().get("refused", []))


# ------------------------------------------------------------ pytest plugin
# Loaded either as the tree's module (conftest imports it) or as a `-p`
# plugin written from this source into an older base. Whichever copy arms
# first OWNS the per-test fixture, so a test fails once, never twice.
try:                                              # a child via sitecustomize may lack pytest
    import pytest as _pytest
except Exception:                                 # pragma: no cover - no pytest in that process
    _pytest = None

if _pytest is not None:
    @_pytest.fixture(autouse=True)
    def _amos_live_store_boundary(request):
        st = state()
        if not st:
            yield
            return
        if st.get("owner") is None:
            st["owner"] = __name__
        mine = st.get("owner") == __name__
        before = len(st["refused"])
        yield
        new = st["refused"][before:]
        if mine and new and request.node.get_closest_marker("expects_live_store_refusal") is None:
            _pytest.fail(
                "this test wrote, or tried to write, a live store: "
                + "; ".join(f"{ev} {p}" for _t, ev, p in new[:5])
                + (f" (+{len(new) - 5} more)" if len(new) > 5 else ""),
                pytrace=False)

    def pytest_configure(config):
        config.addinivalue_line(
            "markers",
            "expects_live_store_refusal: the test deliberately provokes the "
            "live-store refusal and checks it (CL-378)")


def child_bootstrap() -> None:
    """`sitecustomize` entry: arm in a child Python process when asked to."""
    if os.environ.get(ENV_CHILD) == "1":
        install()
