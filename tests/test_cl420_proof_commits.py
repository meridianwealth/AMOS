"""CL-420: the hand-off check's citation check (A) and dangling PROOF commits.

A proof commit is built through a private index to prove a fold before it
lands, and is on no ref by design. Check A read every cited commit off HEAD's
history as a stray code commit, so an addendum that cited its proofs - addendum
925 cites three - could never pass. A proof is now exempt only when its OWN
message declares it (a `Proof-Commit:` trailer, or the legacy subject words)
AND its first parent is in HEAD's history; a landed commit is still owed.

Every world below is a real scratch repository: landed L, a subject-declared
proof P, a trailer-declared proof T, a LOST code commit X (on no ref, an
ordinary message - the case A exists for), a proof F built on a foreign root.
"""
import random
import subprocess

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import handoff_check as HC


def _git(repo, *args, env):
    return subprocess.run(["git", *args], cwd=str(repo), env=env, capture_output=True,
                          text=True, check=True).stdout.strip()


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    repo = tmp_path_factory.mktemp("cl420") / "repo"
    repo.mkdir()
    env = git_env.scratch_env(repo, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                              GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    _git(repo, "init", "-q", "-b", "main", env=env)
    (repo / "a.txt").write_text("a\n")
    _git(repo, "add", "a.txt", env=env)
    _git(repo, "commit", "-q", "-m", "base", env=env)
    (repo / "a.txt").write_text("b\n")
    _git(repo, "commit", "-q", "-am", "the fold lands", env=env)
    landed = _git(repo, "rev-parse", "HEAD", env=env)
    tree = _git(repo, "rev-parse", "HEAD^{tree}", env=env)

    def dangling(msg, parent):
        return _git(repo, "commit-tree", tree, "-p", parent, "-m", msg, env=env)

    root = _git(repo, "commit-tree", tree, "-m", "a foreign root", env=env)
    ids = {
        "L": landed,
        "P": dangling("F420 proof commit (dangling, never on a ref)", landed),
        "T": dangling(f"sealed run of the fold\n\n{HC.PROOF_TRAILER}: sealed suite, addendum 1", landed),
        "X": dangling("the fold lands, second half", landed),
        "F": dangling("F420 proof commit on a foreign root", root),
    }
    # CL-431: a proof counts only when pinned, so the two good proofs are
    for k in ("P", "T"):
        _git(repo, "update-ref", f"refs/proofs/{ids[k]}", ids[k], "", env=env)
    return repo, env, {k: v[:10] for k, v in ids.items()}


@pytest.fixture
def git_scrubbed(world, monkeypatch):
    """HC.git inherits the process environment: point it at the scratch repo only."""
    repo, env, _ids = world
    for k in [k for k in list(__import__("os").environ) if k.upper().startswith("GIT_")]:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", env["GIT_CEILING_DIRECTORIES"])
    return world


def _check(repo, text, proofs=True):
    block = (1, "", "## Addendum 1 — F420 (2026-10-28)\n" + text + "\n")
    return HC.check_addendum(block, is_commit_f=lambda t: HC.is_commit(t, repo),
                             is_ancestor_f=lambda t: HC.is_ancestor(t, repo),
                             is_proof_f=(lambda t: HC.is_proof(t, repo)) if proofs else None)


def test_is_proof_reads_the_commits_own_message_and_its_parent(git_scrubbed):
    repo, _env, ids = git_scrubbed
    assert HC.is_proof(ids["P"], repo) == HC.is_proof(ids["T"], repo) == "PINNED"
    assert HC.is_proof(ids["X"], repo) == "NOT_DECLARED", "a lost code commit never reads as a proof"
    assert HC.is_proof(ids["F"], repo) == "OFF_LINE", "a proof off HEAD's line is not this line's proof"
    assert HC.is_proof(ids["L"][:7] + "zz", repo) == "NOT_A_COMMIT"


def test_a_landed_commit_with_its_proofs_passes(git_scrubbed):
    repo, _env, ids = git_scrubbed
    ok, why = _check(repo, f"built in {ids['L']}; proofs {ids['P']} and {ids['T']}.")
    assert ok, why
    assert "2 proof commit(s) off HEAD by design" in why


def test_twin_the_same_addendum_fails_without_the_proof_reader(git_scrubbed):
    """The shipped default before CL-420, and every stubbed caller since."""
    repo, _env, ids = git_scrubbed
    assert not _check(repo, f"built in {ids['L']}; proof {ids['P']}.", proofs=False)[0]


def test_a_lost_code_commit_still_fails_beside_a_proof(git_scrubbed):
    repo, _env, ids = git_scrubbed
    ok, why = _check(repo, f"built in {ids['L']} and {ids['X']}; proof {ids['P']}.")
    assert not ok and ids["X"] in why and ids["P"] not in why


def test_a_proof_on_a_foreign_root_fails(git_scrubbed):
    repo, _env, ids = git_scrubbed
    assert not _check(repo, f"built in {ids['L']}; proof {ids['F']}.")[0]


def test_proofs_alone_never_stand_in_for_a_landing(git_scrubbed):
    repo, _env, ids = git_scrubbed
    ok, why = _check(repo, f"proved at {ids['P']} and {ids['T']}.")
    assert not ok and "only proof commits" in why


def test_seeded_worlds_agree_with_the_oracle(git_scrubbed):
    """300 seeded addenda over the five commits; A passes exactly when nothing
    lost or foreign is cited and at least one landed commit is."""
    repo, _env, ids = git_scrubbed
    rng = random.Random(420)
    for _ in range(300):
        cited = [k for k in ids if rng.random() < 0.5]
        if not cited:
            continue
        ok, why = _check(repo, "cites " + ", ".join(ids[k] for k in cited) + ".")
        assert ok == ("L" in cited and not {"X", "F"} & set(cited)), (cited, why)
