"""Step 28 planted worlds — H60 temporal intelligence.

DoD pinned here: TTC ledger accumulating per finding with floors
honoured; a planted prediction is calibration-scored against actual; a
foresight list generates with every entry tracked.
"""

from __future__ import annotations

import pytest

from adaptive_apex.health.finding import FindingMalformed
from adaptive_apex.health.temporal import (
    CalibrationLedger, ForesightEntry, PERCENTILE_FLOORS, Prediction,
    TTCLedger, TTCRecord, calibration_summary, generate_foresight,
    ttc_report)


def _rec(i, days=3):
    d0 = f"2026-08-{i + 1:02d}"
    d1 = f"2026-08-{i + 1 + days:02d}"
    return TTCRecord(finding_id=f"F-{i}", detected_on=d0,
                     diagnosed_on=d1, decided_on=d1, remediated_on=d1,
                     verified_on=d1)


# ---- TTC ledger -----------------------------------------------------------

def test_dod_ttc_ledger_accumulates_per_finding(tmp_path):
    led = TTCLedger(root=str(tmp_path))
    for i in range(12):
        led.append("2026-09-09", _rec(i))
    recs = led.records()
    assert len(recs) == 12
    assert recs[0].durations()["detection_to_verification"] == 3


def test_dod_percentile_floors_honoured_below_floor_says_unmeasured(
        tmp_path):
    """N=12: P50 (floor 10) reports a number; P80 (floor 25) and P95
    (floor 100) are UNREPORTABLE strings carrying their N and floor."""
    led = TTCLedger(root=str(tmp_path))
    for i in range(12):
        led.append("2026-09-09", _rec(i))
    rep = ttc_report(led.records())
    e = rep["detection_to_verification"]
    assert e["n"] == 12
    assert e["p50_days"] == 3.0
    assert e["p80_days"] == "unmeasured (N=12, floor 25)"
    assert e["p95_days"] == "unmeasured (N=12, floor 100)"
    assert PERCENTILE_FLOORS == {50: 10, 80: 25, 95: 100}


def test_break_first_percentile_is_classical_nearest_rank(tmp_path):
    """Found attacking this act's own build: round() banker's-rounds the
    .5 boundary. Classical nearest-rank: P50 of 10 values is the 5th."""
    led = TTCLedger(root=str(tmp_path))
    for i, days in enumerate([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]):
        led.append("2026-09-09", _rec(i, days=days))
    rep = ttc_report(led.records())
    assert rep["detection_to_verification"]["p50_days"] == 5.0


def test_backwards_stage_dates_are_the_records_fault():
    with pytest.raises(FindingMalformed, match="backwards"):
        TTCRecord(finding_id="F-x", detected_on="2026-09-09",
                  diagnosed_on="2026-09-01").durations()


def test_incomplete_records_report_none_not_zero():
    r = TTCRecord(finding_id="F-y", detected_on="2026-09-01")
    d = r.durations()
    assert d["detection_to_diagnosis"] is None
    assert d["detection_to_verification"] is None


# ---- calibration ----------------------------------------------------------

def test_dod_planted_prediction_is_calibration_scored(tmp_path):
    led = CalibrationLedger(root=str(tmp_path))
    p = Prediction(prediction_id="P-1", surface="counterfactual",
                   text="re-probe green at close", confidence=0.8,
                   expected_by="2026-09-15", made_on="2026-09-09")
    led.register(p)
    row = led.score(p, run_on="2026-09-16", happened=True,
                    actual_on="2026-09-16",
                    cause_note="fix landed one day late")
    assert row["brier"] == pytest.approx(0.04)
    assert row["timing_error_days"] == 1
    assert led.open_predictions() == []


def test_unscored_predictions_stay_visible_as_open_rows(tmp_path):
    led = CalibrationLedger(root=str(tmp_path))
    led.register(Prediction("P-2", "foresight", "x", 0.5,
                            "2026-10-01", "2026-09-09"))
    assert led.open_predictions() == ["P-2"]


def test_calibration_summary_is_reporting_only_per_surface(tmp_path):
    led = CalibrationLedger(root=str(tmp_path))
    p = Prediction("P-3", "foresight", "x", 1.0, "2026-09-10",
                   "2026-09-09")
    led.register(p)
    led.score(p, run_on="2026-09-11", happened=False)
    summary = calibration_summary(led.rows())
    assert summary["foresight"]["n"] == 1
    assert summary["foresight"]["mean_brier_reporting_only"] == 1.0
    assert "overall" not in summary


# ---- foresight ------------------------------------------------------------

def test_dod_foresight_generates_with_every_entry_tracked(tmp_path):
    led = CalibrationLedger(root=str(tmp_path))
    entries = generate_foresight(
        "2026-09-09",
        signal_lines=[
            ("dependency_growth", "rising", "12 new edges this week"),
            ("unverified_components", "flat", "no change"),
            ("interface_complexity", "falling", "two joints retired"),
        ],
        ledger=led)
    assert len(entries) == 2          # flat generates nothing
    open_ids = led.open_predictions()
    assert len(open_ids) == 2         # every entry is a tracked prediction
    assert all(pid.startswith("FS-2026-09-09") for pid in open_ids)


def test_foresight_without_evidence_is_an_empty_list_not_a_failure(
        tmp_path):
    led = CalibrationLedger(root=str(tmp_path))
    assert generate_foresight("2026-09-09", [], ledger=led) == []
    assert led.open_predictions() == []


def test_foresight_entry_with_blank_early_warning_is_malformed():
    with pytest.raises(FindingMalformed, match="early_warning"):
        ForesightEntry(expected_event="x", probability=0.5,
                       expected_by="2026-10-01", dependency="d",
                       consequence="c", early_warning="  ",
                       prevention="p", contingency="g")
