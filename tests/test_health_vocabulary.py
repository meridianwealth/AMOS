"""Step 23 planted worlds — H46 truth hierarchy, H47 claim status, H48
non-events, H49 unknown objects.

DoD pinned here: a claim promoted without its level's evidence is rejected
by the Grounded pass; a planted non-event is correctly classified into one
of the four classes; a SKIP renders as a complete unknown object.
"""

from __future__ import annotations

import pytest

from adaptive_apex.health.checkers.grounded import check_citations
from adaptive_apex.health.finding import FindingMalformed
from adaptive_apex.health.vocabulary import (
    CLAIM_STATUSES, Claim, NonEvent, Promotion, TRUTH_LEVELS, UnknownObject,
    classify_non_event, promotion_failures, scores_as_failure,
    status_for_evidence, truth_rank, unknown_from_skip)


def _claim(level="IMPLEMENTED", status="SUPPORTED", **evidence):
    ev = {"declaration": "vault note", "spec_node": "s1",
          "implementation_path": "adaptive_apex/x.py"}
    ev.update(evidence)
    return Claim(claim_id="C-1", subject="regime estimator",
                 text="the regime estimator exists as code",
                 truth_level=level, status=status, evidence=ev)


# ---- H46 ------------------------------------------------------------------

def test_truth_levels_are_eleven_and_strictly_ordered():
    assert len(TRUTH_LEVELS) == 11
    assert truth_rank("DECLARED") < truth_rank("FUNCTIONING") < \
        truth_rank("VERIFIED_AND_CHALLENGED")


def test_dod_promotion_without_evidence_is_rejected_by_grounded_pass():
    """The DoD case: IMPLEMENTED -> FUNCTIONING with no planted-world pass
    cited. The GROUNDED pass itself must go RED and halt the emitter —
    the promotion travels the hallucination route."""
    promo = Promotion(claim=_claim(), to_level="FUNCTIONING", evidence={})
    verdict = check_citations("planted_emitter", citations=[],
                              resolve=lambda rid: None, promotions=[promo])
    assert verdict.outcome == "RED"
    assert verdict.halted_emitter == "planted_emitter"
    assert any("without" in f and "H46" in f for f in verdict.failures)


def test_promotion_with_every_intermediate_ticket_passes():
    promo = Promotion(
        claim=_claim(), to_level="EXECUTABLE",
        evidence={"lineage_edge": "fact:regime_label",
                  "run_receipt": "ATTESTED 2026-09-09 Q19.A1"})
    assert promotion_failures(promo) == []
    verdict = check_citations("planted_emitter", citations=[],
                              resolve=lambda rid: None, promotions=[promo])
    assert verdict.outcome == "GREEN"


def test_promotion_cannot_skip_a_levels_ticket_by_jumping_two():
    """IMPLEMENTED -> EXECUTABLE citing a run receipt but no lineage edge:
    the skipped CONNECTED rung must be named in the failure."""
    promo = Promotion(claim=_claim(), to_level="EXECUTABLE",
                      evidence={"run_receipt": "ATTESTED row"})
    fails = promotion_failures(promo)
    assert len(fails) == 1 and "CONNECTED" in fails[0]


def test_demotion_is_always_allowed():
    promo = Promotion(claim=_claim(level="FUNCTIONING"),
                      to_level="DECLARED", evidence={})
    assert promotion_failures(promo) == []


# ---- H47 ------------------------------------------------------------------

def test_claim_statuses_are_eleven():
    assert len(CLAIM_STATUSES) == 11


def test_verified_claim_without_evidence_is_malformed():
    with pytest.raises(FindingMalformed, match="UNKNOWN"):
        Claim(claim_id="C-2", subject="x", text="y",
              truth_level="DECLARED", status="VERIFIED", evidence={})


def test_status_floor_absent_incomplete_conflicting():
    assert status_for_evidence(has_evidence=False, complete=False,
                               conflicting=False) == "UNKNOWN"
    assert status_for_evidence(has_evidence=True, complete=False,
                               conflicting=False) == "PARTIALLY_DETERMINED"
    assert status_for_evidence(has_evidence=True, complete=True,
                               conflicting=True) == "CONTRADICTED"


# ---- H48 ------------------------------------------------------------------

def test_dod_planted_non_events_classify_into_all_four_classes():
    assert classify_non_event(had_capability=False, was_authorised=True,
                              was_vetoed=False) == "CANT"
    assert classify_non_event(had_capability=True, was_authorised=True,
                              was_vetoed=False) == "DIDNT"
    assert classify_non_event(had_capability=True, was_authorised=True,
                              was_vetoed=True) == "WASNT_ALLOWED"
    assert classify_non_event(had_capability=None, was_authorised=None,
                              was_vetoed=None) == "UNKNOWN"


def test_veto_wins_over_incapacity_a_block_is_not_a_failure():
    assert classify_non_event(had_capability=False, was_authorised=False,
                              was_vetoed=True) == "WASNT_ALLOWED"
    assert not scores_as_failure("WASNT_ALLOWED")


def test_unknown_never_scores_as_failure_without_a_named_rule():
    assert not scores_as_failure("UNKNOWN")
    assert scores_as_failure("UNKNOWN",
                             absence_is_failure_rule="H37: unmeasured "
                             "stage is not a pass")


def test_non_event_outside_the_four_classes_is_malformed():
    with pytest.raises(FindingMalformed, match="never collapsed"):
        NonEvent(what="trade not placed", classification="FAILED",
                 basis="planted")


# ---- H49 ------------------------------------------------------------------

def test_dod_skip_renders_as_a_complete_unknown_object():
    obj = unknown_from_skip(
        question_id="Q31.C2", detail="registry.jsonl absent in sandbox",
        next_best_test="plant a one-row registry and re-run the probe")
    assert isinstance(obj, UnknownObject)
    assert obj.next_best_test.startswith("plant")
    assert "UNKNOWN" in obj.current_belief
    assert obj.safe_operating_state


def test_unknown_without_next_best_test_is_malformed():
    with pytest.raises(FindingMalformed, match="next-best-test"):
        unknown_from_skip(question_id="Q1", detail="d", next_best_test="  ")
