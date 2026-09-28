"""F20 (charter build order addendum 42, 2026-09-28): a lesson is filed once,
and seen again at most once a day.

MEASURED on the live ledger before this: 1,023 REAL rows carrying 53 distinct
lesson ids, one of them (`T0-PARITY-S-BG-7685-2026-09-18`) filed 88 times. Both
writers build a deterministic id and appended it every cycle for as long as the
defect stood.

The tests that matter are the ones that would fail if the rule were dropped: a
same-day repeat must add nothing, a later-day repeat must add exactly one small
row, and the comparison must be on the FILING day rather than the lesson's own
date — otherwise a lesson whose id embeds the data date (which is the parity
case, and the one that reached 88) would be re-filed on every cycle again.
"""
from __future__ import annotations

import json
import os

from adaptive_apex.testing import lesson_filing as lf


def _rows(p):
    with open(p, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def _lesson(lid="T0-PARITY-S1-2026-09-18", date="2026-09-18"):
    return {"lesson_id": lid, "kind": "REAL", "date": date,
            "strategy_id": "S1", "cause": "data_revision",
            "statement": "[REAL] S1: a signal flipped"}


def test_the_first_filing_writes_the_row_and_stamps_the_day(tmp_path):
    p = str(tmp_path / "lessons.jsonl")
    assert lf.file_lesson(p, _lesson(), on="2026-09-20") == "filed"
    rows = _rows(p)
    assert len(rows) == 1 and rows[0]["kind"] == "REAL"
    assert rows[0]["date"] == "2026-09-18", "the lesson's own subject date is untouched"
    assert rows[0]["filed_on"] == "2026-09-20", "the day the filing happened is recorded"


def test_a_repeat_on_the_same_day_writes_nothing(tmp_path):
    p = str(tmp_path / "lessons.jsonl")
    lf.file_lesson(p, _lesson(), on="2026-09-20")
    for _ in range(12):                       # twelve cycles in one day
        assert lf.file_lesson(p, _lesson(), on="2026-09-20") == "already"
    assert len(_rows(p)) == 1


def test_a_repeat_on_a_later_day_writes_one_small_seen_row(tmp_path):
    p = str(tmp_path / "lessons.jsonl")
    lf.file_lesson(p, _lesson(), on="2026-09-20")
    assert lf.file_lesson(p, _lesson(), on="2026-09-21") == "seen"
    assert lf.file_lesson(p, _lesson(), on="2026-09-21") == "already"
    assert lf.file_lesson(p, _lesson(), on="2026-09-22") == "seen"
    rows = _rows(p)
    assert [r["kind"] for r in rows] == ["REAL", "SEEN", "SEEN"]
    assert [r["date"] for r in rows[1:]] == ["2026-09-21", "2026-09-22"]
    assert rows[1]["first_filed"] == "2026-09-20"
    assert "statement" not in rows[1], "a sighting is not a re-statement of the lesson"


def test_the_88_filing_case_becomes_one_row_per_day(tmp_path):
    """The measured defect, reproduced: one lesson, many cycles a day, many days."""
    p = str(tmp_path / "lessons.jsonl")
    days = ["2026-09-18", "2026-09-19", "2026-09-20", "2026-09-21"]
    for day in days:
        for _ in range(22):                   # 88 filings in all, as measured
            lf.file_lesson(p, _lesson(), on=day)
    rows = _rows(p)
    assert len(rows) == len(days), "one row per day, not one per cycle"
    assert sum(1 for r in rows if r["kind"] == "REAL") == 1


def test_the_comparison_is_the_filing_day_not_the_lessons_own_date(tmp_path):
    """The parity id embeds the DATA date, so `date` stays put while the cycles
    move. Comparing against it would re-file on every cycle — the defect."""
    p = str(tmp_path / "lessons.jsonl")
    row = _lesson(date="2026-09-18")          # subject date, weeks old
    lf.file_lesson(p, row, on="2026-10-01")
    assert lf.file_lesson(p, row, on="2026-10-01") == "already"
    assert len(_rows(p)) == 1


def test_a_legacy_row_with_no_filed_on_is_seen_rather_than_filed_again(tmp_path):
    """Rows written before F20 carry no `filed_on`. The next cycle must not add
    a second REAL row; the lesson's own date is the best evidence to hand."""
    p = str(tmp_path / "lessons.jsonl")
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(_lesson()) + "\n")   # no filed_on
    assert lf.file_lesson(p, _lesson(), on="2026-09-28") == "seen"
    rows = _rows(p)
    assert sum(1 for r in rows if r["kind"] == "REAL") == 1


def test_two_different_lessons_do_not_deduplicate_each_other(tmp_path):
    p = str(tmp_path / "lessons.jsonl")
    lf.file_lesson(p, _lesson("A"), on="2026-09-20")
    lf.file_lesson(p, _lesson("B"), on="2026-09-20")
    assert sum(1 for r in _rows(p) if r["kind"] == "REAL") == 2


def test_a_row_without_an_id_is_refused_rather_than_filed_blind(tmp_path):
    p = str(tmp_path / "lessons.jsonl")
    try:
        lf.file_lesson(p, {"kind": "REAL", "date": "2026-09-20"}, on="2026-09-20")
    except ValueError as exc:
        assert "lesson_id" in str(exc)
    else:
        raise AssertionError("a lesson with no id cannot be deduplicated and must be refused")


def test_an_unreadable_ledger_files_rather_than_loses_the_lesson(tmp_path):
    """Filing a duplicate is recoverable; losing a lesson is not."""
    p = str(tmp_path / "nested" / "lessons.jsonl")
    assert not os.path.exists(p)
    assert lf.file_lesson(p, _lesson(), on="2026-09-20") == "filed"
    assert len(_rows(p)) == 1


def test_every_existing_reader_still_sees_only_the_real_rows(tmp_path):
    """The emitter and the resolution rule filter kind == REAL. A SEEN row must
    be invisible to them, or F20 would change what the estate believes."""
    p = str(tmp_path / "lessons.jsonl")
    lf.file_lesson(p, _lesson(), on="2026-09-20")
    lf.file_lesson(p, _lesson(), on="2026-09-21")
    real = [r for r in _rows(p) if r.get("kind") == "REAL"]
    assert len(real) == 1 and real[0]["statement"].startswith("[REAL]")
