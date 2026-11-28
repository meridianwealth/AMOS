"""The gate run is written down — H1, closed 2026-08-08.

These tests exist because of a question that could not be answered: the M14
gate reported `PER-SCENARIO FLOOR: 2 scenario(s) below 60%` and nothing on disk
said which two. The IDs were computed by the ported scorer and formatted away,
and the only durable record naming them was hand-written ledger prose.

So the load-bearing test here is not "a file was written". It is
`test_failing_scenario_ids_are_recoverable_from_the_artifact`.
"""
import json

import numpy as np
import pytest

from adaptive_apex.scenarios.apex_gate import evaluate_apex_gate
from adaptive_apex.scenarios.gate_artifact import (
    ARTIFACT_SCHEMA, artifact_path, gate_run_artifact, write_gate_run_artifact)
from adaptive_apex.scenarios.gate_scorer import (
    PER_SCENARIO_FLOOR, score_scenario)

SEED = 46
RUN_DATE = "2026-08-08"


def _rows(spec):
    """spec: {family: [passed, ...]} -> scored results. Mirrors test_apex_gate."""
    out = []
    for family, verdicts in spec.items():
        for i, passed in enumerate(verdicts, start=1):
            out.append(score_scenario([{
                "scenario_id": f"{family}-{i}",
                "family_id": family,
                "class1": False, "class2": False,
                "class3": not passed, "class4_fatal": False, "class5": False,
                "refusal_reason": None,
            }]))
    return out


P, F = True, False


def _gate(spec):
    return evaluate_apex_gate(_rows(spec), rng=np.random.default_rng(SEED))


# ------------------------------------------------------------ the H1 closure

def test_failing_scenario_ids_are_recoverable_from_the_artifact(tmp_path):
    """**The test this file exists for.**

    E2-3 and E2-4 below the floor, exactly as the real gate has them. Both must
    be recoverable from the file WITHOUT re-running the harness — which is the
    thing that was impossible on 2026-08-08.
    """
    g = _gate({"E2": [P, P, F, F], "F1": [P, P, P, P]})
    path = write_gate_run_artifact(g, run_date=RUN_DATE, root=tmp_path)

    read_back = json.loads(path.read_text(encoding="utf-8"))

    assert read_back["floor"]["below"] == ["E2-3", "E2-4"]
    assert read_back["floor"]["threshold"] == PER_SCENARIO_FLOOR
    assert any("E2-3, E2-4" in r for r in read_back["gate"]["reasons"]), (
        "the floor reason must NAME the scenarios, not just count them — "
        "the count alone is what made this unanswerable")


def test_the_oracle_detail_travels_with_the_verdict(tmp_path):
    """A verdict and a class cannot distinguish a guard rail from a real check.

    E2-3 failed for a dozen addenda at `e2_3_oracle`'s bucket guard while the
    ledger described the substantive branch. Both are Class 3 FAILs at rate
    0.0; only the detail string tells them apart.
    """
    class _Oracle:
        passed, failure_class = False, 3
        detail = "one spread figure (80bp) applied across all time buckets"

    class _Outcome:
        scenario_id, family_id = "E2-3", "E2"
        oracle, failure_class = _Oracle(), 3
        substantive, mechanism = False, "REAL RuntimePipeline at two UTC hours"

    g = _gate({"E2": [P, P, F, F]})
    doc = gate_run_artifact(g, [_Outcome()], run_date=RUN_DATE)

    e2_3 = next(s for s in doc["scenarios"] if s["scenario_id"] == "E2-3")
    assert e2_3["oracle_detail"].startswith("one spread figure")
    assert e2_3["oracle_failure_class"] == 3
    assert e2_3["substantive"] is False


