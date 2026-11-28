"""CL-566 (F106 `SEALED-SUITE`): how a test proves a run WROTE NOWHERE LIVE.

THE DEFECT. `tests/test_f70_data_acts.py`'s presample re-judge test proved it
wrote nowhere live by reading three live stores' mtimes before and after the
run. That reading has two failure modes, and both are planted here:

  FALSE RED   a standing loop (another PROCESS) appends to the store while the
              run executes, so the mtime moves with no write of the run's own.
              The test cannot tell the two writers apart.
  VACUOUS     the paths are spelt from the test file's own tree. In a
              worktree, a sealed lane's export or a release, the stores there
              do not exist (the live ones are elsewhere), so the reading is
              None == None and proves nothing, while a write to the real live
              store goes unseen.

THE MECHANISM. `adaptive_apex/research/write_fence.py` (CL-85) is a PEP 578
audit hook on THIS process: armed with the run's temporary root, it refuses
and records every write outside it, records a refusal the code swallowed, and
names every child process it cannot see into. Another process's append never
reaches it, and it needs no path to the live tree at all. CL-88
(`pool_witness`) met the same two-owners-of-one-file shape in a production
script; this is the same lesson for a test.

Each plant is a cheap stand-in for a run; the real run is the f70 test.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time

import pytest

from adaptive_apex.research import write_fence


def _mtimes(paths):
    """The retired proof, kept only to show it reads wrong on the plants."""
    return {str(p): (p.stat().st_mtime_ns if p.exists() else None) for p in paths}


def _fenced(root, run):
    write_fence.arm([root])
    try:
        run()
    finally:
        rec = write_fence.disarm()
    return rec


def _honest_run(root):
    def run():
        (root / "pool.jsonl").write_text("{}\n", encoding="utf-8")
    return run


_APPENDER = r"""
import os, sys, time
store, go, done = sys.argv[1:4]
deadline = time.monotonic() + 30
while not os.path.exists(go):
    if time.monotonic() > deadline:
        sys.exit(2)
    time.sleep(0.01)
with open(store, "a", encoding="utf-8") as f:
    f.write('{"loop": "creation"}\n')
open(done, "w").close()
"""


def _start_appender(store, go, done):
    """A standing loop: ANOTHER process that appends to the live store once the
    run has begun (the run writes `go` inside its own root)."""
    return subprocess.Popen([sys.executable, "-c", _APPENDER, str(store), str(go), str(done)])


def _await(path, proc):
    deadline = time.monotonic() + 30
    while not path.exists():
        assert proc.poll() in (None, 0), "the appender died"
        assert time.monotonic() < deadline, "the appender never wrote"
        time.sleep(0.01)


@pytest.fixture
def estate(tmp_path):
    live = tmp_path / "live" / "trials"
    live.mkdir(parents=True)
    store = live / "kc4_pool.jsonl"
    store.write_text('{"seed": 1}\n', encoding="utf-8")
    run_root = tmp_path / "run"
    run_root.mkdir()
    side = tmp_path / "side"
    side.mkdir()
    return store, run_root, side


def test_plant_a_standing_loop_appending_reads_red_on_mtimes_and_clean_on_the_fence(estate):
    """FALSE RED: the run writes only its own root; a loop appends meanwhile."""
    store, run_root, side = estate
    go, done = run_root / "go", side / "done"
    before = _mtimes([store])
    proc = _start_appender(store, go, done)
    try:
        def run():
            _honest_run(run_root)()
            go.write_text("", encoding="utf-8")        # the run is under way
            _await(done, proc)                         # the loop appends now
        rec = _fenced(run_root, run)
    finally:
        proc.wait(timeout=30)
    assert _mtimes([store]) != before                  # the retired proof: a false red
    assert rec["hermetic"] and rec["refused"] == [], rec   # the fence: clean
    assert rec["allowed"] >= 2                          # and it saw the run's own writes


def test_plant_a_run_writing_the_live_store_is_refused_and_recorded(estate):
    store, run_root, _side = estate

    def run():
        _honest_run(run_root)()
        with open(store, "a", encoding="utf-8") as f:
            f.write('{"leak": true}\n')
    with pytest.raises(PermissionError):
        _fenced(run_root, run)
    rec = write_fence.disarm()                          # already disarmed: the record stays
    assert [os.path.basename(p) for _e, p in rec["refused"]] == ["kc4_pool.jsonl"]
    assert store.read_text(encoding="utf-8") == '{"seed": 1}\n'   # refused, nothing landed


def test_plant_a_swallowed_live_write_is_still_on_the_record(estate):
    store, run_root, _side = estate

    def run():
        _honest_run(run_root)()
        try:                                           # the estate's own habit
            store.write_text("", encoding="utf-8")
        except Exception:
            pass
    rec = _fenced(run_root, run)
    assert not rec["hermetic"] and len(rec["refused"]) == 1
    assert store.read_text(encoding="utf-8") == '{"seed": 1}\n'


def test_plant_vacuous_tree_paths_miss_a_live_write_the_fence_catches(estate, tmp_path):
    """VACUOUS: the retired proof watched the TEST TREE's paths. In a worktree
    they do not exist, so a write to the real live store reads None == None."""
    store, run_root, _side = estate
    tree_paths = [tmp_path / "worktree" / "data" / "trials" / "kc4_pool.jsonl"]
    before = _mtimes(tree_paths)

    def run():
        _honest_run(run_root)()
        try:
            with open(store, "a", encoding="utf-8") as f:
                f.write('{"leak": true}\n')
        except PermissionError:
            pass
    rec = _fenced(run_root, run)
    assert _mtimes(tree_paths) == before == {str(tree_paths[0]): None}   # proves nothing
    assert not rec["hermetic"]                                           # the fence caught it


def test_plant_a_child_process_is_named_not_assumed_clean(estate):
    _store, run_root, _side = estate

    def run():
        _honest_run(run_root)()
        subprocess.run([sys.executable, "-c", "pass"], check=True)
    rec = _fenced(run_root, run)
    assert rec["refused"] == [] and len(rec["unmediated"]) == 1 and not rec["hermetic"]


def test_twin_an_honest_run_reads_hermetic(estate):
    _store, run_root, _side = estate
    rec = _fenced(run_root, _honest_run(run_root))
    assert rec["hermetic"] and rec["refused"] == [] and rec["unmediated"] == []
    assert rec["allowed"] >= 1
