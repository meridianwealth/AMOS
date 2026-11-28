"""Step 15 (H34/H35/H36) + step 21 (H43) — the CAPABILITY checker.

DoD, step 15: a planted orphan (implementation with no requirement) and a
planted two-owner function are both flagged and correctly G-classified.
DoD, step 21: the report emits both necessity statuses with evidence
lines; a planted "review required" finding without what-why-how-next-test
is rejected.

Planted worlds only — no estate store is read or written; every store path
is a tmp_path.
"""

from __future__ import annotations

import pytest

from adaptive_apex.health import CHECKERS
from adaptive_apex.health.capability import (
    ASSESSED_COMPONENTS, Capability, CreationGateAnswers, LIFECYCLE_STATUSES,
    SpecRequirement, assess_necessity, capability_receipt, classify_capability,
    derive_inventory, necessity_receipts, ownership_pass, reconcile,
    standing_necessity_lines, write_matrix)
from adaptive_apex.health.finding import (
    DECISION_TAXONOMY, Finding, FindingMalformed, GAP_CLASSES,
    REQUIRED_VERIFICATION)
from adaptive_apex.health.graphs import (
    LineageEvent, MeasuredDependencyGraph, TraceabilityMatrix)
from adaptive_apex.health.work_orders import LENS_WEIGHT


def _cap_finding(**over):
    base = dict(
        finding_id="F-t-CAP-x", run_on="2026-09-09", seed=None,
        component_no=50, component_label="Harness itself",
        loop="CROSS-CUTTING", lens="CAPABILITY", symptom="planted",
        question_ids=["CAP.G8"], evidence=["planted row"],
        likely_cause="planted", fix_class="G",
        safe_change_envelope="nothing",
        verification_required=sorted(REQUIRED_VERIFICATION),
        do_not=["none"], gap_class="G8",
        decision={"choice": "connect", "what": "w", "why": "y",
                  "how": "h", "next_test": "t"})
    base.update(over)
    return Finding(**base)


# ---------------------------------------------------------------------------
# The eighth checker exists and is wired into the shared surfaces.
# ---------------------------------------------------------------------------

def test_capability_is_the_eighth_checker_and_carries_a_lens_weight():
    assert CHECKERS[-1] == "CAPABILITY" and len(CHECKERS) == 8
    assert "CAPABILITY" in LENS_WEIGHT  # severity_of must not KeyError


def test_capability_receipts_can_never_be_red_by_construction():
    """H34: findings are never freezes. The cap is a refusal, not a quiet
    demotion — a caller asking for RED has misunderstood the ruling."""
    with pytest.raises(ValueError, match="never freezes"):
        capability_receipt("2026-09-09", "CAP.x", "RED", "d", "i")
    r = capability_receipt("2026-09-09", "CAP.x", "AMBER", "d", "i")
    assert r.checker == "CAPABILITY" and r.outcome == "AMBER"


# ---------------------------------------------------------------------------
# Step-15 DoD: planted orphan and planted two-owner, flagged, G-classified.
# ---------------------------------------------------------------------------

def test_dod_planted_orphan_is_flagged_and_classified_G8(tmp_path):
    """An implementation with no requirement tracing to it: the inventory
    derives the orphan row, reconcile G8-classifies it, and the finding
    carries a full H43 decision."""
    orphan = Capability(name="adaptive_apex/orphan_module.py",
                        status="current", requirement_refs=[],
                        implementation_refs=["adaptive_apex/orphan_module.py"],
                        owners=[], consumed_by=[])
    assert classify_capability(orphan) == "G8"
    receipts, findings = reconcile("2026-09-09", [orphan])
    assert len(findings) == 1
    f = findings[0]
    assert f.gap_class == "G8" and f.lens == "CAPABILITY"
    assert "orphan" in f.symptom
    assert f.decision["choice"] in DECISION_TAXONOMY
    # The reconcile receipt is AMBER, never RED (H34).
    assert all(r.outcome in ("GREEN", "AMBER") for r in receipts)


def test_dod_planted_two_owner_function_is_flagged_and_classified_G5():
    """Two tasks writing one fact type: measured lineage shows two owners;
    the ownership pass and reconcile both surface it as G5."""
    events = [
        LineageEvent(1, "task.alpha", "write", "shared_fact"),
        LineageEvent(2, "task.beta", "write", "shared_fact"),
        LineageEvent(3, "task.reader", "read", "shared_fact"),
    ]
    graph = MeasuredDependencyGraph(events)
    problems = ownership_pass(graph)
    assert problems == {"shared_fact": ["task.alpha", "task.beta"]}
    receipts, findings = reconcile("2026-09-09", [], graph)
    g5 = [f for f in findings if f.gap_class == "G5"]
    assert len(g5) == 1 and "shared_fact" in g5[0].symptom
    assert "task.alpha" in g5[0].symptom and "task.beta" in g5[0].symptom


