"""Step 18 (H40) — interface sufficiency and minimum information.

DoD: a planted un-auditable crossing and a planted undeclared-read are
both flagged.
"""

from __future__ import annotations

from adaptive_apex.health.graphs import LineageEvent, MeasuredDependencyGraph
from adaptive_apex.health.interface_questions import (
    NEEDS_CONTRACT_RECORDS, NINE_QUESTIONS, Joint, audit_joint,
    boundary_findings, material_joints)


def test_the_nine_questions_are_the_ruled_nine():
    assert len(NINE_QUESTIONS) == 9
    assert "auditable" in NINE_QUESTIONS
    assert "safely terminable" in NINE_QUESTIONS


def test_material_joints_derive_from_measured_edges():
    graph = MeasuredDependencyGraph([
        LineageEvent(1, "producer.a", "write", "fact_x"),
        LineageEvent(2, "consumer.b", "read", "fact_x"),
    ])
    joints = material_joints(graph)
    assert joints == [Joint("producer.a", "consumer.b", "fact_x")]


def test_dod_planted_unauditable_crossing_is_flagged():
    """A consumer read with NO recorded producer write: 'auditable' and
    'replayable' both go AMBER — the crossing cannot be reconstructed."""
    graph = MeasuredDependencyGraph([
        LineageEvent(2, "consumer.b", "read", "fact_ghost"),
    ])
    receipts = audit_joint("2026-09-09",
                           Joint("producer.a", "consumer.b", "fact_ghost"),
                           graph)
    by_q = {r.question_id.rsplit(".", 1)[1]: r for r in receipts}
    assert by_q["auditable"].outcome == "AMBER"
    assert "UN-AUDITABLE" in by_q["auditable"].detail
    assert by_q["replayable"].outcome == "AMBER"
    assert by_q["information_sendable"].outcome == "AMBER"


def test_healthy_joint_answers_four_and_names_the_missing_five():
    graph = MeasuredDependencyGraph([
        LineageEvent(1, "producer.a", "write", "fact_x"),
        LineageEvent(2, "consumer.b", "read", "fact_x"),
    ])
    receipts = audit_joint("2026-09-09",
                           Joint("producer.a", "consumer.b", "fact_x"),
                           graph)
    assert len(receipts) == 9
    outcomes = {r.question_id.rsplit(".", 1)[1]: r.outcome for r in receipts}
    assert outcomes["auditable"] == "GREEN"
    assert outcomes["replayable"] == "GREEN"
    skipped = [q for q, o in outcomes.items() if o == "SKIPPED"]
    assert len(skipped) == len(NEEDS_CONTRACT_RECORDS)
    # Every skip NAMES its missing input — none may pass unmeasured.
    for r in receipts:
        if r.outcome == "SKIPPED":
            assert "waiting on" in r.detail


def test_dod_planted_undeclared_read_is_a_knowledge_boundary_violation():
    graph = MeasuredDependencyGraph([
        LineageEvent(1, "task.sneaky", "read", "held_out_flag"),
        LineageEvent(1, "task.sneaky", "read", "targeting_table"),
    ])
    receipts, findings = boundary_findings(
        "2026-09-09", graph,
        declared_needs={"task.sneaky": {"targeting_table"}})
    kbv = [f for f in findings
           if "KNOWLEDGE BOUNDARY VIOLATION" in f.symptom]
    assert len(kbv) == 1
    assert kbv[0].gap_class == "G3"
    assert "held_out_flag" in kbv[0].symptom
    assert all(r.outcome in ("GREEN", "AMBER") for r in receipts)


def test_declared_need_with_no_read_is_an_information_sufficiency_gap():
    graph = MeasuredDependencyGraph([
        LineageEvent(1, "task.blind", "read", "fact_a"),
    ])
    _, findings = boundary_findings(
        "2026-09-09", graph,
        declared_needs={"task.blind": {"fact_a", "fact_it_never_reads"}})
    gaps = [f for f in findings
            if "INFORMATION SUFFICIENCY GAP" in f.symptom]
    assert len(gaps) == 1
    assert gaps[0].gap_class == "G3"
    assert gaps[0].decision["choice"] == "connect"


def test_undeclared_task_is_counted_not_judged():
    """A task with NO declaration on file must not be guessed into a
    violation — absence of declaration is absence of evidence."""
    graph = MeasuredDependencyGraph([
        LineageEvent(1, "task.undeclared", "read", "fact_a"),
    ])
    receipts, findings = boundary_findings("2026-09-09", graph,
                                           declared_needs={})
    assert findings == []
    assert "task.undeclared" in receipts[-1].detail
