"""CL-664 (F161): scratch a gate or a suite run makes is removed with the run.

PLANTS (each reads RED on the code before this fold):
  - a gate child's `mkdtemp` folder outlives the gate run (`release_gates._default_runner`);
  - `rmtree(ignore_errors=True)` leaves a read-only file and says nothing;
  - a sweep removes a root whose owner is alive.
TWINS: a removal that finishes reports nothing left; a dead owner's root is swept;
an unknown owner's root is kept.

research/R-F161-temp-scratch-litter.md carries the measurement (146,606 folders).
"""

from __future__ import annotations

import os
import shutil
import stat
import sys
import tempfile
from pathlib import Path

import pytest

from adaptive_apex.governance import release_gates, scratch


def _readonly_tree(base: Path) -> Path:
    d = base / "repo" / ".git" / "objects" / "ab"
    d.mkdir(parents=True)
    f = d / "cdef"
    f.write_bytes(b"x")
    os.chmod(f, stat.S_IREAD)                      # git's object mode
    return base / "repo"


@pytest.fixture
def fake_temp(tmp_path, monkeypatch):
    t = tmp_path / "systemp"
    t.mkdir()
    for k in scratch.ENV_KEYS:
        monkeypatch.setenv(k, str(t))
    monkeypatch.setattr(tempfile, "tempdir", None)
    yield t
    tempfile.tempdir = None


# ---------------------------------------------------------------- PLANTS

def test_plant_a_gate_childs_scratch_does_not_outlive_the_gate(fake_temp):
    """The live mechanism: 44,696 `mc-hc-` folders were made by gate children
    that never removed them. The runner's root takes them with the run."""
    code = ("import tempfile,pathlib;"
            "d=tempfile.mkdtemp(prefix='leak_');"
            "(pathlib.Path(d)/'f').write_text('x')")
    r = release_gates._default_runner([sys.executable, "-c", code], str(fake_temp), 60)
    assert r["rc"] == 0, r
    assert [p.name for p in fake_temp.iterdir()] == []


def test_plant_ignore_errors_rmtree_is_silent_and_leaves_readonly_files(tmp_path):
    """Why the callers that DID clean up still leaked: the stdlib's
    ignore_errors swallows Windows' refusal to delete a read-only file."""
    repo = _readonly_tree(tmp_path)
    if os.name == "nt":
        shutil.rmtree(repo, ignore_errors=True)
        assert repo.exists()                       # the leak, as measured
    assert scratch.remove_tree(repo) == []
    assert not repo.exists()


def test_plant_a_live_owners_root_is_never_swept(tmp_path):
    root = scratch.make_root(scratch.GATE_PREFIX, tmp_path)
    out = scratch.sweep(tmp_path, scratch.GATE_PREFIX)          # this process is alive
    assert out["live"] == [str(root)] and root.exists()


def test_plant_a_root_without_an_owner_record_is_kept(tmp_path):
    bare = tmp_path / (scratch.GATE_PREFIX + "x1")
    bare.mkdir()
    out = scratch.sweep(tmp_path, scratch.GATE_PREFIX)
    assert out["unknown"] == [str(bare)] and bare.exists()


def test_plant_an_unknown_liveness_sweeps_nothing(tmp_path):
    root = scratch.make_root(scratch.GATE_PREFIX, tmp_path)
    out = scratch.sweep(tmp_path, scratch.GATE_PREFIX, alive=lambda rec: None)
    assert out["unknown"] == [str(root)] and root.exists()


# ----------------------------------------------------------------- TWINS

def test_twin_a_dead_owners_root_is_swept_with_its_readonly_files(tmp_path):
    root = scratch.make_root(scratch.GATE_PREFIX, tmp_path)
    _readonly_tree(root)
    out = scratch.sweep(tmp_path, scratch.GATE_PREFIX, alive=lambda rec: False)
    assert out["removed"] == [str(root)] and not root.exists()


def test_twin_other_prefixes_are_never_touched(tmp_path):
    other = tmp_path / "mc-hc-abcd1234"
    other.mkdir()
    scratch.sweep(tmp_path, scratch.GATE_PREFIX, alive=lambda rec: False)
    assert other.exists()


def test_twin_remove_tree_reports_what_it_could_not_remove(tmp_path, monkeypatch):
    d = tmp_path / "x"
    d.mkdir()
    (d / "f").write_text("y")
    monkeypatch.setattr(shutil, "rmtree", lambda *a, **k: None)   # a removal that does nothing
    left = scratch.remove_tree(d)
    assert left and left[0].endswith("f")


def test_twin_a_missing_path_is_already_removed(tmp_path):
    assert scratch.remove_tree(tmp_path / "never") == []


def test_twin_the_gate_still_reports_its_output_and_exit(fake_temp):
    code = "import sys,tempfile;print(tempfile.gettempdir());sys.exit(3)"
    r = release_gates._default_runner([sys.executable, "-c", code], str(fake_temp), 60)
    assert r["rc"] == 3
    assert Path(r["tail"].strip().splitlines()[-1]).parent == fake_temp   # the child saw its root


def test_twin_a_killed_gates_root_is_removed_with_the_run(fake_temp):
    code = "import tempfile,time;tempfile.mkdtemp(prefix='slow_');time.sleep(60)"
    r = release_gates._default_runner([sys.executable, "-c", code], str(fake_temp), 3)
    assert r["rc"] is None
    assert [p.name for p in fake_temp.iterdir()] == []


def test_twin_the_suite_root_is_made_once_and_removed_by_its_owner(tmp_path, monkeypatch):
    env = {k: str(tmp_path) for k in scratch.ENV_KEYS}
    monkeypatch.setattr(tempfile, "tempdir", None)
    monkeypatch.setattr(tempfile, "gettempdir", lambda: str(tmp_path))
    root = scratch.enter_suite(env)
    try:
        assert root is not None and root.parent == tmp_path
        assert all(env[k] == str(root) for k in scratch.ENV_KEYS)
        assert scratch.enter_suite(dict(env)) is None             # a worker inherits it
        (root / "x").mkdir()
    finally:
        left = scratch.leave_suite(root, env)
    assert left == [] and not root.exists()
    assert all(env[k] == str(tmp_path) for k in scratch.ENV_KEYS)
    assert scratch.ENV_SUITE not in env


def test_this_suite_runs_inside_its_own_root():
    """conftest made the session's root: this process's temp folder is it."""
    root = os.environ.get(scratch.ENV_SUITE)
    assert root and Path(tempfile.gettempdir()) == Path(root)
    assert Path(root).name.startswith(scratch.SUITE_PREFIX)
