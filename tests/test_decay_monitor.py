"""The monitor: the seam that cannot be mistaken for evidence, and the loop
that never double-files."""

from __future__ import annotations

import json

import pytest

from adaptive_apex.research.decay_monitor import (
    DecayMonitorMisuse, open_lessons, read_intake, run_monitor)
from adaptive_apex.research.forward_feedback import F28Profile


def _row(**overrides):
    base = {"telemetry_id": "T-001", "kind": "PLACEHOLDER",
            "date": "2026-08-28", "strategy_id": "S1",
            "observed_cost_bps": None, "observed_delay_bars": None,
            "observed_parameter_drift_steps": None,
            "observed_regime_lag_bars": None, "observed_drawdown": 0.31,
            "regime_edge_faded": False, "running_score_fell": False,
            "source": "test"}
    base.update(overrides)
    return base


def _write_intake(path, *rows):
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n",
                    encoding="utf-8")


PROFILE = F28Profile(bad_luck_dial_drawdown=0.25, delay_dial_bars=5.0)


# ------------------------------------------------------------------- the seam

def test_an_unmarked_input_is_refused():
    """An input that does not declare REAL or PLACEHOLDER is how synthetic
    data becomes real by sitting still."""
    import pathlib, tempfile
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "intake.jsonl"
        _write_intake(p, _row(kind="probably-fine"))
        with pytest.raises(DecayMonitorMisuse, match="sitting still"):
            read_intake(p)


def test_a_row_missing_a_field_is_refused(tmp_path):
    p = tmp_path / "intake.jsonl"
    row = _row()
    del row["observed_drawdown"]
    _write_intake(p, row)
    with pytest.raises(DecayMonitorMisuse, match="missing"):
        read_intake(p)


def test_the_kind_propagates_to_the_lesson(tmp_path):
    run_monitor(intake_path=_intake(tmp_path), processed_path=tmp_path / "p.jsonl",
                lessons_path=tmp_path / "l.jsonl", profiles={"S1": PROFILE})
    (lesson,) = open_lessons(tmp_path / "l.jsonl")
    assert lesson["kind"] == "PLACEHOLDER"
    assert "[PLACEHOLDER]" in lesson["statement"], (
        "the marking must be readable in the statement itself, not only in a "
        "field a reader might not check")


def test_real_lessons_are_separable_from_placeholders(tmp_path):
    run_monitor(intake_path=_intake(tmp_path), processed_path=tmp_path / "p.jsonl",
                lessons_path=tmp_path / "l.jsonl", profiles={"S1": PROFILE})
    assert len(open_lessons(tmp_path / "l.jsonl")) == 1
    assert len(open_lessons(tmp_path / "l.jsonl",
                            include_placeholders=False)) == 0


def _intake(tmp_path, *rows):
    p = tmp_path / "intake.jsonl"
    _write_intake(p, *(rows or (_row(),)))
    return p


# ------------------------------------------------------------------- the loop

def test_a_breach_files_a_lesson_naming_its_route(tmp_path):
    (result,) = run_monitor(
        intake_path=_intake(tmp_path), processed_path=tmp_path / "p.jsonl",
        lessons_path=tmp_path / "l.jsonl", profiles={"S1": PROFILE})
    assert result.attribution.cause == "drawdown outside envelope, no dial crossed"
    assert result.lesson_id == "LESSON-T-001"
    (lesson,) = open_lessons(tmp_path / "l.jsonl")
    assert "required response" in lesson["statement"]
    assert lesson["resolved"] is False


def test_a_quiet_snapshot_files_no_lesson_but_is_recorded_as_processed(tmp_path):
    quiet = _row(observed_drawdown=0.10)
    (result,) = run_monitor(
        intake_path=_intake(tmp_path, quiet),
        processed_path=tmp_path / "p.jsonl",
        lessons_path=tmp_path / "l.jsonl", profiles={"S1": PROFILE})
    assert result.lesson_id is None
    assert result.attribution.cause == "bad luck only"
    assert open_lessons(tmp_path / "l.jsonl") == ()
    processed = (tmp_path / "p.jsonl").read_text(encoding="utf-8")
    assert "T-001" in processed, "quiet must be distinguishable from unprocessed"


def test_the_monitor_is_idempotent_by_telemetry_id(tmp_path):
    intake = _intake(tmp_path)
    kw = dict(intake_path=intake, processed_path=tmp_path / "p.jsonl",
              lessons_path=tmp_path / "l.jsonl", profiles={"S1": PROFILE})
    first = run_monitor(**kw)
    second = run_monitor(**kw)
    assert len(first) == 1
    assert second == (), "a processed id must be skipped on re-run"
    assert len(open_lessons(tmp_path / "l.jsonl")) == 1, "no double-filing"


def test_a_strategy_without_a_profile_is_held_not_routed(tmp_path):
    (result,) = run_monitor(
        intake_path=_intake(tmp_path), processed_path=tmp_path / "p.jsonl",
        lessons_path=tmp_path / "l.jsonl", profiles={})
    assert result.attribution is None
    assert "held" in result.note
    assert open_lessons(tmp_path / "l.jsonl") == ()


def test_an_empty_intake_is_an_empty_pass(tmp_path):
    assert run_monitor(intake_path=tmp_path / "none.jsonl",
                       processed_path=tmp_path / "p.jsonl",
                       lessons_path=tmp_path / "l.jsonl", profiles={}) == ()
