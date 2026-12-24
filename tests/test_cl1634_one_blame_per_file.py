"""F345 / CL-1634 (session A13): the revert guard blames a file ONCE per landing, not once per hunk.

`commit_guard.revert_evidence` ran one `git blame -L lo,hi` per changed hunk. A blame's cost is set by
how far back git must walk to attribute the OLDEST line in its ranges, not by how many ranges it is
given (measured on the vault register, 2479 lines: one recent line 0.7 s; five ranges one call at a
time 34.4 s in sum; the same five in ONE call 26.7 s; the whole file 28.5 s; research note
research/R-CL1634-one-blame-per-file.md section 3). So N hunks cost N walks, and a 99-cell landing held
the estate's one landing turn 25+ minutes. And past MAX_HUNKS = 60 hunks the guard stopped reading.

RED plants (written before the build, run on HEAD dd7a38ef8 and seen to fail):
  P1  a change of three separate hunks makes three blame calls (one is owed).
  P2  a revert in the 61st hunk is not seen, and the result reads truncated.
GREEN twins (same path, healthy):
  T1  per-hunk attribution is unchanged: for every hunk the batched reading names exactly the
      introducing commits the per-hunk blame names (a multi-commit history, many hunks).
  T2  an edit across 70 hunks that reverts nothing lands with no hit and is not truncated.
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from adaptive_apex.governance import commit_guard as CG
from adaptive_apex.governance import git_env


#: commit dates fixed, so S1 (committed after the working copy's mtime) is decided by the test
OLD = 1577836800            # 2020-01-01: every history commit
PEER = 1609459200           # 2021-01-01: the peer's commit a stale copy never held


def git(d, *a, at=OLD):
    e = git_env.scrubbed()
    e.update(GIT_AUTHOR_DATE=f"{at} +0000", GIT_COMMITTER_DATE=f"{at} +0000")
    return git_env.run_scratch(["git", *a], cwd=d, text=True, encoding="utf-8",
                               env=e, check=True).stdout.strip()


def write(d, rel, text):
    Path(d, rel).write_text(text, encoding="utf-8", newline="\n")


@pytest.fixture
def repo(tmp_path):
    d = str(tmp_path / "r")
    os.makedirs(d)
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"),
              ("config", "user.name", "t"), ("config", "core.autocrlf", "false"),
              ("config", "commit.gpgsign", "false")):
        git(d, *a)
    return d


def _history(repo, n_lines=200, commits=6):
    """A file whose lines were introduced by `commits` different commits, every one older than any
    working-copy mtime the tests pass."""
    lines = [f"row {i} v0" for i in range(n_lines)]
    write(repo, "reg.md", "\n".join(lines) + "\n")
    git(repo, "add", "reg.md")
    git(repo, "commit", "-qm", "c0")
    for c in range(1, commits):
        for i in range(c, n_lines, commits):
            lines[i] = f"row {i} v{c}"
        write(repo, "reg.md", "\n".join(lines) + "\n")
        git(repo, "commit", "-qam", f"c{c}")
    return lines, git(repo, "rev-parse", "HEAD")


def _count_blames(monkeypatch):
    calls = []
    real = CG._git

    def spy(repo, *args, **kw):
        if args and args[0] == "blame":
            calls.append(args)
        return real(repo, *args, **kw)

    monkeypatch.setattr(CG, "_git", spy)
    return calls


def test_p1_three_hunks_make_one_blame_call(repo, monkeypatch):
    lines, head = _history(repo)
    new = list(lines)
    for i in (10, 90, 170):                       # three separate hunks, each an in-cell append
        new[i] = lines[i] + " ; dated note"
    calls = _count_blames(monkeypatch)
    hits, truncated = CG.revert_evidence(repo, head, "reg.md", "\n".join(lines) + "\n",
                                         "\n".join(new) + "\n", mtime=4e9)
    assert hits == [] and not truncated
    assert len(calls) == 1, f"{len(calls)} blame calls for 3 hunks"


def test_p2_a_revert_past_the_sixtieth_hunk_is_seen(repo):
    lines, _ = _history(repo, n_lines=400, commits=2)
    base = list(lines)
    # a peer's later commit changes row 399; the working copy (mtime older than it) never held it
    lines[399] = "row 399 peer"
    write(repo, "reg.md", "\n".join(lines) + "\n")
    git(repo, "commit", "-qam", "peer", at=PEER)
    head = git(repo, "rev-parse", "HEAD")
    new = list(base)                               # the stale copy: row 399 back to its old text
    for i in range(0, 390, 5):                     # 78 earlier hunks of honest edits
        new[i] = base[i] + " ; edited"
    hits, truncated = CG.revert_evidence(repo, head, "reg.md", "\n".join(lines) + "\n",
                                         "\n".join(new) + "\n", mtime=PEER - 86400)
    assert not truncated
    assert [h.line for h in hits] == ["row 399 peer"] and hits[0].signature == "S1"


def test_t1_each_hunk_names_the_commits_its_own_blame_names(repo):
    lines, head = _history(repo, n_lines=300, commits=7)
    ranges = [(i, i + (i % 3)) for i in range(4, 290, 11)]
    batched = CG._blame_ranges(repo, head, "reg.md", ranges)
    for lo, hi in ranges:
        assert batched[(lo, hi)] == CG._blame(repo, head, "reg.md", lo, hi), (lo, hi)


def test_t2_seventy_honest_hunks_land_clean_and_whole(repo, monkeypatch):
    lines, head = _history(repo, n_lines=400, commits=3)
    new = list(lines)
    for i in range(0, 350, 5):
        new[i] = lines[i] + " ; dated note"
    calls = _count_blames(monkeypatch)
    hits, truncated = CG.revert_evidence(repo, head, "reg.md", "\n".join(lines) + "\n",
                                         "\n".join(new) + "\n", mtime=4e9)
    assert hits == [] and not truncated and len(calls) == 1
