"""The tester's door: the feed is cache, the scorecard is truth, and a
mismatch halts THAT strategy loudly.

The traps these tests pin (correction 4, addendum 138):

* **A feed row with no scorecard row does not enter** — the authority's
  silence beats the cache's claim, and the halt files a REAL lesson on
  the decay monitor's own ledger so it is backlog, not a skip.
* **A non-passed authority status beats a final_pass feed claim.**
* **The spec hash comes from the pool's spawn registration** — the one
  frozen record — and a strategy with no spawn row cannot be tested.
* **Admission is idempotent** — first admission stands, no duplicates.
"""

import json

import openpyxl
import pytest

from adaptive_apex.reporting.scorecard_writer import SHEET_SCORECARD
from adaptive_apex.research.trial_registry import (
    Trial, TrialType, register)
from adaptive_apex.testing.intake import (
    IntakeHalted, admit, spec_hash_from_pool, verify)


def _book(tmp_path, rows):
    """A minimal scorecard workbook with the two columns intake reads."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = SHEET_SCORECARD
    ws.append(["Strategy ID", "F26 · Status"])
    for sid, status in rows:
        ws.append([sid, status])
    p = tmp_path / "book.xlsx"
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


class TestVerification:
    def test_a_verified_pass_enters_with_its_frozen_hash(self, tmp_path):
        pool = _pool(tmp_path)
        book = _book(tmp_path, [("S-T-001", "passed")])
        v = verify(FEED, pool_path=pool, book_path=book,
                   verified_on="2026-08-30")
        assert v.scorecard_status == "passed"
        assert v.spec_hash == spec_hash_from_pool(pool, "S-T-001")
        assert len(v.spec_hash) == 16

    def test_no_scorecard_row_halts_and_files_the_lesson(self, tmp_path):
        pool = _pool(tmp_path)
        book = _book(tmp_path, [])          # the authority has no record
        lessons = tmp_path / "lessons.jsonl"
        with pytest.raises(IntakeHalted, match="cache, never truth"):
            verify(FEED, pool_path=pool, book_path=book,
                   verified_on="2026-08-30", lessons_path=lessons)
        row = json.loads(lessons.read_text().splitlines()[0])
        assert row["kind"] == "REAL"
        assert row["strategy_id"] == "S-T-001"
        assert "HALTED" in row["statement"]

    def test_authority_status_beats_the_feeds_claim(self, tmp_path):
        pool = _pool(tmp_path)
        book = _book(tmp_path, [("S-T-001", "failed")])
        with pytest.raises(IntakeHalted, match="authority wins"):
            verify(FEED, pool_path=pool, book_path=book,
                   verified_on="2026-08-30")

    def test_a_feed_row_not_claiming_final_pass_is_refused(self, tmp_path):
        pool = _pool(tmp_path)
        book = _book(tmp_path, [("S-T-001", "passed")])
        with pytest.raises(IntakeHalted, match="final_pass"):
            verify({**FEED, "final_pass": False}, pool_path=pool,
                   book_path=book, verified_on="2026-08-30")

    def test_no_spawn_record_means_nothing_frozen_to_test(self, tmp_path):
        pool = tmp_path / "empty_pool.jsonl"
        pool.write_text("", encoding="utf-8")
        book = _book(tmp_path, [("S-T-001", "passed")])
        with pytest.raises(IntakeHalted, match="registered specification"):
            verify(FEED, pool_path=pool, book_path=book,
                   verified_on="2026-08-30")

    def test_the_hash_is_stable_and_moves_with_the_spec(self, tmp_path):
        pool = _pool(tmp_path)
        h1 = spec_hash_from_pool(pool, "S-T-001")
        h2 = spec_hash_from_pool(pool, "S-T-001")
        assert h1 == h2
        pool2 = _pool(tmp_path / "b", sid="S-T-001")
        # same id, different basis text -> different identity
        import pathlib
        alt = tmp_path / "c" / "pool.jsonl"
        register(alt, Trial(
            trial_id="S-T-001", date="2026-08-30",
            trial_type=TrialType.EPISODE, strategy_id="S-T-001",
            family="breakout", instrument_bar_size="AMD.US 1d",
            basis="a DIFFERENT frozen basis, long enough to register"))
        assert spec_hash_from_pool(alt, "S-T-001") != h1


class TestAdmission:
    def test_first_admission_stands(self, tmp_path):
        pool = _pool(tmp_path)
        book = _book(tmp_path, [("S-T-001", "passed")])
        v = verify(FEED, pool_path=pool, book_path=book,
                   verified_on="2026-08-30")
        reg = tmp_path / "tester_registry.jsonl"
        assert admit(reg, v) is True
        assert admit(reg, v) is False
        assert len(reg.read_text().splitlines()) == 1
