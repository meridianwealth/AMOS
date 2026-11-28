"""CL-358 (F22): the one git environment — `adaptive_apex/governance/git_env.py`.

Pins what the helper PROMISES, each beside the harm it prevents: the scrub is
git's own harness rule (every GIT_* but trace/debug/test), a scratch directory
cannot discover a repository above it, `pointed` refuses the live git dir, and
a private clone gives a copy the live history while every write lands in the
copy. The live repository is only ever READ here.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env, live_stores

REPO = Path(__file__).resolve().parents[1]
ID = dict(GIT_AUTHOR_NAME="s", GIT_AUTHOR_EMAIL="s@s", GIT_COMMITTER_NAME="s", GIT_COMMITTER_EMAIL="s@s")


def _g(d, *a, check=True):
    r = subprocess.run(["git", *a], cwd=str(d), capture_output=True, text=True,
                       env=git_env.scratch_env(d, **ID))
    if check:
        assert r.returncode == 0, r.stderr
    return r.stdout.strip()


@pytest.fixture()
def live(tmp_path):
    L = tmp_path / "live"
    L.mkdir()
    _g(L, "init", "-q", "-b", "work")
    (L / "a.py").write_text("x = 1\n", encoding="utf-8")
    _g(L, "add", "a.py")
    _g(L, "commit", "-q", "-m", "one")
    _g(L, "branch", "evidence/live-stores")
    return L


def test_the_scrub_removes_every_git_variable_but_the_harness_keep_list():
    env = {"GIT_DIR": "a", "GIT_WORK_TREE": "b", "GIT_INDEX_FILE": "c", "GIT_CONFIG_GLOBAL": "d",
           "GIT_COMMON_DIR": "e", "GIT_TRACE": "1", "GIT_TEST_X": "1", "GIT_FOO_TEST": "1", "PATH": "p"}
    out = git_env.scrubbed(env, GIT_AUTHOR_DATE="z")
    assert out == {"GIT_TRACE": "1", "GIT_TEST_X": "1", "GIT_FOO_TEST": "1", "PATH": "p",
                   "GIT_AUTHOR_DATE": "z"}
    assert env["GIT_DIR"] == "a"                     # the input is never mutated


def test_every_repository_locating_variable_git_names_is_scrubbed():
    """The scrub must cover git's own list for THIS git, whatever it adds."""
    names = subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True,
                           cwd=str(REPO), env=git_env.scrubbed()).stdout.split()
    assert names, "git listed no local variables"
    assert not set(names) & set(git_env.scrubbed({n: "x" for n in names}))


def test_a_scratch_directory_cannot_discover_a_repository_above_it(live):
    inner = live / "scratch"
    inner.mkdir()
    r = subprocess.run(["git", "rev-parse", "--git-dir"], cwd=str(inner), capture_output=True, text=True,
                       env=git_env.scratch_env(inner))
    assert r.returncode != 0, "the scratch directory found the repository above it"


def test_pointed_refuses_the_live_git_dir_and_passes_another(live, tmp_path):
    with pytest.raises(git_env.LiveRepoRefused):
        git_env.pointed(live / ".git", tmp_path, live=live)
    other = tmp_path / "other"
    other.mkdir()
    _g(other, "init", "-q")
    env = git_env.pointed(other / ".git", other, live=live)
    assert env["GIT_DIR"] == str(other / ".git") and env["GIT_WORK_TREE"] == str(other)


def test_pointed_refuses_the_real_live_repository():
    with pytest.raises(git_env.LiveRepoRefused):
        git_env.pointed(REPO / ".git", REPO)