def test_every_scored_scenario_appears_with_its_rate_and_verdict(tmp_path):
    g = _gate({"E2": [P, P, F, F], "F1": [P, P, P, P]})
    doc = gate_run_artifact(g, run_date=RUN_DATE)

    assert len(doc["scenarios"]) == g.nominal_n == 8
    for s in doc["scenarios"]:
        assert set(s) >= {"scenario_id", "family_id", "n_runs", "rate",
                          "verdict", "failing_classes", "below_floor",
                          "oracle_detail"}
    failed = [s for s in doc["scenarios"] if s["verdict"] == "FAIL"]
    assert [s["rate"] for s in failed] == [0.0, 0.0]
    assert all(s["below_floor"] for s in failed)


def test_the_aggregate_block_carries_every_criterion(tmp_path):
    """Nothing that decides the verdict may live only in stdout."""
    g = _gate({"E2": [P, P, F, F], "F1": [P, P, P, P]})
    doc = gate_run_artifact(g, run_date=RUN_DATE)

    assert doc["gate"]["passed"] is g.passed
    assert doc["gate"]["nominal_n"] == g.nominal_n
    assert doc["gate"]["effective_n"] == g.effective_n
    assert doc["gate"]["icc_criterion"] == g.icc
    assert doc["gate"]["icc_measured"] == g.measured_icc
    assert doc["gate"]["lower_bound"] == g.lower_bound
    assert doc["gate"]["class1_occurrences"] == g.class1_occurrences
    assert doc["schema"] == ARTIFACT_SCHEMA
    assert doc["run_date"] == RUN_DATE


def test_a_new_run_gets_a_new_file_rather_than_overwriting(tmp_path):
    """`artifacts/` is append-only. Overwriting a verdict destroys the
    comparison that makes a CHANGE in the verdict visible."""
    g = _gate({"F1": [P, P, P, P]})
    first = write_gate_run_artifact(g, run_date="2026-08-08", root=tmp_path)
    second = write_gate_run_artifact(g, run_date="2026-08-09", root=tmp_path)

    assert first != second
    assert first.exists() and second.exists()
    assert artifact_path("2026-08-08", root=tmp_path) == first


def test_no_wall_clock_is_read(tmp_path):
    """The run date is a parameter with no default, per the determinism rule.

    Calling without one must raise rather than reach for `date.today()`.
    """
    g = _gate({"F1": [P, P, P, P]})
    with pytest.raises(TypeError):
        write_gate_run_artifact(g, root=tmp_path)


def test_the_declines_block_reports_the_backlog_without_scoring_it():
    """The artifact carried the 77 scored and nothing about the 99 declined, so
    a reader saw the rate but not the size of what it was computed over.

    The block is REPORTED, never scored: no criterion reads it, and declines
    never reach the scorer. `unclassified` is separated from the rest because a
    reader who saw only `by_kind` would read every decline as a settled
    finding, which is what 79 of them are not.
    """
    from adaptive_apex.scenarios.decline_evidence import DeclineEvidence, Route
    from adaptive_apex.scenarios.gate_artifact import declines_block

    class _O:
        def __init__(self, sid, kind, ev):
            self.scenario_id, self.kind, self.evidence = sid, kind, ev

    block = declines_block([
        _O("A1-1", "RUN", None),
        _O("A1-3", "NOT_INJECTABLE", DeclineEvidence(
            route=Route.SCENARIO_DEFECT, oracle_branch="if x:",
            defect_case="a")),
        _O("C1-1", "NOT_REGISTRABLE", DeclineEvidence(
            route=Route.UNCLASSIFIED, note="never classified")),
        # An outcome that arrived with no evidence at all is bucketed, not
        # skipped — dropping it would hide the thing the block is for.
        _O("C1-2", "NOT_REGISTRABLE", None),
    ])

    assert block["total"] == 3, "RUN must not be counted as a decline"
    assert block["by_kind"] == {"NOT_INJECTABLE": 1, "NOT_REGISTRABLE": 2}
    assert block["by_route"] == {
        "SCENARIO_DEFECT": 1, "UNCLASSIFIED": 1, "NO_EVIDENCE": 1}
    assert block["unclassified"] == ["C1-1", "C1-2"]
