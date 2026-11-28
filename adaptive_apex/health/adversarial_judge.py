"""H54–H55 — the adversarial judge and three-loop confirmation (v9 build
step 26).

THE GAP, NAMED BEFORE THE BUILD (R3): every conclusion in the estate was
examined by exactly the machinery that produced it. The false-closure
check (H39) re-probes a FIX, but no mechanism existed whose job was to
prove a DIAGNOSIS wrong before the fix is built on it — and when two
reasoning paths disagreed, nothing recorded the disagreement; the louder
path won silently. What this mechanism does that the planted checks do not
require: the judge applies H51's independence test TO ITSELF (a challenge
sharing the proposer's evidence path is refused as no challenge at all),
and disagreement objects are first-class records any surface can emit,
not a by-product of the two DoD cases.

INDEPENDENCE BASIS (R1): the value of a challenge is its independence —
a reviewer sharing the proposer's evidence path adds nothing (Knight &
Leveson 1986 common-mode argument applied to review, grade A). Measured
on planted worlds by research/design_sims/adversarial_judge_sim.py (grade
D own sim): the sim's pre-registered constraint leg REQUIRES the judge's
power to collapse as evidence overlap -> 1, demonstrating the clause is
load-bearing rather than ornamental.

The judge is machine-internal (H55): it does not un-park the H22-H26
human reviewer, and its verdicts are AMBER-shaped work products, never
freezes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from .finding import FindingMalformed
from .materiality import EvidenceRef, independent, shared_components

# --------------------------------------------------------------------------
# H55 — the challenge.
# --------------------------------------------------------------------------

CHALLENGE_VERDICTS = ("OVERTURNED", "STANDS", "NOT_INDEPENDENT",
                      "TOKEN_OBJECTION")

#: H55a (b-revision, ratified 2026-09-09, landed 2026-09-11): the
#: assigned-objector form is REFUTED — token devil's advocacy bolsters
#: the original view (Nemeth et al. 2001, grade A) and would launder
#: confidence into VERIFIED_AND_CHALLENGED. Every material challenge
#: carries a competing hypothesis with its own evidence path.


@dataclass(frozen=True)
class CompetingHypothesis:
    """The alternative-cause obligation: not 'I object' but 'HERE is
    what else explains the evidence, and here is MY evidence for it'."""
    alternative_cause: str
    evidence: Tuple[EvidenceRef, ...]
    disconfirming_lines: Tuple[str, ...] = ()

    def __post_init__(self):
        if not self.alternative_cause.strip():
            raise FindingMalformed(
                "a competing hypothesis names its alternative cause "
                "(H55a) — a blank cause is a token objection wearing "
                "a dataclass")
        if not self.evidence:
            raise FindingMalformed(
                "a competing hypothesis carries its OWN evidence path "
                "(H55a); none supplied")


@dataclass(frozen=True)
class Conclusion:
    """What is being challenged: a diagnosis, root cause, remediation,
    benefit claim, necessity claim, architecture change or learning
    conclusion (H55's list), with the proposer's evidence path."""
    conclusion_id: str
    kind: str
    text: str
    proposer: str
    proposer_evidence: Tuple[EvidenceRef, ...]


@dataclass(frozen=True)
class ChallengeResult:
    verdict: str
    detail: str
    independence_shared: Tuple[str, ...] = ()
    #: H55a: on STANDS, the hypothesis the conclusion DEFEATED — the
    #: certificate names it; on TOKEN_OBJECTION, why no status moves.
    defeated_hypothesis: str = ""
    grants_challenged_status: bool = False


