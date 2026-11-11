"""CL-85 (F22 `HARNESS-HYGIENE`, 2026-10-09): the write fence a planted
harness arms around the code it measures. Every write outside the allowed
roots is refused at its site and recorded, including one the code under test
swallows; a write inside them, a bytecode cache write and a read-only child
are not leads; an unmediated child voids the hermetic claim."""

import ast
import os
import pathlib
import subprocess
import sys

import pytest

from adaptive_apex.research import write_fence

REPO = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture()
def roots(tmp_path):
    scratch, live = tmp_path / "scratch", tmp_path / "live"
    scratch.mkdir()
    live.mkdir()
    return scratch, live


def _fenced(scratch, fn):
    write_fence.arm([scratch])
    try:
        fn()
    finally:
        rep = write_fence.disarm()
    return rep


def test_a_write_outside_the_roots_is_refused_and_recorded(roots):
    scratch, live = roots

    def act():
        with pytest.raises(PermissionError, match="write fence"):
            (live / "store.json").write_text("x")
    rep = _fenced(scratch, act)
    assert not (live / "store.json").exists()
    assert [ev for ev, _ in rep["refused"]] == ["open"]
    assert rep["refused"][0][1].endswith("store.json")
    assert rep["hermetic"] is False


def test_a_refusal_the_code_swallows_is_still_on_the_record(roots):
    """The loop wraps its live regime-lag write in `except Exception: pass`."""
    scratch, live = roots

    def act():
        try:
            with open(live / "lag.json", "w") as fh:
                fh.write("x")
        except Exception:
            pass
    rep = _fenced(scratch, act)
    assert len(rep["refused"]) == 1 and rep["hermetic"] is False
    assert not (live / "lag.json").exists()


@pytest.mark.parametrize("op", ["replace", "remove", "mkdir", "append"])
def test_every_write_shape_into_the_live_tree_is_refused(roots, op):
    scratch, live = roots
    (live / "keep.json").write_text("old")
    tmp = scratch / "new.json"
    tmp.write_text("new")

    def act():
        with pytest.raises(PermissionError):
            if op == "replace":
                os.replace(tmp, live / "keep.json")
            elif op == "remove":
                os.remove(live / "keep.json")
            elif op == "mkdir":
                os.mkdir(live / "sub")
            else:
                with open(live / "keep.json", "a") as fh:
                    fh.write("+")
    rep = _fenced(scratch, act)
    assert (live / "keep.json").read_text() == "old"
    assert len(rep["refused"]) == 1


def test_writes_inside_the_roots_and_reads_anywhere_are_allowed(roots):
    scratch, live = roots
    (live / "read.json").write_text("r")

    def act():
        (scratch / "deep").mkdir()
        (scratch / "deep" / "a.json").write_text("a")
        os.replace(scratch / "deep" / "a.json", scratch / "b.json")
        assert (live / "read.json").read_text() == "r"
        with open(os.devnull, "w") as fh:
            fh.write("x")
    rep = _fenced(scratch, act)
    assert rep["refused"] == [] and rep["hermetic"] is True
    assert rep["allowed"] >= 3


def test_a_bytecode_cache_write_is_counted_not_refused(roots):
    scratch, live = roots
    cache = live / "__pycache__"
    cache.mkdir()

    def act():
        with open(cache / "mod.cpython-314.pyc", "wb") as fh:
            fh.write(b"\0")
    rep = _fenced(scratch, act)
    assert rep["refused"] == [] and rep["bytecode"] == 1


def test_a_disarmed_fence_refuses_nothing(roots):
    scratch, live = roots
    write_fence.arm([scratch])
    write_fence.disarm()
    assert not write_fence.armed()
    (live / "free.json").write_text("x")
    assert (live / "free.json").exists()


def test_children_are_counted_and_only_the_read_only_list_keeps_hermeticity(roots):
    scratch, _ = roots

    def read_only():
        # the judge's own form (`scripts/run_specifications.py`)
        subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO,
                       capture_output=True, text=True, timeout=30)
    rep = _fenced(scratch, read_only)
    assert rep["read_only_children"] == 1 and rep["unmediated"] == []
    assert rep["hermetic"] is True

    def other():
        subprocess.run([sys.executable, "-c", "pass"], timeout=60)
    rep = _fenced(scratch, other)
    assert len(rep["unmediated"]) == 1 and rep["hermetic"] is False


