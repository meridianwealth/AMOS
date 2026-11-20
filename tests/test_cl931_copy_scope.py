"""F251 (CL-931, CL-950): an estate copy's OWN repository describes the copy it sits in.

CL-931. The copier (`health/benchmark.make_estate_copy`) takes some folders and root files; the copy's private
clone (`governance/git_env.private_clone`) read its whole index from HEAD, so every tracked path the copier did
not take read as DELETED. `HC.arch.artifact_records`' working half read 2,577 committed records as lost in every
copy (measured 2026-11-20, `research/measure_r_cl931_copy_scope.py`), so a planted loss and the unplanted control
read alike. The copier now DECLARES what it took; the clone marks skip-worktree only a tracked path that is
outside that declaration AND absent on disk. A loss inside the declared scope, or on any file present on disk,
still reads as before.

CL-950. A copy made from a session's WORKTREE got the MAIN checkout's HEAD (a bare clone of the common git
dir). The clone now takes the source's own HEAD: its branch when on one, else its commit.

Every repository here is a scratch fixture under tmp_path; the estate's repository is never touched.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.health import artifact_records as AR
from adaptive_apex.health import benchmark as bm

ID = dict(GIT_AUTHOR_NAME="s", GIT_AUTHOR_EMAIL="s@s", GIT_COMMITTER_NAME="s", GIT_COMMITTER_EMAIL="s@s")

FILES = {
    "adaptive_apex/m.py": b"x = 1\n",
    "artifacts/counterfactual/c.json": b'["a", "b"]\n',
    "artifacts/health_benchmark/h.jsonl": b'{"r": 1}\n{"r": 2}\n',
    "artifacts/health_benchmark/k.md": b"# record\n\nsome words\n",
    "artifacts/other/r.json": b'{"kept": "the whole record"}\n',      # a record the copier does not take
    "research/n.md": b"# a note\n",                                     # a folder the copier does not take
    "README.md": b"# root, copied by suffix\n",
    "LICENSE": b"root, no copied suffix\n",
}
UNCOPIED = {"artifacts/other/r.json", "research/n.md", "LICENSE"}


def _g(d, *a, check=True, raw=False):
    r = subprocess.run(["git", *a], cwd=str(d), capture_output=True, text=True,
                       env=git_env.scratch_env(d, **ID))
    if check:
        assert r.returncode == 0, r.stderr
    return r.stdout if raw else r.stdout.strip()


@pytest.fixture()
def live(tmp_path):
    L = tmp_path / "live"
    L.mkdir()
    _g(L, "init", "-q", "-b", "work")
    _g(L, "config", "core.autocrlf", "false")
    for rel, body in FILES.items():
        p = L / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(body)
    _g(L, "add", "-A")
    _g(L, "commit", "-q", "-m", "one")
    return L


def _copy(source: Path, tmp_path: Path, name: str = "copy", before_clone=None) -> Path:
    work = tmp_path / name
    bm.make_estate_copy(str(source), str(work))
    if before_clone:
        before_clone(work)
    git_env.private_clone(source, work)
    return work


def _deleted(work: Path):
    st = _g(work, "status", "--porcelain", "--untracked-files=no", raw=True)
    return sorted(l[3:] for l in st.splitlines() if l[:2].strip() == "D")


# ------------------------------------------------------------------ CL-931
def test_plant_an_unplanted_copy_reads_no_committed_record_as_deleted(live, tmp_path):
    """RED before the build: the copy's index claimed every tracked file, so the three the copier did not
    take read DELETED, and `working_changes` read the uncopied record as a loss."""
    work = _copy(live, tmp_path)
    assert not (work / "artifacts/other/r.json").exists()
    assert _deleted(work) == [], "the copy's own repository reads what the copier never took as deleted"
    assert AR.working_changes(str(work)) == []
    rc, _ = AR.artifact_records_receipt("2026-11-20", str(work))
    assert rc.outcome == "GREEN", rc.detail
    (work / "artifacts/health_benchmark/k.md").unlink()                    # one planted loss, after the clone
    rc, _ = AR.artifact_records_receipt("2026-11-20", str(work))
    assert rc.outcome == "AMBER" and "1 committed record(s) rewritten or deleted in the working tree" in rc.detail


def test_twin_a_copied_record_rewritten_or_deleted_in_the_copy_still_reads_lost(live, tmp_path):
    """The plant a benchmark would make, after the clone as every planter runs: both still read as losses,
    and an append still reads kept."""
    work = _copy(live, tmp_path)
    (work / "artifacts/health_benchmark/h.jsonl").write_bytes(b'{"r": 1}\n')
    (work / "artifacts/health_benchmark/k.md").unlink()
    (work / "artifacts/counterfactual/c.json").write_bytes(b'["a", "b"]\n["c"]\n')
    got = {c.path: c.verdict for c in AR.working_changes(str(work))}
    assert got["artifacts/health_benchmark/h.jsonl"] in AR.RECORD_LOST
    assert got["artifacts/health_benchmark/k.md"] == "DELETED"
    assert got["artifacts/counterfactual/c.json"] not in AR.RECORD_LOST


def test_twin_a_live_deletion_inside_the_copied_folders_still_reads_deleted(live, tmp_path):
    """The scope is DECLARED, not inferred from what is absent: a record the live tree lost (uncommitted)
    inside a folder the copier takes is still read as deleted in the copy."""
    (live / "artifacts/counterfactual/c.json").unlink()
    work = _copy(live, tmp_path)
    assert "artifacts/counterfactual/c.json" in _deleted(work)
    got = {c.path: c.verdict for c in AR.working_changes(str(work))}
    assert got["artifacts/counterfactual/c.json"] == "DELETED"


def test_twin_an_uncopied_record_present_on_disk_is_never_hidden(live, tmp_path):
    """A file outside the declared scope that IS on disk (a caller that copies more, as the release gate's
    `_copy_artifacts` does) is read as before: only absence is declared."""
    def add_rewritten(work):
        p = work / "artifacts/other/r.json"
        p.parent.mkdir(parents=True)
        p.write_bytes(b"{}\n")
    work = _copy(live, tmp_path, before_clone=add_rewritten)
    got = {c.path: c.verdict for c in AR.working_changes(str(work))}
    assert got.get("artifacts/other/r.json") in AR.RECORD_LOST


def test_twin_an_uncopied_record_that_reappears_after_the_clone_is_read(live, tmp_path):
    """git's own warning (R-CL931 source 4, Newren 2022): a marked path that later appears on disk may be
    ignored by status and diff. A planter that writes an uncopied path AFTER the clone must still be seen."""
    work = _copy(live, tmp_path)
    p = work / "artifacts/other/r.json"
    p.parent.mkdir(parents=True)
    p.write_bytes(b"{}\n")
    got = {c.path: c.verdict for c in AR.working_changes(str(work))}
    assert got.get("artifacts/other/r.json") in AR.RECORD_LOST


def test_the_copy_declares_its_scope_and_the_clone_records_what_it_marked(live, tmp_path):
    work = _copy(live, tmp_path)
    scope = json.loads((work / git_env.COPY_SCOPE).read_text(encoding="utf-8"))
    assert set(scope["folders"]) == {"adaptive_apex", "artifacts/counterfactual", "artifacts/health_benchmark"}
    assert scope["root_files"] == ["README.md"]
    mark = json.loads((work / ".git" / git_env.CLONE_MARK).read_text(encoding="utf-8"))
    assert mark["uncopied_declared"] == len(UNCOPIED)
    flagged = {l[2:] for l in _g(work, "ls-files", "-v").splitlines() if l.startswith("S ")}
    assert flagged == UNCOPIED
    assert _g(work, "config", "core.sparseCheckout") == "true"
    assert (work / ".git/info/sparse-checkout").read_bytes() == b"/*\n"


def test_twin_a_folder_that_declares_no_scope_marks_nothing(live, tmp_path):
    """Not an estate copy (no declaration): nothing is marked, so a missing tracked file still reads deleted.
    The sealed lane's `carry_history` and every other caller are unchanged."""
    work = tmp_path / "bare_copy"
    work.mkdir()
    (work / "adaptive_apex").mkdir()
    (work / "adaptive_apex/m.py").write_bytes(FILES["adaptive_apex/m.py"])
    git_env.private_clone(live, work)
    assert set(_deleted(work)) == set(FILES) - {"adaptive_apex/m.py"}
    mark = json.loads((work / ".git" / git_env.CLONE_MARK).read_text(encoding="utf-8"))
    assert "uncopied_declared" not in mark
    assert _g(work, "config", "core.sparseCheckout", check=False) == ""


