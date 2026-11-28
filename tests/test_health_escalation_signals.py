"""Steps 19 + 20 (H41, H42) — escalation L3/L4 and predictive signals.

DoD step 19: a planted recurring class escalates past process fix to an
architectural review with a G7/G9/G10 classification.
DoD step 20: baselines accumulating with correct unmeasured labels;
nothing above AMBER emitted.
"""

from __future__ import annotations

import pytest

from adaptive_apex.health.graphs import LineageEvent, MeasuredDependencyGraph
from adaptive_apex.health.learning_health import (
    L3_LIMIT_PROVISIONAL, L4_LIMIT_PROVISIONAL, RECURRENCE_LIMIT,
    escalate, escalate_multilevel, escalation_receipts)
from adaptive_apex.health.predictive_signals import (
    SIGNALS, SignalBoard, compute_signals)


# ---------------------------------------------------------------------------
# Step 19 — the ladder.
# ---------------------------------------------------------------------------

def test_dod_planted_recurring_class_escalates_to_architectural_review():
    """A class at the L3 prior escalates PAST the process fix to an
    architectural analysis carrying G7/G9/G10."""
    escs = escalate_multilevel({"stale_locator": L3_LIMIT_PROVISIONAL})
    assert len(escs) == 1
    e = escs[0]
    assert e.level == 3
    assert e.gap_classes == ("G7", "G9", "G10")
    assert "ARCHITECTURAL" in e.analysis
    assert "CAPABILITY" in e.analysis
    assert "PROVISIONAL" in e.provisional_note


def test_ladder_nests_one_entry_per_class_at_its_highest_level():
    escs = escalate_multilevel({
        "quiet": 1,                                # below L2: nothing
        "process": RECURRENCE_LIMIT,               # L2
        "architectural": L3_LIMIT_PROVISIONAL,     # L3
        "meta": L4_LIMIT_PROVISIONAL,              # L4
    })
    by_class = {e.finding_class: e for e in escs}
    assert "quiet" not in by_class
    assert by_class["process"].level == 2
    assert by_class["architectural"].level == 3
    assert by_class["meta"].level == 4
    assert by_class["meta"].gap_classes == ("G12",)
    assert "estate lack the capability" in by_class["meta"].analysis


def test_remediation_load_triggers_L3_directly_regardless_of_classes():
    """s44: rising load on ONE component opens L3 even with quiet class
    counts."""
    escs = escalate_multilevel({}, component_open_orders={17: 9, 20: 2})
    assert len(escs) == 1
    assert escs[0].finding_class == "component:17"
    assert escs[0].level == 3
    assert "remediation load" in escs[0].analysis


def test_L3_L4_ride_the_capability_lens_and_never_exceed_amber():
    escs = escalate_multilevel({"a": L3_LIMIT_PROVISIONAL,
                                "b": RECURRENCE_LIMIT})
    receipts = escalation_receipts("2026-09-09", escs)
    by_level = {r.question_id: r for r in receipts}
    l3 = next(r for r in receipts if ".L3." in r.question_id)
    l2 = next(r for r in receipts if ".L2." in r.question_id)
    assert l3.checker == "CAPABILITY" and l2.checker == "DOUBLE_LOOP"
    assert all(r.outcome == "AMBER" for r in receipts)
    assert all("PROVISIONAL" in r.inputs_note for r in receipts)


def test_existing_h33_escalate_is_untouched_by_the_extension():
    out = escalate({"stale_locator": RECURRENCE_LIMIT})
    assert out and out[0].process_root


# ---------------------------------------------------------------------------
# Step 20 — measuring mode.
# ---------------------------------------------------------------------------

def _graph():
    return MeasuredDependencyGraph([
        LineageEvent(1, "a", "write", "f1"),
        LineageEvent(2, "b", "read", "f1"),
    ])


def test_compute_signals_are_plain_counts_from_named_sources():
    vals = compute_signals(_graph(), components_with_receipts=[1, 2, 3],
                           inventory_missing=2, open_boundary_findings=1)
    assert set(vals) == set(SIGNALS)
    assert vals["dependency_growth"] == 1.0
    assert vals["unverified_components"] == 47.0
    assert vals["knowledge_gaps"] == 3.0


def test_dod_baselines_accumulate_with_unmeasured_labels(tmp_path):
    board = SignalBoard(root=str(tmp_path))
    vals = {s: 1.0 for s in SIGNALS}
    receipts = board.record("2026-09-09", vals)
    assert all(r.outcome == "SKIPPED" for r in receipts)
    assert all("unmeasured" in r.detail for r in receipts)
    assert all("measuring mode" in r.detail for r in receipts)
    # Accumulation persists across board instances.
    board2 = SignalBoard(root=str(tmp_path))
    assert all(len(board2.baselines[s]) == 1 for s in SIGNALS)


def test_dod_nothing_above_amber_even_on_a_wild_point(tmp_path):
    """Once measured, a point far outside the limits would chart RED —
    H42 caps this surface at AMBER: prediction is not detection."""
    board = SignalBoard(root=str(tmp_path))
    for day in range(8):        # past the provisional floor of 6
        board.record(f"2026-09-0{day + 1}",
                     {s: 10.0 + day * 0.1 for s in SIGNALS})
    receipts = board.record("2026-09-09", {s: 10_000.0 for s in SIGNALS})
    assert all(r.outcome in ("AMBER", "SKIPPED") for r in receipts)
    assert any(r.outcome == "AMBER" for r in receipts)


def test_a_missing_signal_is_loud_not_silent(tmp_path):
    board = SignalBoard(root=str(tmp_path))
    with pytest.raises(ValueError, match="missing from tonight"):
        board.record("2026-09-09", {"dependency_growth": 1.0})