def test_a_fence_with_no_roots_is_refused():
    with pytest.raises(ValueError):
        write_fence.arm([])


@pytest.mark.parametrize("script", ["scripts/plant_strategies.py",
                                    "scripts/plant_buckets.py"])
def test_both_plant_harnesses_fence_the_judge_call(script):
    """By AST: the fence is armed before `judge_survivor` and disarmed in the
    `finally` of the same `try`, and the harness's verdict row carries the
    hermetic flag."""
    tree = ast.parse((REPO / script).read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "judge")
    found = False
    body = list(ast.walk(fn))
    for node in body:
        if not isinstance(node, ast.Try):
            continue
        calls = {getattr(c.func, "attr", "") for c in ast.walk(node) if isinstance(c, ast.Call)}
        fin = {getattr(c.func, "attr", "") for s in node.finalbody for c in ast.walk(s)
               if isinstance(c, ast.Call)}
        if "judge_survivor" in calls and "disarm" in fin:
            found = True
    assert found, f"{script}: judge_survivor is not inside a fenced try/finally"
    src = ast.unparse(fn)
    assert src.index("write_fence.arm(") < src.index("judge_survivor(")
    assert "rec['hermetic']" in src


_WIN = pytest.mark.skipif(os.name != "nt", reason="the Win32 long-path prefix exists only on Windows")
_LONG = "\\\\?\\"


@_WIN
def test_plant_a_long_path_prefixed_write_inside_a_root_is_allowed(roots):
    """CL-391 (F22, 2026-10-26), plant: prod-18's sealed runner armed the fence
    over its work folder and pytest opened its own tmp lock under the
    prefixed spelling; the fence compared that spelling with an unprefixed
    root and refused a write the folder plainly held. RED before the fix with
    the prefixed path on the record. Both spellings of the root are tried."""
    scratch, _ = roots

    def act():
        with open(_LONG + str(scratch / "lock"), "w") as fh:
            fh.write("x")
        os.replace(_LONG + str(scratch / "lock"), _LONG + str(scratch / "lock2"))
        os.mkdir(_LONG + str(scratch / "sub"))
        # a name only the prefix can spell is still a file inside the root
        with open(_LONG + str(scratch / "sub") + "\\spaced.txt ", "w") as fh:
            fh.write("x")
    rep = _fenced(scratch, act)
    assert rep["refused"] == [] and rep["hermetic"] is True
    write_fence.arm([_LONG + str(scratch)])
    try:
        (scratch / "plain.json").write_text("p")
    finally:
        rep = write_fence.disarm()
    assert rep["refused"] == []


@_WIN
def test_twin_a_prefixed_spelling_that_names_another_folder_is_still_refused(roots):
    """CL-391, twin: Win32 does NOT normalise a prefixed path, so `root.` is
    another folder (measured: the write lands there) while `abspath` reads it
    as `root`. Stripping the prefix blindly would let that write out of the
    fence; it, a prefixed write outside, and a prefixed `..` stay refused."""
    scratch, live = roots
    os.mkdir(_LONG + str(scratch) + ".")
    targets = [_LONG + str(scratch) + ".\\escape.json",
               _LONG + str(live / "out.json"),
               _LONG + str(scratch) + "\\..\\live\\dotdot.json"]
    for t in targets:
        def act(t=t):
            with pytest.raises(PermissionError):
                open(t, "w").close()
        rep = _fenced(scratch, act)
        assert len(rep["refused"]) == 1, t
    # the pre-fold fence's own escape (measured by the gate): a root armed in
    # its prefixed spelling took `root.` for `root`
    write_fence.arm([_LONG + str(scratch)])
    try:
        with pytest.raises(PermissionError):
            open(targets[0], "w").close()
    finally:
        rep = write_fence.disarm()
    assert len(rep["refused"]) == 1
    assert not os.path.exists(_LONG + str(scratch) + ".\\escape.json")
    assert not (live / "out.json").exists() and not (live / "dotdot.json").exists()


