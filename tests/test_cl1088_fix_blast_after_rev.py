"""F20 / CL-1088 and CL-1101 (session A10, 2026-12-07; research/R-CL1088-fix-blast-after-rev.md).

CL-1088: `scripts/fix_blast.py` built its AFTER copy from the working tree only, so a blast run after
safe_commit fast-forwarded a worktree to the trunk tip compared --base against the tip, peers' commits
included. `--after REV` (and `--commit SHA` = `--base SHA^ --after SHA`) pins AFTER to a revision, built
exactly as BEFORE is, and the artifact records which.

CL-1101: `tracked_at` named the root code files from the WORKING TREE's index and asked `git archive REV`
for them, so a root file added after REV failed the archive ("pathspec did not match"), and a root file
deleted since REV was left out of the revision's copy.

The plants run on a throwaway git repository, never the live one. Plants are RED on the base 0ba5bb7e.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.fix_blast as fb  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, env=git_env.scrubbed(), capture_output=True,
                          text=True, check=True).stdout.strip()


def _commit(repo: Path, msg: str) -> str:
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", msg)
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """Four commits: c1 has root old_root.py and the build's module at 0; c2 is the BUILD (x.py -> 1);
    c3 is a PEER (new root peer_root.yaml, peer.py, old_root.py deleted); the working tree then carries an
    uncommitted edit and an untracked file."""
    r = tmp_path / "r"
    (r / "adaptive_apex").mkdir(parents=True)
    _git(tmp_path, "init", "-q", str(r))
    (r / "adaptive_apex" / "x.py").write_text("x = 0\n", encoding="utf-8")
    (r / "old_root.py").write_text("OLD = 1\n", encoding="utf-8")
    (r / "NOTES.md").write_text("a record\n", encoding="utf-8")
    c1 = _commit(r, "c1")
    (r / "adaptive_apex" / "x.py").write_text("x = 1  # the build\n", encoding="utf-8")
    c2 = _commit(r, "c2 build")
    (r / "adaptive_apex" / "peer.py").write_text("PEER = 1\n", encoding="utf-8")
    (r / "peer_root.yaml").write_text("peer: 1\n", encoding="utf-8")
    (r / "old_root.py").unlink()
    c3 = _commit(r, "c3 peer")
    (r / "adaptive_apex" / "x.py").write_text("x = 2  # uncommitted\n", encoding="utf-8")
    (r / "adaptive_apex" / "scratch.py").write_text("S = 1\n", encoding="utf-8")
    monkeypatch.setattr(fb, "REPO", str(r))
    return {"repo": r, "c1": c1, "c2": c2, "c3": c3}


# ---- CL-1101: the revision's own root file set -------------------------------------------------------------

def test_plant_a_root_file_added_after_the_revision_does_not_break_its_archive(repo, tmp_path):
    dest = tmp_path / "at_c1"
    dest.mkdir()
    names = fb.tracked_at(repo["c1"], str(dest), False)       # peer_root.yaml exists now, not at c1
    assert "peer_root.yaml" not in names and not (dest / "peer_root.yaml").exists()


def test_plant_a_root_file_deleted_since_the_revision_is_in_its_copy(repo, tmp_path):
    dest = tmp_path / "at_c1"
    dest.mkdir()
    names = fb.tracked_at(repo["c1"], str(dest), False)
    assert "old_root.py" in names
    assert (dest / "old_root.py").read_text(encoding="utf-8") == "OLD = 1\n"


def test_twin_the_revision_copy_carries_its_code_and_no_record(repo, tmp_path):
    dest = tmp_path / "at_c3"
    dest.mkdir()
    names = set(fb.tracked_at(repo["c3"], str(dest), False))
    assert {"adaptive_apex/x.py", "adaptive_apex/peer.py", "peer_root.yaml"} <= names
    assert "old_root.py" not in names and "NOTES.md" not in names          # root *.md stay records
    assert (dest / "adaptive_apex" / "x.py").read_text(encoding="utf-8") == "x = 1  # the build\n"


# ---- CL-1088: two pinned revisions ---------------------------------------------------------------------------

def test_plant_a_pinned_after_lists_only_the_commits_own_files(repo):
    got = fb.changed_files(repo["c1"], repo["c2"])
    assert got == ["adaptive_apex/x.py"]                      # not peer.py, not the untracked scratch


def test_twin_the_working_tree_after_still_lists_peers_and_untracked(repo):
    got = fb.changed_files(repo["c1"])
    assert "adaptive_apex/peer.py" in got and "adaptive_apex/scratch.py (untracked)" in got


def test_plant_commit_names_both_sides():
    assert fb.sides(None, None, "abc123") == ("abc123^", "abc123")
    assert fb.sides(None, None, None) == ("HEAD", None)                    # the default is unchanged
    assert fb.sides("b", "a", None) == ("b", "a")
    with pytest.raises(SystemExit):
        fb.sides("b", None, "abc123")
    with pytest.raises(SystemExit):
        fb.sides(None, "a", "abc123")


def _run_main(monkeypatch, tmp_path, argv):
    """main() with the copies and the nightly stubbed: records which builder made each side."""
    built = []
    monkeypatch.setattr(fb, "make_before", lambda live, dest, rev, inc=False: built.append(("rev", Path(dest).name, rev)))
    monkeypatch.setattr(fb.bm, "make_estate_copy", lambda live, dest, **k: built.append(("wt", Path(dest).name, None)))
    monkeypatch.setattr(fb, "run_nightly", lambda work, run_on, seed: {"rc": 0, "seconds": 0.0, "stderr_tail": ""})
    monkeypatch.setattr(fb, "receipts_for", lambda work, run_on: {"Q": "GREEN"})
    out = tmp_path / "blast.json"
    monkeypatch.setattr(sys, "argv", ["fix_blast.py", *argv, "--out", str(out)])
    rc = fb.main()
    return rc, built, (json.loads(out.read_text(encoding="utf-8")) if out.exists() else None)


def test_plant_commit_builds_the_after_side_from_the_commit_and_records_it(repo, monkeypatch, tmp_path):
    rc, built, res = _run_main(monkeypatch, tmp_path, ["--commit", repo["c2"]])
    assert rc == 0
    assert built == [("rev", "before", repo["c2"] + "^"), ("rev", "after", repo["c2"])]
    assert res["after"] == repo["c2"] and res["after_sha"] == repo["c2"][:len(res["after_sha"])]
    assert res["base_sha"] and repo["c1"].startswith(res["base_sha"])
    assert res["code_files_differing"] == ["adaptive_apex/x.py"]
    assert "after revision" in res["basis"]


def test_twin_without_after_the_working_tree_is_the_after_side(repo, monkeypatch, tmp_path):
    rc, built, res = _run_main(monkeypatch, tmp_path, ["--base", repo["c1"]])
    assert rc == 0
    assert built == [("rev", "before", repo["c1"]), ("wt", "after", None)]
    assert res["after"] == "working tree" and res["after_sha"] is None
    assert "working tree" in res["basis"]


def test_plant_an_after_that_names_no_commit_is_refused_before_any_copy(repo, monkeypatch, tmp_path):
    rc, built, res = _run_main(monkeypatch, tmp_path, ["--base", repo["c1"], "--after", "no-such-rev"])
    assert rc == 2 and built == [] and res is None
