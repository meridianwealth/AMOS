"""Step 27 planted worlds — H56 counterfactuals, H57 tested rollback,
H58 learning revocation, H59 closure certificates / reopen / safe no-op.

DoD pinned here: a planted fix without counterfactual lines is rejected;
an untested rollback blocks M2 quorum; a planted invalidated learning is
revoked with propagation stopped; a closure without certificate is
FALSE-CLOSED; a reopen trigger fires on planted regression.
"""

from __future__ import annotations

import pytest

from adaptive_apex.health.finding import FindingMalformed
from adaptive_apex.health.remediation_controller import CHAIN, ChainedOrder
from adaptive_apex.health.remediation_v9 import (
    ClosureCertificate, Counterfactual, DoNothingDecision, LearningRecord,
    RollbackRecord, close_with_certificate, evaluate_reopen,
    irrevocable_learner_finding_line, require_counterfactual,
    revoke, rollback_blocks_quorum)


def _cf(confidence=0.8):
    return Counterfactual(
        without_change="the stall recurs within a week",
        with_change="the stall clears and stays clear",
        best_alternative="restart the loop daily (masks, does not fix)",
        downside="locator regeneration adds one commit-hook second",
        other_cause_for_improvement="a quiet week could mimic the fix",
        hidden_regression_risk="hook failure would block commits",
        predicted_outcome="fresh-seed re-probe green at close",
        prediction_confidence=confidence)


def _cert(state="VERIFIED_CLOSED"):
    # 2026-09-11 (v10 act, addendum 252): the ratified SAS-§10 landing
    # made the argument line mandatory at M2+ — this helper's planted
    # certificates gain it, per the pin-follows-the-ruled-spec precedent.
    return ClosureCertificate(
        finding_id="F-1", closure_state=state,
        evidence=("failing test green", "pinning green"),
        remediation="regenerate locator at HEAD",
        verification="fresh-seed re-probe + planted-class re-probe",
        adversarial_result="judge challenge STANDS on independent path",
        residual_uncertainty="one venue's records unprobed",
        monitoring_condition="stall alarm on the same queue",
        reopen_trigger="regression",
        reopen_convention_cited="H8 3-sigma control limits on queue age",
        argument="fresh-seed replay is the right evidence KIND for a "
                 "determinism claim; the independent challenge held",
        assumptions=("lineage records complete for the window",))


def _walked_order():
    o = ChainedOrder("WO-9", fix_class="D", finding_class="stale_locator",
                     original_seed=42)
    for state in CHAIN[1:]:
        o.advance(state, evidence=f"planted evidence for {state}",
                  applied_via=("owner_page_D"
                               if state == "REMEDIATION_APPLIED"
                               else None))
    return o


# ---- H56 ------------------------------------------------------------------

def test_dod_material_fix_without_counterfactual_is_rejected():
    with pytest.raises(FindingMalformed, match="H56"):
        require_counterfactual(None, "M2")
    require_counterfactual(None, "M1")   # sub-material may proceed


def test_counterfactual_with_blank_line_is_malformed():
    with pytest.raises(FindingMalformed, match="downside"):
        Counterfactual(
            without_change="a", with_change="b", best_alternative="c",
            downside="  ", other_cause_for_improvement="d",
            hidden_regression_risk="e", predicted_outcome="f",
            prediction_confidence=0.5)


# ---- H57 ------------------------------------------------------------------

def _rollback(tested):
    return RollbackRecord(
        change_id="CH-1", previous_state_ref="git 322918a",
        reason="fix stale locator", evidence=("diff",),
        authority="owner", expected_result="clean revert",
        actual_result="reverted in sandbox" if tested else "",
        procedure="git revert CH-1",
        tested=tested, test_receipt="ATTESTED row" if tested else "")


def test_dod_untested_rollback_blocks_m2_quorum():
    line = rollback_blocks_quorum("M2", _rollback(tested=False))
    assert line is not None and "UNTESTED" in line
    assert rollback_blocks_quorum("M2", _rollback(tested=True)) is None
    assert rollback_blocks_quorum("M1", None) is None
    assert rollback_blocks_quorum("M3", None) is not None


def test_tested_claim_without_receipt_is_malformed():
    with pytest.raises(FindingMalformed, match="test receipt"):
        RollbackRecord(
            change_id="CH-2", previous_state_ref="x", reason="r",
            evidence=(), authority="a", expected_result="e",
            actual_result="", procedure="p", tested=True, test_receipt="")


# ---- H58 ------------------------------------------------------------------

