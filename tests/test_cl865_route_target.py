"""CL-865 (F21): the commit route's TARGET decides which checks run, not the
presence of `--repo`.

Before: `tools/safe_commit.py` read one argument two ways. `estate = a.repo is
None` switched the estate's guards OFF for any `--repo`, while `repo = ... if
a.repo else REPO` sent an EMPTY `--repo` to the estate repository. Measured
2026-11-19 (8b5f61f6): a broken chain left `V` unset and `--repo "$V"`
committed vault files into the code tree with the estate's checks off.

Plants (RED on the code before the fix): an empty and a blank `--repo` land
nothing; `--repo` naming the estate, or a worktree of it, runs the estate's
guards (the 28.F(ii) session binding is the one observed here). Twins (GREEN
before and after): `--repo` naming ANOTHER repository lands there with the
estate's guards off, and no `--repo` runs them, as before.

The estate is a scratch repository standing in for this one (`TSC.REPO` is
monkeypatched); nothing here reads or writes the live repository.
"""
from __future__ import annotations

import contextlib
import io
import os
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import session_binding as SB
from tools import safe_commit as TSC


def git(d, *a):
    return subprocess.run(["git", *a], cwd=d, capture_output=True, text=True,
                          encoding="utf-8", env=git_env.scrubbed(), check=True).stdout.strip()


def _repo(d):
    os.makedirs(d)
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"),
              ("config", "user.name", "t"), ("config", "core.autocrlf", "false"),
              ("config", "commit.gpgsign", "false")):
        git(d, *a)
    Path(d, "a.md").write_text("a.md\n", encoding="utf-8")
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "base")
    return d


@pytest.fixture
def world(tmp_path, monkeypatch):
    estate = _repo(str(tmp_path / "estate"))
    vault = _repo(str(tmp_path / "vault"))
    wt = str(tmp_path / "wt")
    git(estate, "worktree", "add", "-q", "-b", "s/x", wt)
    Path(estate, ".git", "claims.jsonl").touch()
    monkeypatch.setattr(TSC, "REPO", Path(estate))
    calls = []

    def binding(session, repo, **kw):           # the estate's 28.F(ii) guard, observed
        calls.append(str(repo))
        return None

    monkeypatch.setattr(SB, "route_refusal", binding)
    return {"estate": estate, "vault": vault, "wt": wt, "calls": calls}


def _tool(world, *args, repo=None):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = TSC.main(["--claims", os.path.join(world["estate"], ".git", "claims.jsonl"),
                         "--session", "s1", *args], repo=repo or world["estate"])
    return code, buf.getvalue()


def _edit(d):
    Path(d, "a.md").write_text("a.md\nnew\n", encoding="utf-8")


# ------------------------------------------------------------------ plants --

@pytest.mark.parametrize("empty", ["", "   "])
def test_plant_an_empty_repo_argument_lands_nothing_anywhere(world, empty):
    _edit(world["estate"])
    before = git(world["estate"], "rev-parse", "HEAD")
    code, out = _tool(world, "--repo", empty, "-m", "x", "a.md")
    assert code == 1, out
    assert "REFUSED" in out and "--repo" in out and "empty" in out, out
    assert git(world["estate"], "rev-parse", "HEAD") == before


def test_plant_repo_naming_the_estate_runs_the_estates_guards(world):
    _edit(world["estate"])
    code, out = _tool(world, "--repo", world["estate"], "--dry-run", "a.md")
    assert code == 0, out
    assert world["calls"], "the estate's session binding was skipped for --repo <the estate>"


def test_plant_repo_naming_a_worktree_of_the_estate_runs_the_estates_guards(world):
    _edit(world["wt"])
    code, out = _tool(world, "--repo", world["wt"], "--dry-run", "a.md", repo=world["wt"])
    assert code == 0, out
    assert world["calls"], "the estate's session binding was skipped for --repo <a worktree of it>"


def test_plant_repo_that_is_not_a_repository_lands_nothing(world, tmp_path):
    plain = tmp_path / "not_a_repo"
    plain.mkdir()
    code, out = _tool(world, "--repo", str(plain), "-m", "x", "a.md")
    assert code == 1 and "REFUSED" in out and "not a git repository" in out, out


# ------------------------------------------------------------------- twins --

def test_twin_repo_naming_another_repository_lands_there_with_the_estate_guards_off(world):
    _edit(world["vault"])
    before = git(world["estate"], "rev-parse", "HEAD")
    code, out = _tool(world, "--repo", world["vault"], "-m", "x", "a.md")
    assert code == 0 and "COMMITTED" in out, out
    assert world["calls"] == []
    assert git(world["vault"], "log", "--format=%s", "-1") .startswith("x")
    assert git(world["estate"], "rev-parse", "HEAD") == before


def test_twin_no_repo_argument_runs_the_estates_guards_as_before(world):
    _edit(world["estate"])
    code, out = _tool(world, "--dry-run", "a.md")
    assert code == 0, out
    assert world["calls"]