def test_unowned_fact_with_readers_is_G5_with_connect_decision():
    graph = MeasuredDependencyGraph(
        [LineageEvent(1, "task.reader", "read", "ghost_fact")])
    _, findings = reconcile("2026-09-09", [], graph)
    assert findings and findings[0].gap_class == "G5"
    assert findings[0].decision["choice"] == "connect"


def test_missing_requirement_derives_a_missing_row_and_G8(tmp_path):
    """A spec requirement no module matches -> status 'missing' -> G8 with
    a 'create' decision that routes through the H36 gate."""
    matrix = TraceabilityMatrix(at_commit="testcommit", repo_root=str(tmp_path))
    inv = derive_inventory(matrix, [SpecRequirement(
        "spec.nonexistent_capability", ("zz_no_such_term",))])
    assert inv[0].status == "missing"
    _, findings = reconcile("2026-09-09", inv)
    assert findings[0].gap_class == "G8"
    assert findings[0].decision["choice"] == "create"
    assert "s27" in findings[0].decision["how"] or "H36" in findings[0].decision["how"]


def test_matrix_is_a_generated_projection(tmp_path):
    cap = Capability(name="x", status="current", requirement_refs=["x"],
                     implementation_refs=["m.py"], owners=["t"],
                     consumed_by=["u"])
    path = write_matrix([cap], root=str(tmp_path))
    import json
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    assert data["rows"][0]["name"] == "x"
    assert tuple(data["statuses"]) == LIFECYCLE_STATUSES
    assert "unheld" in data["unheld_statuses_note"]


# ---------------------------------------------------------------------------
# Record layer: gap class + decision are enforced where the record lives.
# ---------------------------------------------------------------------------

def test_capability_finding_without_gap_class_is_refused():
    with pytest.raises(FindingMalformed, match="gap class"):
        _cap_finding(gap_class=None)


def test_invalid_gap_class_is_refused_on_any_lens():
    with pytest.raises(FindingMalformed, match="G0-G12"):
        _cap_finding(gap_class="G99")


def test_gap_classes_are_the_thirteen_ruled_ones():
    assert set(GAP_CLASSES) == {f"G{i}" for i in range(13)}


# ---------------------------------------------------------------------------
# Step-21 DoD: malformed 'review required' rejected; necessity lines emit.
# ---------------------------------------------------------------------------

def test_dod_bare_review_required_is_rejected():
    """A decision that names no what-why-how-next-test is the malformed
    'review required' shape H43 forbids."""
    with pytest.raises(FindingMalformed, match="review required|missing"):
        _cap_finding(decision=None)
    with pytest.raises(FindingMalformed, match="missing"):
        _cap_finding(decision={"choice": "fix", "what": "review required",
                               "why": "", "how": "", "next_test": ""})
    with pytest.raises(FindingMalformed, match="taxonomy"):
        _cap_finding(decision={"choice": "review required", "what": "w",
                               "why": "y", "how": "h", "next_test": "t"})


def test_dod_both_standing_necessity_lines_emit_with_evidence():
    lines = standing_necessity_lines("2026-09-09")
    assert {ln.component for ln in lines} == set(ASSESSED_COMPONENTS)
    for ln in lines:
        assert ln.status in ("NOT-CURRENTLY-REQUIRED", "FUNCTIONAL-GAP")
        assert ln.evidence, "a necessity line without evidence is a claim"
        if ln.status == "FUNCTIONAL-GAP":
            assert ln.missing_functions, "a gap names its exact functions"
    receipts = necessity_receipts("2026-09-09", lines)
    assert len(receipts) == 2
    assert all(r.outcome in ("GREEN", "AMBER") for r in receipts)
    gap_receipts = [r for r in receipts if r.outcome == "AMBER"]
    for r in gap_receipts:
        assert "missing functions" in r.detail and "build X" in r.detail


def test_necessity_never_says_build_x_without_functions():
    line = assess_necessity("MetaBrain", {"fn_a": "covered_by_a",
                                          "fn_b": None})
    assert line.status == "FUNCTIONAL-GAP"
    assert line.missing_functions == ["fn_b"]
    assert any("fn_a" in e for e in line.evidence)


def test_unknown_assessment_subject_is_refused():
    with pytest.raises(ValueError, match="standing-assessment"):
        assess_necessity("SomeNewBrain", {"f": None})


# ---------------------------------------------------------------------------
# H36: the creation gate refuses incomplete proposals.
# ---------------------------------------------------------------------------

def test_creation_gate_refuses_any_blank_answer():
    full = dict(gap_proven="g", existing_insufficient="e",
                composition_insufficient="c",
                configuration_insufficient="cf",
                interface_change_insufficient="i",
                minimum_capability="m", authority="G", tests="t",
                rollback="r")
    CreationGateAnswers(**full)   # complete: constructs
    for key in full:
        broken = dict(full)
        broken[key] = "  "
        with pytest.raises(FindingMalformed, match="creation gate refused"):
            CreationGateAnswers(**broken)
