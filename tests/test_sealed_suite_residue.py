"""CL-411's residue (F106, 2026-10-27): what the sealed runner changed, pinned.

Measured on two sealed hermetic samples at HEAD, 115 and 108 failures. A proof
commit carrying this fold read 11. Each test below pins one mechanism behind
that drop: the history carry, the lane-root child guard, the private guard
loader, and the loud hermetic exit. Every git process goes through
`git_env` (CL-358).
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import sealed_suite as SS
from adaptive_apex.governance import suite_store_guard as SG

REPO = Path(__file__).resolve().parents[1]


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True,
                          env=git_env.scratch_env(cwd), check=True).stdout


def _scratch_repo(tmp_path):
    live = tmp_path / "live"
    live.mkdir()
    _git(live, "init", "-q")
    _git(live, "config", "user.email", "t@t")
    _git(live, "config", "user.name", "t")
    (live / "a.txt").write_text("one\n", encoding="utf-8")
    (live / "legend").mkdir()
    (live / "legend" / "old.txt").write_text("x\n", encoding="utf-8")
    _git(live, "add", "-A")
    _git(live, "commit", "-q", "-m", "first")
    first = _git(live, "rev-parse", "HEAD").strip()
    (live / "a.txt").write_text("two\n", encoding="utf-8")
    _git(live, "commit", "-q", "-am", "second")
    second = _git(live, "rev-parse", "HEAD").strip()
    return live, first, second


def _export(live, commit, root, exclude=("legend",)):
    """A stand-in for `release.export`: the commit's files, the excluded tree left out."""
    root.mkdir(parents=True)
    for rel in _git(live, "ls-tree", "-r", "--name-only", commit).splitlines():
        if rel.split("/", 1)[0] in exclude:
            continue
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=str(live),
                                     capture_output=True, env=git_env.scratch_env(live),
                                     check=True).stdout)


def test_the_history_carry_gives_the_export_its_commits_and_never_writes_the_source(tmp_path):
    live, first, second = _scratch_repo(tmp_path)
    root = tmp_path / "work" / "export"
    _export(live, first, root)
    h = SS.carry_history(live, root, first, excluded=("legend",))
    assert h["clean"], h["modified"]
    assert _git(root, "rev-parse", "HEAD").strip() == first, "HEAD is the EXPORTED commit, not the source's"
    assert _git(root, "log", "--format=%H").split() == [first]
    assert _git(live, "rev-parse", "HEAD").strip() == second, "the source repository is untouched"
    assert (root / ".git").is_dir() and not (root / "legend").exists()


def test_without_the_skip_worktree_bits_the_excluded_tree_reads_as_deleted(tmp_path):
    """The twin: the same carry with no declared exclusion reads DIRTY. That is
    why the record carries `clean`, so a dirty carry is seen, never assumed."""
    live, first, _ = _scratch_repo(tmp_path)
    root = tmp_path / "work" / "export"
    _export(live, first, root)
    h = SS.carry_history(live, root, first)
    assert not h["clean"] and any("legend/old.txt" in m for m in h["modified"])


def test_the_lane_names_its_stores_for_every_child_and_no_longer_sets_the_cwd_request(tmp_path):
    env = SS.environment(tmp_path / "work", tmp_path / "seal", None, "hermetic", base={})
    assert env[SG.ENV_LANE_ROOTS].split(os.pathsep) == [
        str(tmp_path / "seal" / "data"), str(tmp_path / "seal" / "artifacts")]
    assert SG.ENV_CHILD not in env and SG.ENV_ROOTS not in env


def _child(guard_dir, code, cwd, extra_env=None):
    env = {k: v for k, v in os.environ.items()
           if k not in (SG.ENV_CHILD, SG.ENV_ROOTS, SG.ENV_LANE_ROOTS)}
    env.update({"PYTHONPATH": str(guard_dir), "PYTHONDONTWRITEBYTECODE": "1", **(extra_env or {})})
    return subprocess.run([sys.executable, "-c", code], cwd=str(cwd), env=env,
                          capture_output=True, text=True)


def test_the_guard_loads_privately_and_still_fences(tmp_path):
    work, guard = tmp_path / "work", tmp_path / "work" / SS.GUARD_DIR
    guard.mkdir(parents=True)
    (guard / "sitecustomize.py").write_text(SS.guard_source(REPO, work, (), "hermetic"), encoding="utf-8")
    outside = tmp_path / "outside.txt"
    code = ("import sys\n"
            "print('pkg' if 'adaptive_apex' in sys.modules else 'nopkg')\n"
            "print(sorted(m for m in sys.modules if m.startswith('adaptive_apex')))\n"
            f"open({str(work / 'in.txt')!r}, 'w').close()\n"
            "try:\n"
            f"    open({str(outside)!r}, 'w').close(); print('WROTE-OUTSIDE')\n"
            "except PermissionError:\n    print('REFUSED-OUTSIDE')\n")
    out = _child(guard, code, work).stdout.split("\n")
    assert out[0] == "nopkg", "the child never binds the tree's PACKAGE"
    assert out[1] == ("['adaptive_apex.governance.suite_store_guard', 'adaptive_apex.research.pool_witness', "
                      "'adaptive_apex.research.write_fence']"), "only the three guard modules, under their own names"
    assert out[2] == "REFUSED-OUTSIDE" and not outside.exists()
    assert (work / "in.txt").exists()


def test_a_tests_own_temporary_package_imports_under_the_guard(tmp_path):
    """The `run_module_selftest` instance, reproduced: under the old guard a
    child's own `adaptive_apex` package could not load, because the guard had
    already bound the name to the export's."""
    work, guard = tmp_path / "work", tmp_path / "work" / SS.GUARD_DIR
    guard.mkdir(parents=True)
    (guard / "sitecustomize.py").write_text(SS.guard_source(REPO, work, (), "hermetic"), encoding="utf-8")
    tree = work / "tree"
    (tree / "adaptive_apex" / "zone").mkdir(parents=True)
    (tree / "adaptive_apex" / "__init__.py").write_text("", encoding="utf-8")
    (tree / "adaptive_apex" / "zone" / "__init__.py").write_text("", encoding="utf-8")
    (tree / "adaptive_apex" / "zone" / "thing.py").write_text("X = 7\n", encoding="utf-8")
    code = "import sys; sys.path.insert(0, '.')\nfrom adaptive_apex.zone import thing\nprint(thing.X)\n"
    r = _child(guard, code, tree)
    assert r.stdout.strip() == "7", r.stderr[-600:]
    # the plant: the old guard's first lines bind the tree's package first
    old = guard / "sitecustomize.py"
    old.write_text(f"import sys\nsys.path.insert(0, {str(REPO)!r})\n"
                   "from adaptive_apex.research import write_fence as _wf\n", encoding="utf-8")
    assert "ModuleNotFoundError" in _child(guard, code, tree).stderr


def _tool():
    spec = importlib.util.spec_from_file_location("sealed_suite_tool", REPO / "tools" / "sealed_suite.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_a_hermetic_failure_is_named_and_makes_the_tool_exit_three():
    tool = _tool()
    rec = {"lanes": {"hermetic": {"not_passed": {
        "tests/a.py::t1": {"outcome": "failed"}, "tests/a.py::t2": {"outcome": "skipped"},
        "tests/b.py::t3": {"outcome": "error"}}}}}
    assert tool.hermetic_failures(rec) == ["tests/a.py::t1", "tests/b.py::t3"]
    assert tool.hermetic_failures({"lanes": {"hermetic": {"not_passed": {}}}}) == []