def challenge(conclusion: Conclusion,
              challenger_evidence: Sequence[EvidenceRef],
              disconfirming: Sequence[str],
              disconfirming_via: Sequence[str] = (),
              hypothesis: Optional[CompetingHypothesis] = None,
              ) -> ChallengeResult:
    """One adversarial challenge. ``disconfirming`` lists the evidence
    lines the challenger found AGAINST the conclusion (empty = it held).
    ``disconfirming_via`` (added in this act's break-first pass) names the
    LABELS of the challenger paths that produced those lines: when given,
    the disconfirmation must ride an INDEPENDENT path — a challenger
    holding one independent path and one shared path cannot overturn on
    evidence sourced from the shared one (the mixed-set common-mode trap).

    Order of decision: independence first — a challenger whose every
    evidence path shares a component with the proposer's is refused as
    NOT_INDEPENDENT (that is not exoneration and not confirmation; the
    conclusion's confidence must not move). Only an independent challenge
    may overturn, and only an independent challenge that FAILED to
    disconfirm counts toward VERIFIED_AND_CHALLENGED.
    """
    if not challenger_evidence:
        raise FindingMalformed(
            "a challenge with no evidence path of its own is an opinion, "
            "not a challenge (H55)")
    indep = [ce for ce in challenger_evidence
             if all(independent(ce, pe)
                    for pe in conclusion.proposer_evidence)]
    if disconfirming and disconfirming_via:
        indep_labels = {ce.label for ce in indep}
        if not set(disconfirming_via) & indep_labels:
            shared: List[str] = []
            for ce in challenger_evidence:
                if ce.label in set(disconfirming_via):
                    for pe in conclusion.proposer_evidence:
                        shared.extend(shared_components(ce, pe))
            return ChallengeResult(
                verdict="NOT_INDEPENDENT",
                detail=("challenge refused: the disconfirming evidence "
                        "rode a path sharing components with the "
                        "proposer's — an independent path merely EXISTING "
                        "does not launder common-mode disconfirmation"),
                independence_shared=tuple(sorted(set(shared))))
    if not indep:
        shared: List[str] = []
        for ce in challenger_evidence:
            for pe in conclusion.proposer_evidence:
                shared.extend(shared_components(ce, pe))
        return ChallengeResult(
            verdict="NOT_INDEPENDENT",
            detail=("challenge refused: every challenger path shares "
                    "components with the proposer's — this is the "
                    "common-mode trap, not a second opinion"),
            independence_shared=tuple(sorted(set(shared))))
    # H55a (2026-09-11): the alternative-cause obligation. A challenge
    # with no competing hypothesis is a TOKEN OBJECTION — it can neither
    # overturn (bare objections bolster, Nemeth 2001) nor grant
    # CHALLENGED status (that would launder confidence). The pre-H55a
    # disconfirmation path survives only INSIDE a hypothesis.
    if hypothesis is None:
        return ChallengeResult(
            verdict="TOKEN_OBJECTION",
            detail="challenge carries no competing hypothesis (H55a): a "
                   "bare objection is refuted as a testing form — no "
                   "status moves in either direction",
            grants_challenged_status=False)
    hyp_indep = [he for he in hypothesis.evidence
                 if all(independent(he, pe)
                        for pe in conclusion.proposer_evidence)]
    if not hyp_indep:
        return ChallengeResult(
            verdict="NOT_INDEPENDENT",
            detail="the competing hypothesis's own evidence path shares "
                   "components with the proposer's (H55a + H51): an "
                   "alternative cause argued from the same evidence is "
                   "the same blind spot",
            grants_challenged_status=False)
    if disconfirming or hypothesis.disconfirming_lines:
        lines = tuple(disconfirming) + hypothesis.disconfirming_lines
        return ChallengeResult(
            verdict="OVERTURNED",
            detail=f"competing hypothesis ({hypothesis.alternative_cause}) "
                   "carries independent disconfirming evidence: "
                   + "; ".join(lines),
            grants_challenged_status=False)
    return ChallengeResult(
        verdict="STANDS",
        detail=f"survived a genuine competing hypothesis on {len(indep)} "
               "disjoint path(s) — eligible for VERIFIED_AND_CHALLENGED "
               "(H46/H55a), certificate names the defeated hypothesis",
        defeated_hypothesis=hypothesis.alternative_cause,
        grants_challenged_status=True)


