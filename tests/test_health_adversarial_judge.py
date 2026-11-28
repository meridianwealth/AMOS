"""Step 26 planted worlds — H54 three-loop confirmation + disagreement
objects, H55 the adversarial judge.

DoD pinned here: a planted wrong diagnosis with plausible evidence is
overturned by the judge; a planted forward/reverse conflict yields a
disagreement object, not a forced verdict.
"""

from __future__ import annotations

import pytest

from adaptive_apex.health.adversarial_judge import (
    ChallengeResult, CompetingHypothesis, Conclusion, DisagreementObject,
    JudgeVindicationLedger, LoopReading, challenge,
    sole_authority_violation, three_loop)
from adaptive_apex.health.finding import FindingMalformed
from adaptive_apex.health.materiality import EvidenceRef


def _ev(label, n, adversarial=False):
    return EvidenceRef(label=label, source_path=f"s{n}", code_path=f"c{n}",
                       model_id=f"m{n}", assumption_set=f"a{n}",
                       data_root=f"d{n}", transform_chain=f"t{n}",
                       adversarial=adversarial)


def _conclusion():
    return Conclusion(
        conclusion_id="D-1", kind="diagnosis",
        text="the stall is caused by a stale locator",
        proposer="CORRECT checker",
        proposer_evidence=(_ev("proposer", 1),))


# ---- H55 ------------------------------------------------------------------

def test_dod_planted_wrong_diagnosis_is_overturned_by_the_judge():
    """H55a amended DoD (2026-09-11, addendum 254 — pin follows the
    ruled spec): the overturn now requires a COMPETING HYPOTHESIS with
    its own evidence path, never a bare objection."""
    result = challenge(
        _conclusion(),
        challenger_evidence=[_ev("judge", 2, adversarial=True)],
        disconfirming=["locator regenerated at HEAD; stall persists on "
                       "fresh-seed replay"],
        hypothesis=CompetingHypothesis(
            alternative_cause="the stall is queue-side backpressure, "
                              "not the locator",
            evidence=(_ev("judge", 2, adversarial=True),),
            disconfirming_lines=("queue drained -> stall clears with "
                                 "the locator untouched",)))
    assert result.verdict == "OVERTURNED"
    assert "backpressure" in result.detail
    assert not result.grants_challenged_status


def test_challenge_sharing_the_proposers_evidence_path_is_refused():
    """Same data root as the proposer: NOT_INDEPENDENT — neither
    confirmation nor exoneration, and the sim's constraint leg exists to
    show this clause is load-bearing."""
    shared = EvidenceRef(label="judge", source_path="s9", code_path="c9",
                         model_id="m9", assumption_set="a9",
                         data_root="d1", transform_chain="t9")
    result = challenge(_conclusion(), [shared], disconfirming=["x"])
    assert result.verdict == "NOT_INDEPENDENT"
    assert "data_root" in result.independence_shared


def test_surviving_independent_challenge_stands_toward_challenged_level():
    # H55a: survival credit requires a GENUINE competing hypothesis;
    # the certificate names what was defeated.
    result = challenge(
        _conclusion(), [_ev("judge", 2)], disconfirming=[],
        hypothesis=CompetingHypothesis(
            alternative_cause="queue-side backpressure",
            evidence=(_ev("judge", 2),)))
    assert result.verdict == "STANDS"
    assert "VERIFIED_AND_CHALLENGED" in result.detail
    assert result.defeated_hypothesis == "queue-side backpressure"
    assert result.grants_challenged_status


def test_dod_token_objection_moves_no_status():
    """H55a amended DoD: a challenge with no competing hypothesis is a
    TOKEN OBJECTION — it can neither overturn nor grant CHALLENGED."""
    result = challenge(_conclusion(), [_ev("judge", 2)],
                       disconfirming=["I object"])
    assert result.verdict == "TOKEN_OBJECTION"
    assert not result.grants_challenged_status


def test_hypothesis_argued_from_the_proposers_evidence_is_refused():
    shared = EvidenceRef(label="hyp", source_path="s9", code_path="c9",
                         model_id="m9", assumption_set="a9",
                         data_root="d1", transform_chain="t9")
    result = challenge(
        _conclusion(), [_ev("judge", 2)], disconfirming=[],
        hypothesis=CompetingHypothesis(alternative_cause="alt",
                                       evidence=(shared,)))
    assert result.verdict == "NOT_INDEPENDENT"
    assert "same blind spot" in result.detail


