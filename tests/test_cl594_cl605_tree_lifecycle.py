"""F119 / CL-594 and CL-605. CL-594: every state of a session branch has an exit
through the one worktree tool, and none loses a commit. CL-605: one gate runs
in an estate copy at a snapshot of a session tree, through the close's own
harness. Every repository is a scratch one, cleaned with rmtree and
`git worktree prune`, never the plain removal command."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import gate_copy as GC
from adaptive_apex.governance import git_env
from adaptive_apex.governance import worktrees as WT

ON = "2026-11-10"


def _g(repo, *args, check=True):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       env=git_env.scratch_env(repo))
    if check and r.returncode:
        raise AssertionError(r.stderr)
    return r.stdout.strip()


@pytest.fixture
def estate(monkeypatch):
    base = Path(tempfile.mkdtemp(prefix="cl594_"))
    monkeypatch.delenv("GIT_INDEX_FILE", raising=False)
    main = base / "main"
    main.mkdir()
    _g(main, "init", "-q", "-b", "work")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false"),
                 ("core.autocrlf", "false")):
        _g(main, "config", k, v)
    for f in ("a.txt", "b.txt"):
        (main / f).write_text("1\n", encoding="utf-8", newline="\n")
    (main / ".gitignore").write_text("out/\n", encoding="utf-8", newline="\n")
    _g(main, "add", ".")
    _g(main, "commit", "-q", "-m", "base")
    yield {"base": base, "main": main, "board": base / "board"}
    for p in sorted(base.glob("wt-*")):
        shutil.rmtree(p, ignore_errors=True)
    _g(main, "worktree", "prune", check=False)
    shutil.rmtree(base, ignore_errors=True)


def _add(e, session="S-A", **kw):
    return WT.add(e["main"], session, by="t", on=ON, why="test", root=e["board"],
                  path=e["base"] / f"wt-{session}", **kw)


def _remove(e, p, **kw):
    return WT.remove(e["main"], p, by="t", on=ON, why="test", root=e["board"], **kw)


def _own_commit(tree, name="a.txt", text="own\n"):
    (Path(tree) / name).write_text(text, encoding="utf-8", newline="\n")
    _g(tree, "commit", "-qam", "past the route")
    return _g(tree, "rev-parse", "HEAD")


def _hand_delete_tree(e, p):
    """The state CL-594 met: the tree's folder gone and git's record pruned, the branch left."""
    shutil.rmtree(p)
    _g(e["main"], "worktree", "prune")


def _ref(e, ref):
    return _g(e["main"], "rev-parse", "--verify", "--quiet", ref, check=False)


# ------------------------------------------------------------ CL-594
def test_the_cl594_state_remove_then_add_again_for_the_same_session(estate):
    p = _add(estate)
    _remove(estate, p)
    assert _ref(estate, "refs/heads/s/S-A") == ""          # the landed branch went with its tree
    p2 = _add(estate)                                       # before CL-594: refused for good
    assert p2.exists()


def test_add_clears_a_landed_branch_left_with_no_tree_and_says_so(estate):
    p = _add(estate)
    _hand_delete_tree(estate, p)
    notes = []
    _add(estate, notes=notes)
    assert notes and notes[0].startswith("cleared landed refs/heads/s/S-A")
    assert "cleared landed" in AS._rows(AS.ledger_path(estate["board"]))[-1]["why"]


def test_add_refuses_an_unlanded_branch_without_park_and_changes_nothing(estate):
    p = _add(estate)
    sha = _own_commit(p)
    _hand_delete_tree(estate, p)
    with pytest.raises(WT.WorktreeRefused, match="--park"):
        _add(estate)
    assert _ref(estate, "refs/heads/s/S-A") == sha
    assert not (estate["base"] / "wt-S-A").exists()


def test_add_with_park_keeps_every_commit_under_refs_parked(estate):
    p = _add(estate)
    sha = _own_commit(p)
    _hand_delete_tree(estate, p)
    notes = []
    p2 = _add(estate, park=True, notes=notes)
    parked = WT.park_ref("S-A", ON, sha)
    assert _ref(estate, parked) == sha and "parked" in notes[0]
    assert _g(p2, "rev-parse", "HEAD") == _g(estate["main"], "rev-parse", "work")


def test_a_patch_equivalent_commit_on_the_working_line_counts_as_landed(estate):
    p = _add(estate)
    sha = _own_commit(p, "b.txt", "same change\n")
    (estate["main"] / "b.txt").write_text("same change\n", encoding="utf-8", newline="\n")
    _g(estate["main"], "commit", "-qam", "landed by the route, re-made")
    assert WT.unlanded_commits(estate["main"], sha) == []
    _hand_delete_tree(estate, p)
    notes = []
    _add(estate, notes=notes)
    assert notes[0].startswith("cleared landed")


def test_remove_of_a_tree_whose_folder_is_gone_keeps_an_unlanded_branch_and_clear_park_parks_it(estate):
    p = _add(estate)
    sha = _own_commit(p)
    shutil.rmtree(p)                                        # folder gone, git still lists it (prunable)
    notes = []
    _remove(estate, p, notes=notes)
    assert _ref(estate, "refs/heads/s/S-A") == sha and notes[0].startswith("kept")
    out = WT.clear(estate["main"], "S-A", on=ON, park=True)
    assert out.startswith("parked") and _ref(estate, WT.park_ref("S-A", ON, sha)) == sha


def test_remove_with_park_parks_a_present_trees_unlanded_branch(estate):
    p = _add(estate)
    sha = _own_commit(p)
    with pytest.raises(WT.WorktreeRefused, match="--park"):
        _remove(estate, p)
    _remove(estate, p, park=True)
    assert not p.exists() and _ref(estate, WT.park_ref("S-A", ON, sha)) == sha
    assert _ref(estate, "refs/heads/s/S-A") == ""


def test_clear_refuses_a_branch_a_tree_still_has_checked_out(estate):
    _add(estate)
    with pytest.raises(WT.WorktreeRefused, match="checked out"):
        WT.clear(estate["main"], "S-A", on=ON)


def test_add_names_a_prunable_tree_holding_the_branch(estate):
    p = _add(estate)
    shutil.rmtree(p)                                        # git still lists it
    with pytest.raises(WT.WorktreeRefused, match="prunable"):
        _add(estate)


def test_a_branch_that_moved_since_it_was_read_is_left_alone(estate):
    p = _add(estate)
    _hand_delete_tree(estate, p)
    st = WT.branch_state(estate["main"], "S-A")
    _g(estate["main"], "branch", "-f", "s/S-A", "work")     # moved under the reader (same sha here)
    (estate["main"] / "a.txt").write_text("2\n", encoding="utf-8", newline="\n")
    _g(estate["main"], "commit", "-qam", "line moves")
    _g(estate["main"], "branch", "-f", "s/S-A", "work")     # now at a different sha
    moved = _ref(estate, "refs/heads/s/S-A")
    assert moved != st.sha
    with pytest.raises(WT.WorktreeRefused):
        WT.clear_branch(estate["main"], st, session="S-A", on=ON, park=False)
    assert _ref(estate, "refs/heads/s/S-A") == moved


def test_the_audit_lists_each_branch_with_its_exit_and_adds_no_finding(estate):
    p = _add(estate)
    _hand_delete_tree(estate, p)
    q = _add(estate, "S-B")
    _own_commit(q)
    _hand_delete_tree(estate, q)
    au = WT.audit(estate["main"], AS._rows(AS.ledger_path(estate["board"])))
    joined = "\n".join(au.branches)
    assert "clear S-A deletes it" in joined and "clear S-B --park keeps them" in joined
    assert not any("s/S-A" in f or "s/S-B" in f for f in au.findings if "no tree" in f)


# ------------------------------------------------------------ CL-605
def test_a_clean_tree_snapshots_to_its_head(estate):
    p = _add(estate)
    assert GC.snapshot(p) == _g(p, "rev-parse", "HEAD")


def test_a_snapshot_carries_edits_and_untracked_files_moves_no_ref_and_leaves_the_index(estate):
    p = _add(estate)
    (p / "a.txt").write_text("edited\n", encoding="utf-8", newline="\n")
    (p / "new.txt").write_text("new\n", encoding="utf-8", newline="\n")
    (p / "out").mkdir()
    (p / "out" / "ignored.json").write_text("{}\n", encoding="utf-8")
    refs_before = _g(estate["main"], "for-each-ref")
    status_before = _g(p, "status", "--porcelain")
    snap = GC.snapshot(p)
    assert _g(p, "show", f"{snap}:a.txt") == "edited"
    assert _g(p, "show", f"{snap}:new.txt") == "new"
    assert _g(p, "cat-file", "-e", f"{snap}:out/ignored.json", check=False) == ""
    assert _g(p, "rev-parse", f"{snap}^") == _g(p, "rev-parse", "HEAD")
    assert _g(estate["main"], "for-each-ref") == refs_before
    assert _g(p, "status", "--porcelain") == status_before


def _junction(link: Path, target: Path) -> None:
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)
    else:
        os.symlink(target, link)


def test_the_copy_is_removed_only_when_every_junction_points_inside_it(tmp_path):
    outside = tmp_path / "live_store"
    outside.mkdir()
    (outside / "row.jsonl").write_text("row\n", encoding="utf-8")
    base = tmp_path / f"{GC.BASE_PREFIX}x"
    (base / "estate_copy" / "data").mkdir(parents=True)
    (base / "releases" / "r1").mkdir(parents=True)
    _junction(base / "releases" / "r1" / "data", base / "estate_copy" / "data")
    _junction(base / "releases" / "r1" / "stray", outside)
    left = GC.remove_copy(base)
    assert left and "outside" in left and base.exists() and (outside / "row.jsonl").exists()
    os.rmdir(base / "releases" / "r1" / "stray") if os.name == "nt" else os.unlink(base / "releases" / "r1" / "stray")
    assert GC.remove_copy(base) is None and not base.exists()
    assert (outside / "row.jsonl").exists()


def test_a_folder_the_tool_did_not_make_is_never_removed(tmp_path):
    (tmp_path / "other").mkdir()
    assert GC.remove_copy(tmp_path / "other") and (tmp_path / "other").exists()


def test_only_a_script_under_scripts_is_a_gate():
    with pytest.raises(GC.GateCopyRefused, match="scripts/"):
        GC.run("HEAD", ["tests/test_x.py"])
    with pytest.raises(GC.GateCopyRefused, match="at least one"):
        GC.run("HEAD", [])


def test_run_is_the_closes_own_harness_on_a_copy_and_removes_it(monkeypatch, tmp_path):
    """The wiring a close uses (handoff_check.run_fold_gates): the estate copy WITH artifacts, the history
    carried, release_gates.run_gates inside the export, under repo_watch — and no gate verdict written."""
    from adaptive_apex.governance import gate_verdicts as GV
    from adaptive_apex.governance import release_gates as RG
    from adaptive_apex.governance import sealed_suite as SS
    base = tmp_path / f"{GC.BASE_PREFIX}t"
    where = base / "releases" / "r1"
    where.mkdir(parents=True)
    seen = {}

    class FakeRelease:
        @staticmethod
        def _hermetic_release(commit, on, *, with_artifacts=False):
            seen["hermetic"] = (commit, str(on), with_artifacts)
            return where

    monkeypatch.setattr(GC, "_release_tool", lambda: FakeRelease)
    monkeypatch.setattr(SS, "carry_history", lambda live, root, commit, excluded=(): seen.setdefault(
        "carried", (Path(root), commit)) and {"clean": True})
    monkeypatch.setattr(RG, "run_gates", lambda root, sel, **kw: seen.setdefault("ran", (Path(root), sel, kw))
                        and {g: {"verdict": "GREEN", "tail": "ok"} for g in sel["gates"]})
    monkeypatch.setattr(GV, "write", lambda *a, **k: (_ for _ in ()).throw(AssertionError("verdict written")))
    import contextlib
    from adaptive_apex.governance import repo_watch
    monkeypatch.setattr(repo_watch, "watched", lambda label, repo: seen.setdefault(
        "watched", label) and contextlib.nullcontext())
    head = _g(Path(GC.REPO), "rev-parse", "HEAD")
    res = GC.run("HEAD", ["scripts/mc_x.py"], on=ON, live=Path(GC.REPO))
    assert seen["watched"] == "worktree_gate_copy"
    assert seen["hermetic"] == (head, ON, True)
    assert seen["carried"] == (where, head)
    assert seen["ran"][0] == where and list(seen["ran"][1]["gates"]) == ["scripts/mc_x.py"]
    assert res["results"]["scripts/mc_x.py"]["verdict"] == "GREEN"
    assert res["removed"] and not base.exists()
