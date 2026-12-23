"""F119 / CL-1564: the merge-forward must not re-insert a line the shared copy
RECEIVED and then edited in place, beside the edit.

`adaptive_apex/governance/commit_guard.py` (`closest_base`, `_sync_once`). The
shape, measured on the vault 2026-12-22 (A12, CL-1560's status cell) and
replayed 2026-12-23 (research/data/R-CL-dup-row/): a one-line landing C added
a register row; the copy received it (the route synced it); a peer then edited
that row in the copy; at the NEXT landing CL-737 D1's base walk scored the copy
1 away from C's parent and 2 away from C, took the older base, and the
insertion-only union kept the peer's edit AND HEAD's original (MERGED_UNION).

The fix holds the walk at a commit the route RECORDED as synced into the copy
when a line that commit added is missing from the copy with another line in its
place. A copy the route never synced (a raced, conflicted or crashed landing),
or one that lacks the line with nothing in its place (a stale writer's revert,
or a deletion, which content cannot tell apart), is walked as before.

Each test runs real git in a throwaway directory; nothing in this tree is
written. Landings go in as HEAD-plus-mine blobs (the copy untouched) and are
merged forward with `history=(repo, "<landing>^")`, the form both shipped
callers pass. Research note `research/R-CL1564-edit-floor.md`.
"""
from __future__ import annotations

import collections
import os
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import commit_guard as CG

PATH = "reg.md"
ROWS = [f"| **CL-{n}** | row {n} of the register, a long enough cell of text | OPEN |"
        for n in range(1, 31)]
P0 = "# register\n" + "\n".join(ROWS) + "\n"
X = "| **CL-31** | the row a door just landed, read by its owner next | OPEN |"
X_EDIT = "| **CL-31** | the row a door just landed, read by its owner next | FIXED 2026-12-23 |"
Y = "| **CL-32** | a peer's later row, landed by another session | OPEN |"
Z = "| **CL-33** | a peer's uncommitted row, written into the copy | OPEN |"


def git(d, *a):
    return git_env.run_scratch(["git", *a], cwd=d, text=True, encoding="utf-8",
                               env=git_env.scrubbed(), check=True).stdout.strip()


def write(d, text):
    Path(d, PATH).write_bytes(text.encode("utf-8"))


def read(d):
    return Path(d, PATH).read_bytes().decode("utf-8")


def count(text, line):
    return collections.Counter(text.split("\n"))[line]


@pytest.fixture
def repo(tmp_path):
    d = str(tmp_path / "r")
    os.makedirs(d)
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"),
              ("config", "user.name", "t"), ("config", "core.autocrlf", "false"),
              ("config", "commit.gpgsign", "false")):
        git(d, *a)
    write(d, P0)
    git(d, "add", PATH)
    git(d, "commit", "-q", "-m", "base")
    return d


def land(d, text, sync=True):
    """Commit `text` as a HEAD-plus-mine blob without touching the copy, then
    (if `sync`) merge it forward as the route does. Returns the SyncResult."""
    parent = git(d, "rev-parse", "HEAD")
    parent_txt = git_env.run_scratch(["git", "show", f"{parent}:{PATH}"], cwd=d,
                                     env=git_env.scrubbed(), check=True).stdout.decode("utf-8")
    # bytes, not text: a text-mode pipe on Windows writes "\r\n" for "\n"
    blob = git_env.run_scratch(["git", "hash-object", "-w", "--stdin"], cwd=d,
                               env=git_env.scrubbed(), check=True,
                               input=text.encode("utf-8")).stdout.decode("ascii").strip()
    git(d, "update-index", "--cacheinfo", f"100644,{blob},{PATH}")
    tree = git(d, "write-tree")
    new = git(d, "commit-tree", tree, "-p", parent, "-m", "landing")
    git(d, "update-ref", "refs/heads/main", new)
    if not sync:
        return None
    return CG.sync_worktree(d, PATH, parent_txt, text, history=(d, f"{new}^"))


