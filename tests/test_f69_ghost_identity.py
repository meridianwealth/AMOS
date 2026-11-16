"""F69 / CL-211 — the daemon manager's ghost walker on REAL processes.

The row: the scheduled `ensure` killed ANY python process whose command line
merely contained a loop script's name, and a pytest run naming
`tests/test_venue_fee_measure.py` died mid-suite. Every process here runs in
a temp tree with the manager's ROOT redirected to it, so nothing outside
that tree can be named — which is itself one of the properties under test.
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
        "f69_dm_under_test", os.path.join(HERE, "scripts", "daemon_manager.py"))
    dm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dm)
    dm.ROOT, dm.PID_DIR, dm.LOOPS = str(root), str(root / "data" / "daemon"), loops
    return dm


@pytest.fixture
def tree(tmp_path):
    for t in ("root", "copy"):
        (tmp_path / t / "scripts").mkdir(parents=True)
        (tmp_path / t / "tests").mkdir()
        for f in ("scripts/loop_tester.py", "scripts/regime_loop.py",
                  "tests/test_venue_fee_measure.py"):
            (tmp_path / t / f).write_text(SLEEPER, encoding="utf-8")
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


def test_only_the_processes_running_this_roots_loop_scripts_are_ghosts(tree):
    base, loops, spawn = tree
    root = base / "root"
    ghost_abs = spawn([str(root / "scripts" / "regime_loop.py")], base)
    ghost_rel = spawn(["scripts/loop_tester.py", "--continuous"], root)
    row_case = spawn(["-c", "import time; time.sleep(60)",
                      "tests/test_venue_fee_measure.py"], root)
    as_arg = spawn(["-c", "import time; time.sleep(60)",
                    str(root / "scripts" / "loop_tester.py"), "--continuous"], root)
    copy = spawn([str(base / "copy" / "scripts" / "loop_tester.py"), "--continuous"], base)
    one_shot = spawn(["scripts/loop_tester.py", "--run-on", "2026-10-13"], root)
    _settle()
    dm = _dm(root, loops)
    assert dm._unmanaged() == sorted([ghost_abs.pid, ghost_rel.pid])

    cleared = dm.clear_unmanaged()
    assert cleared == sorted([ghost_abs.pid, ghost_rel.pid])
    time.sleep(0.5)
    assert ghost_abs.poll() is not None and ghost_rel.poll() is not None
    for p in (row_case, as_arg, copy, one_shot):
        assert p.poll() is None, "a process that is not this root's loop was killed"

    rows = [json.loads(l) for l in open(root / "data" / "daemon" / "ghost_kills.jsonl",
                                        encoding="utf-8")]
    assert sorted(r["pid"] for r in rows if r["action"] == "killed") == cleared
    assert {r["loop"] for r in rows} == {"tester", "regime"}
    assert all(r["argv"] and r["recheck"] == "same process" for r in rows)


def test_a_managed_loop_is_never_its_own_ghost(tree):
    base, loops, spawn = tree
    root = base / "root"
    dm = _dm(root, {"tester": loops["tester"]})
    try:
        dm.start("tester")
        _settle()
        assert dm._unmanaged() == []
        assert dm.clear_unmanaged() == []
        assert dm._alive(dm._read_pid("tester"))
    finally:
        dm.stop("tester")


def test_a_redirected_root_cannot_name_the_live_trees_processes(tree):
    """The second vector: tests that call `ensure` redirect ROOT but kept the
    real pattern, so a test run could kill another session's processes."""
    base, loops, spawn = tree
    live_tree_loop = spawn([str(base / "copy" / "scripts" / "loop_tester.py"),
                            "--continuous"], base)
    _settle()
    dm = _dm(base / "root", loops)
    assert live_tree_loop.pid not in dm._unmanaged()
    assert live_tree_loop.pid not in dm.clear_unmanaged()
    assert live_tree_loop.poll() is None


def test_a_pid_that_changed_since_listing_is_skipped_and_recorded(tree, monkeypatch):
    base, loops, spawn = tree
    root = base / "root"
    ghost = spawn([str(root / "scripts" / "regime_loop.py")], base)
    _settle()
    dm = _dm(root, loops)
    monkeypatch.setattr(dm, "_recheck", lambda pr: PI.Proc(
        pr.pid, pr.name, (sys.executable, "-c", "someone else"), pr.cwd, pr.create_time))
    assert dm.clear_unmanaged() == []
    assert ghost.poll() is None
    rows = [json.loads(l) for l in open(root / "data" / "daemon" / "ghost_kills.jsonl",
                                        encoding="utf-8")]
    assert rows[-1]["action"] == "skipped" and "command line changed" in rows[-1]["recheck"]


@pytest.mark.skipif(os.name != "nt", reason="the CIM fallback is Windows'")
def test_without_psutil_a_relative_ghost_is_unresolved_and_never_killed(tree, monkeypatch):
    base, loops, spawn = tree
    root = base / "root"
    rel = spawn(["scripts/loop_tester.py", "--continuous"], root)
    absolute = spawn([str(root / "scripts" / "regime_loop.py")], base)
    row_case = spawn(["-c", "import time; time.sleep(60)",
                      "tests/test_venue_fee_measure.py"], root)
    _settle()
    dm = _dm(root, loops)
    monkeypatch.setattr(PI, "python_processes", lambda: None)
    assert dm._unmanaged() == [absolute.pid]
    assert (rel.pid, "tester") in [(p, l) for p, l, _w in dm._unresolved()]
    assert row_case.pid not in dm._unmanaged()


def test_plant_cl385b_a_loop_launched_through_a_venv_is_never_its_own_ghost(tree):
    """F112 / CL-385 part B: the manager launches a release's loops on the
    release environment's interpreter. On Windows that interpreter is a venv
    REDIRECTOR that starts the base interpreter as a child with the same
    command line (measured, research/R-CL385-release-interpreter-isolation.md
    section 14). The child is a LOOP no PID file owns; on 28037857 it read as
    a ghost, and `ensure` would kill every loop it had just started."""
    base, loops, spawn = tree
    root = base / "root"
    venv = base / "venv"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(venv)], check=True,
                   capture_output=True, timeout=300)
    vpy = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    dm = _dm(root, {"tester": loops["tester"]})
    dm.PY = str(vpy)
    try:
        dm.start("tester")
        _settle()
        rec = dm._read_pid("tester")
        assert dm._alive(rec)
        assert dm._unmanaged() == [], "the venv's child was read as a ghost"
        assert dm.clear_unmanaged() == []
        assert dm._alive(dm._read_pid("tester")), "the loop was killed as its own ghost"
    finally:
        dm.stop("tester")
