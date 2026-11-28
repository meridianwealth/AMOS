"""H46–H49 — the evidence and claim vocabulary layer (v9 build step 23).

THE GAP, NAMED BEFORE THE BUILD (R3): before this module, a claim in the
estate had exactly one axis — it existed in some record or it did not.
"The regime estimator works" and "the regime estimator's module file
parses" were the same kind of sentence; a SKIP receipt said only SKIPPED;
a thing that did not happen had no vocabulary at all beyond absence. The
2026-09-08 vendor-catalogue miss travelled on precisely that flatness: the
capability was DESIGNED, and nothing could say "designed but nothing more."

What this mechanism does that the planted checks do not require: the truth
hierarchy and claim statuses are importable vocabulary for EVERY surface
(the capability inventory adopts truth levels as its existence axis per
H46; H48 classification is mandatory on replay traces and liveness
findings), not just for the three DoD cases; and promotion checking is a
pure function any emitter can call before it speaks, not a monitor that
fires after.

Determinism: no wall clock, no randomness; ``run_on`` threaded by callers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from .finding import FindingMalformed

# --------------------------------------------------------------------------
# H46 — the truth hierarchy.
# --------------------------------------------------------------------------

#: Eleven levels, strictly ordered. No lower level may silently be
#: represented as a higher one; the required-evidence table below is what
#: "silently" means in code.
TRUTH_LEVELS = (
    "DECLARED",                # someone said it should exist
    "DESIGNED",                # a governing spec designs it
    "IMPLEMENTED",             # code exists at a named path
    "CONNECTED",               # a lineage edge shows something reads/writes it
    "EXECUTABLE",              # it has run: a receipt with its name exists
    "OBSERVED",                # its output has been seen in a real record
    "FUNCTIONING",             # planted-world / suite evidence it behaves
    "EFFECTIVE",               # a measured outcome delta, not just behaviour
    "CAUSALLY_EFFECTIVE",      # counterfactual or intervention evidence
    "VERIFIED",                # independently confirmed (H51 independence)
    "VERIFIED_AND_CHALLENGED", # survived an adversarial challenge (H55)
)

#: Evidence KIND required to hold each level (the level's entry ticket).
#: DECLARED needs only the declaration itself. Kinds are deliberately
#: coarse — they name what class of record must be cited, not its content;
#: GROUNDED's existing citation checks verify the record itself is real.
LEVEL_EVIDENCE: Dict[str, str] = {
    "DECLARED": "declaration",
    "DESIGNED": "spec_node",
    "IMPLEMENTED": "implementation_path",
    "CONNECTED": "lineage_edge",
    "EXECUTABLE": "run_receipt",
    "OBSERVED": "output_record",
    "FUNCTIONING": "planted_world_pass",
    "EFFECTIVE": "measured_outcome_delta",
    "CAUSALLY_EFFECTIVE": "counterfactual_or_intervention",
    "VERIFIED": "independent_confirmation",
    "VERIFIED_AND_CHALLENGED": "adversarial_challenge_survived",
}


def truth_rank(level: str) -> int:
    if level not in TRUTH_LEVELS:
        raise FindingMalformed(f"unknown truth level {level!r}; "
                               f"one of {TRUTH_LEVELS}")
    return TRUTH_LEVELS.index(level)


# --------------------------------------------------------------------------
# H47 — claim statuses.
# --------------------------------------------------------------------------

CLAIM_STATUSES = (
    "VERIFIED", "SUPPORTED", "INFERRED", "HYPOTHESISED", "UNKNOWN",
    "CONTRADICTED", "NOT_YET_DETERMINABLE", "PARTIALLY_DETERMINED",
    "DETERMINED_WITH_UNCERTAINTY", "RESOLVED", "REOPENED",
)


@dataclass(frozen=True)
class Claim:
    """A material claim: what is being said, at which truth level, with
    which status, resting on which evidence. ``evidence`` maps evidence
    kind -> the record/path cited (checkable by GROUNDED); ``assumptions``
    are stated per H47, never implicit."""
    claim_id: str
    subject: str
    text: str
    truth_level: str
    status: str
    evidence: Dict[str, str] = field(default_factory=dict)
    assumptions: Tuple[str, ...] = ()
    basis: str = ""

    def __post_init__(self):
        truth_rank(self.truth_level)
        if self.status not in CLAIM_STATUSES:
            raise FindingMalformed(
                f"unknown claim status {self.status!r}; "
                f"one of {CLAIM_STATUSES}")
        if self.status == "VERIFIED" and not self.evidence:
            raise FindingMalformed(
                "a VERIFIED claim with no evidence is manufactured "
                "evidence's next of kin (H47): cite the record or say "
                "UNKNOWN")
        if not self.text.strip() or not self.subject.strip():
            raise FindingMalformed("claim needs non-empty subject and text")


def status_for_evidence(*, has_evidence: bool, complete: bool,
                        conflicting: bool) -> str:
    """H47's floor: absent says UNKNOWN, incomplete says
    PARTIALLY_DETERMINED, conflicting says CONTRADICTED. A caller may hold
    a claim at a LOWER commitment than this returns; never higher."""
    if conflicting:
        return "CONTRADICTED"
    if not has_evidence:
        return "UNKNOWN"
    if not complete:
        return "PARTIALLY_DETERMINED"
    return "SUPPORTED"


# --------------------------------------------------------------------------
# H46 — promotion checking (consumed by the GROUNDED pass).
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Promotion:
    """A request to represent ``claim`` at ``to_level``. Evidence carries
    kind -> citation; the required kind for every level ABOVE the claim's
    current one must be present — a promotion may not skip a level's
    entry ticket by jumping two at once."""
    claim: Claim
    to_level: str
    evidence: Dict[str, str] = field(default_factory=dict)


def promotion_failures(promotion: Promotion) -> List[str]:
    """Pure check, GROUNDED-shaped: a list of plain-words failures, empty
    when the promotion is honest. Demotions and same-level restatements
    never fail (honesty downward is always allowed)."""
    claim, to = promotion.claim, promotion.to_level
    from_rank, to_rank = truth_rank(claim.truth_level), truth_rank(to)
    failures: List[str] = []
    if to_rank <= from_rank:
        return failures
    held = dict(claim.evidence)
    held.update(promotion.evidence)
    for level in TRUTH_LEVELS[from_rank + 1: to_rank + 1]:
        kind = LEVEL_EVIDENCE[level]
        if not held.get(kind, "").strip():
            failures.append(
                f"claim {claim.claim_id!r} promoted "
                f"{claim.truth_level} -> {to} without {level}'s required "
                f"evidence kind {kind!r} (H46: no lower level may "
                "silently be represented as a higher level)")
    return failures


# --------------------------------------------------------------------------
# H48 — non-event classification.
# --------------------------------------------------------------------------

NON_EVENT_CLASSES = ("CANT", "DIDNT", "WASNT_ALLOWED", "UNKNOWN")


@dataclass(frozen=True)
class NonEvent:
    """Something material that did not happen, classified — never
    collapsed into bare absence."""
    what: str
    classification: str
    basis: str

    def __post_init__(self):
        if self.classification not in NON_EVENT_CLASSES:
            raise FindingMalformed(
                f"non-event class {self.classification!r} not in "
                f"{NON_EVENT_CLASSES} (H48: never collapsed)")
        if not self.basis.strip():
            raise FindingMalformed(
                "a non-event without a basis line is unclassifiable "
                "in retrospect (R1)")


def classify_non_event(*, had_capability: Optional[bool],
                       was_authorised: Optional[bool],
                       was_vetoed: Optional[bool]) -> str:
    """H48's decision order: a veto names WASNT_ALLOWED before anything
    else (a block by authority/risk/compliance/safety is not a failure);
    lacking capability or information is CANT; capable and authorised but
    unacted is DIDNT; anything unresolvable is UNKNOWN, and UNKNOWN is
    never scored as failure unless an explicit rule says absence fails."""
    if was_vetoed is True:
        return "WASNT_ALLOWED"
    if had_capability is False:
        return "CANT"
    if had_capability is True and was_authorised is True:
        return "DIDNT"
    return "UNKNOWN"


def scores_as_failure(classification: str,
                      absence_is_failure_rule: str = "") -> bool:
    """UNKNOWN and WASNT_ALLOWED are not failures; UNKNOWN may only fail
    under an explicitly NAMED rule (pass its name, not a boolean habit)."""
    if classification == "DIDNT":
        return True
    if classification == "CANT":
        return True
    if classification == "UNKNOWN" and absence_is_failure_rule.strip():
        return True
    return False


# --------------------------------------------------------------------------
# H49 — the unknown object.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class UnknownObject:
    """Every material unknown, as an object. An unknown without a
    next-best-test line is malformed — the whole point is that an unknown
    is WORK, not an shrug."""
    what_is_unknown: str
    why_unknown: str
    why_it_matters: str
    observable: str
    not_observable: str
    current_belief: str
    confidence: str
    alternative_hypotheses: Tuple[str, ...]
    next_best_test: str
    required_capability: str
    human_role: str
    safe_operating_state: str

    def __post_init__(self):
        if not self.next_best_test.strip():
            raise FindingMalformed(
                "unknown object without a next-best-test line is "
                "malformed (H49)")
        for name in ("what_is_unknown", "why_unknown", "why_it_matters",
                     "safe_operating_state"):
            if not getattr(self, name).strip():
                raise FindingMalformed(f"unknown object field {name} "
                                       "may not be blank (H49)")


def unknown_from_skip(*, question_id: str, detail: str,
                      next_best_test: str,
                      required_capability: str = "",
                      safe_operating_state: str =
                      "unchanged — a SKIP takes no action") -> UnknownObject:
    """H49's upgrade path: a SKIP receipt becomes a complete unknown
    object. The caller supplies the next best test — that line is exactly
    what a bare SKIP lacked."""
    return UnknownObject(
        what_is_unknown=f"outcome of {question_id}",
        why_unknown=detail or "skipped: dependency not available",
        why_it_matters=("a skipped check is an unmeasured stage, not a "
                        "passed one (the H37 false-green lesson)"),
        observable="whether the named dependency exists and loads",
        not_observable="the answer the skipped check would have given",
        current_belief="none held — absence of evidence says UNKNOWN (H47)",
        confidence="n/a",
        alternative_hypotheses=("dependency genuinely absent",
                                "dependency present but unwired"),
        next_best_test=next_best_test,
        required_capability=required_capability or
        "the dependency the SKIP names",
        human_role="rule on priority if the SKIP persists",
        safe_operating_state=safe_operating_state)