def test_a_private_clone_reads_the_live_history_and_takes_the_writes(live, tmp_path):
    copy = tmp_path / "copy"
    copy.mkdir()
    (copy / "a.py").write_text("x = 1\n", encoding="utf-8")
    git_env.private_clone(live, copy)
    assert _g(copy, "rev-parse", "HEAD") == _g(live, "rev-parse", "HEAD")
    assert _g(copy, "branch", "--format=%(refname:short)").split() == \
        _g(live, "branch", "--format=%(refname:short)").split()
    assert _g(copy, "status", "--porcelain") == ""
    assert _g(copy, "remote") == "", "the clone kept a road back to the live repo"
    live_head = _g(live, "rev-parse", "HEAD")
    (copy / "b.py").write_text("y\n", encoding="utf-8")
    _g(copy, "add", "b.py")
    _g(copy, "commit", "-q", "-m", "base")
    assert _g(live, "rev-parse", "HEAD") == live_head, "a write in the copy reached the live repo"


def test_a_private_clone_is_never_the_live_tree(live, tmp_path):
    copy = tmp_path / "copy"
    copy.mkdir()
    git_env.private_clone(live, copy)
    assert live_stores.is_live_tree(str(live)) is True
    assert live_stores.is_live_tree(str(copy)) is False


def test_a_private_clone_refuses_a_copy_inside_the_source(live):
    with pytest.raises(git_env.LiveRepoRefused):
        git_env.private_clone(live, live / "inner")


def test_pointed_refuses_a_worktree_of_the_live_repository(live, tmp_path):
    """Plant (2026-10-23, found running this fold's tests in a worktree): a
    worktree's `.git` is a GITFILE and its own git dir sits under the live
    common dir; both reach the live config and refs, and a raw path compare
    passed both. The twin, a separate repository, still passes."""
    wt = tmp_path / "wt"
    _g(live, "worktree", "add", "-q", "--detach", str(wt))
    with pytest.raises(git_env.LiveRepoRefused):
        git_env.pointed(wt / ".git", wt, live=live)                  # the gitfile
    own = _g(wt, "rev-parse", "--absolute-git-dir")
    with pytest.raises(git_env.LiveRepoRefused):
        git_env.pointed(own, wt, live=live)                          # the worktree's own git dir
    with pytest.raises(git_env.LiveRepoRefused):
        git_env.pointed(live / ".git", live, live=wt)                # asked from the worktree side
    other = tmp_path / "other"
    other.mkdir()
    _g(other, "init", "-q")
    assert git_env.pointed(other / ".git", other, live=live)["GIT_DIR"] == str(other / ".git")


def test_a_private_clone_of_a_release_reads_its_commit_from_the_stamp(live, tmp_path):
    """Plant (2026-10-23, CL-370's real comparison): a RELEASE is a non-git
    export, so `private_clone(<release>, copy)` refused ("not a git working
    tree") and the nightly smoke test and the benchmark could not run from a
    release, where the standing loops run. The stamp names the repository
    (`git_root`) and the commit: the copy clones that repository and its HEAD
    is THAT commit, never the live branch's. Twin: a non-git folder with no
    stamp still refuses."""
    import json
    first = _g(live, "rev-parse", "HEAD")
    (live / "a.py").write_text("x = 2\n", encoding="utf-8")
    _g(live, "commit", "-q", "-am", "two")
    rel = tmp_path / "releases" / "r1"
    rel.mkdir(parents=True)
    (rel / "a.py").write_text("x = 1\n", encoding="utf-8")
    (rel / "RELEASE.json").write_text(json.dumps({"commit": first, "git_root": str(live)}), encoding="utf-8")
    copy = tmp_path / "copy"
    copy.mkdir()
    (copy / "a.py").write_text("x = 1\n", encoding="utf-8")
    git_env.private_clone(rel, copy)
    assert _g(copy, "rev-parse", "HEAD") == first                  # the release's commit, not live HEAD
    assert _g(copy, "status", "--porcelain", "--untracked-files=no") == ""
    bare = tmp_path / "bare"
    bare.mkdir()
    other = tmp_path / "copy2"
    other.mkdir()
    with pytest.raises(RuntimeError):
        git_env.private_clone(bare, other)
