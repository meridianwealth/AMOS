"""F21 / CL-755: the commit route reads BYTES, not CR-folded text.

The gap (research/R-CL755-eol-blind-route.md): every guard in
`adaptive_apex/governance/safe_commit.py` read a path with CRLF folded to LF,
so a HEAD-plus-mine blob built with `tr -d '\\r'` from the ledger landed as
`MILESTONE_LEDGER.md  +1 -0` while git recorded 103,730 insertions and 103,728
deletions (660b60e5). And the merge-forward (`commit_guard.sync_worktree`)
re-encoded the whole working copy to its majority ending, and folded
`git merge-file`'s output a second time, so a lone-CR blank line (`\\r\\r\\n`)
came back as `\\r\\n`. The plants below are RED on the parent of the fix; each
has a GREEN twin on the same path.
"""
from __future__ import annotations

import contextlib
import io
import os
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import commit_guard as CG
from adaptive_apex.governance import safe_commit as SC
from tools import safe_commit as TSC

REPO = Path(__file__).resolve().parents[1]
DOC = "notes.md"
#: a mixed-ending record shaped like the ledger: CRLF lines, LF lines, and a
#: lone-CR blank line (`\r\r\n`), the bytes at the CL-616 note in HEAD
MIXED = (b"# record\r\n\r\nfirst entry\r\n\r\r\nsecond entry\n\nthird entry\r\n"
         b"\r\nfourth entry\n")


def git(d, *a):
    return subprocess.run(["git", *a], cwd=d, capture_output=True, text=True,
                          encoding="utf-8", env=git_env.scrubbed(), check=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    d = str(tmp_path / "r")
    os.makedirs(d)
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"),
              ("config", "user.name", "t"), ("config", "core.autocrlf", "false"),
              ("config", "commit.gpgsign", "false")):
        git(d, *a)
    Path(d, DOC).write_bytes(MIXED)
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "base")
    return d


