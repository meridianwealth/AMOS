"""F238 / CL-1563 — the readers OUTSIDE the close (the dispatcher's REOPENED reading, the close runner's stale
reader, `assignments.py`'s board) subtract the rows a cluster's fold note disposes. They read that note through
`handoff_check.noted_reader()`, which read the FILE on the disk of whichever tree ran the tool. A tree behind the
working line read a landed fold as undone: on 2026-12-23 the assistant's tree (HEAD d1709e87) read F03's close
F03-20261222T235456Z-629 REOPENED with CL-1506 open, and refused a hand, while the line's committed note disposed
1506 (landed 9b7441fc).

The worlds below are real git: a main tree on a branch (the working line) and a linked worktree behind it, and a
release folder (no `.git`, a stamp naming the live tree). RED plants: the reader asked from the stale tree, or from
the release, must read the LINE's note. GREEN twins: a tree level with the line reads the same; a note absent from
the line subtracts nothing; the close's own check R (`noted_rows` with an explicit tree) still reads the tree it
is given, because a close judges the head it was handed."""
from __future__ import annotations

import contextlib
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from adaptive_apex.governance import fold_note as FN
from adaptive_apex.governance import git_env
from adaptive_apex.governance import handoff_check as HC

CLUSTER = "F03-DATA-GATE-GATES-NOTHING"
ROWS = {"1171", "1483", "1506"}


def _git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True,
                   env=git_env.scratch_env(Path(cwd).parent))


def _note(rows) -> str:
    return FN.render(FN.FoldNote(CLUSTER, "A8", 1896, {r: "DONE" for r in sorted(rows)}))


def _write_note(tree: Path, rows):
    p = FN.note_path(CLUSTER, tree)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(_note(rows).encode("utf-8"))


@pytest.fixture
def world(tmp_path, monkeypatch):
    """main/ on branch `line` carries the note with 1506; wt/ is a linked worktree one commit behind (no 1506)."""
    main = tmp_path / "main"
    main.mkdir()
    _git(main, "init", "-q", "-b", "line")
    _git(main, "config", "user.email", "t@example.invalid")
    _git(main, "config", "user.name", "t")
    _write_note(main, {"1171", "1483"})
    _git(main, "add", "-A")
    _git(main, "commit", "-q", "-m", "hand 11 fold note")
    old = subprocess.run(["git", "-C", str(main), "rev-parse", "HEAD"], capture_output=True, text=True,
                         env=git_env.scratch_env(tmp_path)).stdout.strip()
    _write_note(main, ROWS)
    _git(main, "add", "-A")
    _git(main, "commit", "-q", "-m", "fold note adds 1506")
    wt = tmp_path / "wt"
    _git(main, "worktree", "add", "-q", "--detach", str(wt), old)
    # the record the note is judged against: F03's hand holds the three rows, nothing folded yet
    from adaptive_apex.governance import assignments as AS
    from adaptive_apex.governance import id_registry as IR
    hand = SimpleNamespace(all_rows=[f"CL-{r}" for r in sorted(ROWS)])
    monkeypatch.setattr(AS, "load", lambda root=None: {CLUSTER: [hand]})
    monkeypatch.setattr(AS, "current", lambda cluster, root=None, state=None: hand if cluster == CLUSTER else None)
    monkeypatch.setattr(IR, "CL_DISPOSITION", {})
    monkeypatch.setattr(IR, "build_index", lambda *a, **k: object())
    idx = SimpleNamespace(issuances=[SimpleNamespace(prefix="CL", local=r, status="FIXED") for r in ROWS])
    fc = SimpleNamespace(_index=lambda index=None: idx, status_reads_open=lambda i: i.status == "OPEN",
                         one_read=lambda index: contextlib.nullcontext())
    monkeypatch.setattr(HC, "_tools_module", lambda name: fc)
    return SimpleNamespace(main=main, wt=wt, tmp=tmp_path)


# ---- RED plants: the fault -------------------------------------------------------------------------------------

def test_plant_a_tree_behind_the_line_reads_the_lines_note(world):
    """The 2026-12-23 instance: asked from a tree whose note lacks 1506, the reader names 1506 open."""
    assert HC.noted_reader(world.wt)(CLUSTER, ROWS) == ROWS


def test_plant_a_tree_behind_the_line_never_reads_its_own_file(world):
    """The stale tree's own file is planted with NO rows of the hand: the line's note is the one read."""
    FN.note_path(CLUSTER, world.wt).write_bytes(b"{}")
    assert HC.noted_reader(world.wt)(CLUSTER, ROWS) == ROWS


def test_plant_a_release_reads_the_live_lines_note(world):
    """A release (no `.git`, frozen at its commit) answers for the live tree its stamp names (CL-244)."""
    rel = world.tmp / "release"
    rel.mkdir()
    (rel / "RELEASE.json").write_text(json.dumps({"commit": "x", "live_root": str(world.main)}), encoding="utf-8")
    _write_note(rel, {"1171"})
    assert HC.noted_reader(rel)(CLUSTER, ROWS) == ROWS


def test_plant_an_uncommitted_edit_in_the_main_tree_is_not_the_record(world):
    """The record is the COMMITTED note at the line's tip, not the main tree's working file."""
    _write_note(world.main, {"1171"})
    assert HC.noted_reader(world.wt)(CLUSTER, ROWS) == ROWS


# ---- GREEN twins: same path, healthy ---------------------------------------------------------------------------

def test_twin_a_tree_level_with_the_line_reads_the_same(world):
    assert HC.noted_reader(world.main)(CLUSTER, ROWS) == ROWS


def test_plant_a_note_absent_from_the_line_subtracts_nothing(world):
    _git(world.main, "rm", "-q", str(FN.note_path(CLUSTER, world.main)))
    _git(world.main, "commit", "-q", "-m", "note gone")
    assert HC.noted_reader(world.wt)(CLUSTER, ROWS) == set()


def test_twin_the_close_reads_the_tree_it_is_given(world):
    """Check R inside a close (`noted_rows` with an explicit tree) judges the head it was handed, unchanged."""
    assert HC.noted_rows(CLUSTER, set(ROWS), world.wt) == {"1171", "1483"}
    assert HC.noted_rows(CLUSTER, set(ROWS), world.main) == ROWS


def test_plant_a_line_that_cannot_be_read_is_raised_not_read_as_nothing(tmp_path, world):
    """A folder that is neither a tree nor a release: the reader raises, so the dispatcher NAMES the unread note
    (`open_rows_reader`'s `unread`) instead of silently reading every row open (R4 clause b)."""
    lone = tmp_path / "lone"
    lone.mkdir()
    with pytest.raises(Exception):
        HC.noted_reader(lone)(CLUSTER, ROWS)


def test_plant_fold_note_check_judges_text_it_is_given(world):
    """`fold_note.check(text=)` judges given bytes exactly as it judges the file."""
    by_text = FN.check(CLUSTER, root=world.wt, text=_note(ROWS))
    by_file = FN.check(CLUSTER, root=world.main)
    assert by_text == by_file and by_text[1] == []
