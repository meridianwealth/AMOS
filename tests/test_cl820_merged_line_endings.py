"""F21 / CL-820: a line the merge-forward brings in takes the COMMIT's ending.

The gap (research/R-CL820-merged-line-endings.md): CL-755's
`commit_guard._encode_preserving` kept each EXISTING line's own ending but gave
every line the merge brought in the working copy's MAJORITY ending. The shared
tree's ledger then read 103 lines re-terminated against HEAD (7d45fd94,
2026-11-17): 102 of them A1's CL-771 CARRIES lines (6ae57594), stored LF and
written CRLF. The zero-tolerance EOL guard (CL-755) refuses that copy's next
working-tree commit. The plants are RED on the parent of the fix; each has a
GREEN twin on the same path.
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
#: CRLF-majority, with LF lines and a lone-CR blank line: the ledger's shape
MIXED = (b"# record\r\n\r\nfirst entry\r\n\r\r\nsecond entry\n\nthird entry\r\n"
         b"\r\nfourth entry\r\nfifth entry\r\n")
#: the incident: A1's CARRIES commit, whose ledger lines are stored LF
INCIDENT = "6ae57594086be3d0c5e26644f126e6f87cc09881"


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


def fold(b: bytes) -> str:
    return b.decode("utf-8").replace("\r\n", "\n")


# -------------------------------------------------------------- the unit --

def test_plant_a_merged_in_lf_line_keeps_the_commits_lf():
    """A peer's uncommitted CRLF line in a CRLF-majority copy; the commit adds an
    LF line. Before the fix the added line came back CRLF."""
    before = b"peer\r\n" + MIXED
    committed = MIXED + b"mine\n"
    out, lost = CG._encode_preserving(before, fold(before), fold(before) + "mine\n", fold(MIXED),
                                      fold(committed), True, committed_raw=committed)
    assert lost is None
    assert out == b"peer\r\n" + MIXED + b"mine\n", out[-40:]


def test_twin_a_merged_in_crlf_line_stays_crlf():
    before = b"peer\r\n" + MIXED
    committed = MIXED + b"mine\r\n"
    out, lost = CG._encode_preserving(before, fold(before), fold(before) + "mine\n", fold(MIXED),
                                      fold(committed), True, committed_raw=committed)
    assert lost is None and out == b"peer\r\n" + MIXED + b"mine\r\n"


def test_twin_bytes_that_are_not_the_commit_fall_back_to_the_majority():
    """Bytes that share no line with the merge give no ending: the majority stands."""
    before = b"peer\r\n" + MIXED
    out, lost = CG._encode_preserving(before, fold(before), fold(before) + "mine\n", fold(MIXED),
                                      fold(MIXED + b"mine\n"), True, committed_raw=b"something else\n")
    assert lost is None and out.endswith(b"mine\r\n")


def test_twin_the_copys_own_lines_keep_their_endings():
    """CL-755's half stands: an existing line keeps ITS ending even where the
    commit's bytes end it differently."""
    before = b"peer\r\n" + MIXED
    committed = MIXED.replace(b"second entry\n", b"second entry\r\n") + b"mine\n"
    out, lost = CG._encode_preserving(before, fold(before), fold(before) + "mine\n", fold(MIXED),
                                      fold(committed), True, committed_raw=committed)
    assert lost is None and b"second entry\n" in out and out.endswith(b"mine\n")


# ------------------------------------------------------------- the route --

def test_plant_the_route_merges_forward_with_the_commits_endings(repo):
    """A blob commit through tools/safe_commit.py, a peer line in the working copy:
    after the merge-forward the copy is the peer's line plus HEAD byte for byte."""
    Path(repo, DOC).write_bytes(b"peer line\r\n" + MIXED)
    f = blob(repo, MIXED + b"my line\n")
    code, out = tool(repo, "-m", "x", "--base", "HEAD", "--blob", f"{DOC}={f}")
    assert code == 0 and f"working tree {DOC}: MERGED" in out, out
    head = subprocess.run(["git", "cat-file", "blob", f"HEAD:{DOC}"], cwd=repo,
                          capture_output=True, env=git_env.scrubbed(), check=True).stdout
    assert Path(repo, DOC).read_bytes() == b"peer line\r\n" + head


def test_plant_a_clean_copy_is_brought_to_head_byte_for_byte(repo):
    f = blob(repo, MIXED + b"my line\n")
    code, out = tool(repo, "-m", "x", "--base", "HEAD", "--blob", f"{DOC}={f}")
    assert code == 0, out
    assert Path(repo, DOC).read_bytes() == MIXED + b"my line\n"


def test_twin_a_crlf_line_through_the_route_stays_crlf(repo):
    """The healthy path, GREEN before and after the fix: the commit's line ends
    the way the copy's majority does, so both rules agree."""
    Path(repo, DOC).write_bytes(b"peer line\r\n" + MIXED)
    f = blob(repo, MIXED + b"my line\r\n")
    code, out = tool(repo, "-m", "x", "--base", "HEAD", "--blob", f"{DOC}={f}")
    assert code == 0 and f"working tree {DOC}: MERGED" in out, out
    assert Path(repo, DOC).read_bytes() == b"peer line\r\n" + MIXED + b"my line\r\n"


# ---------------------------------------------- the incident, on git's record --

def _raw(rev: str):
    r = subprocess.run(["git", "cat-file", "blob", rev], cwd=str(REPO), capture_output=True,
                       env=git_env.scrubbed())
    return r.stdout if r.returncode == 0 else None


def test_plant_the_incident_replays_clean_on_gits_record():
    """The shared copy as it stood before 6ae57594 (its parent's bytes), merged
    forward over A1's commit: the result is the commit's bytes exactly. With the
    majority rule (no committed bytes) the same merge re-terminates A1's lines,
    which is the 102 measured on the shared tree."""
    parent, mine = _raw(f"{INCIDENT}^:MILESTONE_LEDGER.md"), _raw(f"{INCIDENT}:MILESTONE_LEDGER.md")
    if parent is None or mine is None:
        pytest.skip("the incident commit is not in this object store")
    base, committed = fold(parent), fold(mine)
    out, lost = CG._encode_preserving(parent, base, committed, base, committed, True,
                                      committed_raw=mine)
    assert lost is None and out == mine
    old, lost = CG._encode_preserving(parent, base, committed, base, committed, True)
    assert lost is None and SC.byte_change(mine, old).eol_lines >= 100
