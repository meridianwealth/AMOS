"""H56–H59 — counterfactual engine, tested rollback, learning revocation,
closure certificates / reopen triggers / safe no-op (v9 build step 27).

THE GAP, NAMED BEFORE THE BUILD (R3): the H38/H39 chain proves a fix's
SYMPTOM went away on a fresh seed — it does not require the fix to have
predicted anything (so nothing could be scored), does not test that the
fix can be undone (so "reversible" was a word, not a property), cannot
revoke a promoted learning (so a wrong lesson propagated forever), and a
finding could only end CLOSED or reopened (so "we chose to do nothing,
and here is why" was unrecordable — the most honest verdict had no
vocabulary). What this mechanism does that the planted checks do not
require: certificates, counterfactual lines, rollback records and
revocations are all first-class records ANY closure path can carry, and
the chain itself is UNTOUCHED — this module wires ON TOP of
``remediation_controller.ChainedOrder.close`` (wire, do not duplicate);
H38a's authority posture is unchanged (orchestrate-only; C and I
diagnostic-only in perpetuity).

REOPEN THRESHOLDS (R1): no new numbers — non-persisting improvement
reuses the maturation-horizon convention, regression reuses the estate's
3-sigma/CUSUM conventions on the finding's own metric (grade A by reuse);
the trigger record cites the convention it reuses by name.

Determinism: ``run_on`` threaded; no clock, no randomness.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from .finding import FindingMalformed
from .materiality import quorum_met
from .remediation_controller import ChainedOrder

# --------------------------------------------------------------------------
# H56 — the counterfactual engine.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Counterfactual:
    """What a material remediation must SAY before it is applied. Every
    line is words a scorer can later compare against what happened; the
    prediction fields make the H60 calibration loop possible."""
    without_change: str
    with_change: str
    best_alternative: str
    downside: str
    other_cause_for_improvement: str
    hidden_regression_risk: str
    predicted_outcome: str          #: scored at close
    prediction_confidence: float    #: 0..1, scored at close (Brier)

    def __post_init__(self):
        for name in ("without_change", "with_change", "best_alternative",
                     "downside", "other_cause_for_improvement",
                     "hidden_regression_risk", "predicted_outcome"):
            if not getattr(self, name).strip():
                raise FindingMalformed(
                    f"counterfactual line {name} may not be blank (H56): "
                    "a fix that cannot say what happens without it cannot "
                    "be scored, only believed")
        if not 0.0 <= self.prediction_confidence <= 1.0:
            raise FindingMalformed("prediction_confidence must be in [0,1]")


def require_counterfactual(cf: Optional[Counterfactual],
                           materiality: str) -> None:
    """M2+ remediations are rejected without their counterfactual lines
    (H56 'material'); M0/M1 may proceed but the absence is recorded by
    the caller, not silently."""
    if materiality in ("M2", "M3", "M4") and cf is None:
        raise FindingMalformed(
            f"a {materiality} remediation without counterfactual lines "
            "is rejected (H56)")


# --------------------------------------------------------------------------
# H57 — tested rollback.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class RollbackRecord:
    """Every reversible material change preserves this. ``tested`` is the
    load-bearing bit: a rollback that has never run is a hope."""
    change_id: str
    previous_state_ref: str
    reason: str
    evidence: Tuple[str, ...]
    authority: str
    expected_result: str
    actual_result: str
    procedure: str
    tested: bool
    test_receipt: str = ""

    def __post_init__(self):
        for name in ("change_id", "previous_state_ref", "reason",
                     "authority", "procedure"):
            if not getattr(self, name).strip():
                raise FindingMalformed(
                    f"rollback record field {name} may not be blank (H57)")
        if self.tested and not self.test_receipt.strip():
            raise FindingMalformed(
                "a rollback claimed TESTED must cite its test receipt "
                "(H57) — an uncited test is a claim, not a record")


def rollback_blocks_quorum(materiality: str,
                           record: Optional[RollbackRecord]) -> Optional[str]:
    """H57's quorum hook: at M2+ an absent or untested rollback is a
    stated quorum failure (plain words, or None when satisfied)."""
    if materiality in ("M0", "M1"):
        return None
    if record is None:
        return (f"{materiality} change carries no rollback record — "
                "quorum unsatisfiable at M2+ (H57)")
    if not record.tested:
        return (f"{materiality} change's rollback is defined but UNTESTED "
                "— does not satisfy quorum at M2+ (H57)")
    return None


# --------------------------------------------------------------------------
# H58 — learning revocation.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class LearningRecord:
    learning_id: str
    learner: str
    lesson: str
    promoted_on: str
    revocable: bool
    propagated_to: Tuple[str, ...] = ()


@dataclass(frozen=True)
class RevocationRecord:
    """The full H58 sequence, as one record. Every field is what WAS
    done, not what should be — this is written after the acts."""
    learning_id: str
    revoked_on: str
    contrary_evidence: str
    propagation_stopped: Tuple[str, ...]
    affected_states: Tuple[str, ...]
    rolled_back_where_safe: Tuple[str, ...]
    marked_invalidated: bool
    why: str
    alternatives_retested: str
    recurrence_prevention: str


def revoke(learning: LearningRecord, *, run_on: str,
           contrary_evidence: str,
           affected_states: Sequence[str],
           rolled_back_where_safe: Sequence[str],
           alternatives_retested: str,
           recurrence_prevention: str) -> RevocationRecord:
    if not learning.revocable:
        raise FindingMalformed(
            f"learning {learning.learning_id} is marked irrevocable — "
            "that is itself an H58 finding (a learner whose updates "
            "cannot be reversed); raise the finding, do not force the "
            "revocation")
    if not contrary_evidence.strip():
        raise FindingMalformed("revocation without contrary evidence is "
                               "deletion, not revocation (H58)")
    return RevocationRecord(
        learning_id=learning.learning_id, revoked_on=run_on,
        contrary_evidence=contrary_evidence,
        propagation_stopped=tuple(learning.propagated_to),
        affected_states=tuple(affected_states),
        rolled_back_where_safe=tuple(rolled_back_where_safe),
        marked_invalidated=True, why=contrary_evidence,
        alternatives_retested=alternatives_retested,
        recurrence_prevention=recurrence_prevention)


def irrevocable_learner_finding_line(learning: LearningRecord) -> Optional[str]:
    """H58's report-card hook: the REVOCABLE column's failing entry."""
    if learning.revocable:
        return None
    return (f"learner {learning.learner}: lesson {learning.learning_id} "
            "cannot be reversed — irrevocable learning is a finding in "
            "itself (H58)")


# --------------------------------------------------------------------------
# H59 — closure certificates, reopen triggers, safe no-op.
# --------------------------------------------------------------------------

CLOSURE_STATES = (
    "VERIFIED_CLOSED", "CONDITIONALLY_CLOSED", "MONITORING", "ESCALATED",
    "UNRESOLVED", "UNKNOWN", "REJECTED_AS_INVALID", "ROLLED_BACK",
    "REOPENED",
)

#: The five ruled DO_NOTHING reasons (H59) — a safe no-op cites exactly
#: one of these, in these words.
DO_NOTHING_REASONS = (
    "insufficient evidence", "undemonstrated benefit",
    "risk over benefit", "unsafe timing", "preferable current state",
)

#: The reopen trigger kinds, each reusing a ratified convention (R1: the
#: convention is cited on the record, no new thresholds introduced here).
REOPEN_TRIGGERS = (
    "contrary_evidence", "non_persisting_improvement", "regression",
    "environment_or_architecture_change", "invalidated_assumption",
)


@dataclass(frozen=True)
class ClosureCertificate:
    finding_id: str
    closure_state: str
    evidence: Tuple[str, ...]
    remediation: str
    verification: str
    adversarial_result: str
    residual_uncertainty: str
    monitoring_condition: str
    reopen_trigger: str          #: one of REOPEN_TRIGGERS + its cited convention
    reopen_convention_cited: str
    #: SAS-§10 landing (2026-09-11, v10 act; obligations ratified addendum
    #: 251, spec-led until here): the inference justification — WHY this
    #: evidence warrants THIS closure, including at M2+ the evidence-
    #: appropriateness line (is this the right KIND of evidence for the
    #: claim). Defaulted for replay of pre-landing records; enforced at
    #: M2+ by close_with_certificate.
    argument: str = ""
    #: SAS-§10: assumptions as first-class enumerated items, never prose.
    assumptions: tuple = ()

    def __post_init__(self):
        if self.closure_state not in CLOSURE_STATES:
            raise FindingMalformed(
                f"closure state {self.closure_state!r} not in "
                f"{CLOSURE_STATES} (H59)")
        if self.reopen_trigger not in REOPEN_TRIGGERS:
            raise FindingMalformed(
                f"reopen trigger {self.reopen_trigger!r} not in "
                f"{REOPEN_TRIGGERS}")
        for name in ("remediation", "verification", "adversarial_result",
                     "residual_uncertainty", "monitoring_condition",
                     "reopen_convention_cited"):
            if not getattr(self, name).strip():
                raise FindingMalformed(
                    f"certificate field {name} may not be blank (H59): "
                    "closure without the full certificate is FALSE-CLOSED")
        if not self.evidence:
            raise FindingMalformed("certificate needs evidence lines")


@dataclass(frozen=True)
class DoNothingDecision:
    """H59's safe no-op: an explicit recorded decision, never an absence."""
    finding_id: str
    decided_on: str
    reason: str
    detail: str

    def __post_init__(self):
        if self.reason not in DO_NOTHING_REASONS:
            raise FindingMalformed(
                f"DO_NOTHING reason {self.reason!r} must be one of "
                f"{DO_NOTHING_REASONS} (H59) — a reason outside the "
                "ruled five is a new ruling, not a habit")
        if not self.detail.strip():
            raise FindingMalformed("DO_NOTHING carries its reasoning in "
                                   "plain words, never bare")


