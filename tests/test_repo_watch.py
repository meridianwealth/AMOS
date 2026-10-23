"""CL-358 (F22): the repo watcher — `adaptive_apex/governance/repo_watch.py`.

A plant and a twin per verdict, on a throwaway repository: the acts another
session or the estate performs during a run (a routed commit, an evidence
snapshot, a notes move, a store written) read CLEAN, and the acts fb81af0's
harness performed or could have (an unrouted commit, a config rewrite with
core.worktree, a rewound or deleted ref) read SUSPECT, each by its own kind.
Report mode: nothing here may raise.
"""
from __future__ import annotations

import json
import subprocess

import pytest

from adaptive_apex.governance import git_env, repo_watch

ID = dict(GIT_AUTHOR_NAME="s", GIT_AUTHOR_EMAIL="s@s", GIT_COMMITTER_NAME="s", GIT_COMMITTER_EMAIL="s@s")


def _g(d, *a):
    r = subprocess.run(["git", *a], cwd=str(d), capture_output=True, text=True,
                       env=git_env.scratch_env(d, **ID))
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


@pytest.fixture()
def live(tmp_path):
    L = tmp_path / "live"
    (L / "data").mkdir(parents=True)
    _g(L, "init", "-q", "-b", "work")
    (L / ".gitignore").write_text("data/\n", encoding="utf-8")
    (L / "a.py").write_text("x = 1\n", encoding="utf-8")
    (L / "data" / "s.jsonl").write_text("{}\n", encoding="utf-8")
    _g(L, "add", "a.py", ".gitignore")
    _g(L, "commit", "-q", "-m", "one\n\nCommit-Route: safe_commit")
    _g(L, "branch", "evidence/live-stores")
    (L / "a.py").write_text("x = 2\n", encoding="utf-8")
    _g(L, "commit", "-q", "-am", "two\n\nCommit-Route: safe_commit")
    return L


def _window(L, act):
    before = repo_watch.fingerprint(L, stores=True)
    act(L)
    return repo_watch.compare(before, repo_watch.fingerprint(L, stores=True))


def _commit(msg):
    def act(L):
        (L / "a.py").write_text("x = 9\n", encoding="utf-8")
        _g(L, "commit", "-q", "-am", msg)
    return act


def _evidence(L):
    c = _g(L, "commit-tree", _g(L, "rev-parse", "HEAD^{tree}"), "-p", "evidence/live-stores",
           "-m", "evidence snapshot 2026-10-23: 1 store(s) captured")
    _g(L, "update-ref", "refs/heads/evidence/live-stores", c)


CLEAN = {
    "a routed commit": _commit("three\n\nCommit-Route: safe_commit"),
    "an evidence snapshot": _evidence,
    "a notes ref": lambda L: _g(L, "notes", "add", "-m", "n", "HEAD"),
    "a live store written": lambda L: (L / "data" / "s.jsonl").write_text("{}\n{}\n", encoding="utf-8"),
    "nothing": lambda L: None,
}
SUSPECT = {
    "an unrouted commit": (_commit("base"), "COMMIT_UNROUTED"),
    "core.worktree written": (lambda L: _g(L, "config", "core.worktree", str(L.parent)), "WORKTREE_SET"),
    "user identity written": (lambda L: _g(L, "config", "user.name", "t"), "CONFIG_CHANGED"),
    "a rewound branch": (lambda L: _g(L, "update-ref", "refs/heads/work", "HEAD~1"), "REF_REWOUND"),
    "a deleted branch": (lambda L: _g(L, "update-ref", "-d", "refs/heads/evidence/live-stores"), "REF_DELETED"),
    "a switched HEAD": (lambda L: _g(L, "symbolic-ref", "HEAD", "refs/heads/evidence/live-stores"), "HEAD_SWITCHED"),
    "an unrouted commit on the evidence branch": (
        lambda L: _g(L, "update-ref", "refs/heads/evidence/live-stores",
                     _g(L, "commit-tree", _g(L, "rev-parse", "HEAD^{tree}"), "-p",
                        "evidence/live-stores", "-m", "base")), "COMMIT_UNROUTED"),
}


@pytest.mark.parametrize("name", sorted(CLEAN))
def test_what_a_session_or_the_estate_does_reads_clean(live, name):
    res = _window(live, CLEAN[name])
    assert res["verdict"] == "CLEAN", res["findings"]


@pytest.mark.parametrize("name", sorted(SUSPECT))
def test_what_a_harness_must_never_do_reads_suspect_by_its_kind(live, name):
    act, kind = SUSPECT[name]
    res = _window(live, act)
    assert res["verdict"] == "SUSPECT"
    assert kind in {x["kind"] for x in res["findings"] if x["level"] == "SUSPECT"}


def test_a_store_write_is_listed_never_attributed(live):
    res = _window(live, CLEAN["a live store written"])
    notes = [x for x in res["findings"] if x["kind"] == "STORES_CHANGED"]
    assert notes and notes[0]["level"] == "NOTE" and "data/s.jsonl" in notes[0]["first"]


def test_watched_records_a_row_and_never_raises(live, tmp_path):
    out = tmp_path / "watch.jsonl"
    with repo_watch.watched("t", live, out=out, clock=lambda: 1.0):
        _commit("base")(live)
    rows = [json.loads(l) for l in out.read_text(encoding="utf-8").splitlines()]
    assert rows[-1]["label"] == "t" and rows[-1]["verdict"] == "SUSPECT"
    # a broken window (the repository vanishes) is recorded as an error, never raised
    state = repo_watch.start("t2", tmp_path / "nowhere", out=out, write=False)
    assert "error" in state and repo_watch.finish(state) is None


def test_the_watcher_on_the_real_repository_only_reads_it():
    before = repo_watch.fingerprint(git_env.live_repo())
    assert before["git"] and before["refs"] and before["config_sha"]