@_WIN
def test_the_unprefixed_reading_names_only_the_same_file():
    """CL-391: what `_unprefix` strips and what it keeps, as data."""
    u = write_fence._unprefix
    assert u(_LONG + "C:\\a\\b") == "C:\\a\\b"
    assert u(_LONG + "UNC\\srv\\sh\\x") == "\\\\srv\\sh\\x"
    for kept in (_LONG + "C:\\a.\\b", _LONG + "C:\\a\\..\\b", _LONG + "C:\\a\\b ",
                 _LONG + "C:\\a\\\\b", _LONG + "Volume{0}\\a", _LONG + "GLOBALROOT\\x", "\\\\.\\nul"):
        assert u(kept) == kept, kept
    assert write_fence._unprefix("\\\\.\\C:\\a", "\\\\.\\") == "C:\\a"


_B = chr(92)


def _admin_share(path) -> str:
    """`path` spelt through the SMB redirector's admin share, or "" when the
    path has no drive letter or the share cannot be reached on this machine."""
    p = os.path.abspath(str(path))
    if len(p) < 3 or p[1:3] != ":" + _B:
        return ""
    unc = _B * 2 + "localhost" + _B + p[0] + "$" + p[2:]
    return unc if os.path.isdir(unc) else ""


@_WIN
def test_plant_a_redirector_spelling_of_a_folder_inside_a_root_is_allowed(roots):
    """CL-417 (F22, 2026-10-28), plant: the fence read its roots by spelling,
    so a write through the admin share (by any host name, and its long-path
    UNC form) into a folder INSIDE its root was refused, a permanent false
    red in the sealed lane (measured: 7 of 13 spellings of one folder). RED
    before the fix. It is now re-spelt under the root by folder identity and
    counted, in both directions of arming."""
    scratch, _ = roots
    unc = _admin_share(scratch)
    if not unc:
        pytest.skip("no admin share reachable for the temporary folder")
    (scratch / "sub").mkdir()
    by_ip = _B * 2 + "127.0.0.1" + unc[len(_B * 2 + "localhost"):]
    long_unc = _LONG + "UNC" + unc[1:]

    def act():
        with open(unc + _B + "a.txt", "w") as fh:
            fh.write("x")
        with open(by_ip + _B + "sub" + _B + "b.txt", "w") as fh:
            fh.write("x")
        with open(long_unc + _B + "c.txt", "w") as fh:
            fh.write("x")
        os.mkdir(unc + _B + "made")
    rep = _fenced(scratch, act)
    assert rep["refused"] == [] and rep["hermetic"] is True
    assert rep["identity"] == 4
    assert (scratch / "sub" / "b.txt").exists() and (scratch / "c.txt").exists()
    assert (scratch / "made").is_dir()
    # a root armed in the redirector's spelling holds the drive spelling too
    write_fence.arm([unc])
    try:
        (scratch / "plain.json").write_text("p")
    finally:
        rep = write_fence.disarm()
    assert rep["refused"] == [] and rep["identity"] == 1


@_WIN
def test_twin_a_redirector_write_that_lands_outside_a_root_is_still_refused(roots):
    """CL-417, twin: identity must not open the fence for a write that LANDS
    outside. A junction inside the root onto a live folder (Windows resolves
    it through the share too), a share spelling of the live folder, and a
    `..` hop out are each refused, in the share and drive spellings."""
    import _winapi
    scratch, live = roots
    unc = _admin_share(scratch)
    if not unc:
        pytest.skip("no admin share reachable for the temporary folder")
    _winapi.CreateJunction(str(live), str(scratch / "j"))
    targets = [unc + _B + "j" + _B + "via_share.json", str(scratch / "j" / "via_drive.json"),
               _admin_share(live) + _B + "direct.json",
               unc + _B + ".." + _B + "live" + _B + "hop.json"]
    for t in targets:
        def act(t=t):
            with pytest.raises(PermissionError):
                open(t, "w").close()
        rep = _fenced(scratch, act)
        assert len(rep["refused"]) == 1 and rep["identity"] == 0, t
    assert list(live.iterdir()) == []


