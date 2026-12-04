"""F20 / CL-1068 (session A8, 2026-12-04; research/R-CL1068-fix-blast-noise-floor.md): every fix_blast since
2026-12-02 moved the same 111 questions whatever the change. 110 were `ARCH.append_only` stores going SKIPPED ->
GREEN, because `fix_blast.make_before` rebuilt the before-copy by hand and never seeded the live append-only
baseline that `benchmark.make_estate_copy` (the after-copy, CL-896) seeds. The 111th was `WATCH.heartbeat`, a
wall-clock age against the copy's frozen file, which crosses its 15-minute line between the two nightlies. And a
blast whose copies answered 0 questions read "moved 0" (cl1001_2026-11-30).

Plants are RED on the base (11353cf7 + sync 9db14cab); twins are green on both.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.fix_blast as fb  # noqa: E402
from adaptive_apex.health import benchmark as bm  # noqa: E402
from tests.test_cl896_copy_baseline import (  # noqa: E402
    LEDGER, OTHER, STORE, _live, _nightly_monitor, _rewrite_first_row)


def _rev_code(rev, dest, include_config=False):
    """The revision's code, as `git archive` would lay it down: x.py at its old value, no new module."""
    p = Path(dest) / "adaptive_apex" / "x.py"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("x = 0  # the revision\n", encoding="utf-8")
    return ["adaptive_apex/x.py"]


def _before(tmp_path, monkeypatch, live):
    monkeypatch.setattr(fb, "tracked_at", _rev_code)
    dest = tmp_path / "before"
    fb.make_before(str(live), str(dest), "HEAD")
    return dest


def test_plant_the_before_copy_reads_the_live_baseline_not_first_sight(tmp_path, monkeypatch):
    live = _live(tmp_path)
    before = _before(tmp_path, monkeypatch, live)
    mon = _nightly_monitor(before, monkeypatch)
    assert [mon.check_and_update(r) for r in (STORE, OTHER)] == ["GREEN", "GREEN"], mon.last


def test_plant_a_real_rewrite_in_the_before_copy_still_reads_red(tmp_path, monkeypatch):
    """A real cross-lens move still shows: the seeded baseline makes the before side able to see tampering."""
    live = _live(tmp_path)
    before = _before(tmp_path, monkeypatch, live)
    _rewrite_first_row(before / STORE)
    mon = _nightly_monitor(before, monkeypatch)
    assert mon.check_and_update(STORE) == "RED", mon.last.get(STORE)


def test_twin_a_no_op_reads_the_same_in_both_copies(tmp_path, monkeypatch):
    """Same code, same stores: the two copies' append-only readings are identical (0 moved)."""
    live = _live(tmp_path)
    before = _before(tmp_path, monkeypatch, live)
    after = tmp_path / "after"
    bm.make_estate_copy(str(live), str(after))
    got = {}
    for name, copy in (("before", before), ("after", after)):
        mon = _nightly_monitor(copy, monkeypatch)
        got[name] = [mon.check_and_update(r) for r in (STORE, OTHER, LEDGER)]
    assert got["before"] == got["after"] == ["GREEN"] * 3, got


def test_the_before_copy_runs_the_revisions_code_and_not_the_working_trees(tmp_path, monkeypatch):
    live = _live(tmp_path)
    (live / "adaptive_apex" / "new_module.py").write_text("NEW = 1\n", encoding="utf-8")
    (live / "new_root_tool.py").write_text("ROOT = 1\n", encoding="utf-8")
    before = _before(tmp_path, monkeypatch, live)
    assert (before / "adaptive_apex" / "x.py").read_text(encoding="utf-8") == "x = 0  # the revision\n"
    assert not (before / "adaptive_apex" / "new_module.py").exists()
    assert not (before / "new_root_tool.py").exists()
    assert (before / STORE).read_bytes() == (live / STORE).read_bytes()      # the stores are tonight's
    assert (before / LEDGER).read_bytes() == (live / LEDGER).read_bytes()    # a root record, not code


def test_plant_the_heartbeat_is_set_aside_as_clock_coupled():
    b = fb.blast({"WATCH.heartbeat": "GREEN", "Q": "GREEN"},
                 {"WATCH.heartbeat": "RED", "Q": "GREEN"},
                 {"WATCH.heartbeat": "RED", "Q": "GREEN"})
    assert b["moved"] == {}
    assert b["set_aside"]["WATCH.heartbeat"]["why"].startswith("coupled to live state")


def test_plant_a_blast_that_answered_nothing_is_not_a_reading():
    b = fb.blast({}, {}, {})
    assert b["reading"].startswith("NOT A READING") and "0 questions" in b["reading"]
    assert fb.reading({"Q": "GREEN"}, {"Q": "GREEN"}, (1, 0)).startswith("NOT A READING")


def test_twin_a_blast_on_answered_questions_is_a_reading():
    b = fb.blast({"Q": "GREEN"}, {"Q": "RED"}, {"Q": "RED"})
    assert b["reading"] == "READING" and b["moved"] == {"Q": {"before": "GREEN", "after": "RED"}}
