"""F104 / CL-1038: every removal `backup` makes clears git's read-only objects, and one that cannot
finish is a VERDICT, never a crash and never a silence.

`remote_drill` and `restore_drill` clear an earlier clone before cloning; `copy_estate` clears a
killed `.partial`; `prune` deletes old copies and partials. Each called `shutil.rmtree`, which on
Windows raises on git's read-only object files (measured by A10 on 2026-12-02 and reproduced by
A15 on 2026-12-03), and `prune`'s partial clear passed `ignore_errors=True`, so a partial that was
NOT removed was still listed as cleared. Research note `research/R-CL1038-readonly-clear.md`.

Plants (RED on the HEAD before the fix) and twins (the same path, healthy, GREEN on both).
"""
from __future__ import annotations

import os
import stat
import sys

import pytest

from adaptive_apex.governance import backup as B
from tests.test_backup import _g, estate, short, world  # noqa: F401  (fixtures)


def _read_only_file(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("x\n")
    os.chmod(path, stat.S_IREAD)


def _head(local):
    return _g(local, "rev-parse", "HEAD").strip()


# ------------------------------------------------------------------ remote_drill
def test_p1_a_remote_drill_run_twice_in_one_scratch_returns_a_verdict(world, short):
    """PLANT: the second run must clear the first run's clone (read-only objects) and drill."""
    local, _remote, t = world
    scratch = str(short / "rd")
    assert B.remote_drill(t, _head(local), scratch).ok
    again = B.remote_drill(t, _head(local), scratch)
    assert again.ok, again.problems


def test_t1_a_remote_drill_in_a_fresh_scratch_passes(world, short):
    """TWIN: the nightly's path (a fresh scratch) is unchanged."""
    local, _remote, t = world
    r = B.remote_drill(t, _head(local), str(short / "fresh"))
    assert r.ok and r.head == _head(local), r.problems


@pytest.mark.skipif(sys.platform != "win32", reason="an open handle blocks deletion on Windows only")
def test_p3_a_clear_that_cannot_finish_is_a_failed_verdict_not_a_crash(world, short):
    """PLANT: a file held open under the old clone cannot be removed; the drill must say so in its
    verdict (ok False, the path named) and must not clone into the dirty folder."""
    local, _remote, t = world
    scratch = str(short / "held")
    assert B.remote_drill(t, _head(local), scratch).ok
    held = os.path.join(scratch, t.name + ".git", "HELD")
    with open(held, "w", encoding="utf-8") as fh:
        fh.write("held\n")
        fh.flush()
        r = B.remote_drill(t, _head(local), scratch)
    assert not r.ok
    assert any("could not be cleared" in p for p in r.problems), r.problems


# ------------------------------------------------------------------ restore_drill
def test_p2_a_restore_drill_run_twice_in_one_scratch_returns_a_verdict(estate, short):
    """PLANT: the bundle clones of the first drill are read-only objects; the second drill clears them."""
    live, repos, dest = estate
    c = B.copy_estate(live, repos, str(dest), "2026-10-23")
    assert c.ok, c.error
    scratch = str(short / "drill")
    assert B.restore_drill(c.path, scratch).ok
    again = B.restore_drill(c.path, scratch)
    assert again.ok, again.problems


# ------------------------------------------------------------------ copy_estate
def test_p4_a_killed_partial_holding_read_only_files_is_cleared_before_the_copy(estate):
    """PLANT: a `.partial` left by a killed copy holds a read-only file; the next copy of that date
    clears it and copies."""
    live, repos, dest = estate
    _read_only_file(str(dest / ("2026-10-23" + B.PARTIAL) / "repos" / "objects" / "ro"))
    c = B.copy_estate(live, repos, str(dest), "2026-10-23")
    assert c.ok, c.error
    assert not (dest / ("2026-10-23" + B.PARTIAL)).exists()


# ------------------------------------------------------------------ prune
def test_p5_prune_clears_a_partial_holding_read_only_files_and_lists_only_what_it_cleared(tmp_path):
    """PLANT: `ignore_errors=True` left the partial on disk and still listed it as cleared."""
    (tmp_path / "2026-01-01").mkdir()
    (tmp_path / "2026-01-01" / B.MANIFEST).write_text("{}")
    _read_only_file(str(tmp_path / ("2026-01-02" + B.PARTIAL) / "ro"))
    out = B.prune(str(tmp_path), verified=["2026-01-01"])
    assert not (tmp_path / ("2026-01-02" + B.PARTIAL)).exists()
    assert out["partials_cleared"] == ["2026-01-02" + B.PARTIAL]


def test_p6_prune_deletes_an_old_copy_holding_read_only_files(tmp_path):
    """PLANT: an old copy carrying a read-only file is deleted, not a traceback."""
    days = [f"2026-01-{d:02d}" for d in range(1, 6)]
    for s in days:
        (tmp_path / s).mkdir()
        (tmp_path / s / B.MANIFEST).write_text("{}")
    _read_only_file(str(tmp_path / days[0] / "ro"))
    out = B.prune(str(tmp_path), verified=[days[-1]], daily=2)
    assert days[0] in out["deleted"] and not (tmp_path / days[0]).exists()


def test_t2_prune_leaves_a_kept_copy_with_read_only_files_untouched(tmp_path):
    """TWIN: a read-only file inside a KEPT copy, and a folder this module did not write, are untouched."""
    days = [f"2026-01-{d:02d}" for d in range(1, 4)]
    for s in days:
        (tmp_path / s).mkdir()
        (tmp_path / s / B.MANIFEST).write_text("{}")
    _read_only_file(str(tmp_path / days[-1] / "ro"))
    (tmp_path / "notes").mkdir()
    out = B.prune(str(tmp_path), verified=[days[-1]], daily=1)
    assert (tmp_path / days[-1] / "ro").is_file() and (tmp_path / "notes").is_dir()
    assert days[-1] in out["kept"]


@pytest.mark.skipif(sys.platform != "win32", reason="an open handle blocks deletion on Windows only")
def test_p7_prune_names_a_copy_it_could_not_delete(tmp_path):
    """PLANT: a copy whose removal cannot finish is named under `not_cleared`, never listed as deleted."""
    days = [f"2026-01-{d:02d}" for d in range(1, 4)]
    for s in days:
        (tmp_path / s).mkdir()
        (tmp_path / s / B.MANIFEST).write_text("{}")
    with open(tmp_path / days[0] / "held", "w", encoding="utf-8") as fh:
        fh.write("held\n")
        fh.flush()
        out = B.prune(str(tmp_path), verified=[days[-1]], daily=1)
    assert days[0] not in out["deleted"]
    assert any(days[0] in x for x in out.get("not_cleared", [])), out
