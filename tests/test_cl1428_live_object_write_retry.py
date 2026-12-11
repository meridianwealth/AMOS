"""F58 / CL-1428 — the evidence snapshot's object writes into the LIVE
repository survive a transient "Permission denied" (research/R-CL1428-live-object-write-retry.md).

Measured 2026-12-11 in the live tree: a whole take failed on
`hash-object -w` with "unable to write file .git/objects/f8/..: Permission
denied", and the same take of one path landed seconds later. CL-550's retry
(`git_env.run_scratch`) covers a harness's scratch repositories only.

The retry is for content-addressed writes only (`hash-object -w`,
`update-index`, `write-tree`, `commit-tree`). Writing the same object twice
writes the same name, so a retry cannot record anything the first attempt
would not have. `update-ref` is NEVER retried: its refusal is the
compare-and-swap that tells two writers apart (`_Moved`).

Plants 1-2 are RED on aacea3af. Twins 3-5 are GREEN before and after.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import evidence_snapshot as ES  # noqa: E402

A = "data/trials/kc4_pool.jsonl"
DENIED = b"error: unable to write file .git/objects/f8/721b4c: Permission denied\nfatal: Unable to add (NULL) to database\n"


def git(d, *a):
    return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True,
                          env=git_env.scrubbed())


@pytest.fixture
def repo(tmp_path):
    d = tmp_path / "r"
    d.mkdir()
    git(d, "init", "-q", "-b", "main")
    git(d, "config", "user.email", "t@t")
    git(d, "config", "user.name", "t")
    git(d, "config", "core.autocrlf", "false")
    (d / A).parent.mkdir(parents=True)
    (d / A).write_bytes(b'{"i":1}\n{"i":2}\n')
    (d / "code.py").write_text("x = 1\n")
    git(d, "add", "code.py")
    git(d, "commit", "-qm", "code")
    return d


@pytest.fixture
def flaky(monkeypatch):
    """Fail the first N calls of the named git subcommand with the measured stderr."""
    real = subprocess.run
    state = {"left": {}, "calls": []}

    def run(argv, *a, **kw):
        sub = argv[3] if len(argv) > 3 and argv[0] == "git" and argv[1] == "-C" else None
        state["calls"].append(sub)
        if sub and state["left"].get(sub, 0) > 0:
            state["left"][sub] -= 1
            return subprocess.CompletedProcess(argv, 128, b"", DENIED)
        return real(argv, *a, **kw)

    monkeypatch.setattr(ES.subprocess, "run", run)
    monkeypatch.setattr(ES, "WRITE_RETRY_DELAYS_S", (0.0, 0.0, 0.0, 0.0), raising=False)
    return state


# ------------------------------------------------------------------ plants (RED on aacea3af)
def test_1_a_held_object_file_on_hash_object_is_retried_and_the_take_lands(repo, flaky):
    flaky["left"]["hash-object"] = 2
    s = ES.take(str(repo), "2026-12-11")
    assert s.commit and A in s.captured
    assert ES.holds(str(repo), s.commit, A)


def test_2_a_held_object_file_on_write_tree_is_retried(repo, flaky):
    flaky["left"]["write-tree"] = 1
    assert ES.take(str(repo), "2026-12-11").commit


# ------------------------------------------------------------------ twins (GREEN before and after)
def test_3_a_refusal_that_outlasts_the_retries_still_raises(repo, flaky):
    flaky["left"]["hash-object"] = 99
    with pytest.raises(ES.SnapshotError, match="Permission denied"):
        ES.take(str(repo), "2026-12-11")
    assert ES.newest(str(repo)) is None


def test_4_a_failure_that_is_not_a_held_file_is_never_retried(repo, flaky, monkeypatch):
    real = ES.subprocess.run
    seen = []

    def run(argv, *a, **kw):
        if argv[:4] == ["git", "-C", str(repo), "write-tree"]:
            seen.append(1)
            return subprocess.CompletedProcess(argv, 128, b"", b"fatal: git-write-tree: error building trees\n")
        return real(argv, *a, **kw)

    monkeypatch.setattr(ES.subprocess, "run", run)
    with pytest.raises(ES.SnapshotError, match="error building trees"):
        ES.take(str(repo), "2026-12-11")
    assert seen == [1]


def test_5_update_ref_is_never_retried(repo, flaky):
    flaky["left"]["update-ref"] = 1
    with pytest.raises(ES.SnapshotError):
        ES.take(str(repo), "2026-12-11", attempts=1)
    assert flaky["calls"].count("update-ref") == 1
