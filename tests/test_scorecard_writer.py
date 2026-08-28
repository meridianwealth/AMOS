"""The writer: headers verified not trusted, and the bar R-CL-24 puts on `passed`."""

from __future__ import annotations

import openpyxl
import pytest

from adaptive_apex.reporting.scorecard_writer import (
    JUDGE_HEADERS, TRIAL_HEADERS, ScorecardWriteRefused, scorecard_row,
    write_judge_records, write_trial_registry)
from adaptive_apex.research.trial_registry import Trial, TrialType


def _trial_sheet():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Trial registry (KC4)"
    full = ("Trial id", "Date",
            "Trial type (episode | sweep variant | ...)",
            "Strategy ID (FK, if any)", "Family / class",
            "Instrument · bar size", "Regime label (filtered)", "Cluster id",
            "Held-out batch id (if any)", "Result summary",
            "Basis / provenance")
    for i, h in enumerate(full, 1):
        ws.cell(1, i, h)
    return ws


def _judge_sheet():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Judge record (F23–F28)"
    for i, h in enumerate(JUDGE_HEADERS, 1):
        ws.cell(1, i, h + " · full header text")
    return ws


def _trial(tid="T1", retro=False):
    return Trial(trial_id=tid, date="2026-08-28",
                 trial_type=TrialType.EPISODE,
                 basis="a basis long enough to satisfy the registry floor",
                 strategy_id="S1", family="breakout",
                 retrospective=retro)


# ---------------------------------------------------------------- the headers

def test_a_moved_header_stops_the_write():
    """A value under the wrong header is worse than no value."""
    ws = _trial_sheet()
    ws.cell(1, 3, "Something else entirely")
    with pytest.raises(ScorecardWriteRefused, match="schema has moved"):
        write_trial_registry(ws, [_trial()])


def test_headers_are_never_rewritten():
    ws = _trial_sheet()
    before = [c.value for c in ws[1]]
    write_trial_registry(ws, [_trial()])
    assert [c.value for c in ws[1]] == before


# ------------------------------------------------------------- the rendering

def test_trials_render_sorted_and_idempotent():
    ws = _trial_sheet()
    trials = [_trial("T2"), _trial("T1")]
    write_trial_registry(ws, trials)
    first = [[c.value for c in row] for row in ws.iter_rows(min_row=2)]
    write_trial_registry(ws, trials)
    second = [[c.value for c in row] for row in ws.iter_rows(min_row=2)]
    assert first == second, "regeneration must be idempotent"
    assert ws.cell(2, 1).value == "T1" and ws.cell(3, 1).value == "T2"


def test_a_retrospective_trial_is_marked_in_the_rendered_basis():
    ws = _trial_sheet()
    write_trial_registry(ws, [_trial(retro=True)])
    assert "[RETROSPECTIVE]" in ws.cell(2, 11).value


def test_a_hand_edit_is_lost_on_regeneration():
    """The workbook is a REPORT: making hand edits survive would re-create
    the two-source drift the archive/live split just resolved."""
    ws = _trial_sheet()
    write_trial_registry(ws, [_trial()])
    ws.cell(2, 10, "hand-typed conclusion")
    write_trial_registry(ws, [_trial()])
    assert ws.cell(2, 10).value != "hand-typed conclusion"


def test_judge_records_render_with_unruled_defaults():
    ws = _judge_sheet()
    n = write_judge_records(ws, [{
        "strategy_id": "S1", "batch_id": "CAL-1",
        "g1_state": "FAILED",
        "g1_doors": {"sample_sufficiency": "FAILED"},
        "g2_creation_score": 0.32, "effective_trials": 16,
        "clustering_method": "ONC", "judgement": "FAILED",
    }], generated_on="2026-08-28")
    assert n == 1
    assert ws.cell(2, 28).value == "unruled", "g3 threshold defaults to unruled"
    assert ws.cell(2, 32).value == "unruled", "g4 line defaults to unruled"
    assert ws.cell(2, 36).value == "2026-08-28"


# ------------------------------------------------------------- the status bar

def test_passed_with_a_silent_e_field_is_refused():
    """R-CL-24 at the write boundary — the last gate before operators read it."""
    with pytest.raises(ScorecardWriteRefused, match="SPEC SILENT"):
        scorecard_row(strategy_id="S1", status="passed",
                      has_silent_e_field=True)


def test_passed_without_silence_renders():
    row = scorecard_row(strategy_id="S1", status="passed",
                        has_silent_e_field=False)
    assert row.status == "passed"


def test_the_status_vocabulary_is_closed():
    with pytest.raises(ScorecardWriteRefused, match="ratified vocabulary"):
        scorecard_row(strategy_id="S1", status="promising",
                      has_silent_e_field=False)
    # the reasoned forms pass
    assert scorecard_row(strategy_id="S1", status="failed: G1 — MinTRL",
                         has_silent_e_field=True).status.startswith("failed")


def test_calibration_status_is_admissible_and_silence_does_not_bar_it():
    """Only `passed` certifies completeness; a calibration row may carry a
    silent field because it certifies nothing."""
    row = scorecard_row(strategy_id="S1", status="calibration",
                        has_silent_e_field=True)
    assert row.status == "calibration"