def test_dod_zero_vindication_judge_cannot_grant_challenged(tmp_path):
    """H55a(b): H12 applied to the challenger — a judge with zero
    lifetime vindicated challenges is denied CHALLENGED-granting
    authority; one vindicated challenge earns it."""
    led = JudgeVindicationLedger(root=str(tmp_path))
    ok, words = led.can_grant_challenged("kernel_judge")
    assert not ok and "zero lifetime" in words
    led.record(run_on="2026-09-11", judge="kernel_judge",
               conclusion_id="D-1", verdict="OVERTURNED",
               hypothesis="backpressure", vindicated=None)
    assert not led.can_grant_challenged("kernel_judge")[0]
    led.record(run_on="2026-09-12", judge="kernel_judge",
               conclusion_id="D-1", verdict="OVERTURNED",
               hypothesis="backpressure", vindicated=True)
    ok2, words2 = led.can_grant_challenged("kernel_judge")
    assert ok2 and "1 vindicated" in words2


def test_break_first_mixed_set_cannot_launder_shared_path_disconfirmation():
    """Found attacking this act's own build: a challenger with one
    independent AND one shared path must not overturn on disconfirmation
    sourced from the shared one. Pinned so the hole stays closed."""
    shared = EvidenceRef(label="shared_path", source_path="s9",
                         code_path="c9", model_id="m9",
                         assumption_set="a9", data_root="d1",
                         transform_chain="t9")
    indep = _ev("indep_path", 3, adversarial=True)
    result = challenge(_conclusion(), [shared, indep],
                       disconfirming=["claimed contradiction"],
                       disconfirming_via=["shared_path"])
    assert result.verdict == "NOT_INDEPENDENT"
    assert "launder" in result.detail
    result2 = challenge(_conclusion(), [shared, indep],
                        disconfirming=["claimed contradiction"],
                        disconfirming_via=["indep_path"],
                        hypothesis=CompetingHypothesis(
                            alternative_cause="alt cause",
                            evidence=(indep,)))
    assert result2.verdict == "OVERTURNED"


def test_challenge_without_evidence_is_an_opinion_and_malformed():
    with pytest.raises(FindingMalformed, match="opinion"):
        challenge(_conclusion(), [], disconfirming=[])


def test_hypothesis_without_cause_or_evidence_is_malformed():
    with pytest.raises(FindingMalformed, match="token objection"):
        CompetingHypothesis(alternative_cause="  ",
                            evidence=(_ev("x", 5),))
    with pytest.raises(FindingMalformed, match="OWN evidence"):
        CompetingHypothesis(alternative_cause="alt", evidence=())


def test_sole_authority_rule():
    v = sole_authority_violation("learner_X", ["learner_X"])
    assert v is not None and "sole" in v
    assert sole_authority_violation("learner_X",
                                    ["learner_X", "judge"]) is None


# ---- H54 ------------------------------------------------------------------

def test_dod_forward_reverse_conflict_yields_disagreement_object():
    verdict, obj = three_loop(
        _conclusion(),
        readings=[
            LoopReading("forward", supports=True,
                        claims="mechanism implies the stall",
                        evidence_source="loop traces",
                        assumptions=("traces complete",)),
            LoopReading("reverse", supports=False,
                        claims="reconstructed outcome contradicts it",
                        evidence_source="paper ledger",
                        assumptions=("ledger rows complete",)),
        ],
        materiality="M3")
    assert verdict == "DISAGREEMENT"
    assert isinstance(obj, DisagreementObject)
    assert len(obj.conflicting_claims) == 2
    assert obj.highest_information_test
    assert "different evidence" in obj.likely_cause_of_disagreement


def test_unanimous_loops_confirm_with_no_object():
    verdict, obj = three_loop(
        _conclusion(),
        readings=[
            LoopReading("forward", True, "ok", "traces"),
            LoopReading("reverse", True, "ok", "ledger"),
            LoopReading("adversarial", True, "held", "judge path"),
        ],
        materiality="M2")
    assert verdict == "CONFIRMED" and obj is None


def test_one_loop_agreeing_with_itself_is_refused():
    with pytest.raises(FindingMalformed, match="two distinct loops"):
        three_loop(_conclusion(),
                   readings=[LoopReading("forward", True, "a", "s"),
                             LoopReading("forward", True, "b", "s")],
                   materiality="M2")


def test_disagreement_object_without_test_line_is_malformed():
    with pytest.raises(FindingMalformed, match="highest-information"):
        DisagreementObject(
            conclusion_id="D-1", conflicting_claims=("a", "b"),
            evidence_sources=("s1", "s2"), assumptions=(),
            likely_cause_of_disagreement="x",
            highest_information_test="  ",
            materiality="M2", authority="owner", safe_state="hold")
