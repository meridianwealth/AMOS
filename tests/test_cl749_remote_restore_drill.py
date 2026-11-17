"""F104 / CL-749: the off-site remote is RESTORED, not only pushed to.

Before this row the nightly proved a push by `ls-remote` alone (the remote's
ref names the SHA pushed); nothing cloned the remote back, so whether the
GitLab copy could rebuild the tree (read access, every object present and
intact) was assumed. `backup.remote_drill` clones the declared ref back from
the declared URL into a scratch directory, requires the head the record says
the remote acknowledged to be in it and reachable from the cloned head, and
re-hashes every object with `git fsck`. Research note
`research/R-CL749-remote-restore-drill.md`.

Each plant has a healthy twin on the same path (R-24). Repositories are
synthetic, in a SHORT temp directory (MAX_PATH, measured 2026-10-23 for
test_backup.py), with their git environment from `git_env` (CL-358).
"""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from adaptive_apex.governance import backup as B
from adaptive_apex.governance import git_env


def _g(repo, *a):
    env = git_env.scratch_env(repo, GIT_AUTHOR_NAME="s", GIT_AUTHOR_EMAIL="s@s",
                              GIT_COMMITTER_NAME="s", GIT_COMMITTER_EMAIL="s@s")
    r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=env)
    assert r.returncode == 0, r.stderr
    return r.stdout


@pytest.fixture()
def world():
    d = Path(tempfile.mkdtemp(prefix="b749_"))
    remote, local = d / "remote.git", d / "local"
    env = git_env.scratch_env(d)
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], env=env, check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(local)], env=env, check=True)
    _g(local, "config", "core.autocrlf", "false")
    for i in range(12):
        (local / f"f{i}.txt").write_text(f"file {i}\n")
    _g(local, "add", "-A")
    _g(local, "commit", "-q", "-m", "base")
    url = str(remote).replace("\\", "/")
    _g(local, "remote", "add", "origin", url)
    _g(local, "push", "-q", "origin", "main:main")
    head = _g(local, "rev-parse", "main").strip()
    yield d, local, remote, B.Target("syn", str(local), "origin", url, "refs/heads/main"), head
    shutil.rmtree(d, ignore_errors=True)


# ------------------------------------------------------------------ the drill
def test_a_healthy_remote_restores_and_the_pushed_head_is_in_it(world):
    d, local, remote, t, head = world
    r = B.remote_drill(t, head, str(d / "scratch"))
    assert r.ok, r.problems
    assert r.head == head and r.target == "syn"


def test_a_remote_holding_a_corrupt_object_fails_the_drill(world):
    d, local, remote, t, head = world
    blob = _g(local, "rev-parse", "main:f3.txt").strip()
    loose = remote / "objects" / blob[:2] / blob[2:]
    assert loose.is_file(), "the plant needs the blob loose on the remote"
    loose.chmod(0o644)
    loose.write_bytes(b"\x78\x01garbage-not-zlib")
    r = B.remote_drill(t, head, str(d / "scratch"))
    assert not r.ok and r.problems


def test_a_remote_rewound_past_the_pushed_head_fails_the_drill(world):
    d, local, remote, t, head = world
    (local / "n.txt").write_text("later\n")
    _g(local, "add", "-A")
    _g(local, "commit", "-q", "-m", "later")
    newer = _g(local, "rev-parse", "main").strip()
    _g(local, "push", "-q", "origin", "main:main")
    _g(remote, "update-ref", "refs/heads/main", head)      # someone rewinds the remote
    r = B.remote_drill(t, newer, str(d / "scratch"))
    assert not r.ok and any("not in the restored" in p or "not reachable" in p for p in r.problems), r.problems


def test_a_remote_that_moved_on_past_the_pushed_head_still_passes(world):
    d, local, remote, t, head = world
    (local / "n.txt").write_text("later\n")
    _g(local, "add", "-A")
    _g(local, "commit", "-q", "-m", "later")
    _g(local, "push", "-q", "origin", "main:main")
    r = B.remote_drill(t, head, str(d / "scratch"))
    assert r.ok, r.problems


def test_an_unreachable_remote_fails_the_drill_and_names_the_clone(world):
    d, local, remote, t, head = world
    gone = B.Target(t.name, t.path, t.remote, str(d / "nowhere.git").replace("\\", "/"), t.ref)
    r = B.remote_drill(gone, head, str(d / "scratch"))
    assert not r.ok and any("clone" in p for p in r.problems)


# ------------------------------------------------------------------ what the run expects
def test_the_expected_head_is_this_runs_ack_else_the_newest_recorded_one():
    rows = [{"kind": "run", "pushes": [{"target": "repo", "pushed": True, "matches": True,
                                        "remote_head_after": "a" * 40}]},
            {"kind": "run", "pushes": [{"target": "repo", "pushed": True, "matches": True,
                                        "remote_head_after": "b" * 40}]}]
    this = [{"target": "repo", "refused": True, "pushed": False},
            {"target": "vault", "pushed": True, "matches": True, "remote_head_after": "c" * 40}]
    assert B.remote_expectations(this, rows) == {"repo": "b" * 40, "vault": "c" * 40}
    assert B.remote_expectations([{"target": "x", "pushed": False}], []) == {}


def test_a_remote_drill_is_due_monthly_like_the_copy_drill():
    rows = [{"kind": "run", "stamp": "2026-10-01", "remote_drill_ok": True}]
    assert not B.drill_due(rows, "2026-10-30", key="remote_drill_ok")
    assert B.drill_due(rows, "2026-10-31", key="remote_drill_ok")
    assert B.drill_due([{"kind": "run", "stamp": "2026-10-29", "drill_ok": True}], "2026-10-30",
                       key="remote_drill_ok")


# ------------------------------------------------------------------ the reading
NOW = 1_000_000.0
PUSHED = [{"target": "repo", "attempted": True, "pushed": True, "matches": True}]
RUN = {"kind": "run", "stamp": "d", "epoch": NOW - 3600, "copy_ok": True, "drill_ok": True, "pushes": PUSHED}


def test_a_failed_remote_drill_reads_red():
    r = B.reading([dict(RUN, remote_drill_ok=False, remote_drill=[{"target": "repo", "problems": ["x"]}])], NOW)
    assert (r["state"], r["severity"]) == ("REMOTE_DRILL_FAILED", "RED"), r


def test_a_passing_remote_drill_reads_ok():
    r = B.reading([dict(RUN, remote_drill_ok=True)], NOW)
    assert (r["state"], r["severity"]) == ("OK", None), r


def test_pushing_for_a_month_with_no_remote_drill_reads_overdue():
    rows = [dict(RUN, epoch=NOW - 40 * 86400), dict(RUN)]
    r = B.reading(rows, NOW)
    assert (r["state"], r["severity"]) == ("REMOTE_DRILL_OVERDUE", "AMBER"), r


def test_a_copy_only_estate_owes_no_remote_drill():
    rows = [dict(RUN, epoch=NOW - 40 * 86400, pushes=[]), dict(RUN, pushes=[])]
    assert B.reading(rows, NOW)["state"] == "OK"
