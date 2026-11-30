"""CL-999 (F35): record_ruling's history walk reads only the versions where the row CHANGED, and stops
at the first that holds the `**YES** — ...` lead (session A9, 2026-11-30).

Before: `history_cells` ran `git show` on every one of HISTORY_DEPTH vault commits of open-items.md, a
2.6 MB file each, BEFORE `recover_lead` read any (CL-972's dry run: 303 spawns, 133 s profiled, 364 s
measured 2026-11-30). Each test builds a throwaway vault in git and counts the `git show` spawns.
"""
from __future__ import annotations

import subprocess

import pytest

from adaptive_apex.governance import ruling_record as RR
from adaptive_apex.governance.git_env import scratch_env

HEAD_ROW = "| Row | Class | Where | What | Measured | Why | Owner | Needs a ruling | Built | Status |"


def _row(rid: str, needs: str) -> str:
    return f"| **{rid}** | [X] | w | what | m | why | eng | {needs} | — | OPEN |"


def _commit(vault, rows, msg):
    p = vault / "05-build" / "open-items.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("# open items\n\n" + HEAD_ROW + "\n" + "\n".join(rows) + "\n", encoding="utf-8")
    env = scratch_env(vault)
    subprocess.run(["git", "-C", str(vault), "add", "-A"], check=True, capture_output=True, env=env)
    subprocess.run(["git", "-C", str(vault), "-c", "user.name=t", "-c", "user.email=t@t",
                    "commit", "-q", "-m", msg], check=True, capture_output=True, env=env)


@pytest.fixture
def vault(tmp_path):
    v = tmp_path / "vault"
    v.mkdir()
    subprocess.run(["git", "init", "-q", str(v)], check=True, capture_output=True, env=scratch_env(v))
    return v


@pytest.fixture
def shows(monkeypatch):
    """Count every `git show` the walk spawns."""
    calls = []
    real = RR._git

    def spy(vault, *args, **kw):
        if args and args[0] == "show":
            calls.append(args[1])
        return real(vault, *args, **kw)
    monkeypatch.setattr(RR, "_git", spy)
    return calls


def _history(vault, rid):
    return RR.history_cells(str(vault), rid)


def test_plant_a_row_with_no_lead_still_refuses_with_the_same_words(vault, shows):
    for i in range(6):
        _commit(vault, [_row("CL-1", "no"), _row("CL-2", f"x{i}")], f"c{i}")
    with pytest.raises(RR.RulingRefused) as e:
        RR.recover_lead("no", _history(vault, "CL-1"))
    assert str(e.value) == ("the cell's `**YES** — ...` lead is gone and neither its own "
                            "`- was:` tail nor the vault's history holds it")


def test_plant_a_row_with_no_lead_does_not_show_every_version(vault, shows):
    """THE FAULT: six commits, the row unchanged in all but its first; the walk may read one version."""
    for i in range(6):
        _commit(vault, [_row("CL-1", "no"), _row("CL-2", f"x{i}")], f"c{i}")
    with pytest.raises(RR.RulingRefused):
        RR.recover_lead("no", _history(vault, "CL-1"))
    assert len(shows) <= 1, shows


def test_plant_a_lead_three_commits_back_is_recovered(vault, shows):
    _commit(vault, [_row("CL-1", "**YES** — which of (a) or (b)?"), _row("CL-2", "a")], "lead")
    _commit(vault, [_row("CL-1", "no"), _row("CL-2", "b")], "lead lost")
    _commit(vault, [_row("CL-1", "no"), _row("CL-2", "c")], "other row")
    _commit(vault, [_row("CL-1", "no"), _row("CL-2", "d")], "other row")
    got = RR.recover_lead("no", _history(vault, "CL-1"))
    assert got == "**YES** — which of (a) or (b)?"
    assert len(shows) <= 2, shows        # the version that lost it, then the one that held it


def test_twin_the_newest_lead_wins_over_an_older_one(vault, shows):
    _commit(vault, [_row("CL-1", "**YES** — old ask")], "old")
    _commit(vault, [_row("CL-1", "**YES** — new ask")], "new")
    _commit(vault, [_row("CL-1", "no")], "lost")
    assert RR.recover_lead("no", _history(vault, "CL-1")) == "**YES** — new ask"


def test_twin_a_cell_carrying_its_lead_never_walks(vault, shows):
    _commit(vault, [_row("CL-1", "no")], "c0")
    assert RR.recover_lead("**YES** — ask", _history(vault, "CL-1")) == "**YES** — ask"
    assert shows == []


def test_the_walk_stops_at_the_first_version_holding_the_lead(vault, shows):
    for i in range(4):
        _commit(vault, [_row("CL-1", f"**YES** — ask {i}")], f"lead {i}")
    _commit(vault, [_row("CL-1", "no")], "lost")
    assert RR.recover_lead("no", _history(vault, "CL-1")) == "**YES** — ask 3"
    assert len(shows) == 2, shows


def test_a_row_absent_from_older_versions_is_skipped_as_before(vault, shows):
    _commit(vault, [_row("CL-2", "a")], "before the row")
    _commit(vault, [_row("CL-2", "a"), _row("CL-1", "**YES** — ask")], "row born")
    _commit(vault, [_row("CL-2", "b"), _row("CL-1", "no")], "lost")
    assert RR.recover_lead("no", _history(vault, "CL-1")) == "**YES** — ask"


def test_the_depth_window_is_kept(vault, shows):
    """A lead older than the window is not recovered, as before: the window's oldest version is read."""
    _commit(vault, [_row("CL-1", "**YES** — ancient")], "ancient")
    for i in range(3):
        _commit(vault, [_row("CL-1", "no"), _row("CL-2", str(i))], f"c{i}")
    with pytest.raises(RR.RulingRefused):
        RR.recover_lead("no", RR.history_cells(str(vault), "CL-1", depth=3))
    assert RR.recover_lead("no", RR.history_cells(str(vault), "CL-1", depth=4)) == "**YES** — ancient"


def test_a_row_id_is_matched_whole_not_as_a_prefix(vault, shows):
    """CL-1's walk must not read CL-10's changes as its own."""
    _commit(vault, [_row("CL-1", "**YES** — one"), _row("CL-10", "a")], "c0")
    _commit(vault, [_row("CL-1", "no"), _row("CL-10", "b")], "c1")
    _commit(vault, [_row("CL-1", "no"), _row("CL-10", "c")], "c2")
    assert RR.recover_lead("no", _history(vault, "CL-1")) == "**YES** — one"
    assert len(shows) <= 2, shows