@_WIN
def test_twin_an_identity_match_alone_does_not_open_the_fence(roots, monkeypatch):
    """CL-417, twin: Windows file ids can be zero or unstable on some file
    systems (bpo-33935, bpo-40095), so a FALSE identity match must not let a
    write out. Three false matches, each onto the root's own id: every folder
    reporting one id, the live SIBLING colliding, and a same-named folder
    elsewhere colliding. Each live write is still refused; with no id at all,
    nothing is re-spelt. (Found by this fold's own break test: with one id
    comparison, the first two let the write out.)"""
    scratch, live = roots
    twin = live / scratch.name
    twin.mkdir()
    real = write_fence._identity
    root_id = real(str(scratch))
    if not _admin_share(live):
        pytest.skip("no admin share reachable for the temporary folder")
    collide = {
        "constant": lambda path: (1, 1),
        "sibling": lambda path: root_id if os.path.samefile(path, live) else real(path),
        "same_name": lambda path: root_id if os.path.samefile(path, twin) else real(path),
    }
    for how, fake in collide.items():
        monkeypatch.setattr(write_fence, "_identity", fake)
        folder = twin if how == "same_name" else live
        target = _admin_share(folder) + _B + "store.json"

        def act(target=target):
            with pytest.raises(PermissionError):
                open(target, "w").close()
        rep = _fenced(scratch, act)
        assert len(rep["refused"]) == 1 and rep["identity"] == 0, how
        assert not os.path.exists(target), how
    monkeypatch.setattr(write_fence, "_identity", lambda path: None)
    target = write_fence._norm(_admin_share(scratch) + _B + "x")
    assert write_fence._respelt(target, (write_fence._norm(scratch),)) is None
    assert not (live / "store.json").exists()


# CL-660 (F106, found by CL-566's build): a refused `tempfile` call must FAIL,
# not retry. On Windows `tempfile` reads a PermissionError at its mkdir/open as
# a name collision and retries up to TMP_MAX (2147483647), so before the fix a
# fenced mkdtemp outside the roots never returned. Each plant runs in a child
# with a timeout, so a regression reads RED instead of hanging the suite.
_TEMPFILE_CHILD = r"""
import sys, tempfile
sys.path.insert(0, sys.argv[1])
from adaptive_apex.research import write_fence as wf
root, target, call = sys.argv[2:5]
wf.arm([root])
try:
    made = {"mkdtemp": lambda: tempfile.mkdtemp(dir=target),
            "mkstemp": lambda: tempfile.mkstemp(dir=target),
            "named": lambda: tempfile.NamedTemporaryFile(dir=target, delete=False).name,
           }[call]()
    rep = wf.disarm()
    print("MADE", rep["allowed"], len(rep["refused"]))
except PermissionError:
    rep = wf.disarm()
    print("REFUSED", len(rep["refused"]), rep["refused"][0][0])
"""


def _tempfile_child(root, target, call):
    r = subprocess.run([sys.executable, "-c", _TEMPFILE_CHILD, str(REPO), str(root),
                        str(target), call], capture_output=True, text=True, timeout=60)
    return r.stdout.split()


@pytest.mark.parametrize("call", ["mkdtemp", "mkstemp", "named"])
def test_plant_cl660_a_refused_tempfile_call_fails_at_once(roots, call):
    scratch, live = roots
    out = _tempfile_child(scratch, live, call)          # mkdtemp, mkstemp: timed out on the fault
    assert out[:2] == ["REFUSED", "1"], out
    # NamedTemporaryFile was already refused at once: `io.open` audits the
    # FOLDER path in write mode before tempfile's name loop begins
    assert out[2] == {"mkdtemp": "tempfile.mkdtemp", "mkstemp": "tempfile.mkstemp",
                      "named": "open"}[call], out
    assert list(live.iterdir()) == []                   # nothing landed


@pytest.mark.parametrize("call", ["mkdtemp", "mkstemp", "named"])
def test_twin_cl660_a_tempfile_call_inside_the_roots_is_allowed_and_counted_once(roots, call):
    scratch, _live = roots
    out = _tempfile_child(scratch, scratch, call)
    # the fix adds no count: mkdtemp and mkstemp are one write each, and
    # NamedTemporaryFile two (the folder-path open event and the file)
    assert out == ["MADE", {"named": "2"}.get(call, "1"), "0"], out