def close_with_certificate(order: ChainedOrder, run_on: str, *,
                           certificate: Optional[ClosureCertificate],
                           counterfactual: Optional[Counterfactual],
                           materiality: str,
                           reprobe: Callable[[int], bool],
                           fresh_seed: int,
                           class_chart_position: str,
                           planted_reprobe: Optional[Callable[[], bool]] = None,
                           ):
    """H59 layered over H39 (wire, do not duplicate): the v8 chain's
    ``close`` runs UNCHANGED underneath — fresh-seed re-probe, planted
    re-probe, recurrence risk — and this wrapper refuses to reach it
    without the certificate and (at M2+) the counterfactual. Returns
    (final_state, receipts, scored_prediction_note).

    A close attempted without a certificate returns ``FALSE_CLOSED``
    without touching the chain — the order stays wherever it was, and
    the caller's next honest move is to write the certificate or record
    a DoNothingDecision.
    """
    if certificate is None:
        return ("FALSE_CLOSED", [],
                "closure without certificate is FALSE-CLOSED (H59); "
                "the chain was not consulted")
    if materiality in ("M2", "M3", "M4") and not certificate.argument.strip():
        return ("FALSE_CLOSED", [],
                f"a {materiality} closure without its argument line — WHY "
                "this evidence warrants this closure, and whether it is "
                "the right KIND of evidence — is FALSE-CLOSED (SAS-§10, "
                "landed 2026-09-11); the chain was not consulted")
    require_counterfactual(counterfactual, materiality)
    kwargs = dict(reprobe=reprobe, fresh_seed=fresh_seed,
                  class_chart_position=class_chart_position)
    if planted_reprobe is not None:
        kwargs["planted_reprobe"] = planted_reprobe
    final, receipts = order.close(run_on, **kwargs)
    note = ""
    if counterfactual is not None:
        outcome_matched = final == "CLOSED"
        note = (f"prediction '{counterfactual.predicted_outcome}' at "
                f"confidence {counterfactual.prediction_confidence:.2f} "
                f"scored against outcome {final}: Brier "
                f"{(counterfactual.prediction_confidence - (1.0 if outcome_matched else 0.0)) ** 2:.3f} "
                "(H56 scored at close; H60 tracks the calibration)")
    return (final, receipts, note)


def evaluate_reopen(certificate: ClosureCertificate, *,
                    contrary_evidence: str = "",
                    improvement_persisted: Optional[bool] = None,
                    regression_alarm: bool = False,
                    environment_changed: bool = False,
                    assumption_invalidated: str = "") -> Optional[str]:
    """Fires the certificate's reopen trigger. Returns the reopen reason
    in plain words, or None. Threshold-free by design: the CALLER brings
    the alarm from the ratified convention the certificate cites (CUSUM/
    3-sigma for regression; the maturation horizon for persistence)."""
    if contrary_evidence.strip():
        return f"REOPENED: contrary evidence — {contrary_evidence}"
    if improvement_persisted is False:
        return ("REOPENED: improvement did not persist past the "
                f"cited horizon ({certificate.reopen_convention_cited})")
    if regression_alarm:
        return ("REOPENED: regression alarm from "
                f"{certificate.reopen_convention_cited}")
    if environment_changed:
        return "REOPENED: material environment or architecture change"
    if assumption_invalidated.strip():
        return f"REOPENED: assumption invalidated — {assumption_invalidated}"
    return None
