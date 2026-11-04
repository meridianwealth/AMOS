"""F118 / CL-432: mc_f46_register_shape draws its worlds' bases as of a pinned
vault commit, never the newest 60 versions, whose window moved past every row
wider than its header and left three plants with no eligible world.
"""
from __future__ import annotations

import importlib.util
import inspect
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def gate():
    spec = importlib.util.spec_from_file_location("_mc_f46_cl432", REPO / "scripts" / "mc_f46_register_shape.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _holds_the_pin(gate) -> bool:
    return bool(gate._git("cat-file", "-t", gate.BASES_AS_OF).strip() == "commit")


def _over_wide(gate, rev):
    _no, t = gate._fault_table(gate.show(rev, "open-items.md"))
    width = len(gate._cells(t.lines[0]))
    return sum(len(gate._cells(line)) > width for line in t.lines)


def test_main_reads_the_pin_and_never_the_newest_window(gate):
    src = inspect.getsource(gate.main)
    assert 'history("open-items.md", BASES_AS_OF)' in src
    assert 'history("open-items.md")' not in src


def test_plant_the_pin_carries_the_stressor_its_child_lost(gate):
    """Why this commit: its child 6ca6d2e holds none, which is the one world that
    read residue 29 of 30 when the row pinned there."""
    if not _holds_the_pin(gate):
        pytest.skip("this vault does not hold the pin")
    assert _over_wide(gate, gate.BASES_AS_OF) > 0
    assert _over_wide(gate, "6ca6d2e") == 0


def test_twin_history_at_the_pin_cannot_move_when_a_repository_gains_commits(gate, tmp_path, monkeypatch):
    from adaptive_apex.governance import git_env
    env = git_env.scratch_env(tmp_path)

    def g(*a):
        return subprocess.run(["git", "-C", str(tmp_path), *a], capture_output=True, text=True, env=env, check=True).stdout

    g("init", "-q", "-b", "m")
    g("config", "user.email", "g@g")
    g("config", "user.name", "g")
    (tmp_path / "05-build").mkdir()
    reg = tmp_path / "05-build" / "open-items.md"
    for i in range(3):
        reg.write_text(f"v{i}\n", encoding="utf-8")
        g("add", "-A")
        g("commit", "-qm", f"c{i}")
    pin = g("rev-parse", "HEAD~1").strip()
    monkeypatch.setattr(gate, "_git", lambda *a: g(*a))
    before = gate.history("open-items.md", pin)
    reg.write_text("v9\n", encoding="utf-8")
    g("add", "-A")
    g("commit", "-qm", "later")
    assert gate.history("open-items.md", pin) == before and len(before) == 2
    assert len(gate.history("open-items.md")) == 4        # the unpinned read is the one that moves
