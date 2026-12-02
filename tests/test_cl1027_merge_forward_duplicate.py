"""F119 / CL-1027: the merge-forward after a HEAD-plus-mine `--blob` landing
must not keep a line twice because the working copy held it at another point.

`adaptive_apex/governance/commit_guard.py` `_sync_once`. The shape, measured on
the vault 2026-12-02 (CL-1025, session A10): the door wrote a register row into
the working copy after peers' uncommitted rows; the blob placed the same row at
its id's place in HEAD; `git merge-file` saw two insertions at two points and
kept both, and the route reported MERGED. Research note
`research/R-CL1027-merge-forward-duplicate.md`.

Each test runs real git in a throwaway directory; nothing in this tree is
written. Plant first: the RED plant and its GREEN twin share one path.
"""
from __future__ import annotations

import contextlib
import io
import os
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import commit_guard as CG
from tools import safe_commit as TSC

ROW = "| **CL-9** | a register row the door wrote |"
PEER = "| **CL-8** | a peer's uncommitted row |"
BASE = "# register\n| **CL-1** | one |\n| **CL-2** | two |\n| **CL-3** | three |\n"


def git(d, *a):
    return git_env.run_scratch(["git", *a], cwd=d, text=True, encoding="utf-8",
                               env=git_env.scrubbed(), check=True).stdout.strip()


def write(d, rel, text, nl="\n"):
    p = Path(d, rel)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.replace("\n", nl).encode("utf-8"))


def read(d, rel):
    return Path(d, rel).read_bytes().decode("utf-8")


@pytest.fixture
def repo(tmp_path):
    d = str(tmp_path / "r")
    os.makedirs(d)
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"),
              ("config", "user.name", "t"), ("config", "core.autocrlf", "false"),
              ("config", "commit.gpgsign", "false")):
        git(d, *a)
    write(d, "reg.md", BASE)
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "base")
    return d


def _lines(text):
    return text.replace("\r\n", "\n").split("\n")


def test_red_plant_a_row_the_copy_holds_at_another_point_is_kept_once(repo):
    """The CL-1025 shape: the copy has the row AFTER a peer's row at the end;
    the commit places it after CL-1. On HEAD the merge kept it twice, MERGED."""
    committed = BASE.replace("| **CL-1** | one |\n", "| **CL-1** | one |\n" + ROW + "\n")
    write(repo, "reg.md", BASE + PEER + "\n" + ROW + "\n")
    r = CG.sync_worktree(repo, "reg.md", BASE, committed)
    got = _lines(read(repo, "reg.md"))
    assert got.count(ROW) == 1, (r, got)
    assert got.count(PEER) == 1                      # the peer's row is never touched
    assert got.index(ROW) == _lines(committed).index(ROW)   # HEAD's position is kept
    assert r.state == "MERGED" and "CL-9" in r.detail, r   # and the result says so


def test_green_twin_a_row_the_copy_holds_at_the_commits_point_merges_as_before(repo):
    committed = BASE.replace("| **CL-1** | one |\n", "| **CL-1** | one |\n" + ROW + "\n")
    write(repo, "reg.md", committed + PEER + "\n")
    r = CG.sync_worktree(repo, "reg.md", BASE, committed)
    got = _lines(read(repo, "reg.md"))
    assert r.state == "MERGED" and got.count(ROW) == 1 and got.count(PEER) == 1, r


def test_a_line_the_base_already_held_is_left_as_git_merged(repo):
    """Not a novel line (the base holds it): two inserted copies may be two real
    blocks. The route does not guess; it keeps git's merge, as before."""
    base = BASE + "```\n"
    committed = base.replace("| **CL-1** | one |\n", "| **CL-1** | one |\n```\n")
    ours = base + PEER + "\n```\n"
    write(repo, "reg.md", ours)
    r = CG.sync_worktree(repo, "reg.md", base, committed)
    got = _lines(read(repo, "reg.md"))
    assert r.state == "MERGED" and got.count("```") == 3, (r, got)


def test_a_novel_line_the_copy_holds_twice_is_not_repaired(repo):
    """Ambiguous: the copy inserted the line twice. Nothing is dropped by guess;
    the copy is left as it was and the route says UNVERIFIED."""
    committed = BASE.replace("| **CL-1** | one |\n", "| **CL-1** | one |\n" + ROW + "\n")
    ours = BASE + ROW + "\n" + PEER + "\n" + ROW + "\n"
    write(repo, "reg.md", ours)
    r = CG.sync_worktree(repo, "reg.md", BASE, committed)
    assert r.state == "UNVERIFIED" and read(repo, "reg.md") == ours, r


def test_crlf_copy_keeps_its_endings_when_the_duplicate_is_dropped(repo):
    committed = BASE.replace("| **CL-1** | one |\n", "| **CL-1** | one |\n" + ROW + "\n")
    write(repo, "reg.md", BASE + PEER + "\n" + ROW + "\n", nl="\r\n")
    r = CG.sync_worktree(repo, "reg.md", BASE, committed,
                         committed_raw=committed.replace("\n", "\r\n").encode("utf-8"))
    raw = read(repo, "reg.md")
    assert r.state == "MERGED", r
    assert raw.count(ROW) == 1 and raw.count("\r\n") == raw.count("\n"), repr(raw)


def test_the_route_end_to_end_reports_the_dropped_copy(repo):
    """Through `tools/safe_commit.py --blob`: HEAD holds the row once and so does
    the working copy, and the printed sync line names it."""
    committed = BASE.replace("| **CL-1** | one |\n", "| **CL-1** | one |\n" + ROW + "\n")
    write(repo, "reg.md", BASE + PEER + "\n" + ROW + "\n")
    blob = os.path.join(repo, ".git", "mine")
    Path(blob).write_bytes(committed.encode("utf-8"))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = TSC.main(["--claims", os.path.join(repo, ".git", "claims.jsonl"),
                         "--session", "s1", "-m", "x", "--base", "HEAD",
                         "--blob", f"reg.md={blob}", "reg.md"], repo=repo)
    out = buf.getvalue()
    assert code == 0, out
    assert git(repo, "show", "HEAD:reg.md").count(ROW) == 1
    assert _lines(read(repo, "reg.md")).count(ROW) == 1, out
    assert "MERGED" in out and "CL-9" in out, out
