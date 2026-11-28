"""The one worktree tool and landing FROM a worktree (ARCH-06 §28.F (ii), (iii),
(iv) v1.7; F119 / CL-429). Every repository is a scratch one; worktrees are
cleaned with rmtree and `git worktree prune`, never the plain removal command
(CL-167 as extended by 28.F(iv)). The landing tests drive the REAL route,
`tools/safe_commit.py` main, from inside a linked worktree."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import git_env
from adaptive_apex.governance import worktrees as WT
from adaptive_apex.health import release_promotion as RP
from tools import safe_commit as TSC


def _g(repo, *args, check=True, env=None):
    e = git_env.scratch_env(repo)
    e.update(env or {})
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, env=e)
    if check and r.returncode:
        raise AssertionError(r.stderr)
    return r.stdout.strip()


@pytest.fixture
def estate(monkeypatch):
    base = Path(tempfile.mkdtemp(prefix="wt_test_"))
    monkeypatch.delenv("GIT_INDEX_FILE", raising=False)
    main = base / "main"
    main.mkdir()
    _g(main, "init", "-q", "-b", "work")
    for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false"),
                 ("core.autocrlf", "false")):
        _g(main, "config", k, v)
    for f in ("a.txt", "b.txt", "c.txt"):
        (main / f).write_text("1\n", encoding="utf-8", newline="\n")
    (main / ".gitignore").write_text("__pycache__/\nout/\n", encoding="utf-8", newline="\n")
    _g(main, "add", ".")
    _g(main, "commit", "-q", "-m", "base")
    board = base / "board"
    yield {"base": base, "main": main, "board": board}
    for p in sorted(base.glob("wt-*")) + sorted(base.glob("moved*")):
        shutil.rmtree(p, ignore_errors=True)
    _g(main, "worktree", "prune", check=False)
    shutil.rmtree(base, ignore_errors=True)


def _add(e, session="S-A"):
    return WT.add(e["main"], session, by="t", on="2026-10-29", why="test", root=e["board"],
                  path=e["base"] / f"wt-{session}")


def _peer_commit(e, name, text, session="S-PEER"):
    (e["main"] / name).write_text(text, encoding="utf-8", newline="\n")
    _g(e["main"], "add", name)
    _g(e["main"], "commit", "-q", "-m", f"peer {name}\n\nCommit-Session: {session}")


def _land(tree, *paths, msg="land"):
    claims = os.path.join(str(tree), "..", "claims.jsonl")
    return TSC.main(["-m", msg, "--claims", claims, *paths], repo=str(tree))


# ------------------------------------------------------------ add, rebind, remove
def test_add_makes_a_plain_tree_at_the_working_tip_and_binds_it(estate):
    p = _add(estate)
    assert _g(p, "rev-parse", "HEAD") == _g(estate["main"], "rev-parse", "HEAD")
    assert _g(p, "symbolic-ref", "HEAD") == "refs/heads/s/S-A"
    assert WT.links_in(p) == []
    rows = AS._rows(AS.ledger_path(estate["board"]))
    assert rows[-1]["event"] == "bound" and WT.canon(rows[-1]["tree"]) == WT.canon(p)


def test_add_refuses_an_existing_path_and_an_existing_branch(estate):
    _add(estate)
    with pytest.raises(WT.WorktreeRefused):
        _add(estate)


def test_remove_deletes_a_clean_tree_and_unbinds(estate):
    p = _add(estate)
    gone = WT.remove(estate["main"], p, by="t", on="2026-10-29", why="done", root=estate["board"])
    assert gone == ["S-A"] and not p.exists()
    assert not any(WT.canon(t.path) == WT.canon(p) for t in WT.list_trees(estate["main"]))
    assert AS._rows(AS.ledger_path(estate["board"]))[-1]["event"] == "unbound"


def test_remove_refuses_uncommitted_untracked_and_ignored_work(estate):
    p = _add(estate)
    for plant in ("a.txt", "new.txt", "out/result.json"):
        f = p / plant
        f.parent.mkdir(exist_ok=True)
        f.write_text("work\n", encoding="utf-8")
        with pytest.raises(WT.WorktreeRefused, match="uncommitted work"):
            WT.remove(estate["main"], p, by="t", on="2026-10-29", why="x", root=estate["board"])
        assert p.exists()
        _g(p, "checkout", "--", "a.txt") if plant == "a.txt" else f.unlink()


def test_remove_ignores_caches(estate):
    p = _add(estate)
    (p / "__pycache__").mkdir()
    (p / "__pycache__" / "x.pyc").write_bytes(b"0")
    WT.remove(estate["main"], p, by="t", on="2026-10-29", why="x", root=estate["board"])
    assert not p.exists()


def test_remove_refuses_a_tree_holding_a_junction_and_the_store_behind_it_survives(estate):
    p = _add(estate)
    store = estate["base"] / "store"
    store.mkdir()
    (store / "live.jsonl").write_text("row\n", encoding="utf-8")
    link = p / "data"
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(store)], check=True, capture_output=True)
    else:
        os.symlink(store, link)
    with pytest.raises(WT.WorktreeRefused, match="junction"):
        WT.remove(estate["main"], p, by="t", on="2026-10-29", why="x", root=estate["board"])
    assert (store / "live.jsonl").exists() and p.exists()
    os.rmdir(link) if os.name == "nt" else os.unlink(link)       # unlink the junction itself


def test_remove_refuses_commits_the_working_line_lacks(estate):
    p = _add(estate)
    (p / "a.txt").write_text("own\n", encoding="utf-8", newline="\n")
    _g(p, "commit", "-qam", "past the route")
    with pytest.raises(WT.WorktreeRefused, match="lacks"):
        WT.remove(estate["main"], p, by="t", on="2026-10-29", why="x", root=estate["board"])


def test_remove_refuses_the_main_tree_and_a_stranger(estate, tmp_path):
    with pytest.raises(WT.WorktreeRefused, match="main working tree"):
        WT.remove(estate["main"], estate["main"], by="t", on="2026-10-29", why="x", root=estate["board"])
    with pytest.raises(WT.WorktreeRefused, match="not a worktree"):
        WT.remove(estate["main"], tmp_path, by="t", on="2026-10-29", why="x", root=estate["board"])


def test_rebind_moves_the_tree_and_the_binding(estate):
    _add(estate)
    new = estate["base"] / "moved-a"
    p = WT.rebind(estate["main"], "S-A", new, by="t", on="2026-10-29", why="tidy", root=estate["board"])
    assert WT.canon(p) == WT.canon(new) and new.exists()
    assert WT.audit(estate["main"], AS._rows(AS.ledger_path(estate["board"]))).findings == []


# ------------------------------------------------------------ the audit (28.F(iii))
def _audit(e):
    return WT.audit(e["main"], AS._rows(AS.ledger_path(e["board"])))


def test_a_clean_estate_audits_clean(estate):
    _add(estate)
    assert _audit(estate).findings == []


def test_a_tree_moved_by_hand_is_named(estate):
    p = _add(estate)
    _g(estate["main"], "worktree", "move", str(p), str(estate["base"] / "moved-by-hand"))
    f = _audit(estate).findings
    assert any("no longer knows" in x for x in f) and any("no session is bound to" in x for x in f)


def test_a_tree_deleted_by_hand_is_named(estate):
    p = _add(estate)
    shutil.rmtree(p)
    f = _audit(estate).findings
    assert any("prunable" in x for x in f)


def test_a_junction_in_a_tree_is_named(estate):
    p = _add(estate)
    store = estate["base"] / "store2"
    store.mkdir()
    link = p / "data"
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(store)], check=True, capture_output=True)
    else:
        os.symlink(store, link)
    try:
        assert any("junction" in x for x in _audit(estate).findings)
    finally:
        os.rmdir(link) if os.name == "nt" else os.unlink(link)


def test_the_reader_wraps_the_audit_and_shadow_caps_it(estate):
    p = _add(estate)
    shutil.rmtree(p)
    ev = AS._rows(AS.ledger_path(estate["board"]))
    assert RP.trees_receipt("2026-10-29", str(estate["main"]), events=ev).outcome == "AMBER"
    r = RP.trees_receipt("2026-10-29", str(estate["main"]), shadow=True, events=ev)
    assert r.outcome == "SKIPPED" and "would read AMBER" in r.detail


# ------------------------------------------------------------ sync and landing FROM a worktree
def test_sync_fast_forwards_and_git_names_a_conflicting_edit(estate):
    p = _add(estate)
    _peer_commit(estate, "b.txt", "peer\n")
    (p / "c.txt").write_text("mine\n", encoding="utf-8", newline="\n")
    ok, _ = WT.sync(estate["main"], p)
    assert ok and (p / "b.txt").read_text(encoding="utf-8") == "peer\n"
    _peer_commit(estate, "c.txt", "peer-c\n")
    ok, words = WT.sync(estate["main"], p)
    assert not ok and "c.txt" in words


def test_a_landing_from_a_worktree_goes_onto_the_working_line(estate):
    p = _add(estate)
    (p / "a.txt").write_text("2\n", encoding="utf-8", newline="\n")
    (p / "c.txt").write_text("still working\n", encoding="utf-8", newline="\n")
    before = _g(estate["main"], "rev-parse", "refs/heads/work")
    assert _land(p, "a.txt") == 0
    tip = _g(estate["main"], "rev-parse", "refs/heads/work")
    assert tip != before and _g(estate["main"], "show", f"{tip}:a.txt") == "2"
    # the tree fast-forwarded behind it and kept its other uncommitted work
    assert _g(p, "rev-parse", "HEAD") == tip
    assert (p / "c.txt").read_text(encoding="utf-8") == "still working\n"
    assert _g(p, "status", "--porcelain", "--", "a.txt") == ""
    # the shared tree was merged forward for the landed path
    assert (estate["main"] / "a.txt").read_text(encoding="utf-8") == "2\n"


def test_a_file_the_landing_creates_reaches_the_shared_tree(estate, capsys):
    """F140 / CL-598: a created path came back ABSENT and read as deleted in the shared tree."""
    p = _add(estate)
    (p / "new").mkdir()
    (p / "new" / "made.txt").write_text("made\n", encoding="utf-8", newline="\n")
    assert _land(p, "new/made.txt") == 0
    assert "shared tree new/made.txt: CREATED" in capsys.readouterr().out
    assert (estate["main"] / "new" / "made.txt").read_bytes() == b"made\n"
    assert _g(estate["main"], "status", "--porcelain") == ""


def test_a_created_path_never_overwrites_other_bytes_in_the_shared_tree(estate, capsys):
    p = _add(estate)
    (estate["main"] / "d.txt").write_text("someone's draft\n", encoding="utf-8", newline="\n")
    (p / "d.txt").write_text("landed\n", encoding="utf-8", newline="\n")
    assert _land(p, "d.txt") == 0
    assert "shared tree d.txt: PRESENT" in capsys.readouterr().out
    assert (estate["main"] / "d.txt").read_text(encoding="utf-8") == "someone's draft\n"


def test_a_deletion_removes_only_an_unchanged_shared_copy(estate, capsys):
    p = _add(estate)
    (p / "b.txt").unlink()
    (p / "c.txt").unlink()
    (estate["main"] / "c.txt").write_text("a peer's uncommitted edit\n", encoding="utf-8", newline="\n")
    assert _land(p, "b.txt", "c.txt") == 0
    out = capsys.readouterr().out
    assert "shared tree b.txt: REMOVED" in out and "shared tree c.txt: KEPT" in out
    assert not (estate["main"] / "b.txt").exists()
    assert (estate["main"] / "c.txt").read_text(encoding="utf-8") == "a peer's uncommitted edit\n"
    assert _g(estate["main"], "status", "--porcelain", "--", "b.txt") == ""


def test_a_peer_change_since_the_trees_base_is_refused_naming_the_peer(estate, capsys):
    p = _add(estate)
    _peer_commit(estate, "a.txt", "peer\n", session="S-PEER")
    (p / "a.txt").write_text("mine\n", encoding="utf-8", newline="\n")
    tip = _g(estate["main"], "rev-parse", "refs/heads/work")
    assert _land(p, "a.txt") == 1
    out = capsys.readouterr().out
    assert "S-PEER" in out and "ARCH-06 §28.F(ii)" in out and "tools/worktree.py sync" in out
    assert _g(estate["main"], "rev-parse", "refs/heads/work") == tip


def test_a_peer_change_to_ANOTHER_path_does_not_refuse(estate):
    p = _add(estate)
    _peer_commit(estate, "b.txt", "peer\n")
    (p / "a.txt").write_text("mine\n", encoding="utf-8", newline="\n")
    assert _land(p, "a.txt") == 0
    tip = _g(estate["main"], "rev-parse", "refs/heads/work")
    assert _g(estate["main"], "show", f"{tip}:b.txt") == "peer"          # the peer's line kept


def test_a_tree_with_commits_of_its_own_cannot_land(estate, capsys):
    p = _add(estate)
    (p / "b.txt").write_text("own\n", encoding="utf-8", newline="\n")
    _g(p, "commit", "-qam", "past the route")
    (p / "a.txt").write_text("2\n", encoding="utf-8", newline="\n")
    assert _land(p, "a.txt") == 1
    assert "commits of its own" in capsys.readouterr().out
