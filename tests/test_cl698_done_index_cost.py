"""F22 / CL-698: the DONE index reads history ONCE per graded revision.

A BUILT row's verification asked git `log <rev> --since=<date> -- <file>` per
named file per row, and `log -1 -- <file>` per never-held check. Measured on
the live register at wt-A5 (research/R-F22-cl698-cl700.md, Part B): 2,057
`--since` walks took 733 s of a 1,121 s build. The plant counts the walks a
grading makes; the twins prove the one-read answers equal git's own per-file
answers on this repository's history.

These read the repository's own history through `done_index._git` (cwd the
repository root), exactly as `tests/test_done_index.py` does.
"""
from __future__ import annotations

import pytest

from adaptive_apex.governance import done_index as di


@pytest.fixture(autouse=True)
def _fresh_caches():
    di._clear_caches()
    yield
    di._clear_caches()


def _git_per_file(rel, date, rev="HEAD"):
    out = di._git("log", rev, f"--since={date}T00:00:00", "--reverse",
                  "--format=%h %cs %ct", "--", rel)
    return [(r[0], r[1], int(r[2])) for r in
            (ln.split() for ln in out.splitlines() if ln.strip())]


#: Busy files from the measured build's top of the cost table, a quiet one,
#: and dates either side of their busiest weeks. CHOSEN A PRIORI to span
#: many commits, few, and none.
CASES = [
    ("adaptive_apex/governance/id_registry.py", "2026-10-01"),
    ("tests/test_one_register.py", "2026-11-01"),
    ("adaptive_apex/governance/done_index.py", "2026-09-20"),
    ("scripts/loop_background.py", "2026-10-20"),
    ("MILESTONE_LEDGER.md", "2026-11-10"),
    ("CLAUDE.md", "2030-01-01"),                     # none on or after
]


@pytest.mark.parametrize("rel,date", CASES)
def test_twin_the_one_read_answers_what_the_per_file_walk_answers(rel, date):
    assert di._commits_since(rel, date, "HEAD") == _git_per_file(rel, date)


def test_twin_the_answer_at_an_older_revision_is_that_revision_s_history():
    rev = di._git("rev-list", "-1", "--before=2026-10-15T00:00:00", "HEAD")
    assert rev
    rel = "adaptive_apex/governance/id_registry.py"
    assert di._commits_since(rel, "2026-10-01", rev) == _git_per_file(rel, "2026-10-01", rev)


def test_twin_a_deleted_path_is_held_once_and_a_never_held_one_is_not():
    deleted = "research/F164-drafts/build_core.py"   # deleted in history, never re-added
    assert deleted not in di._held_at("HEAD")
    assert di._git("log", "-1", "--format=%h", "HEAD", "--", deleted)
    assert di._never_held(deleted, "HEAD") is False
    assert di._never_held("adaptive_apex/no_such_module_cl698.py", "HEAD") is True


def test_plant_grading_many_files_walks_history_once_not_once_per_file(monkeypatch):
    """RED on HEAD da37a9b2: one `log --since` walk per file per question."""
    calls = []
    real = di._git

    def counting(*args):
        calls.append(args)
        return real(*args)
    monkeypatch.setattr(di, "_git", counting)
    # the ledger is left out: its blame alone is a minute, and it adds no path
    for rel, date in [c for c in CASES if c[0] != "MILESTONE_LEDGER.md"]:
        di._touched_since_detail(rel, date, "HEAD")
        di._tied_first_day((rel,), date, "HEAD", ("CL-698",), ())
    # a history WALK names a path or lists every commit's paths; a subject
    # read (`log -1 --format=%s <commit>`) is neither
    walks = [a for a in calls if a[0] == "log" and ("--" in a or "--name-only" in a)]
    since = [a for a in walks if any(str(x).startswith("--since") for x in a)]
    assert since == [], f"{len(since)} per-file --since walks"
    assert len(walks) == 1, f"{len(walks)} history reads for one revision"


def test_plant_a_commit_s_full_id_is_read_once_per_index(monkeypatch):
    """RED on HEAD: `_survives` ran `rev-parse` on every call."""
    calls = []
    real = di._git

    def counting(*args):
        calls.append(args)
        return real(*args)
    short = real("log", "-1", "--format=%h", "HEAD", "--",
                 "adaptive_apex/governance/id_registry.py")
    assert short
    monkeypatch.setattr(di, "_git", counting)
    for _ in range(5):
        di._survives(short, "adaptive_apex/governance/id_registry.py", "HEAD")
    assert sum(1 for a in calls if a[0] == "rev-parse") == 1
