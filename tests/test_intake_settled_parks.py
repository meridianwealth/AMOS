"""A DECIDED park is not a defect (2026-09-07, the watcher's
intake-starvation finding): the authority still wins — nothing admits —
but the park is recorded ONCE, files no lesson row, stops re-reporting,
and lifts by itself the day the scorecard says passed."""

import importlib.util
import json
import pathlib

import openpyxl
import pytest

from adaptive_apex.reporting.scorecard_writer import SHEET_SCORECARD
from adaptive_apex.research.trial_registry import Trial, TrialType, register
from adaptive_apex.testing.intake import IntakeHalted, IntakeParked, verify


def _book(tmp_path, rows, name="book.xlsx"):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = SHEET_SCORECARD
    ws.append(["Strategy ID", "F26 · Status"])
    for sid, status in rows:
        ws.append([sid, status])
    p = tmp_path / name
    wb.save(p)
    return p


def _pool(tmp_path, sid="S-T-001"):
    p = tmp_path / "pool.jsonl"
    register(p, Trial(
        trial_id=sid, date="2026-08-30", trial_type=TrialType.EPISODE,
        strategy_id=sid, family="breakout",
        instrument_bar_size="AMD.US 1d",
        basis="spawned from shape breakout; convention cutoff 2026-08-25; "
              "origin mechanism-cited; E-fields frozen at spawn"))
    return p


FEED = {"strategy_id": "S-T-001", "family": "breakout",
        "instrument": "AMD.US", "final_pass": True,
        "batch_id": "BG-S-T-001"}


def test_parked_raises_intake_parked_and_files_no_lesson(tmp_path):
    pool = _pool(tmp_path)
    book = _book(tmp_path, [("S-T-001", "parked")])
    lessons = tmp_path / "lessons.jsonl"
    with pytest.raises(IntakeParked, match="settled decision"):
        verify(FEED, pool_path=pool, book_path=book,
               verified_on="2026-09-07", lessons_path=lessons)
    assert not lessons.exists()      # a decision is not a defect to file


def test_parked_still_refuses_admission_for_undistinguishing_callers(tmp_path):
    pool = _pool(tmp_path)
    book = _book(tmp_path, [("S-T-001", "parked")])
    with pytest.raises(IntakeHalted):    # subclass: authority still wins
        verify(FEED, pool_path=pool, book_path=book,
               verified_on="2026-09-07")


def test_other_disagreements_still_halt_loudly_with_lessons(tmp_path):
    pool = _pool(tmp_path)
    book = _book(tmp_path, [("S-T-001", "failed")])
    lessons = tmp_path / "lessons.jsonl"
    with pytest.raises(IntakeHalted, match="authority wins"):
        verify(FEED, pool_path=pool, book_path=book,
               verified_on="2026-09-07", lessons_path=lessons)
    assert lessons.exists()          # a real defect still files


# ---- the sweep: record once, quiet thereafter, lifts on passed ------------

def _loop_tester():
    spec = importlib.util.spec_from_file_location(
        "loop_tester_under_test",
        pathlib.Path("scripts/loop_tester.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _wire(mod, tmp_path, book):
    mod.PASSES = tmp_path / "bg_passes.jsonl"
    mod.POOL = _pool(tmp_path)
    mod.BOOK = book
    mod.REGISTRY = tmp_path / "registry.jsonl"
    mod.LESSONS = tmp_path / "lessons.jsonl"
    mod.SETTLED_PARKS = tmp_path / "settled_parks.jsonl"
    mod.PASSES.write_text(json.dumps(FEED) + "\n", encoding="utf-8")


def test_sweep_records_park_once_then_goes_quiet(tmp_path):
    mod = _loop_tester()
    _wire(mod, tmp_path, _book(tmp_path, [("S-T-001", "parked")]))
    s1 = mod.intake_sweep("2026-09-07")
    assert s1["parked_settled"] and not s1["halted"]
    assert mod.SETTLED_PARKS.exists()
    s2 = mod.intake_sweep("2026-09-08")
    assert s2["parked_settled"] == [] and s2["halted"] == []
    rows = [l for l in mod.SETTLED_PARKS.read_text(
        encoding="utf-8").splitlines() if l.strip()]
    assert len(rows) == 1            # once means once


def test_park_lifts_by_itself_when_scorecard_says_passed(tmp_path):
    mod = _loop_tester()
    _wire(mod, tmp_path, _book(tmp_path, [("S-T-001", "parked")]))
    mod.intake_sweep("2026-09-07")   # settles the park
    # The authority changes its word: the same sweep now admits.
    mod.BOOK = _book(tmp_path, [("S-T-001", "passed")], name="book2.xlsx")
    s = mod.intake_sweep("2026-09-08")
    assert s["admitted"] == ["S-T-001"]


def test_genuine_halts_unaffected_by_the_park_path(tmp_path):
    mod = _loop_tester()
    _wire(mod, tmp_path, _book(tmp_path, [("S-T-001", "failed")]))
    s = mod.intake_sweep("2026-09-07")
    assert s["halted"] and s["parked_settled"] == []
    assert mod.LESSONS.exists()      # real defects still file lessons
