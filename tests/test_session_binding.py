"""ONE SESSION, ONE TREE (ARCH-06 §28.F v1.7; F119 / CL-428). Every row of
`research/R-GIT-4-WORKTREE-SESSION-BINDING.md` §4's attack matrix is a test
here, run on the REAL check against a scratch repository with real linked
worktrees; the live repository and its board are never read or written. A
worktree is cleaned with rmtree and `git worktree prune`, never the plain
removal command (CL-167 as extended by 28.F(iv))."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import git_env
from adaptive_apex.governance import live_root as LR
from adaptive_apex.governance import session_binding as SB

A, B, G, N = "S-A", "S-B", "S-G", "S-N"
PRE, POST = "2026-10-20", "2026-10-29"


def _g(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          check=True, env=git_env.scratch_env(repo)).stdout.strip()


@pytest.fixture
def world(tmp_path):
    main = tmp_path / "main"
    main.mkdir()
    _g(main, "init", "-q", "-b", "work")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false")):
        _g(main, "config", k, v)
    (main / "a.txt").write_text("1\n", encoding="utf-8")
    (main / "sub").mkdir()
    (main / "sub" / "b.txt").write_text("1\n", encoding="utf-8")
    _g(main, "add", ".")
    _g(main, "commit", "-q", "-m", "c1")
    wa, wb = tmp_path / "wt-a", tmp_path / "wt-b"
    _g(main, "worktree", "add", "-q", "-b", "s/a", str(wa))
    _g(main, "worktree", "add", "-q", "-b", "s/b", str(wb))
    yield {"main": main, "wa": wa, "wb": wb, "tmp": tmp_path}
    for w in (wa, wb, tmp_path / "wt-a-moved"):
        shutil.rmtree(w, ignore_errors=True)
    _g(main, "worktree", "prune")


def _hand(session, cluster, on, tree=None, rows=("CL-1",)):
    e = {"event": "handed", "cluster": cluster, "session": session, "by": "t", "rows": list(rows), "on": on}
    if tree is not None:
        e["tree"] = str(tree)
    return e


def _close(cluster, on):
    return {"event": "closed", "cluster": cluster, "by": "t", "on": on, "verdict": {"passed": True}}


def _board(w):
    return [_hand(A, "F1", POST, w["wa"]), _hand(B, "F2", POST, w["wb"]), _hand(G, "F3", PRE)]


def _chk(w, session, cwd, events=None, paths=None):
    return SB.check(session, cwd, events=_board(w) if events is None else events,
                    main_tree=w["main"], paths=paths)


# ------------------------------------------------------------ the matrix (R-GIT-4 §4)
def test_right_session_own_tree_is_allowed(world):
    assert _chk(world, A, world["wa"]).ok


def test_own_tree_from_a_subfolder_is_allowed(world):
    (world["wa"] / "sub").mkdir(exist_ok=True)
    assert _chk(world, A, world["wa"] / "sub").ok


def test_own_tree_with_the_path_case_changed_is_allowed(world):
    v = _chk(world, A, Path(str(world["wa"]).upper()) if Path(str(world["wa"]).upper()).exists() else world["wa"])
    assert v.ok


def test_a_grandfathered_session_in_the_shared_tree_is_allowed(world):
    v = _chk(world, G, world["main"])
    assert v.ok and v.binding.source == "migration"


def test_right_session_in_a_peers_tree_is_refused(world):
    v = _chk(world, A, world["wb"])
    assert not v.ok and f"bound to {B}" in v.reason


def test_a_peer_sitting_in_the_sessions_tree_is_refused(world):
    v = _chk(world, B, world["wa"])
    assert not v.ok and f"bound to {A}" in v.reason


def test_a_session_never_handed_is_refused(world):
    v = _chk(world, N, world["wa"])
    assert not v.ok and "no hand on the board" in v.reason


def test_a_new_session_committing_from_the_shared_tree_is_refused(world):
    v = _chk(world, A, world["main"])
    assert not v.ok and f"bound to {G}" in v.reason


def test_the_grandfathered_session_after_its_last_old_hand_closes_is_refused(world):
    ev = [_hand(G, "F3", PRE), _close("F3", POST), _hand(G, "F9", POST, world["wb"])]
    v = _chk(world, G, world["main"], events=ev)
    assert not v.ok and "the shared tree takes no engineering commit" in v.reason


def test_a_worktree_moved_without_a_rebind_is_refused(world):
    moved = world["tmp"] / "wt-a-moved"
    _g(world["main"], "worktree", "move", str(world["wa"]), str(moved))
    v = _chk(world, A, moved)
    assert not v.ok and "unbound" in v.reason


def test_a_separate_clone_is_refused(world):
    clone = world["tmp"] / "clone"
    subprocess.run(["git", "clone", "-q", str(world["main"]), str(clone)], check=True,
                   env=git_env.scratch_env(clone))
    ev = _board(world) + [{"event": "bound", "cluster": "", "session": N, "tree": str(clone),
                           "role": "engineering", "by": "t", "why": "x", "on": POST}]
    v = _chk(world, N, clone, events=ev)
    assert not v.ok and "not a worktree of THIS repository" in v.reason


def test_a_peer_declaring_the_sessions_name_from_its_tree_is_allowed_the_known_limit(world):
    """28.G: one account types every command; the check reads what is
    declared and where it is said from, never who said it."""
    assert _chk(world, A, world["wa"]).ok


# ------------------------------------------------------------ rebind, roles, unbound hands
def test_a_rebind_moves_the_binding(world):
    moved = world["tmp"] / "wt-a-moved"
    _g(world["main"], "worktree", "move", str(world["wa"]), str(moved))
    ev = _board(world) + [{"event": "bound", "cluster": "", "session": A, "tree": str(moved),
                           "role": "engineering", "by": "t", "why": "moved", "on": POST}]
    assert _chk(world, A, moved, events=ev).ok
    assert not _chk(world, A, world["main"], events=ev).ok


def test_cl580_a_hand_after_the_cutoff_to_the_shared_tree_is_refused(world):
    late = "2026-11-10"
    v = _chk(world, N, world["main"], events=[_hand(N, "F9", late, world["main"])])
    assert not v.ok and "CL-580" in v.reason and SB.CLAUSE in v.message


def test_cl580_a_hand_on_the_cutoff_day_to_the_shared_tree_finishes_where_it_is(world):
    v = _chk(world, N, world["main"], events=[_hand(N, "F9", SB.SHARED_TREE_HANDS_UNTIL, world["main"])])
    assert v.ok


def test_cl580_a_late_rebind_to_the_shared_tree_is_refused(world):
    rows = [_hand(N, "F9", POST, world["wa"]),
            {"event": "bound", "session": N, "tree": str(world["main"]), "by": "t",
             "on": "2026-11-10", "why": "moved back"}]
    v = _chk(world, N, world["main"], events=rows)
    assert not v.ok and "CL-580" in v.reason


def test_cl580_a_late_hand_to_its_own_worktree_is_allowed(world):
    v = _chk(world, N, world["wa"], events=[_hand(N, "F9", "2026-11-10", world["wa"])])
    assert v.ok


def test_cl580_the_assistant_keeps_the_shared_tree_after_the_cutoff(world):
    rows = [{"event": "bound", "session": "amos-assistant", "tree": str(world["main"]), "by": "t",
             "on": "2026-11-10", "why": "governance record", "role": SB.ASSISTANT}]
    v = SB.check("amos-assistant", world["main"], events=rows, main_tree=world["main"],
                 paths=["MILESTONE_LEDGER.md"])
    assert v.ok


def test_cl580_the_shared_tree_is_read_from_git(world):
    assert SB.is_shared_tree(world["main"]) and SB.is_shared_tree(world["main"] / "sub")
    assert not SB.is_shared_tree(world["wa"])


def test_cl580_the_hand_command_refuses_the_shared_tree(world):
    import importlib.util
    spec = importlib.util.spec_from_file_location("assign_tool", Path(__file__).resolve().parents[1] / "tools" / "assignments.py")
    tool = importlib.util.module_from_spec(spec); spec.loader.exec_module(tool)
    with pytest.raises(AS.AssignmentRefused, match="CL-580"):
        tool._refuse_shared_tree(str(world["main"]))
    tool._refuse_shared_tree(str(world["main"]), close_only=True)
    tool._refuse_shared_tree(str(world["main"]), role=SB.ASSISTANT)
    tool._refuse_shared_tree(str(world["wa"]))


def test_a_post_amendment_hand_without_a_tree_leaves_the_session_unbound(world):
    v = _chk(world, N, world["wa"], events=[_hand(N, "F7", POST)])
    assert not v.ok and "records no tree" in v.reason


def _assistant(world):
    return _board(world) + [{"event": "bound", "cluster": "", "session": "amos-assistant",
                             "tree": str(world["main"]), "role": "assistant", "by": "t",
                             "why": "R-F119-1", "on": POST}]


def test_the_assistant_lands_the_governance_record_from_the_shared_tree(world):
    v = _chk(world, "amos-assistant", world["main"], events=_assistant(world),
             paths=["MILESTONE_LEDGER.md", "research/R-X.md", "CLAUDE.md", "FIX_DRILL.md"])
    assert v.ok


def test_the_assistant_role_carries_no_code(world):
    v = _chk(world, "amos-assistant", world["main"], events=_assistant(world),
             paths=["MILESTONE_LEDGER.md", "adaptive_apex/x.py"])
    assert not v.ok and "governance record only" in v.reason


def test_no_session_declared_is_refused(world):
    assert not _chk(world, None, world["wa"]).ok


def test_every_refusal_names_the_clause(world):
    assert _chk(world, N, world["wa"]).message.startswith("REFUSED under ARCH-06 §28.F")


# ------------------------------------------------------------ the route's scope
def test_the_route_refuses_only_inside_the_estate_repository(world, tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    _g(other, "init", "-q")
    ev = _board(world)
    # a landing in another repository (a test's scratch repo, the vault) is outside the rule
    assert SB.route_refusal(N, other, estate_root=world["main"], events=ev) is None
    # inside the estate it is the check's verdict
    assert SB.route_refusal(A, world["wa"], estate_root=world["main"], events=ev) is None
    msg = SB.route_refusal(N, world["wa"], estate_root=world["main"], events=ev)
    assert msg and msg.startswith("REFUSED under ARCH-06 §28.F")


# ------------------------------------------------------------ the live root from a worktree
def test_a_linked_worktree_answers_the_main_tree(world):
    assert SB.canon(LR.main_tree_of(world["wa"])) == SB.canon(world["main"])
    assert SB.canon(LR.live_root(world["wa"])) == SB.canon(world["main"])


def test_the_main_tree_and_a_plain_folder_answer_themselves(world, tmp_path):
    assert LR.main_tree_of(world["main"]) is None
    assert SB.canon(LR.live_root(world["main"])) == SB.canon(world["main"])
    plain = tmp_path / "plain"
    plain.mkdir()
    assert LR.main_tree_of(plain) is None


def test_a_release_stamp_still_wins(world, tmp_path):
    rel = tmp_path / "rel"
    rel.mkdir()
    (rel / LR.STAMP).write_text(json.dumps({"live_root": str(world["main"])}), encoding="utf-8")
    assert SB.canon(LR.live_root(rel)) == SB.canon(world["main"])


def test_the_board_and_the_claims_resolve_to_one_copy_from_a_worktree(world, monkeypatch):
    monkeypatch.setattr(AS, "REPO", world["wa"])
    assert SB.canon(AS.store_dir()) == SB.canon(world["main"] / AS.STORE_REL)


# ------------------------------------------------------------ the board's rows
def test_hand_records_the_tree_and_the_line(tmp_path):
    row = AS.hand("F1", A, by="t", on=POST, rows=["CL-1"], root=tmp_path, tree="C:/wt-a",
                  line={"head": "abc", "live_ready": None})
    assert row["tree"] == "C:/wt-a" and row["line"]["head"] == "abc"


def test_bind_needs_a_reason_and_a_known_role(tmp_path):
    with pytest.raises(AS.AssignmentRefused):
        AS.bind(A, "C:/x", by="t", on=POST, why="", root=tmp_path)
    with pytest.raises(AS.AssignmentRefused):
        AS.bind(A, "C:/x", by="t", on=POST, why="x", role="king", root=tmp_path)
    AS.bind(A, "C:/x", by="t", on=POST, why="moved", root=tmp_path)


def test_a_bound_row_moves_no_assignment(tmp_path):
    AS.hand("F1", A, by="t", on=POST, rows=["CL-1"], root=tmp_path)
    AS.bind(A, "C:/x", by="t", on=POST, why="moved", root=tmp_path)
    st = AS.load(tmp_path)
    assert list(st) == ["F1"] and st["F1"][-1].state == "OPEN"
