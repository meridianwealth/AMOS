"""H50–H51 — materiality M0–M4, evidence quorum, tested independence
(v9 build step 24).

THE GAP, NAMED BEFORE THE BUILD (R3): the estate had severity (lens weight
x blast radius x money, work_orders.severity_of) for ORDERING work, but
nothing gated how much EVIDENCE a conclusion needed before acting on it —
a one-source diagnosis and a three-way-confirmed one carried identical
weight everywhere. What this mechanism does that the planted checks do not
require: the evidence fingerprint is importable by anything that counts
confirmations (the adversarial judge applies it to ITSELF per H55), and
materiality is computed from the finding's own factors so every finding
gains the axis, not just the two DoD cases.

MAPPING BASIS (R1, in the same breath as the figures): mapping is on the
FACTORS, never the severity product — a scalar product collapses which
factor dominated, and H50's M4 classes (safety / compliance / capital /
architecture / irreversible) are categorical, not numeric. Shape follows
MIL-STD-882E / ISO 31000 risk matrices (grade A on shape). Band edges are
a priori, grade E, PROVISIONAL until quorum_calibration re-rules them from
measured finding streams (simulation_and_research_queue_v9).

INDEPENDENCE BASIS: independence cannot be assumed — common-mode failures
dominate redundant confirmations (Knight & Leveson 1986, grade A). Two
confirmations sharing ANY fingerprint component count as ONE.

Determinism: pure functions; no clock, no randomness.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from .finding import Finding, FindingMalformed
from .work_orders import LENS_WEIGHT

MATERIALITY_LEVELS = ("M0", "M1", "M2", "M3", "M4")

#: H50's categorical M4 classes. M4 is reached ONLY through these — no
#: numeric path leads there, because "critical" is a kind, not a size.
M4_CLASSES = ("safety", "compliance", "capital", "architecture_integrity",
              "irreversible")

#: Provisional band edges (a priori, grade E, re-rulable by
#: quorum_calibration): blast radius thresholds for the numeric factors.
_BLAST_HIGH = 8    # dependents at which any finding is at least M3
_BLAST_MID = 3     # dependents at which any finding is at least M2


def materiality_of(finding: Finding, blast_radius: int,
                   m4_tags: Sequence[str] = ()) -> str:
    """One materiality per finding, from its own factors.

    Order of decision (the categorical rung first, then factors):
      M4  — any named M4 class tag (categorical only);
      M3  — max-weight lens (GROUNDED/CORRECT) on the money path, or
            blast radius >= _BLAST_HIGH;
      M2  — max-weight lens off the money path, money-path findings of any
            lens, or blast radius >= _BLAST_MID;
      M1  — everything else with a real symptom;
      M0  — reserved for informational rows the caller marks by passing
            blast_radius < 0 is refused — M0 is a choice, not a fallthrough.
    """
    for tag in m4_tags:
        if tag not in M4_CLASSES:
            raise FindingMalformed(
                f"unknown M4 tag {tag!r}; one of {M4_CLASSES} — an M4 "
                "claim outside the ruled classes is exactly the "
                "unfalsifiable escalation H50 forbids")
    if blast_radius < 0:
        raise FindingMalformed("blast_radius must be >= 0")
    if m4_tags:
        return "M4"
    w = LENS_WEIGHT[finding.lens]
    max_w = max(LENS_WEIGHT.values())
    if (w == max_w and finding.money_path) or blast_radius >= _BLAST_HIGH:
        return "M3"
    if w == max_w or finding.money_path or blast_radius >= _BLAST_MID:
        return "M2"
    return "M1"


# --------------------------------------------------------------------------
# H51 — evidence fingerprints and tested independence.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class EvidenceRef:
    """One confirmation path, fingerprinted on the axes along which
    common-mode failure travels (Knight & Leveson): where the data came
    from, which code produced it, which model/estimator, which assumption
    set, which raw data root, which transformation chain. Blank components
    are treated as UNKNOWN and conservatively SHARED — an unfingerprinted
    confirmation can never be the independent one."""
    label: str
    source_path: str = ""
    code_path: str = ""
    model_id: str = ""
    assumption_set: str = ""
    data_root: str = ""
    transform_chain: str = ""
    adversarial: bool = False   #: True when this path exists to refute

    def _components(self) -> Tuple[Tuple[str, str], ...]:
        return (("source_path", self.source_path),
                ("code_path", self.code_path),
                ("model_id", self.model_id),
                ("assumption_set", self.assumption_set),
                ("data_root", self.data_root),
                ("transform_chain", self.transform_chain))


def shared_components(a: EvidenceRef, b: EvidenceRef) -> List[str]:
    """The components along which two confirmations are the SAME path.
    A blank component on either side counts as shared (unknown provenance
    can never demonstrate independence)."""
    out = []
    for (name, va), (_, vb) in zip(a._components(), b._components()):
        if not va.strip() or not vb.strip() or va == vb:
            out.append(name)
    return out


def independent(a: EvidenceRef, b: EvidenceRef) -> bool:
    """Materially independent = disjoint on EVERY fingerprint component.
    Tested, not assumed (H51)."""
    return not shared_components(a, b)


def effective_confirmations(evidences: Sequence[EvidenceRef],
                            ) -> List[EvidenceRef]:
    """Collapse the confirmation set: any evidence sharing a component
    with an earlier-kept one counts as the same path and is dropped.
    Order-stable greedy — deterministic for a given input order."""
    kept: List[EvidenceRef] = []
    for e in evidences:
        if all(independent(e, k) for k in kept):
            kept.append(e)
    return kept


# --------------------------------------------------------------------------
# H51 — quorum.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class QuorumVerdict:
    met: bool
    reasons: List[str]
    effective_count: int
    required_count: int


#: Quorum counts per materiality — the ruling's own numbers (H51 text),
#: not derived here. Full verification (REQUIRED_VERIFICATION) remains the
#: floor everywhere; quorum adds on top, never substitutes.
_REQUIRED = {"M0": 1, "M1": 1, "M2": 2, "M3": 3, "M4": 3}


def quorum_met(materiality: str, evidences: Sequence[EvidenceRef], *,
               reversible: bool = True,
               authority_named: str = "",
               rollback_tested: bool = False,
               containment_named: str = "") -> QuorumVerdict:
    """Does this evidence set carry this materiality?

    M0-M1: one strong path plus reversibility (an irreversible act never
    rides a single confirmation). M2: two materially independent. M3:
    three, at least one adversarial. M4: three independent including
    adversarial, PLUS explicit authority, PLUS a TESTED rollback or a
    named containment (H57: an untested rollback does not satisfy quorum
    at M2+ — at M2/M3 it simply cannot be counted as the rollback leg;
    at M4 its absence is fatal unless containment is named).
    """
    if materiality not in MATERIALITY_LEVELS:
        raise FindingMalformed(f"unknown materiality {materiality!r}")
    reasons: List[str] = []
    eff = effective_confirmations(evidences)
    need = _REQUIRED[materiality]
    if len(eff) < need:
        collapsed = len(evidences) - len(eff)
        reasons.append(
            f"{materiality} needs {need} materially independent "
            f"confirmation(s); {len(evidences)} supplied collapse to "
            f"{len(eff)} (shared source/code/model/assumptions/data/"
            f"transform count as one — {collapsed} collapsed)")
    if materiality in ("M0", "M1") and not reversible:
        reasons.append(f"{materiality} rides one confirmation only while "
                       "the act is reversible; this one is not")
    if materiality in ("M3", "M4") and not any(e.adversarial for e in eff):
        reasons.append(f"{materiality} quorum requires an adversarial "
                       "challenge among the independent confirmations "
                       "(H51/H55); none present")
    if materiality == "M4":
        if not authority_named.strip():
            reasons.append("M4 requires explicit authority, named")
        if not rollback_tested and not containment_named.strip():
            reasons.append("M4 requires a TESTED rollback or a named "
                           "containment (H57: defined-but-untested does "
                           "not count)")
    return QuorumVerdict(met=not reasons, reasons=reasons,
                         effective_count=len(eff), required_count=need)
