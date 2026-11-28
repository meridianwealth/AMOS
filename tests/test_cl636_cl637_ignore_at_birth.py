"""F58 / CL-636 and CL-637 — a live store born after the untrack act is
ignored without a person running the generator, and the generator keeps
every byte outside its block on a CRLF working copy.

CL-636: the generated `.gitignore` block named stores by path and took a new
one only when a session ran `tools/evidence_snapshot.py gitignore --write`.
None did after 2026-10-15, and the nightly's own receipt named the exposure
every night (WO-2026-10-15-0002) while it grew from a handful to 154. Two
mechanisms now close it: a directory one writer owns (`AFTER_CENSUS_PREFIX`)
whose class leaves git is ONE pattern line, so a file born in it is ignored
at birth; and the nightly writes the same generated block into git's local
exclude file (`.git/info/exclude`, untracked, shared by every worktree), so a
store born anywhere else is protected from the next night — never a write to
a tracked file by a daemon, which was CL-237's reason for not doing this.

CL-637: `splice_gitignore` stripped one LF after the end marker, so on a CRLF
copy it kept the CR LF and added a blank line.

Research: `research/R-CL636-CL637-ignore-at-birth.md`. Gate:
`scripts/mc_cl636_ignore_at_birth.py`.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import live_stores as LS  # noqa: E402


def git(d, *a):
    return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True,
                          env=git_env.scrubbed())


@pytest.fixture
def repo(tmp_path):
    d = tmp_path / "r"
    d.mkdir()
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"),
              ("config", "user.name", "t"), ("config", "core.autocrlf", "false")):
        git(d, *a)
    (d / "data" / "governance").mkdir(parents=True)
    (d / "data" / "health").mkdir(parents=True)
    (d / "data/health/sim_envelope_2026-10-01.json").write_text("{}")      # W, tracked
    (d / ".gitignore").write_text("*.pyc\n" + LS.gitignore_block([]), encoding="utf-8",
                                  newline="\n")
    git(d, "add", "-A")
    git(d, "commit", "-qm", "base")
    return d


def _exclude(d) -> Path:
    return Path(d) / ".git" / "info" / "exclude"


# ------------------------------------------------------------ CL-637 the splice
CRLF = ("# hand line one\r\n" + LS.GITIGNORE_BEGIN + "\r\n/data/a.jsonl\r\n"
        + LS.GITIGNORE_END + "\r\n\r\n# hand line two\r\n")


def _outside(text):
    head, rest = text.split(LS.GITIGNORE_BEGIN, 1)
    tail = rest.split(LS.GITIGNORE_END, 1)[1]
    return head, tail


def test_cl637_plant_a_crlf_splice_adds_no_line_after_the_block():
    new = LS.splice_gitignore(CRLF, ["data/a.jsonl", "data/b.jsonl"])
    assert _outside(new) == _outside(CRLF)                # every byte outside the block kept
    head, _tail = _outside(CRLF)
    assert new.startswith(head + LS.gitignore_block(["data/a.jsonl", "data/b.jsonl"], "\r\n"))
    assert new.count("\r\n\r\n# hand line two") == 1      # the one blank line the copy had, not two
    assert LS.splice_gitignore(new, ["data/a.jsonl", "data/b.jsonl"]) == new


def test_cl637_plant_the_block_takes_the_copys_own_line_ending():
    new = LS.splice_gitignore(CRLF, ["data/a.jsonl"])
    block = new.split(LS.GITIGNORE_BEGIN, 1)[1].split(LS.GITIGNORE_END, 1)[0]
    assert "\n" not in block.replace("\r\n", "")          # no bare LF inside a CRLF block
    assert new == CRLF.replace("/data/a.jsonl\r\n", LS.gitignore_block(
        ["data/a.jsonl"]).split(LS.GITIGNORE_BEGIN + "\n", 1)[1].split(
        LS.GITIGNORE_END, 1)[0].replace("\n", "\r\n"))


def test_cl637_twin_an_lf_splice_is_unchanged():
    lf = CRLF.replace("\r\n", "\n")
    new = LS.splice_gitignore(lf, ["data/a.jsonl", "data/b.jsonl"])
    assert _outside(new) == _outside(lf)
    assert "\r" not in new
    assert LS.splice_gitignore(new, ["data/a.jsonl", "data/b.jsonl"]) == new


def test_cl637_an_appended_block_follows_the_files_ending():
    text = "# a\r\n# b\r\n"
    new = LS.splice_gitignore(text, ["data/a.jsonl"])
    assert new.startswith(text)
    assert "\n" not in new[len(text):].replace("\r\n", "")
    assert LS.splice_gitignore("", ["data/a.jsonl"]).startswith(LS.GITIGNORE_BEGIN)


def test_cl637_outside_lines_dropped_or_added_are_refused():
    head, tail = _outside(CRLF)                  # the end line's own CR LF is the block's
    assert LS.outside_block(CRLF) == (head, tail[2:])
    assert LS.outside_block(CRLF.replace("\r\n", "\n")) == (head.replace("\r\n", "\n"),
                                                           tail[2:].replace("\r\n", "\n"))
    assert LS.outside_block("no block\n") == ("no block\n", "")


# ------------------------------------------------------------ CL-636 prefix lines
def test_cl636_plant_a_file_born_in_a_leaving_prefix_is_ignored_at_birth(repo):
    p = repo / "data/governance/promotion_runs/2026-11-12.log"
    p.parent.mkdir(parents=True)
    p.write_text("x\n")
    assert LS.classify("data/governance/promotion_runs/2026-11-12.log") == LS.L
    assert LS.drift(str(repo))["exposed"] == []


def test_cl636_twin_a_write_once_file_born_beside_it_is_not_ignored(repo):
    # same path through the same block: a W store is never caught by a prefix line
    p = repo / "data/governance/preregistration.md"
    p.write_text("x\n")
    assert LS.classify("data/governance/preregistration.md") == LS.W
    assert LS.drift(str(repo))["stays_uncommitted"] == ["data/governance/preregistration.md"]


def test_cl636_a_prefix_line_is_written_only_for_a_leaving_class():
    block = LS.gitignore_block([])
    for prefix, cls, _basis in LS.AFTER_CENSUS_PREFIX:
        assert (("/" + prefix) in block.splitlines()) == (cls in LS.LEAVES), prefix
    # a path under a prefix line is never listed besides it
    assert "/data/governance/shared_watch/heartbeat.json" not in LS.gitignore_block(
        ["data/governance/shared_watch/heartbeat.json"]).splitlines()


def test_cl636_nothing_under_a_leaving_prefix_classifies_as_staying():
    # a prefix line ignores EVERYTHING under it, so the table must agree:
    # an exact after-census entry under it may not say F or W
    for prefix, cls, _b in LS.AFTER_CENSUS_PREFIX:
        if cls not in LS.LEAVES:
            continue
        for p in list(LS.AFTER_CENSUS) + sorted(LS.PROMOTED_TO_E):
            if p.startswith(prefix):
                assert LS.classify(p) in LS.LEAVES, p
        for fam in LS.FAMILIES:
            assert not fam[2].startswith(prefix) or fam[1] in LS.LEAVES


def test_cl636_ignored_block_paths_skips_the_prefix_lines():
    assert LS.ignored_block_paths(LS.gitignore_block(["data/x.jsonl"])) == ["data/x.jsonl"]


# ------------------------------------------------------------ CL-636 the local exclude
def test_cl636_plant_a_store_born_after_is_protected_by_the_local_exclude(repo):
    store = repo / "data/governance/new_ledger.jsonl"
    store.write_text("{}\n")
    assert LS.drift(str(repo))["exposed"] == ["data/governance/new_ledger.jsonl"]
    out = LS.write_local_exclude(str(repo))
    assert out["added"] == ["data/governance/new_ledger.jsonl"]
    assert LS.drift(str(repo))["exposed"] == []
    git(repo, "clean", "-fdq")                            # the act the row names
    assert store.exists()


def test_cl636_twin_the_exclude_keeps_hand_lines_and_never_takes_a_staying_file(repo):
    ex = _exclude(repo)
    hand = "# git's own comment\r\n**/.claude/scheduled_tasks.lock\r\n"
    ex.write_bytes(hand.encode())
    (repo / "data/governance/preregistration.md").write_text("x\n")    # W, untracked
    (repo / "data/governance/new_ledger.jsonl").write_text("{}\n")
    LS.write_local_exclude(str(repo))
    text = ex.read_bytes().decode()
    assert text.startswith(hand)
    assert "/data/governance/preregistration.md" not in text.splitlines()
    assert LS.drift(str(repo))["stays_uncommitted"] == ["data/governance/preregistration.md"]
    # idempotent: a second night writes the same bytes
    before = ex.read_bytes()
    assert LS.write_local_exclude(str(repo))["added"] == []
    assert ex.read_bytes() == before


def test_cl636_a_path_reclassified_to_staying_leaves_the_exclude(repo, monkeypatch):
    (repo / "data/governance/new_ledger.jsonl").write_text("{}\n")
    LS.write_local_exclude(str(repo))
    real = LS.classify
    monkeypatch.setattr(LS, "classify", lambda p: LS.W if p.endswith("new_ledger.jsonl") else real(p))
    LS.write_local_exclude(str(repo))
    assert "/data/governance/new_ledger.jsonl" not in _exclude(repo).read_text().splitlines()


def test_cl636_the_nightly_reading_protects_then_reads(repo):
    (repo / "data/governance/new_ledger.jsonl").write_text("{}\n")
    outcome, detail = LS.nightly_drift(str(repo), "2026-11-12", root=str(repo / "_home"))
    assert outcome == "GREEN", detail
    assert "local exclude" in detail and "new_ledger.jsonl" in detail
    assert "/data/governance/new_ledger.jsonl" in _exclude(repo).read_text().splitlines()


def test_cl636_twin_the_nightly_still_names_what_it_cannot_protect(repo):
    # unclassified is a person's act: named, never ignored
    (repo / "data/governance/mystery.bin").write_text("x")
    outcome, detail = LS.nightly_drift(str(repo), "2026-11-12", root=str(repo / "_home"))
    assert outcome == "AMBER" and "unclassified 1" in detail
    assert "mystery.bin" not in _exclude(repo).read_text()


def test_cl636_a_worktree_may_not_write_the_shared_exclude(repo, tmp_path):
    # every worktree reads the one exclude file; only the live tree writes it
    wt = tmp_path / "wt"
    git(repo, "worktree", "add", "-q", str(wt))
    with pytest.raises(RuntimeError, match="not the live tree"):
        LS.write_local_exclude(str(wt))
    assert not _exclude(repo).exists() or "CL-167" not in _exclude(repo).read_text()
