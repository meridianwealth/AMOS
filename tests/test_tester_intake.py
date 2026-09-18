"""The tester's door: the PASS LEDGER is the authority, and a row that
does not derive a pass halts THAT strategy loudly.

THE AUTHORITY CHANGED ON 2026-09-18 and these tests changed with it.
They previously pinned a synthetic WORKBOOK as the authority (correction
4, addendum 138). That rested on the workbook being an independent
record; it was not — `regenerate_scorecard.py` mints its `passed` cells
by reading `bg_passes.jsonl`, so the authority was a render of the feed
it was checking. The workbook is no longer on the admission path.

The traps these tests pin:

* **A feed row with no LEDGER row does not enter** — and the halt files
  a REAL lesson on the decay monitor's own ledger so it is backlog, not
  a skip.
* **A ledger row that does not claim a final pass beats a feed claim
  that does.**
* **A duplicate re-ask of an identical spec parks** (addendum 141) —
  same recipe, same instrument, one strategy — so the rule the
  regenerator used to apply survives the move.
* **The spec hash comes from the pool's spawn registration** — the one
  frozen record — and a strategy with no spawn row cannot be tested.
* **Admission is idempotent** — first admission stands, no duplicates.
* **The workbook and the ledger are RECONCILED, never merged** —
  `reconcile_authorities` reports disagreement and decides nothing.
"""

import json

import openpyxl
import pytest

from adaptive_apex.reporting.scorecard_writer import SHEET_SCORECARD
from adaptive_apex.research.trial_registry import (
    Trial, TrialType, register)
from adaptive_apex.testing.intake import (
    IntakeHalted, IntakeParked, admit, ledger_status,
    reconcile_authorities, spec_hash_from_pool, verify)