def tool(d, *args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = TSC.main(["--claims", os.path.join(d, ".git", "claims.jsonl"),
                         "--session", "s1", *args], repo=d)
    return code, buf.getvalue()


def blob(d, data: bytes) -> str:
    f = os.path.join(d, ".git", "mine")
    Path(f).write_bytes(data)
    return f


# ------------------------------------------------------------ the route --

def test_plant_a_cr_stripped_blob_is_refused(repo):
    """The 660b60e5 shape: HEAD's bytes with every CR removed, plus one line."""
    f = blob(repo, MIXED.replace(b"\r", b"") + b"my line\n")
    code, out = tool(repo, "-m", "x", "--base", "HEAD", "--blob", f"{DOC}={f}")
    assert code == 1, out
    assert "re-terminates 5 line(s) whose text it keeps" in out, out
    assert "CR 7 -> 0" in out, out
    assert git(repo, "rev-list", "--count", "HEAD") == "1"            # nothing landed


def test_twin_head_bytes_plus_my_line_lands(repo):
    f = blob(repo, MIXED + b"my line\n")
    code, out = tool(repo, "-m", "x", "--base", "HEAD", "--blob", f"{DOC}={f}")
    assert code == 0 and f"{DOC}  +1 -0" in out, out
    assert subprocess.run(["git", "cat-file", "blob", f"HEAD:{DOC}"], cwd=repo,
                          capture_output=True,
                          env=git_env.scratch_env(repo)).stdout == MIXED + b"my line\n"


def test_the_route_prints_the_change_on_bytes(repo):
    f = blob(repo, MIXED + b"my line\n")
    code, out = tool(repo, "-m", "x", "--base", "HEAD", "--blob", f"{DOC}={f}", "--dry-run")
    assert code == 0 and "CR 7 -> 7, 0 unchanged line(s) re-terminated" in out, out


def test_plant_a_named_eol_rewrite_lands_and_says_so(repo):
    f = blob(repo, MIXED.replace(b"\r", b""))
    code, out = tool(repo, "-m", "normalise", "--base", "HEAD", "--blob", f"{DOC}={f}",
                     "--allow-eol-rewrite", DOC)
    # text unchanged except the lone CR: the blob still lands as a deliberate act
    assert code == 0, out
    assert "Acknowledged line-ending rewrite(s), named with --allow-eol-rewrite: " \
        f"{DOC}" in git(repo, "log", "-1", "--format=%B")


def test_plant_a_working_tree_eol_rewrite_is_refused_too(repo):
    Path(repo, DOC).write_bytes(MIXED.replace(b"\r\n", b"\n").replace(b"\r", b"")
                                + b"x\n")
    code, out = tool(repo, "-m", "x", DOC)
    assert code == 1 and "re-terminates" in out, out


def test_byte_change_counts_what_the_folded_count_cannot():
    b = SC.byte_change(MIXED, MIXED.replace(b"\r", b"") + b"my line\n")
    assert (b.eol_lines, b.cr_head, b.cr_new) == (5, 7, 0)
    assert SC.byte_change(MIXED, MIXED + b"x\n").eol_lines == 0
    assert SC.byte_change(b"a", b"a\nb\n").eol_lines == 0       # the last piece gains an end


def test_raw_lines_reads_text_exactly_as_the_folded_guards_do():
    text, ends = SC.raw_lines(MIXED)
    assert text == MIXED.decode().replace("\r\n", "\n").split("\n")
    assert ends[3] == b"\r\n" and text[3] == "\r"                    # the lone-CR line


def test_the_incident_replays_on_gits_own_record():
    """660b60e5 on this repository's history: 103,725 kept lines re-terminated,
    where the route printed +1 -0. Skipped where the history is absent."""
    if subprocess.run(["git", "cat-file", "-e", "660b60e5^{commit}"], cwd=REPO,
                      capture_output=True, env=git_env.scrubbed()).returncode != 0:
        pytest.skip("660b60e5 is not in this clone")
    b = SC.byte_change(SC.raw_blob(str(REPO), "660b60e5^:MILESTONE_LEDGER.md"),
                       SC.raw_blob(str(REPO), "660b60e5:MILESTONE_LEDGER.md"))
    assert (b.cr_head, b.cr_new, b.eol_lines) == (103727, 0, 103725)


# ----------------------------------------------------- the merge-forward --

def test_plant_the_merge_forward_keeps_each_lines_own_ending(repo):
    """A peer's uncommitted CRLF line at the top; my blob appends. Before the
    fix the whole file came back CRLF (the LF lines re-terminated)."""
    Path(repo, DOC).write_bytes(b"peer line\r\n" + MIXED)
    f = blob(repo, MIXED + b"my line\n")
    code, out = tool(repo, "-m", "x", "--base", "HEAD", "--blob", f"{DOC}={f}")
    assert code == 0 and f"working tree {DOC}: MERGED" in out, out
    got = Path(repo, DOC).read_bytes()
    assert got.startswith(b"peer line\r\n" + MIXED), got
    # ~~+ 2, two new CRLF lines~~ (struck 2026-11-17, F21 / CL-820, A5: "+2" pinned
    # the defect: the commit's LF line came back CRLF, the copy's majority. The
    # merged-in line now keeps the commit's own LF, so only the peer's CRLF adds one.)
    assert got.count(b"\r") == MIXED.count(b"\r") + 1, got
    assert got.endswith(b"my line\n"), got


def test_plant_a_lone_cr_line_survives_the_merge_forward(repo):
    Path(repo, DOC).write_bytes(b"peer line\r\n" + MIXED)
    f = blob(repo, MIXED + b"my line\n")
    tool(repo, "-m", "x", "--base", "HEAD", "--blob", f"{DOC}={f}")
    assert b"first entry\r\n\r\r\nsecond entry\n" in Path(repo, DOC).read_bytes()


def test_plant_a_clean_working_copy_is_brought_to_head_byte_for_byte(repo):
    f = blob(repo, MIXED + b"my line\n")
    code, out = tool(repo, "-m", "x", "--base", "HEAD", "--blob", f"{DOC}={f}")
    assert code == 0, out
    assert Path(repo, DOC).read_bytes().replace(b"my line\r\n", b"my line\n") \
        == MIXED + b"my line\n"


def test_plant_a_result_losing_a_blank_line_is_refused():
    """The superset proof counts EVERY line, blank and lone-CR ones included,
    which the older text check skipped (`ln.strip()`)."""
    before = b"a\r\n\r\r\nb\r\n"
    ours = before.decode().replace("\r\n", "\n")
    merged = "a\nb\n"                                 # the lone-CR line gone
    out, lost = CG._encode_preserving(before, ours, merged, ours, ours, True)
    assert out == b"" and lost and lost[0] == 1


def test_twin_a_line_the_commit_removed_may_go():
    before = b"a\r\n\r\r\nb\r\n"
    ours = before.decode().replace("\r\n", "\n")
    committed = "a\nb\n"
    out, lost = CG._encode_preserving(before, ours, committed, ours, committed, True)
    assert lost is None and out == b"a\r\nb\r\n"
