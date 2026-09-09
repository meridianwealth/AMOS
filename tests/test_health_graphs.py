"""Build step 2 DoD: a locator generated at HEAD resolves to real files; a
lineage edge appears within one tick of the read that created it."""

import pytest

from adaptive_apex.health.graphs import (
    LineageEvent, LineageRecorder, MeasuredDependencyGraph,
    TraceabilityMatrix)


def test_dod_matrix_scans_real_repo_and_locator_paths_resolve():
    m = TraceabilityMatrix(at_commit="testhead")
    assert "adaptive_apex/health/ledger.py" in m.modules()
    assert m.resolves("adaptive_apex/health/ledger.py")
    assert m.resolves("adaptive_apex/health/ledger.py:HarnessLedger")
    assert not m.resolves("adaptive_apex/health/does_not_exist.py")


def test_matrix_row_maps_node_to_modules_and_tests():
    m = TraceabilityMatrix(at_commit="testhead")
    row = m.row_for("meta.ledger", terms=["health/ledger", "health_ledger"])
    assert "adaptive_apex/health/ledger.py" in row.modules
    assert "tests/test_health_ledger_and_finding.py" in row.tests


def test_matrix_refuses_missing_commit_pin():
    with pytest.raises(ValueError):
        TraceabilityMatrix(at_commit="")


def test_unmatchable_spec_node_is_absent_not_convergent():
    m = TraceabilityMatrix(at_commit="testhead")
    row = m.row_for("nonexistent.node", terms=["zqxwv_no_such_term"])
    assert row.modules == [] and row.tests == []


def test_dod_lineage_edge_appears_within_one_tick(tmp_path):
    rec = LineageRecorder(root=str(tmp_path))
    rec.record_write(tick=1, task="fabric.sentinel", fact_type="anomaly_flags")
    rec.record_read(tick=1, task="fabric.ladder", fact_type="anomaly_flags")
    g = MeasuredDependencyGraph(rec.events())
    assert ("fabric.sentinel", "fabric.ladder") in g.edges


def test_read_before_any_write_creates_no_edge(tmp_path):
    rec = LineageRecorder(root=str(tmp_path))
    rec.record_read(tick=1, task="b", fact_type="f")
    rec.record_write(tick=2, task="a", fact_type="f")
    g = MeasuredDependencyGraph(rec.events())
    assert g.edges == set()


def test_single_writer_breach_is_surfaced():
    events = [LineageEvent(1, "a", "write", "scorecard"),
              LineageEvent(2, "b", "write", "scorecard")]
    g = MeasuredDependencyGraph(events)
    assert g.single_writer_breaches() == {"scorecard": {"a", "b"}}


def test_blast_radius_names_every_reader():
    events = [LineageEvent(1, "gate", "write", "targeting_table"),
              LineageEvent(2, "spawn", "read", "targeting_table"),
              LineageEvent(3, "judge", "read", "targeting_table")]
    g = MeasuredDependencyGraph(events)
    assert g.fact_dependents("targeting_table") == {"spawn", "judge"}


def test_h30_origin_is_the_upstream_member():
    events = [LineageEvent(1, "gate", "write", "verdicts"),
              LineageEvent(2, "spawn", "read", "verdicts"),
              LineageEvent(2, "spawn", "write", "recipes"),
              LineageEvent(3, "judge", "read", "recipes")]
    g = MeasuredDependencyGraph(events)
    assert g.origin_of({"gate", "spawn", "judge"}) == "gate"


def test_sr5_reconciliation_flags_both_directions():
    events = [LineageEvent(1, "a", "write", "f"),
              LineageEvent(1, "b", "read", "f")]
    g = MeasuredDependencyGraph(events)
    rep = g.reconcile_declared([("a", "b"), ("a", "c")])
    assert rep["declared_without_evidence"] == [("a", "c")]
    assert rep["observed_without_declaration"] == []
    rep2 = g.reconcile_declared([])
    assert rep2["observed_without_declaration"] == [("a", "b")]


def test_lineage_event_refuses_unknown_action():
    with pytest.raises(ValueError):
        LineageEvent(1, "a", "mutate", "f")