class JudgeVindicationLedger:
    """H55a(b): H12 applied to the challenger itself. Every material
    challenge outcome is recorded; an overturn is VINDICATED only when a
    later act confirms the competing hypothesis was right (the caller
    scores, the ledger records — the shadow-ledger pattern). A judge
    with ZERO lifetime vindicated challenges has not earned the
    authority to grant CHALLENGED status: its STANDS verdicts still
    record survival evidence, but the truth level may not promote to
    VERIFIED_AND_CHALLENGED on its say-so."""

    BASENAME = "judge_vindication.jsonl"

    def __init__(self, root: str = "data/health") -> None:
        import os as _os
        self.path = _os.path.join(root, self.BASENAME)

    def record(self, *, run_on: str, judge: str, conclusion_id: str,
               verdict: str, hypothesis: str,
               vindicated: Optional[bool]) -> None:
        """``vindicated`` None = not yet scoreable (recorded, open);
        True/False when a later act confirms or refutes the challenge."""
        import io as _io
        import json as _json
        import os as _os
        _os.makedirs(_os.path.dirname(self.path), exist_ok=True)
        with _io.open(self.path, "a", encoding="utf-8") as f:
            f.write(_json.dumps(
                {"run_on": run_on, "judge": judge,
                 "conclusion_id": conclusion_id, "verdict": verdict,
                 "hypothesis": hypothesis, "vindicated": vindicated},
                sort_keys=True) + "\n")

    def lifetime_vindicated(self, judge: str) -> int:
        import io as _io
        import json as _json
        import os as _os
        if not _os.path.exists(self.path):
            return 0
        n = 0
        with _io.open(self.path, encoding="utf-8") as f:
            for line in f:
                row = _json.loads(line)
                if row.get("judge") == judge and row.get("vindicated") is True:
                    n += 1
        return n

    def can_grant_challenged(self, judge: str) -> Tuple[bool, str]:
        n = self.lifetime_vindicated(judge)
        if n == 0:
            return (False,
                    f"judge {judge!r} has zero lifetime vindicated "
                    "challenges — no authority to grant CHALLENGED "
                    "status (H55a: H12 applied to the challenger; "
                    "its record accrues until one challenge is "
                    "confirmed right)")
        return (True, f"judge {judge!r}: {n} vindicated challenge(s)")


def sole_authority_violation(proposer: str, verifiers: Sequence[str],
                             ) -> Optional[str]:
    """H55: no learner or checker is the sole authority for a material
    change it proposed. Returns the violation in plain words, or None."""
    others = [v for v in verifiers if v != proposer]
    if not others:
        return (f"{proposer} proposed this change and is its only "
                "verifier — sole-authority violation (H55); an "
                "independent path must verify before it lands")
    return None


# --------------------------------------------------------------------------
# H54 — three-loop confirmation and disagreement objects.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class LoopReading:
    """One loop's answer: forward operational reasoning, reverse outcome
    reconstruction, or the adversarial challenge."""
    loop: str                       #: forward | reverse | adversarial
    supports: bool
    claims: str
    evidence_source: str
    assumptions: Tuple[str, ...] = ()


@dataclass(frozen=True)
class DisagreementObject:
    """H54: disagreement is never forced to consensus — it becomes this
    record, and the record is itself a finding-grade surface."""
    conclusion_id: str
    conflicting_claims: Tuple[str, ...]
    evidence_sources: Tuple[str, ...]
    assumptions: Tuple[str, ...]
    likely_cause_of_disagreement: str
    highest_information_test: str
    materiality: str
    authority: str
    safe_state: str

    def __post_init__(self):
        if not self.highest_information_test.strip():
            raise FindingMalformed(
                "a disagreement object without its highest-information "
                "test is a stalemate, not a work item (H54)")


def three_loop(conclusion: Conclusion,
               readings: Sequence[LoopReading], *,
               materiality: str,
               authority: str = "owner",
               safe_state: str = "hold the conclusion un-acted-on",
               highest_information_test: str = "",
               ) -> Tuple[str, Optional[DisagreementObject]]:
    """(verdict, disagreement). Verdict CONFIRMED only when every loop
    supports; any split -> DISAGREEMENT with the object built, never a
    majority vote (H54: never forced to consensus). Fewer than two loops
    is refused — one loop confirming itself is the gap this closes."""
    loops = {r.loop for r in readings}
    if len(readings) < 2 or len(loops) < 2:
        raise FindingMalformed(
            "three-loop confirmation needs at least two distinct loops; "
            "one loop agreeing with itself is the sole-authority shape")
    if all(r.supports for r in readings):
        return ("CONFIRMED", None)
    if not highest_information_test.strip():
        split = {r.loop: r.supports for r in readings}
        highest_information_test = (
            "name the test that distinguishes the split readings "
            f"({split}) — required before this can move")
    obj = DisagreementObject(
        conclusion_id=conclusion.conclusion_id,
        conflicting_claims=tuple(f"{r.loop}: {r.claims}"
                                 for r in readings),
        evidence_sources=tuple(r.evidence_source for r in readings),
        assumptions=tuple(a for r in readings for a in r.assumptions),
        likely_cause_of_disagreement=(
            "loops read different evidence"
            if len({r.evidence_source for r in readings}) > 1
            else "loops share evidence but differ on assumptions"),
        highest_information_test=highest_information_test,
        materiality=materiality, authority=authority,
        safe_state=safe_state)
    return ("DISAGREEMENT", obj)