def test_dod_invalidated_learning_is_revoked_with_propagation_stopped():
    learning = LearningRecord(
        learning_id="L-1", learner="spawn learner",
        lesson="family X spawns best at 4h", promoted_on="2026-09-01",
        revocable=True,
        propagated_to=("spawn defaults", "family conventions"))
    rec = revoke(learning, run_on="2026-09-09",
                 contrary_evidence="matured N=25 shows the 4h edge was "
                 "a regime artefact",
                 affected_states=["spawn defaults table"],
                 rolled_back_where_safe=["spawn defaults table"],
                 alternatives_retested="1d and 4h re-scored on matured set",
                 recurrence_prevention="lesson class gains a regime "
                 "stamp requirement")
    assert rec.propagation_stopped == ("spawn defaults",
                                       "family conventions")
    assert rec.marked_invalidated


def test_irrevocable_learning_is_a_finding_not_a_forced_revocation():
    learning = LearningRecord(
        learning_id="L-2", learner="ranker", lesson="x",
        promoted_on="2026-09-01", revocable=False)
    with pytest.raises(FindingMalformed, match="irrevocable"):
        revoke(learning, run_on="2026-09-09", contrary_evidence="e",
               affected_states=[], rolled_back_where_safe=[],
               alternatives_retested="n/a", recurrence_prevention="n/a")
    line = irrevocable_learner_finding_line(learning)
    assert line is not None and "H58" in line


# ---- H59 ------------------------------------------------------------------

def test_dod_closure_without_certificate_is_false_closed():
    order = _walked_order()
    final, receipts, note = close_with_certificate(
        order, "2026-09-09", certificate=None, counterfactual=_cf(),
        materiality="M2", reprobe=lambda seed: True, fresh_seed=777,
        class_chart_position="1 in window (limit 3)")
    assert final == "FALSE_CLOSED"
    assert order.state == CHAIN[-1]     # the chain was never consulted
    assert "FALSE-CLOSED" in note


def test_certified_close_runs_the_v8_chain_and_scores_the_prediction():
    order = _walked_order()
    final, receipts, note = close_with_certificate(
        order, "2026-09-09", certificate=_cert(),
        counterfactual=_cf(confidence=0.8), materiality="M2",
        reprobe=lambda seed: True, fresh_seed=777,
        class_chart_position="1 in window (limit 3)")
    assert final == "CLOSED" and order.state == "CLOSED"
    assert "Brier 0.040" in note


def test_false_closure_still_caught_underneath_the_certificate():
    """The v8 overfitted-fix world must survive the wrapper: certificate
    present, but the re-probe greens only on the memorised seed."""
    order = _walked_order()
    final, receipts, note = close_with_certificate(
        order, "2026-09-09", certificate=_cert(),
        counterfactual=_cf(), materiality="M2",
        reprobe=lambda seed: seed == 42, fresh_seed=777,
        class_chart_position="1 in window (limit 3)")
    assert final == "FALSE_CLOSED_CAUGHT"
    assert order.state == "ROOT_CAUSE_ESTABLISHED"


def test_certificate_field_vocabularies_are_closed():
    with pytest.raises(FindingMalformed, match="closure state"):
        _cert(state="DONE")
    with pytest.raises(FindingMalformed, match="reopen trigger"):
        ClosureCertificate(
            finding_id="F", closure_state="MONITORING", evidence=("e",),
            remediation="r", verification="v", adversarial_result="a",
            residual_uncertainty="u", monitoring_condition="m",
            reopen_trigger="bad_vibes", reopen_convention_cited="c")


def test_dod_reopen_trigger_fires_on_planted_regression():
    reason = evaluate_reopen(_cert(), regression_alarm=True)
    assert reason is not None and "REOPENED: regression" in reason
    assert "3-sigma" in reason
    assert evaluate_reopen(_cert()) is None


def test_reopen_fires_on_non_persisting_improvement_and_contrary():
    assert "did not persist" in evaluate_reopen(
        _cert(), improvement_persisted=False)
    assert "contrary evidence" in evaluate_reopen(
        _cert(), contrary_evidence="fault seen again on 2026-09-12")


def test_do_nothing_is_explicit_and_reasoned():
    d = DoNothingDecision(finding_id="F-1", decided_on="2026-09-09",
                          reason="risk over benefit",
                          detail="the fix touches the money path for an "
                          "M1 nuisance")
    assert d.reason == "risk over benefit"
    with pytest.raises(FindingMalformed, match="ruled five"):
        DoNothingDecision(finding_id="F-1", decided_on="2026-09-09",
                          reason="too busy", detail="x")
