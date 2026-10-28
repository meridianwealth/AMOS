"""CL-431: a cited proof commit is unreachable, so git gc deletes it; a pin keeps it.

Every world is a real scratch repository. The decisive case runs git's own
`gc --prune=now` (the grace period `gc.pruneExpire` brought forward): an
unpinned proof becomes NOT_A_COMMIT, which a citation reader cannot tell from
any other hex string - the silence the fault names - while a pinned one
survives. The hand-off check therefore refuses an unpinned proof by name while
it still exists to be pinned.
"""
import os
import subprocess

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import handoff_check as HC
from adaptive_apex.governance import proof_commits as PC


def _git(repo, *args, env):
    return subprocess.run(["git", *args], cwd=str(repo), env=env, capture_output=True,
                          text=True, check=True).stdout.strip()


@pytest.fixture
def world(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    repo.mkdir()
    env = git_env.scratch_env(repo, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                              GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    for k in [k for k in list(os.environ) if k.upper().startswith("GIT_")]:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", env["GIT_CEILING_DIRECTORIES"])
    _git(repo, "init", "-q", "-b", "main", env=env)
    (repo / "a.txt").write_text("a\n")
    _git(repo, "add", "a.txt", env=env)
    _git(repo, "commit", "-q", "-m", "the fold lands", env=env)
    landed = _git(repo, "rev-parse", "HEAD", env=env)
    tree = _git(repo, "rev-parse", "HEAD^{tree}", env=env)
    ids = {
        "L": landed,
        "U": _git(repo, "commit-tree", tree, "-p", landed, "-m",
                  f"sealed run\n\n{PC.PROOF_TRAILER}: addendum 1", env=env),
        "X": _git(repo, "commit-tree", tree, "-p", landed, "-m", "the fold, second half", env=env),
    }
    return repo, env, ids


def _check(repo, text):
    block = (1, "", "## Addendum 1 — F431 (2026-10-28)\n" + text + "\n")
    return HC.check_addendum(block, is_commit_f=lambda t: HC.is_commit(t, repo),
                             is_ancestor_f=lambda t: HC.is_ancestor(t, repo),
                             is_proof_f=lambda t: HC.is_proof(t, repo))


def test_an_unpinned_proof_is_named_while_it_still_exists(world):
    repo, _env, ids = world
    ok, why = _check(repo, f"landed {ids['L'][:10]}; proof {ids['U'][:10]}.")
    assert not ok and "not pinned" in why and "tools/pin_proof.py" in why


def test_pinning_makes_it_count(world):
    repo, _env, ids = world
    assert PC.pin(ids["U"], repo) == (ids["U"], "PINNED")
    assert PC.pins(repo) == [ids["U"]]
    ok, why = _check(repo, f"landed {ids['L'][:10]}; proof {ids['U'][:10]}.")
    assert ok and "1 proof commit(s)" in why, why


def test_the_pin_is_create_only_and_refuses_a_commit_that_is_not_a_proof(world):
    repo, env, ids = world
    assert PC.pin(ids["U"], repo)[1] == "PINNED"
    assert PC.pin(ids["U"], repo)[1] == "ALREADY_PINNED"
    assert PC.pin(ids["X"], repo)[1] == "NOT_DECLARED"
    assert PC.pin("deadbeefdeadbeef", repo)[1] == "NOT_A_COMMIT"
    refs = _git(repo, "for-each-ref", "--format=%(refname)", env=env).split()
    assert refs == ["refs/heads/main", f"refs/proofs/{ids['U']}"], refs


def test_git_gc_deletes_an_unpinned_proof_and_keeps_a_pinned_one(world):
    """The fault, run: `gc --prune=now` is git's own pruning with the grace
    period brought forward. The twin proof, pinned, survives the same run."""
    repo, env, ids = world
    twin = _git(repo, "commit-tree", _git(repo, "rev-parse", "HEAD^{tree}", env=env), "-p", ids["L"],
                "-m", f"second proof\n\n{PC.PROOF_TRAILER}: addendum 1", env=env)
    assert PC.pin(twin, repo)[1] == "PINNED"
    _git(repo, "-c", "gc.reflogExpireUnreachable=now", "gc", "-q", "--prune=now", env=env)
    assert PC.reading(ids["U"], repo) == (None, "NOT_A_COMMIT"), "git gc kept an unreachable proof"
    assert PC.reading(twin, repo) == (twin, "PINNED")
    # what the fault meant: the pruned citation now reads as no commit at all
    ok, why = _check(repo, f"landed {ids['L'][:10]}; proof {ids['U'][:10]}.")
    assert ok and "proof" not in why, "a pruned proof is invisible to the reader - why the pin is owed first"


def test_pin_proof_tool_reports_each_commit(world, capsys):
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location(
        "_pin_proof", Path(__file__).resolve().parents[1] / "tools" / "pin_proof.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    repo, _env, ids = world
    assert mod.main(["--repo", str(repo), ids["U"]]) == 0
    assert mod.main(["--repo", str(repo), ids["X"]]) == 1
    out = capsys.readouterr().out
    assert "PINNED" in out and "NOT_DECLARED" in out
