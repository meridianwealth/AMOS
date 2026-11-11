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
*(Dated note, 2026-10-26, CL-392: two spellings per root were not enough. An
8.3 short name, an admin share (`\\\\localhost\\C$\\...`, `\\\\?\\UNC\\...`) or
a junction OUTSIDE the roots reached a store unrefused, and the long-path strip
read `\\\\?\\UNC\\...` as a relative path and `data.` as `data`. A write the
spellings place outside every root is now read by the IDENTITY of the folders
it passes through (`_by_identity`: one `stat`, cached per folder against its
own identity), which every spelling of one folder shares; it is reported under
the root's own spelling, so exemptions match as before. Measured against
Windows' own answer by `scripts/mc_cl392_store_guard_spelling.py`.)*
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
#: A sealed LANE's own stores (os.pathsep-joined), guarded in every child the
#: lane spawns whatever that child's cwd. Distinct from ENV_CHILD, whose
#: default is the child's cwd: CL-411's residue (F106, 2026-10-27).
ENV_LANE_ROOTS = "AMOS_SUITE_STORE_LANE_ROOTS"
STORE_DIRS = ("data", "artifacts")
#: Carved out: governed by conftest's I02 boundary, with its own exemption.
CARVE_OUT = ("data/health",)
#: The process-wide state, on `sys`, so two copies of this file (the tree's
#: module and a `-p` plugin written from its source) share ONE hook and ONE record.
_STATE_ATTR = "_amos_suite_store_guard"
_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC


class LiveStoreWrite(PermissionError):
    """A test tried to write a live store."""


_LONG = "\\\\?\\"


def _unprefixed(raw: str) -> str:
    """`raw` without the Win32 long-path prefix, but only when both spellings
    name one file (CL-392, the rule `research/write_fence.py` `_unprefix`
    carries for CL-391, restated because this file may import nothing from the
    tree): Win32 does not normalise a prefixed path, so `\\\\?\\C:\\data.\\x`
    is the folder `data.` and stripping it would read `data`. A drive or
    `UNC\\` spelling already in normal form is stripped (`UNC\\` to `\\\\`, never
    to a relative `UNC\\...`); any other keeps its prefix, read literally."""
    if os.name != "nt" or not raw.startswith(_LONG):
        return raw
    rest = raw[4:]
    if rest[:4].upper() == "UNC\\":
        cand = "\\\\" + rest[4:]
    elif len(rest) >= 3 and rest[0].isalpha() and rest[1:3] == ":\\":
        cand = rest
    else:
        return raw
    return cand if os.path.abspath(cand) == cand else raw


def _norm(p) -> str:
    raw = _unprefixed(os.fsdecode(p))
    if raw.startswith(_LONG):
        return os.path.normcase(raw)              # literal: Win32 does not normalise it
    return os.path.normcase(os.path.abspath(raw))


def _identity(path):
    """(volume, file id) of an EXISTING folder, following junctions; None when
    it cannot be read. Every spelling of one folder (8.3 short name, `\\\\?\\`,
    an admin share by any host name, a junction elsewhere) has the same one
    (measured 2026-10-26, CL-392)."""
    try:
        s = os.stat(path)
    except (OSError, ValueError):
        return None
    return (s.st_dev, s.st_ino) if s.st_ino else None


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


def _ids(st: dict) -> dict:
    """{identity: (kind, lexical spelling)} for every root and carve-out that
    exists, read once per path and retried while one is missing (a fixtures
    root may be created after the guard is armed)."""
    ids = st.setdefault("ids", {})
    done = st.setdefault("ids_for", set())
    for kind in ("carve", "roots"):
        for r in st[kind]:
            if (kind, r) in done:
                continue
            i = _identity(r)
            if i is not None:
                done.add((kind, r))
                if kind == "carve" or i not in ids:
                    ids[i] = (kind, r)
    return ids


def _by_identity(st: dict, p: str):
    """CL-392: the canonical spelling of `p` under a guarded root, found by the
    identity of the folders it passes through, or None. The guard compared
    SPELLINGS only, so an 8.3 short name, an admin share or a junction outside
    the roots reached a live store unrefused. Walks up from `p`'s folder to the
    first one whose identity is a root's (guarded) or a carve-out's (not);
    each folder's answer is cached against its own identity, so a write costs
    one `stat` once its folder is known, and a folder replaced by a junction
    is read again."""
    ids = _ids(st)
    if not ids:
        return None
    cache = st.setdefault("id_cache", {})
    parent, name = os.path.split(p)
    here = _identity(parent)
    if here is None:
        return None
    hit = cache.get(parent)
    if hit is not None and hit[0] == here:
        return None if hit[1] is None else os.path.join(hit[1], name)
    found, d, tail, i = None, parent, [], here
    for _ in range(64):
        if i is not None and i in ids:
            kind, r = ids[i]
            found = None if kind == "carve" else os.path.join(r, *reversed(tail))
            break
        known = cache.get(d) if d != parent else None
        if known is not None and i is not None and known[0] == i:
            found = None if known[1] is None else os.path.join(known[1], *reversed(tail))
            break
        up, leaf = os.path.split(d)
        if up == d or not leaf:
            break
        tail.append(leaf)
        d, i = up, _identity(up)
    if found is not None:
        found = os.path.normcase(found)
        if _under(found, st["carve"]):
            found = None
    if len(cache) > 4096:
        cache.clear()
    cache[parent] = (here, found)
    return None if found is None else os.path.join(found, name)


def _guarded(st: dict, path):
    """The path a write would land on, spelled under its guarded root, or None
    when it lands under no root (or under a carve-out)."""
    try:
        p = _norm(path)
    except (TypeError, ValueError):            # a file descriptor, not a path
        return None
    if _under(p, st["roots"]):
        return None if _under(p, st["carve"]) else p
    return _by_identity(st, p)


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


def _refuse(st: dict, event: str, path, p: str, args=()) -> None:
    """`p` is the path as `_guarded` spelled it under its root."""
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
            g = _guarded(st, path) if writes else None
            if g is not None:
                _refuse(st, event, path, g, args)
        elif event in ("os.rename", "os.replace", "os.link", "os.symlink"):
            for p in args[:2]:
                g = None if p is None or isinstance(p, int) else _guarded(st, p)
                if g is not None:
                    _refuse(st, event, p, g)
        elif event in ("os.remove", "os.rmdir", "os.truncate", "shutil.rmtree"):
            p = args[0]
            g = None if p is None or isinstance(p, int) else _guarded(st, p)
            if g is not None:
                _refuse(st, event, p, g)
        elif event == "tempfile.mkstemp":
            # CL-660 (F106, 2026-11-11): tempfile audits each candidate name
            # OUTSIDE the loop that, on Windows, reads a PermissionError as a
            # name collision and retries up to TMP_MAX (2147483647 there), so
            # a LiveStoreWrite at the `os.open` inside it hung the test. The
            # name is refused here and the call ends. `tempfile.mkdtemp` is
            # left to the folder rule below: a folder is allowed.
            p = args[0]
            g = None if p is None or isinstance(p, int) else _guarded(st, p)
            if g is not None:
                _refuse(st, event, p, g)
        elif event == "os.mkdir":
            p = args[0]
            # a folder carries no content; counted, never refused (`_coordination`)
            g = None if isinstance(p, int) else _guarded(st, p)
            if g is not None:
                _refuse(st, event, p, g)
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
    """`sitecustomize` entry: arm in a child Python process when asked to.

    Two requests, either or both. `ENV_LANE_ROOTS` arms the sealed lane's own
    stores, so a child the lane spawns guards the stores the lane guards and
    NOT its cwd. Before CL-411's residue was measured (F106, 2026-10-27), the
    runner set `ENV_CHILD` for the whole lane, so an executor test's child,
    running in the TEST's temporary estate, had that estate's own `data/`
    refused: 9 of the sealed lane's 115 failures, none a code defect.
    `ENV_CHILD` keeps its meaning, the child's cwd stores, for a caller that
    sets it explicitly."""
    lane = [r for r in os.environ.get(ENV_LANE_ROOTS, "").split(os.pathsep) if r]
    if lane:
        install(roots=lane)
    if os.environ.get(ENV_CHILD) == "1":
        install()