def _book(tmp_path, rows):
    """A minimal scorecard workbook. No longer the authority — kept only
    so the reconciliation test has a second record to compare against."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = SHEET_SCORECARD
    ws.append(["Strategy ID", "F26 · Status"])
    for sid, status in rows:
        ws.append([sid, status])
    p = tmp_path / "book.xlsx"
    wb.save(p)
    return p


def _ledger(tmp_path, rows, name="bg_passes.jsonl"):
    """The creation loop's pass ledger — now the authority.

    `rows` are (strategy_id, family, instrument, final_pass) in the order
    the loop wrote them, because ORDER is what decides a duplicate.
    """
    p = tmp_path / name
    with p.open("w", encoding="utf-8") as fh:
        for sid, family, instrument, final_pass in rows:
            fh.write(json.dumps({
                "strategy_id": sid, "family": family,
                "instrument": instrument, "final_pass": final_pass,
                "batch_id": f"BG-{sid}"}) + "\n")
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
        led = _ledger(tmp_path, [("S-T-001", "breakout", "AMD.US", True)])
        v = verify(FEED, pool_path=pool, passes_path=led,
                   verified_on="2026-08-30")
        assert v.scorecard_status == "passed"
        assert v.spec_hash == spec_hash_from_pool(pool, "S-T-001")
        assert len(v.spec_hash) == 16

    def test_no_ledger_row_halts_and_files_the_lesson(self, tmp_path):
        pool = _pool(tmp_path)
        led = _ledger(tmp_path, [])         # the authority has no record
        lessons = tmp_path / "lessons.jsonl"
        with pytest.raises(IntakeHalted, match="no pass row exists"):
            verify(FEED, pool_path=pool, passes_path=led,
                   verified_on="2026-08-30", lessons_path=lessons)
        row = json.loads(lessons.read_text().splitlines()[0])
        assert row["kind"] == "REAL"
        assert row["strategy_id"] == "S-T-001"
        assert "HALTED" in row["statement"]

    def test_authority_status_beats_the_feeds_claim(self, tmp_path):
        """The feed row handed in claims a pass; the LEDGER row does not."""
        pool = _pool(tmp_path)
        led = _ledger(tmp_path, [("S-T-001", "breakout", "AMD.US", False)])
        with pytest.raises(IntakeHalted, match="not passed"):
            verify(FEED, pool_path=pool, passes_path=led,
                   verified_on="2026-08-30")

    def test_a_feed_row_not_claiming_final_pass_is_refused(self, tmp_path):
        pool = _pool(tmp_path)
        led = _ledger(tmp_path, [("S-T-001", "breakout", "AMD.US", True)])
        with pytest.raises(IntakeHalted, match="final_pass"):
            verify({**FEED, "final_pass": False}, pool_path=pool,
                   passes_path=led, verified_on="2026-08-30")

    def test_no_spawn_record_means_nothing_frozen_to_test(self, tmp_path):
        pool = tmp_path / "empty_pool.jsonl"
        pool.write_text("", encoding="utf-8")
        led = _ledger(tmp_path, [("S-T-001", "breakout", "AMD.US", True)])
        with pytest.raises(IntakeHalted, match="registered specification"):
            verify(FEED, pool_path=pool, passes_path=led,
                   verified_on="2026-08-30")

    def test_a_duplicate_re_ask_of_the_same_spec_parks(self, tmp_path):
        """Addendum 141, carried across: same recipe, same instrument,
        ONE strategy. The regenerator derived this from ledger ORDER and
        so does the ledger authority, or moving the authority would have
        silently admitted five duplicates the estate has parked."""
        pool = _pool(tmp_path)
        led = _ledger(tmp_path, [
            ("S-T-000", "breakout", "AMD.US", True),    # first wins
            ("S-T-001", "breakout", "AMD.US", True),    # same spec
        ])
        assert ledger_status(led, "S-T-000") == "passed"
        assert ledger_status(led, "S-T-001") == "parked"
        with pytest.raises(IntakeParked):
            verify(FEED, pool_path=pool, passes_path=led,
                   verified_on="2026-08-30")

    def test_a_park_lifts_when_the_ledger_stops_deriving_it(self, tmp_path):
        """A park is DERIVED, never stored, so it lifts by itself.

        A first draft of `ledger_status` also read `settled_parks.jsonl`
        and returned `parked` for anything listed there. That made a park
        PERMANENT, because that file records only that a park was
        reported once so the sweep stops repeating it. This test is the
        one that would have caught it.
        """
        led = _ledger(tmp_path, [
            ("S-T-000", "breakout", "AMD.US", True),
            ("S-T-001", "breakout", "AMD.US", True)])
        assert ledger_status(led, "S-T-001") == "parked"
        alone = _ledger(tmp_path, [
            ("S-T-001", "breakout", "AMD.US", True)], name="alone.jsonl")
        assert ledger_status(alone, "S-T-001") == "passed"

    def test_an_unknown_id_is_absent_not_failed(self, tmp_path):
        """Silence and refusal are different answers and stay different."""
        led = _ledger(tmp_path, [("S-T-001", "breakout", "AMD.US", True)])
        assert ledger_status(led, "S-NOT-HERE") is None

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
        led = _ledger(tmp_path, [("S-T-001", "breakout", "AMD.US", True)])
        v = verify(FEED, pool_path=pool, passes_path=led,
                   verified_on="2026-08-30")
        reg = tmp_path / "tester_registry.jsonl"
        assert admit(reg, v) is True
        assert admit(reg, v) is False
        assert len(reg.read_text().splitlines()) == 1


class TestReconciliation:
    """The comparison `regenerate_scorecard.py` never made."""

    def test_agreement_reports_nothing(self, tmp_path):
        led = _ledger(tmp_path, [("S-T-001", "breakout", "AMD.US", True)])
        book = _book(tmp_path, [("S-T-001", "passed")])
        assert reconcile_authorities(led, book) == []

    def test_a_stage_suffix_on_the_book_is_agreement_not_drift(self,
                                                               tmp_path):
        """The tester extends `passed` to `passed:T1`; that is the grey
        writer doing its job, not the two records disagreeing."""
        led = _ledger(tmp_path, [("S-T-001", "breakout", "AMD.US", True)])
        book = _book(tmp_path, [("S-T-001", "passed:T1")])
        assert reconcile_authorities(led, book) == []

    def test_a_real_disagreement_is_named_and_decides_nothing(self,
                                                              tmp_path):
        led = _ledger(tmp_path, [("S-T-001", "breakout", "AMD.US", True)])
        book = _book(tmp_path, [("S-T-001", "failed")])
        rows = reconcile_authorities(led, book)
        assert len(rows) == 1
        assert rows[0]["strategy_id"] == "S-T-001"
        assert rows[0]["ledger"] == "passed"
        assert rows[0]["book"] == "failed"
