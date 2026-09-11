"""Step 32 planted worlds — H68 detector-change gate, H71 decision
quality apart from outcome.

DoD: a planted detector change that explains only its inspiring event is
rejected at the gate; a planted lucky outcome classifies as
wrong-decision-good-outcome; a planted correct no-trade is preserved as
evidence, not flagged.
"""

from __future__ import annotations

import pytest

from adaptive_apex.health.decision_quality import (
    DecisionRecord, NO_ACTION_CLASSES, QUADRANTS, classify_no_action,
    classify_outcome)
from adaptive_apex.health.detector_gate import (
    DetectorChange, FIVE_CHECKS, GateEvidence, detector_change_gate)
from adaptive_apex.health.finding import FindingMalformed


def _change():
    return DetectorChange(change_id="DC-1", detector="stall detector",
                          inspiring_event="the 09-08 fabric stall",
                          description="lower the stall threshold to 2 days")


# ---- H68 ------------------------------------------------------------------

def test_dod_change_explaining_only_its_inspiring_event_is_rejected():
    ev = GateEvidence(
        catches_original=(True, "replays the 09-08 stall, fires"),
        holds_on_adjacent=(False, ""),
        quiet_on_non_events=(False, ""),
        prospective_pass=(False, ""),
        alarm_cost_fits=(False, ""))
    v = detector_change_gate(_change(), ev)
    assert not v.adopted
    assert "holds_on_adjacent" in v.failed_checks
    assert "necessary, never" in v.detail


def test_change_passing_all_five_is_adopted_but_not_deployed():
    ev = GateEvidence(
        catches_original=(True, "replay fires"),
        holds_on_adjacent=(True, "3 historical stalls, all caught"),
        quiet_on_non_events=(True, "20 quiet weeks, zero alarms"),
        prospective_pass=(True, "unseen fortnight, 1 catch 0 false"),
        alarm_cost_fits=(True, "projected 2/yr vs budget headroom"))
    v = detector_change_gate(_change(), ev)
    assert v.adopted and v.failed_checks == ()
    assert "does not deploy" in v.detail


def test_claimed_pass_with_blank_basis_is_manufactured_evidence():
    with pytest.raises(FindingMalformed, match="manufactured"):
        GateEvidence(
            catches_original=(True, "  "),
            holds_on_adjacent=(True, "x"),
            quiet_on_non_events=(True, "x"),
            prospective_pass=(True, "x"),
            alarm_cost_fits=(True, "x"))
    assert len(FIVE_CHECKS) == 5


# ---- H71 ------------------------------------------------------------------

def _decision(correct):
    return DecisionRecord(
        decision_id="D-9", what_was_decided="sized the position at 2x",
        pit_information="vol regime read CALM from the label store as of "
                        "the decision bar",
        decision_correct_under_pit=correct,
        basis="the CALM read was itself stale by 3 days at decision time")


def test_dod_lucky_outcome_is_wrong_decision_good_outcome():
    quadrant, line = classify_outcome(_decision(correct=False),
                                      outcome_good=True)
    assert quadrant == "WRONG_DECISION_GOOD_OUTCOME"
    assert line is not None and "LUCK, STILL A FINDING" in line


def test_unlucky_but_right_is_not_a_failure():
    quadrant, line = classify_outcome(_decision(correct=True),
                                      outcome_good=False)
    assert quadrant == "CORRECT_DECISION_ADVERSE_OUTCOME"
    assert "NOT A FAILURE" in line
    assert len(QUADRANTS) == 4


def test_decision_without_pit_context_is_hindsight_and_refused():
    with pytest.raises(FindingMalformed, match="hindsight"):
        DecisionRecord(decision_id="D", what_was_decided="w",
                       pit_information="  ",
                       decision_correct_under_pit=True, basis="b")


def test_dod_correct_no_trade_is_preserved_as_evidence():
    record, non_event, evidence = classify_no_action(
        "NT-1", "correctly_rejected",
        basis="edge below cost floor at decision time")
    assert record.classification == "correctly_rejected"
    assert evidence is not None and "CORRECT OPERATION EVIDENCE" in evidence


def test_sharia_veto_is_never_a_missed_opportunity():
    record, non_event, evidence = classify_no_action(
        "NT-2", "no_opportunity", basis="failed the crypto screen",
        sharia_veto=True)
    assert record.sharia_veto
    assert non_event is not None
    assert non_event.classification == "WASNT_ALLOWED"
    assert "never a missed opportunity" in non_event.basis


def test_no_action_taxonomy_is_closed_at_ten():
    assert len(NO_ACTION_CLASSES) == 10
    with pytest.raises(FindingMalformed, match="ruled ten"):
        classify_no_action("NT-3", "forgot", basis="x")
