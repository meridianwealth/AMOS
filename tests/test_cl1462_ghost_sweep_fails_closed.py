"""F346 / CL-1462 — the ghost sweep FAILS CLOSED on a read it could not make,
and a kill is recorded as one only when the process is seen to have gone.

The row (vault 05-build/open-items.md, CL-1462): on 2026-12-14, under a
machine short of virtual memory, `scripts/daemon_manager.py` killed 14
standing loops as ghosts. Every one was the base-interpreter CHILD of a
release loop's venv redirector, which the pid record names. The sweep counted
the child as managed only through `psutil.Process(pid).children()`, and
`_descendants` swallowed that read's failure (`except Exception: continue`),
so the child read as a LOOP no pid file owns. And `clear_unmanaged` wrote
`action: "killed"` after `taskkill` whatever it returned: the cross_asset
child pid 16012 (one create time) is recorded "killed" five times between
2026-12-14 and 2026-12-17.

Plants (red on the base, before the build):
  * a failed process-tree read kills the venv-launched loop's own child;
  * a process whose ancestry cannot be read is killed as a ghost;
  * a kill that did not take is recorded "killed" and reported cleared.
Twins (green before and after, same path, healthy):
  * a real stray is still cleared when the tree read fails;
  * a kill that took is recorded "killed" and reported cleared.

Real processes in a temp tree, the manager's ROOT redirected to it, as
`tests/test_f69_ghost_identity.py` does.
"""
import importlib.util
import json
import os
import subprocess
import sys
import time

import pytest

from adaptive_apex.runtime import process_identity as PI

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pytestmark = pytest.mark.skipif(not PI.available(), reason="psutil not importable")

SLEEPER = "import time\nwhile True: time.sleep(0.2)\n"


def _dm(root, loops):
    spec = importlib.util.spec_from_file_location(
        "cl1462_dm_under_test", os.path.join(HERE, "scripts", "daemon_manager.py"))
    dm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dm)
    dm.ROOT, dm.PID_DIR, dm.LOOPS = str(root), str(root / "data" / "daemon"), loops
    return dm


@pytest.fixture
def tree(tmp_path):
    (tmp_path / "root" / "scripts").mkdir(parents=True)
    for f in ("scripts/loop_tester.py", "scripts/regime_loop.py"):
        (tmp_path / "root" / f).write_text(SLEEPER, encoding="utf-8")
    loops = {"tester": (["scripts/loop_tester.py", "--continuous"], "data/t.log"),
             "regime": (["scripts/regime_loop.py"], "data/r.log")}
    procs = []

    def spawn(argv, cwd):
        p = subprocess.Popen([sys.executable] + argv, cwd=str(cwd),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        procs.append(p)
        return p
    yield tmp_path, loops, spawn
    for p in procs:
        if p.poll() is None:
            p.kill()


def _settle():
    time.sleep(1.5)


def _rows(root):
    path = root / "data" / "daemon" / "ghost_kills.jsonl"
    if not path.exists():
        return []
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def _tree_read_fails(monkeypatch):
    """The 2026-12-14 failure: the process-tree read raises. WHY it raised then
    is not measured (the sweep kept no exception); an OSError stands for it."""
    import psutil

    def boom(self, recursive=False):
        raise OSError("planted: the process snapshot could not be taken")
    monkeypatch.setattr(psutil.Process, "children", boom)


def _venv_python(base):
    venv = base / "venv"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(venv)], check=True,
                   capture_output=True, timeout=300)
    return venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


@pytest.mark.skipif(os.name != "nt", reason="the venv redirector pair is Windows'")
def test_plant_cl1462_a_failed_tree_read_kills_no_venv_launched_loop(tree, monkeypatch):
    base, loops, _spawn = tree
    root = base / "root"
    dm = _dm(root, {"tester": loops["tester"]})
    dm.PY = str(_venv_python(base))
    try:
        dm.start("tester")
        _settle()
        rec = dm._read_pid("tester")
        assert dm._alive(rec)
        _tree_read_fails(monkeypatch)
        assert dm.clear_unmanaged() == [], "the loop's own child was killed as a ghost"
        monkeypatch.undo()
        _settle()
        assert dm._alive(dm._read_pid("tester"))
        import psutil
        kids = psutil.Process(rec["pid"]).children(recursive=True)
        assert kids and all(k.is_running() for k in kids), "the loop's child is gone"
        assert not [r for r in _rows(root) if r["action"] == "killed"]
    finally:
        dm.stop("tester")


def test_twin_cl1462_a_stray_is_still_cleared_when_the_tree_read_fails(tree, monkeypatch):
    base, loops, spawn = tree
    root = base / "root"
    ghost = spawn([str(root / "scripts" / "regime_loop.py")], base)
    _settle()
    dm = _dm(root, loops)
    _tree_read_fails(monkeypatch)
    assert dm.clear_unmanaged() == [ghost.pid]
    time.sleep(0.5)
    assert ghost.poll() is not None
    assert [r["action"] for r in _rows(root) if r["pid"] == ghost.pid] == ["killed"]


def test_plant_cl1462_an_unread_ancestry_is_never_a_ghost(tree, monkeypatch):
    """UNRESOLVED is never a ghost (process_identity's own rule): a process
    whose ownership cannot be read is left alone, and the reason is recorded."""
    import psutil
    base, loops, spawn = tree
    root = base / "root"
    stray = spawn([str(root / "scripts" / "regime_loop.py")], base)
    _settle()
    dm = _dm(root, loops)
    _tree_read_fails(monkeypatch)

    def no_parents(self):
        raise OSError("planted: the parent map could not be read")
    monkeypatch.setattr(psutil.Process, "parents", no_parents)
    assert dm.clear_unmanaged() == []
    assert stray.poll() is None, "a process whose ownership was unread was killed"
    rows = [r for r in _rows(root) if r["pid"] == stray.pid]
    assert rows and rows[-1]["action"] == "skipped"
    assert "ownership unread" in rows[-1]["recheck"]


def test_plant_cl1462_a_kill_that_did_not_take_is_not_recorded_killed(tree, monkeypatch):
    base, loops, spawn = tree
    root = base / "root"
    ghost = spawn([str(root / "scripts" / "regime_loop.py")], base)
    _settle()
    dm = _dm(root, loops)
    monkeypatch.setattr(dm, "_kill", lambda pid: None)   # taskkill that did nothing
    assert dm.clear_unmanaged() == [], "a kill that did not take was reported cleared"
    assert ghost.poll() is None
    rows = [r for r in _rows(root) if r["pid"] == ghost.pid]
    assert rows and rows[-1]["action"] != "killed"


def test_twin_cl1462_a_kill_that_took_is_recorded_killed(tree):
    base, loops, spawn = tree
    root = base / "root"
    ghost = spawn([str(root / "scripts" / "regime_loop.py")], base)
    _settle()
    dm = _dm(root, loops)
    assert dm.clear_unmanaged() == [ghost.pid]
    time.sleep(0.5)
    assert ghost.poll() is not None
    rows = [r for r in _rows(root) if r["pid"] == ghost.pid]
    assert [r["action"] for r in rows] == ["killed"]