# ------------------------------------------------------------------ CL-950
def _worktree_behind(live: Path, tmp_path: Path, *, detach: bool = False) -> Path:
    wt = tmp_path / "wt"
    if detach:
        _g(live, "worktree", "add", "-q", "--detach", str(wt))
    else:
        _g(live, "worktree", "add", "-q", "-b", "s/X", str(wt))
    (live / "adaptive_apex/m.py").write_bytes(b"x = 2\n")              # the main checkout moves on
    _g(live, "commit", "-q", "-am", "two")
    return wt


def test_plant_a_copy_of_a_worktree_takes_the_worktree_head(live, tmp_path):
    """RED before the build: the copy's HEAD was the main checkout's ('two'), not the worktree's ('one'),
    so the code copied and the HEAD it is judged against were two different trees."""
    wt = _worktree_behind(live, tmp_path)
    work = _copy(wt, tmp_path)
    assert _g(work, "rev-parse", "HEAD") == _g(wt, "rev-parse", "HEAD") != _g(live, "rev-parse", "HEAD")
    assert _g(work, "symbolic-ref", "HEAD") == "refs/heads/s/X"
    assert _g(work, "status", "--porcelain", "--untracked-files=no") == ""


def test_plant_a_detached_worktree_gives_a_detached_copy_at_its_commit(live, tmp_path):
    wt = _worktree_behind(live, tmp_path, detach=True)
    work = _copy(wt, tmp_path)
    assert _g(work, "rev-parse", "HEAD") == _g(wt, "rev-parse", "HEAD")
    assert _g(work, "symbolic-ref", "-q", "HEAD", check=False) == ""
    assert _g(work, "status", "--porcelain", "--untracked-files=no") == ""


def test_twin_a_copy_of_the_main_checkout_keeps_its_branch(live, tmp_path):
    work = _copy(live, tmp_path)
    assert _g(work, "symbolic-ref", "HEAD") == "refs/heads/work"
    assert _g(work, "rev-parse", "HEAD") == _g(live, "rev-parse", "HEAD")
