"""F118 / CL-1024 (session A7): done_index's git blame is cached ON DISK by (resolved commit, file).

research/R-CL990-1-breach-cures-four-steps.md section 7. `build_done_index` ran one `git blame -w -M` per cited
file (234 of 314 s, profiled 2026-12-02), cached in process memory only, so every pytest process and every state
of mc_f100_vault_readers paid it again. A blame of one file at one COMMIT never changes, so the on-disk entry is
keyed by the resolved commit id and the path, never by a clock.

RED plants (written before the build): there is no disk cache, so a second process re-blames; and once there is
one, a CHANGED blob (a new commit) must get a fresh blame, and a corrupt or mismatched entry must read as a miss.
GREEN twin: the blamed set is identical with the cache cold and warm.
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import done_index as DI
from adaptive_apex.governance import git_env


def _git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=str(repo), env=git_env.scratch_env(repo), capture_output=True,
                       text=True, check=True)
    return r.stdout.strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "cl1024@example.invalid")
    _git(root, "config", "user.name", "cl1024")
    (root / "f.py").write_text("value = 1\nother = 2\n", encoding="utf-8")
    _git(root, "add", "f.py")
    _git(root, "commit", "-q", "-m", "one")
    for k, v in git_env.scratch_env(root).items():
        if os.environ.get(k) != v:
            monkeypatch.setenv(k, v)
    for k in [k for k in os.environ if k.startswith("GIT_") and k not in git_env.scratch_env(root)]:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(DI, "REPO_ROOT", root)
    monkeypatch.setenv(DI.BLAME_CACHE_ENV, str(tmp_path / "cache"))
    DI._clear_caches()
    DI._pin_rev("HEAD")
    yield root
    DI._clear_caches()


def _blames(monkeypatch):
    calls = []
    real = DI._git_rc
    monkeypatch.setattr(DI, "_git_rc", lambda *a: (calls.append(a[0]) if a else None, real(*a))[1])
    return calls


def test_cl1024_a_second_process_reads_the_blame_from_disk(repo, monkeypatch):
    first = DI._blamed_commits("f.py", "HEAD")
    DI._clear_caches()                                  # a new process: memory empty
    DI._pin_rev("HEAD")
    calls = _blames(monkeypatch)
    second = DI._blamed_commits("f.py", "HEAD")
    assert second == first and len(first) == 1
    assert "blame" not in calls, "the second process blamed again instead of reading the disk entry"


def test_cl1024_a_changed_blob_gets_a_fresh_blame(repo, monkeypatch):
    one = DI._blamed_commits("f.py", "HEAD")
    (repo / "f.py").write_text("value = 1\nother = 3\n", encoding="utf-8")
    _git(repo, "commit", "-q", "-am", "two")
    DI._clear_caches()
    DI._pin_rev("HEAD")
    calls = _blames(monkeypatch)
    two = DI._blamed_commits("f.py", "HEAD")
    assert "blame" in calls
    assert one < two and _git(repo, "rev-parse", "HEAD") in two


@pytest.mark.parametrize("damage", ["corrupt", "other_commit", "other_path"])
def test_cl1024_a_bad_entry_reads_as_a_miss(repo, monkeypatch, damage):
    good = DI._blamed_commits("f.py", "HEAD")
    entries = list(Path(os.environ[DI.BLAME_CACHE_ENV]).glob("*.json"))
    assert len(entries) == 1
    e = entries[0]
    if damage == "corrupt":
        e.write_text("{not json", encoding="utf-8")
    else:
        obj = json.loads(e.read_text(encoding="utf-8"))
        obj["found"] = ["f" * 40]
        obj["commit" if damage == "other_commit" else "path"] = "0" * 40 if damage == "other_commit" else "g.py"
        e.write_text(json.dumps(obj), encoding="utf-8")
    DI._clear_caches()
    DI._pin_rev("HEAD")
    calls = _blames(monkeypatch)
    assert DI._blamed_commits("f.py", "HEAD") == good
    assert "blame" in calls


def test_cl1024_cold_and_warm_read_the_same_and_a_failed_blame_is_not_stored(repo, monkeypatch):
    cold = DI._blamed_commits("f.py", "HEAD")
    DI._clear_caches()
    DI._pin_rev("HEAD")
    warm = DI._blamed_commits("f.py", "HEAD")
    assert cold == warm
    DI._clear_caches()
    DI._pin_rev("HEAD")
    assert DI._blamed_commits("missing.py", "HEAD") == frozenset()
    names = sorted(p.name for p in Path(os.environ[DI.BLAME_CACHE_ENV]).glob("*.json"))
    assert len(names) == 1, "a blame that failed was stored as if it had found nothing"


def test_cl1024_off_switch_reads_and_writes_nothing(repo, monkeypatch, tmp_path):
    monkeypatch.setenv(DI.BLAME_CACHE_ENV, "off")
    DI._blamed_commits("f.py", "HEAD")
    assert not (tmp_path / "cache").exists()


def test_cl1024_an_unpinned_call_runs_no_extra_git_and_no_disk(repo, monkeypatch, tmp_path):
    """A direct call (a replay, a test) with no index pinned blames as before: no rev-parse, nothing stored."""
    DI._clear_caches()
    calls = []
    real = DI._git
    monkeypatch.setattr(DI, "_git", lambda *a: (calls.append(a[0]), real(*a))[1])
    DI._blamed_commits("f.py", "HEAD")
    assert "rev-parse" not in calls
    assert not list((tmp_path / "cache").glob("*.json"))


def test_cl1024_a_pin_is_per_repository(repo, monkeypatch, tmp_path):
    """The order-dependent defect the focused run found: a revision resolved in one repository must never
    key a blame in another."""
    other = tmp_path / "other"
    other.mkdir()
    monkeypatch.setattr(DI, "REPO_ROOT", other)
    assert (str(other), "HEAD") not in DI._REV_CACHE
