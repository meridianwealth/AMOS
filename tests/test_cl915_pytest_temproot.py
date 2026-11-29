"""CL-915 (F244-PYTEST-SHARED-BASETEMP): each pytest session keeps pytest's own
temporary base inside the session's scratch root, not in the one per-user
folder (`pytest-of-<user>`) every session on the machine shared.

THE GAP. `scratch.enter_suite` pointed every child's tempfile at the session's
root but pinned `PYTEST_DEBUG_TEMPROOT` to the shared system temp folder
(CL-664 kept pytest's three-run retention). Every run that named no
`--basetemp` (the builder's `tools/suite_time.py`, a hand-typed pytest, a nested
run inside a test) then numbered its base in the same folder and ran the same
exit-time `cleanup_dead_symlinks` over the same `pytest-current` link, which
raised `PermissionError: [WinError 5]` when two sessions ended near each other.

PLANTS (each RED on the code before this fold):
  - two sessions get the same pytest base folder;
  - a nested pytest run inside a session gets the same base as its controller.
TWINS (the same path, healthy):
  - a base the user set before the session is kept, for the session and its nested runs;
  - at the end the variable is restored and the base goes with the root;
  - this very run's `tmp_path` sits inside this session's root.

research/R-CL915-pytest-shared-basetemp.md carries the route and the measurement.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

from adaptive_apex.governance import scratch

TEMPROOT = "PYTEST_DEBUG_TEMPROOT"


@pytest.fixture
def systemp(tmp_path, monkeypatch):
    """A fake system temp folder; `gettempdir` reads it."""
    t = tmp_path / "systemp"
    t.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", None)
    monkeypatch.setattr(tempfile, "gettempdir", lambda: str(t))
    yield t
    tempfile.tempdir = None


def _env(t: Path, **extra) -> dict:
    env = {k: str(t) for k in scratch.ENV_KEYS}
    env.update(extra)
    return env


def _inside(p, root) -> bool:
    return os.path.normcase(os.path.abspath(p)).startswith(os.path.normcase(os.path.abspath(root)) + os.sep)


# ---------------------------------------------------------------- PLANTS

def test_plant_two_sessions_get_two_pytest_bases(systemp):
    a_env, b_env = _env(systemp), _env(systemp)
    a = scratch.enter_suite(a_env)
    b = scratch.enter_suite(b_env)
    try:
        assert a_env[TEMPROOT] != b_env[TEMPROOT], "two sessions share one pytest base"
        assert _inside(a_env[TEMPROOT], a) and _inside(b_env[TEMPROOT], b)
        assert Path(a_env[TEMPROOT]).is_dir() and Path(b_env[TEMPROOT]).is_dir()
    finally:
        scratch.leave_suite(a, a_env)
        scratch.leave_suite(b, b_env)


def test_plant_a_nested_run_gets_its_own_pytest_base(systemp):
    env = _env(systemp)
    root = scratch.enter_suite(env)
    try:
        child = dict(env)                                  # what a spawned pytest inherits
        assert scratch.enter_suite(child) is None          # it still makes no root of its own
        assert child[TEMPROOT] != env[TEMPROOT], "a nested run shares its controller's pytest base"
        assert _inside(child[TEMPROOT], root) and Path(child[TEMPROOT]).is_dir()
    finally:
        scratch.leave_suite(root, env)


# ---------------------------------------------------------------- TWINS

def test_twin_a_base_the_user_set_is_kept(systemp, tmp_path):
    mine = str(tmp_path / "mine")
    env = _env(systemp, **{TEMPROOT: mine})
    root = scratch.enter_suite(env)
    try:
        assert env[TEMPROOT] == mine
        child = dict(env)
        scratch.enter_suite(child)
        assert child[TEMPROOT] == mine                     # nested runs keep the user's choice too
    finally:
        scratch.leave_suite(root, env)
    assert env[TEMPROOT] == mine


def test_twin_the_variable_is_restored_and_the_base_goes_with_the_root(systemp):
    env = _env(systemp)
    root = scratch.enter_suite(env)
    base = Path(env[TEMPROOT])
    (base / "pytest-of-x" / "pytest-0").mkdir(parents=True)
    left = scratch.leave_suite(root, env)
    assert left == [] and not base.exists() and not root.exists()
    assert TEMPROOT not in env
    assert all(env[k] == str(systemp) for k in scratch.ENV_KEYS)


def test_twin_this_runs_tmp_path_is_inside_this_sessions_root(tmp_path, request):
    root = os.environ.get(scratch.ENV_SUITE)
    given = request.config.option.basetemp             # an xdist worker's lies inside its controller's base
    if given and not _inside(given, root or "\0"):
        pytest.skip("this run named its own --basetemp")
    if os.environ.get(TEMPROOT) and not _inside(os.environ[TEMPROOT], root or "\0"):
        pytest.skip("this run was given its own pytest base from outside")
    assert root and _inside(tmp_path, root)
