"""F119 / CL-1567: the deploy gate reads whether a watched file's CONTENT is
HEAD's, not what a stale index says about it.

`adaptive_apex/governance/deploy_gate.py` (`uncommitted`, `restart_decision`).
The shape, measured on the live tree 2026-12-23 (A12, then A15): a
`.git/index.lock` left since 2026-12-11 14:27Z refuses every landing's
shared-index re-sync, so the index holds the trees of 12-11. `git status`
then reads files committed since as MM (index != HEAD, disk != index), and a
file added since as D plus ?? (HEAD has it, the index does not), while each
file's bytes on disk hash to HEAD's blob. The gate built `uncommitted` from
that status, so `restart_decision` DEFERRED every runner whose watched code
changed, onto committed code, for as long as the lock stood.

The stale index is built here exactly as the live tree has it: commit, then
`git read-tree <older commit>` (the index rewound, the working tree left at
HEAD). Each test runs real git in tmp_path; nothing in this tree is written.
Research note `research/R-CL1567-content-not-index.md`.
"""
from __future__ import annotations

import os
import subprocess

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import deploy_gate as dg

V1 = "import os\n\ndef main():\n    return os.sep\n"
V2 = "import os\n\ndef main():\n    return os.sep, 2\n"
NEW = "def helper():\n    return 3\n"
RELS = ["loop.py", "lib/new_mod.py"]


def _git(root, *a, text=True):
    return subprocess.run(["git", "-C", str(root), *a], check=True, capture_output=True,
                          text=text, env=git_env.scrubbed()).stdout


def _write(root, rel, body, newline="\n"):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8", newline=newline) as fh:
        fh.write(body)


@pytest.fixture()
def stale(tmp_path):
    """C1 holds loop.py v1; C2 (HEAD) holds loop.py v2 and adds lib/new_mod.py.
    The working tree is C2's; the index is rewound to C1, as a refused re-sync
    leaves it."""
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@t")
    _git(tmp_path, "config", "user.name", "t")
    _git(tmp_path, "config", "core.autocrlf", "false")
    _write(tmp_path, "loop.py", V1)
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "c1")
    c1 = _git(tmp_path, "rev-parse", "HEAD").strip()
    _write(tmp_path, "loop.py", V2)
    _write(tmp_path, "lib/new_mod.py", NEW)
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "c2")
    c2 = _git(tmp_path, "rev-parse", "HEAD").strip()
    _git(tmp_path, "read-tree", c1)
    return tmp_path, c1, c2


@pytest.fixture()
def synced(stale):
    """The same tree with a healthy index: the twins' path."""
    root, c1, c2 = stale
    _git(root, "read-tree", c2)
    _git(root, "update-index", "-q", "--refresh")
    return root, c1, c2


def test_plant_a_stale_index_is_not_read_as_uncommitted_work(stale):
    """RED on the status reader: status reads loop.py MM and lib/new_mod.py
    D plus ??, though both equal HEAD byte for byte. The runner must hand over."""
    root, c1, c2 = stale
    porcelain = _git(root, "status", "--porcelain=v1", "--untracked-files=all")
    assert "MM loop.py" in porcelain and "?? lib/new_mod.py" in porcelain   # the plant holds
    assert dg.uncommitted(str(root), RELS) == []
    d = dg.restart_decision(str(root), "runner", RELS, c1)
    assert d.action == dg.RESTART, d


def test_plant_a_present_index_lock_is_named_in_the_decision(stale):
    """RED on HEAD: the lock that refuses the re-sync was named nowhere the
    gate writes. Its path, its mtime and its size go on the decision; the
    decision itself does not change on it."""
    root, c1, c2 = stale
    assert dg.restart_decision(str(root), "runner", RELS, c1).index_lock is None
    lock = root / ".git" / "index.lock"
    lock.write_bytes(b"x" * 7)
    os.utime(lock, (1765463228, 1765463228))           # 2025-12-11T14:27:08Z
    d = dg.restart_decision(str(root), "runner", RELS, c1)
    assert d.action == dg.RESTART
    assert d.index_lock == {"path": str(lock).replace("\\", "/"),
                            "since": "2025-12-11T14:27:08+00:00", "bytes": 7}
    assert "index.lock" in d.note
    s = dg.start_decision(str(root), "runner", RELS)
    assert s.index_lock == d.index_lock and "index.lock" in s.note


def test_plant_a_real_edit_under_a_stale_index_defers_and_only_it(stale):
    """RED on the status reader: a watched file whose bytes are not HEAD's is
    uncommitted whatever the index says; the phantom file is not listed beside
    it, so the decision row names the real edit only."""
    root, c1, c2 = stale
    _write(root, "loop.py", V2 + "# half-finished\n")
    d = dg.restart_decision(str(root), "runner", RELS, c1)
    assert d.action == dg.DEFER and d.uncommitted == ["loop.py"]


def test_twin_a_real_edit_under_a_healthy_index_defers(synced):
    """GREEN twin: the same edit, the index healthy."""
    root, c1, c2 = synced
    assert dg.uncommitted(str(root), RELS) == []
    _write(root, "loop.py", V2 + "# half-finished\n")
    d = dg.restart_decision(str(root), "runner", RELS, c1)
    assert d.action == dg.DEFER and d.uncommitted == ["loop.py"]


def test_twin_a_deleted_and_an_untracked_watched_file_are_uncommitted(synced):
    """GREEN twin: a file HEAD has and the disk lacks, and a file the disk has
    and HEAD lacks, are both not HEAD's code."""
    root, c1, c2 = synced
    (root / "lib" / "new_mod.py").unlink()
    _write(root, "extra.py", NEW)
    got = dg.uncommitted(str(root), RELS + ["extra.py"])
    assert got == ["extra.py", "lib/new_mod.py"]


def test_twin_a_watched_name_neither_in_head_nor_on_disk_is_not_listed(synced):
    root, c1, c2 = synced
    assert dg.uncommitted(str(root), RELS + ["gone.py"]) == []


def test_plant_a_line_ending_rewrite_of_committed_content_is_not_uncommitted(tmp_path):
    """RED on the status reader (measured 2026-12-23, Git for Windows): under
    core.autocrlf, a committed LF file rewritten with CRLF reads ' M' in
    `git status` while `git hash-object` (the path's clean filter) gives
    HEAD's blob. Hashing the raw bytes instead would read every CRLF
    checkout as edited, so the comparison must go through the filters."""
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@t")
    _git(tmp_path, "config", "user.name", "t")
    _git(tmp_path, "config", "core.autocrlf", "true")
    _write(tmp_path, "loop.py", V1)
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "c1")
    _write(tmp_path, "loop.py", V1, newline="\r\n")
    assert dg.uncommitted(str(tmp_path), ["loop.py"]) == []


def test_twin_committed_code_restarts_and_outside_a_repository_fails_open(synced, tmp_path_factory):
    root, c1, c2 = synced
    d = dg.restart_decision(str(root), "runner", RELS, c1)
    assert d.action == dg.RESTART and "index.lock" not in d.note
    bare = tmp_path_factory.mktemp("not_a_repo")
    assert dg.uncommitted(str(bare), RELS) is None
    assert dg.restart_decision(str(bare), "runner", RELS, None).action == dg.NOT_JUDGED
