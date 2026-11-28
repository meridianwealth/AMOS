"""F91 / CL-750: the readers of the rulings sitting read it at the LIVE root, as the sitting itself does.

Before this build, `tools/fold_clusters.py` resolved the sitting at `REPO`, the tree its code runs from.
From a worktree behind master, a RULED row whose ruling note postdates the tree read as queued, so a claim
was refused "ruling-blocked" while the refusal's own clause (read from the live vault) said RULED (wt-A4,
CL-694, 2026-11-16). From the current release (b88fad4) the dispatcher read CL-656, CL-697, CL-718 and
CL-736 as blocked (measured 2026-11-17, research/R-CL750-sitting-root.md). Nothing told a session its tree
was behind.
"""
from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import live_root as LR  # noqa: E402
from adaptive_apex.alerts import rulings as RL  # noqa: E402
from tools import fold_clusters as FC  # noqa: E402


def _capture_queue(monkeypatch):
    seen = []

    def fake_queue(repo=".", vault=None, **kw):
        seen.append(str(repo))
        return []
    monkeypatch.setattr(RL, "queue", fake_queue)
    return seen


# ------------------------------------------------------------- the sitting root --

def test_plant_ruling_queue_ids_reads_the_live_root_not_the_code_tree(tmp_path, monkeypatch):
    code, live = tmp_path / "code", tmp_path / "live"
    code.mkdir(); live.mkdir()
    monkeypatch.setattr(FC, "REPO", code)
    monkeypatch.setattr(LR, "live_root", lambda root=None: live)
    seen = _capture_queue(monkeypatch)
    FC.ruling_queue_ids()
    assert seen == [str(live)]


def test_twin_in_the_live_tree_the_sitting_is_the_code_tree(tmp_path, monkeypatch):
    monkeypatch.setattr(FC, "REPO", tmp_path)
    monkeypatch.setattr(LR, "live_root", lambda root=None: Path(root))
    seen = _capture_queue(monkeypatch)
    FC.ruling_queue_ids()
    assert seen == [str(tmp_path)]


def test_plant_every_board_reader_of_the_sitting_goes_through_sitting_root():
    """`--blockers` and `--owed` read the queue inline in `main`; none may pass the code tree."""
    tree = ast.parse((REPO / "tools" / "fold_clusters.py").read_text(encoding="utf-8"))
    bad = []
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "queue" and node.args):
            first = ast.unparse(node.args[0])
            if first != "str(sitting_root())":
                bad.append((node.lineno, first))
    assert bad == []


def test_plant_the_refusals_row_clauses_read_the_live_ledgers_addenda(tmp_path, monkeypatch):
    from tools import fold_claim as TOOL
    code, live = tmp_path / "code", tmp_path / "live"
    code.mkdir(); live.mkdir()
    (code / "MILESTONE_LEDGER.md").write_text("## Addendum 1 — old\n", encoding="utf-8")
    (live / "MILESTONE_LEDGER.md").write_text("## Addendum 1 — old\n\n## Addendum 9 — the ruling\n",
                                              encoding="utf-8")
    monkeypatch.setattr(LR, "live_root", lambda root=None: live)
    monkeypatch.setattr(RL, "_fault_rows", lambda vault: [])
    _cells, held = TOOL._block_cells(["CL-1"], str(code))
    assert held == {1, 9}


# -------------------------------------------------------------- the behind note --

def _git(cwd, *args):
    # the module name, not an alias: the git_env census reads `git_env.` (CL-830)
    from adaptive_apex.governance import git_env
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True,
                          env=git_env.scratch_env(cwd)).stdout.strip()


def _two_commit_world(tmp_path):
    live = tmp_path / "live"
    live.mkdir()
    _git(live, "init", "-q")
    _git(live, "config", "user.email", "t@example.invalid")
    _git(live, "config", "user.name", "t")
    for n in (1, 2):
        (live / "f.txt").write_text(str(n), encoding="utf-8")
        _git(live, "add", "f.txt")
        _git(live, "commit", "-q", "-m", f"c{n}")
    first = _git(live, "rev-parse", "HEAD~1")
    wt = tmp_path / "wt"
    from adaptive_apex.governance import git_env
    subprocess.run(["git", "clone", "-q", str(live), str(wt)], check=True, capture_output=True,
                   env=git_env.scratch_env(tmp_path))
    return live, wt, first


def test_plant_a_tree_behind_the_live_head_is_told_to_sync(tmp_path):
    from tools import fold_claim as TOOL
    live, wt, first = _two_commit_world(tmp_path)
    _git(wt, "checkout", "-q", first)
    note = TOOL._behind_note(str(wt), live=str(live))
    assert note and "1 commit" in note and "tools/worktree.py sync" in note


def test_twin_a_tree_at_the_live_head_is_told_nothing(tmp_path):
    from tools import fold_claim as TOOL
    live, wt, _first = _two_commit_world(tmp_path)
    assert TOOL._behind_note(str(wt), live=str(live)) is None
    assert TOOL._behind_note(str(live), live=str(live)) is None


def test_an_unreadable_position_is_said_never_silent(tmp_path):
    from tools import fold_claim as TOOL
    (tmp_path / "a").mkdir(); (tmp_path / "b").mkdir()
    note = TOOL._behind_note(str(tmp_path / "a"), live=str(tmp_path / "b"))
    assert note and "could not" in note


def test_plant_the_claim_prints_the_behind_note_before_its_verdict(tmp_path, monkeypatch, capsys):
    from tools import fold_claim as TOOL
    from adaptive_apex.governance import session_binding as SB
    from adaptive_apex.governance import sanction_ladder as LAD

    class C:
        key = "F91-SESSION-ACCOUNTABILITY"
        alone = False
    monkeypatch.setattr(SB, "route_refusal", lambda *a, **k: None)
    monkeypatch.setattr(LAD, "live_standing", lambda *a, **k: None)
    monkeypatch.setattr(TOOL, "_cluster", lambda key: C)
    monkeypatch.setattr(TOOL.SC, "rev", lambda *a, **k: "f" * 40)
    monkeypatch.setattr(FC, "ruling_blocked", lambda q, live=None: {C.key: ["CL-7"]})
    monkeypatch.setattr(TOOL, "_block_cells", lambda ids, repo: ({"CL-7": "YES — owed"}, {1}))
    monkeypatch.setattr(TOOL, "_behind_note", lambda repo, live=None: "BEHIND: 3 commits; sync")
    rc = TOOL.main(["claim", "F91", "--session", "s", "--file", "a.py"],
                   repo=str(tmp_path), ledger=str(tmp_path / "claims.jsonl"), queue_ids={"CL-7"})
    out = capsys.readouterr().out
    assert rc == 1
    assert "BEHIND: 3 commits; sync" in out
    assert out.index("BEHIND") < out.index("REFUSED")