def with_row(text, row, after):
    return text.replace(after + "\n", after + "\n" + row + "\n", 1)


# ------------------------------------------------------------- the plant --

def test_red_a_received_row_edited_in_the_copy_is_not_put_back_beside_the_edit(repo):
    """A12's case: C adds X and is synced; the owner edits X in the copy; the
    next landing (Y elsewhere) must keep the edit ONCE and not re-insert X."""
    c_txt = with_row(P0, X, ROWS[29])
    assert land(repo, c_txt).state in CG.SYNCED_STATES
    write(repo, read(repo).replace(X, X_EDIT))
    r = land(repo, with_row(c_txt, Y, ROWS[9]))
    after = read(repo)
    assert count(after, X_EDIT) == 1 and count(after, X) == 0, (r, after)
    assert count(after, Y) == 1
    assert r.state == "MERGED", r


# ------------------------------------------------------------ the twins --

def test_green_a_copy_the_route_never_synced_still_gets_the_missed_row(repo):
    """CL-737's case: C landed but its merge-forward never ran (raced,
    conflicted, crashed); the next landing brings X in."""
    c_txt = with_row(P0, X, ROWS[29])
    land(repo, c_txt, sync=False)
    r = land(repo, with_row(c_txt, Y, ROWS[9]))
    after = read(repo)
    assert r.state in CG.SYNCED_STATES, r
    assert count(after, X) == 1 and count(after, Y) == 1


def test_green_a_missed_row_and_a_peer_row_at_the_same_point_are_both_kept(repo):
    """The coincidence a positional test alone misreads as an edit: the copy
    missed C (X at the end) and a peer wrote Z at the same point."""
    c_txt = with_row(P0, X, ROWS[29])
    land(repo, c_txt, sync=False)
    write(repo, with_row(read(repo), Z, ROWS[29]))
    r = land(repo, with_row(c_txt, Y, ROWS[9]))
    after = read(repo)
    assert r.state in CG.SYNCED_STATES, r
    assert count(after, X) == 1 and count(after, Z) == 1 and count(after, Y) == 1


def test_green_a_stale_writer_that_reverted_a_received_row_gets_it_back(repo):
    """The class D1 also repairs: a writer read the copy before C's sync and
    wrote it back after, with its own edit elsewhere; X is lacking with
    nothing in its place, so the walk passes C and X comes back."""
    c_txt = with_row(P0, X, ROWS[29])
    assert land(repo, c_txt).state in CG.SYNCED_STATES
    stale = P0.replace(ROWS[4], ROWS[4].replace("OPEN", "FIXED"))
    write(repo, stale)
    r = land(repo, with_row(c_txt, Y, ROWS[9]))
    after = read(repo)
    assert r.state in CG.SYNCED_STATES, r
    assert count(after, X) == 1 and count(after, Y) == 1
    assert count(after, ROWS[4].replace("OPEN", "FIXED")) == 1


def test_pinned_a_deleted_received_row_is_restored_as_before(repo):
    """The deliberate residual, pinned: a copy that lacks a received row with
    nothing in its place is a stale writer's revert or a peer's deletion, and
    the bytes cannot tell which. The walk restores it (nothing is lost; the
    row is visible). Changing this is a design decision, not a test edit."""
    c_txt = with_row(P0, X, ROWS[29])
    assert land(repo, c_txt).state in CG.SYNCED_STATES
    write(repo, read(repo).replace(X + "\n", ""))
    r = land(repo, with_row(c_txt, Y, ROWS[9]))
    after = read(repo)
    assert count(after, X) == 1 and count(after, Y) == 1, r


def test_the_route_records_each_landing_it_synced_and_no_other(repo):
    c_txt = with_row(P0, X, ROWS[29])
    land(repo, c_txt)
    synced_c = git(repo, "rev-parse", "HEAD")
    land(repo, with_row(c_txt, Y, ROWS[9]), sync=False)
    missed = git(repo, "rev-parse", "HEAD")
    got = CG.read_synced(repo, PATH)
    assert synced_c in got and missed not in got
