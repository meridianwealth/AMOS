"""H71 — decision quality apart from outcome (v10 step 32).

THE GAP, NAMED BEFORE THE BUILD (R3): the estate scored OUTCOMES
(verdict maturation, vindication rates) but never the DECISION as made
under point-in-time information — so a wrong call rescued by luck was
never flagged (the sim's B3 class: 51 damage-days of defects that bite
later), and a right call punished by variance looked like failure.
Symmetrically, a no-trade had no vocabulary: a Sharia veto, an empty
opportunity set, and a suppressed signal all collapsed into "nothing
happened". What this mechanism does that the planted checks do not
require: the quadrant and no-action classifications are importable
vocabulary wiring the EXISTING gate ledger and allocator
counterfactuals (H71's own no-new-machinery clause), and correct
no-trades are preserved as positive evidence rows, not absences.

Determinism: pure functions over caller-supplied records.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

from .finding import FindingMalformed
from .vocabulary import NonEvent, classify_non_event

#: The two-axis quadrants (H71). Luck is a finding; unlucky-right is not.
QUADRANTS = (
    "CORRECT_DECISION_GOOD_OUTCOME",
    "WRONG_DECISION_GOOD_OUTCOME",      # luck — still a finding
    "CORRECT_DECISION_ADVERSE_OUTCOME", # variance — not a failure
    "WRONG_DECISION_ADVERSE_OUTCOME",
)

#: The ten no-action classes (H71's ruled list).
NO_ACTION_CLASSES = (
    "no_opportunity", "ineligible", "correctly_rejected", "suppressed",
    "unobservable", "no_coverage", "edge_insufficient_after_costs",
    "risk_limited", "capital", "execution",
)


@dataclass(frozen=True)
class DecisionRecord:
    """A material decision as it was MADE: the point-in-time information
    context is mandatory — judging a decision on information that
    arrived later is hindsight, the exact defect H71 forbids."""
    decision_id: str
    what_was_decided: str
    pit_information: str          #: what was knowable at decision time
    decision_correct_under_pit: bool
    basis: str

    def __post_init__(self):
        if not self.pit_information.strip():
            raise FindingMalformed(
                "a decision judged without its point-in-time information "
                "context is judged by hindsight (H71)")
        if not self.basis.strip():
            raise FindingMalformed("R1: basis never blank")


def classify_outcome(decision: DecisionRecord,
                     outcome_good: bool) -> Tuple[str, Optional[str]]:
    """(quadrant, finding_line). Outcome-only attribution is forbidden:
    the quadrant needs BOTH axes, and two quadrants carry lines the
    outcome alone would never produce — luck is a finding, and
    unlucky-but-right is explicitly not a failure."""
    if decision.decision_correct_under_pit and outcome_good:
        return ("CORRECT_DECISION_GOOD_OUTCOME", None)
    if not decision.decision_correct_under_pit and outcome_good:
        return ("WRONG_DECISION_GOOD_OUTCOME",
                f"LUCK, STILL A FINDING (H71): {decision.decision_id} was "
                f"wrong under its point-in-time information "
                f"({decision.basis}) — the good outcome hides a defect "
                "that bites later; a finding is cut at the decision's "
                "class, not at the outcome's")
    if decision.decision_correct_under_pit and not outcome_good:
        return ("CORRECT_DECISION_ADVERSE_OUTCOME",
                f"NOT A FAILURE (H71): {decision.decision_id} was correct "
                "under point-in-time information; the adverse outcome is "
                "variance and must not demote the decision process")
    return ("WRONG_DECISION_ADVERSE_OUTCOME",
            f"wrong decision, adverse outcome: {decision.decision_id} — "
            "the ordinary finding route applies")


@dataclass(frozen=True)
class NoActionRecord:
    """A classified no-action. A Sharia-prohibited non-trade routes to
    H48's WASNT_ALLOWED and is NEVER a missed opportunity; a CORRECT
    no-trade is preserved as evidence of correct operation — a row, not
    an absence."""
    instance_id: str
    classification: str
    basis: str
    sharia_veto: bool = False

    def __post_init__(self):
        if self.classification not in NO_ACTION_CLASSES:
            raise FindingMalformed(
                f"no-action class {self.classification!r} not in the "
                f"ruled ten (H71): {NO_ACTION_CLASSES}")
        if not self.basis.strip():
            raise FindingMalformed("R1: basis never blank")


def classify_no_action(instance_id: str, classification: str, basis: str,
                       sharia_veto: bool = False,
                       ) -> Tuple[NoActionRecord, Optional[NonEvent],
                                  Optional[str]]:
    """(record, non_event, evidence_line). The Sharia veto ALWAYS wins
    the classification (H48's veto-first order) and produces the
    WASNT_ALLOWED non-event — never a missed opportunity. A
    correctly_rejected no-trade returns a positive evidence line for
    preservation."""
    if sharia_veto:
        record = NoActionRecord(instance_id=instance_id,
                                classification="correctly_rejected",
                                basis=basis, sharia_veto=True)
        return (record,
                NonEvent(what=f"no-trade {instance_id}",
                         classification=classify_non_event(
                             had_capability=True, was_authorised=False,
                             was_vetoed=True),
                         basis=f"Sharia veto: {basis} — never a missed "
                               "opportunity (H71)"),
                f"CORRECT OPERATION EVIDENCE: {instance_id} vetoed by "
                "the screen exactly as ruled")
    record = NoActionRecord(instance_id=instance_id,
                            classification=classification, basis=basis)
    if classification == "correctly_rejected":
        return (record, None,
                f"CORRECT OPERATION EVIDENCE: {instance_id} correctly "
                f"rejected ({basis}) — preserved as evidence, not "
                "flagged (H71)")
    return (record, None, None)
