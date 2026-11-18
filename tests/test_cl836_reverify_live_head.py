"""CL-836 (F119, session A10): the claim's BUILD-START RE-VERIFY reads the
surface files up to the LIVE head, not the claiming tree's HEAD.

Measured 2026-11-18 ~14:40Z: wt-A10, 60 commits behind, printed
"adaptive_apex/governance/commit_guard.py: unchanged since research" while
9d83837d (F21 / CL-820) had changed it at the live head."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import safe_commit as SC  # noqa: E402
from tools import fold_claim as TOOL  # noqa: E402

SRC = "X = 1\n\n\ndef f():\n    return 1\n\n\ndef g():\n    return 2\n"


def _git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True,
                          env=git_env.scratch_env(cwd)).stdout.strip()


def _world(tmp_path):
    """A live repository and a WORKTREE of it (one object store, as in this
    estate), left at the research commit while a peer lands on the live line."""
    live = tmp_path / "live"
    live.mkdir()
    _git(live, "init", "-q", "-b", "main")
    _git(live, "config", "user.email", "t@example.invalid")
    _git(live, "config", "user.name", "t")
    (live / "m.py").write_text(SRC, encoding="utf-8", newline="\n")
    _git(live, "add", "m.py")
    _git(live, "commit", "-q", "-m", "research base")
    since = _git(live, "rev-parse", "HEAD")
    _git(live, "worktree", "add", "-q", "--detach", str(tmp_path / "wt"), since)
    (live / "m.py").write_text(SRC.replace("return 2", "return 20"), encoding="utf-8", newline="\n")
    _git(live, "add", "m.py")
    _git(live, "commit", "-q", "-m", "peer edits g")
    return live, tmp_path / "wt", since


def test_plant_a_behind_tree_is_not_told_its_surface_is_unchanged(tmp_path, monkeypatch, capsys):
    live, wt, since = _world(tmp_path)
    monkeypatch.setattr("adaptive_apex.governance.live_root.live_root", lambda repo=None: live)
    TOOL._print_reverify(str(wt), ["m.py::g"], since)
    out = capsys.readouterr().out
    assert "unchanged since research" not in out, out
    assert "1 commit(s) since research" in out and "peer edits g" in out
    assert "g <- YOURS" in out


def test_twin_a_tree_at_the_live_head_reads_its_own_head(tmp_path, monkeypatch, capsys):
    live, _wt, since = _world(tmp_path)
    monkeypatch.setattr("adaptive_apex.governance.live_root.live_root", lambda repo=None: live)
    TOOL._print_reverify(str(live), ["m.py::g"], since)
    out = capsys.readouterr().out
    assert "1 commit(s) since research" in out and "behind" not in out


def test_twin_an_untouched_surface_still_reads_unchanged_on_a_behind_tree(tmp_path, monkeypatch, capsys):
    live, wt, since = _world(tmp_path)
    (wt / "n.py").write_text("Y = 1\n", encoding="utf-8")
    monkeypatch.setattr("adaptive_apex.governance.live_root.live_root", lambda repo=None: live)
    TOOL._print_reverify(str(wt), ["n.py::module::Y"], since)
    out = capsys.readouterr().out
    assert "n.py: unchanged since research" in out and "at the live head" in out


def test_changes_since_reads_up_to_a_named_commit(tmp_path):
    live, wt, since = _world(tmp_path)
    head = _git(live, "rev-parse", "HEAD")
    ch = SC.changes_since(str(wt), "m.py", since, upto=head)
    assert ch["committed"] == ["g"] and len(ch["commits"]) == 1
    assert ch["uncommitted"] == []                       # the tree's own copy is still read against ITS head


def test_an_unreadable_live_head_is_said_never_silent(tmp_path, monkeypatch, capsys):
    live, wt, since = _world(tmp_path)
    def boom(repo=None):
        raise RuntimeError("no live root")
    monkeypatch.setattr("adaptive_apex.governance.live_root.live_root", boom)
    TOOL._print_reverify(str(wt), ["m.py::g"], since)
    out = capsys.readouterr().out
    assert "live head was not read" in out
