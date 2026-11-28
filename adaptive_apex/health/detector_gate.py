"""H68 — the detector-change gate: would-we-have-seen-it (v10 step 32).

THE GAP, NAMED BEFORE THE BUILD (R3): the estate fences STRATEGY
overfitting everywhere (KC4, pre-registration, matured scoring) but its
own SENSES had no fence — a detector tuned to catch last week's incident
would be adopted because it catches last week's incident, which is the
APR plausible-but-wrong lesson applied to monitoring. The sim charges
this honestly: H68 falsely rejects ~15% of good changes, and that cost
is disclosed in the v10 ratification rather than hidden. What this
mechanism does that the planted check does not require: the verdict
object carries all five checks answered individually, so a rejection
tells the proposer WHICH fence failed, and a pass is re-checkable when
the H31 budget or H12 floor moves.

TRIM BASIS (R1): FRDBA's thirteen tests A–M collapsed to FIVE (ruled
trim; real-time availability and gate feasibility fold into prospective
testing). FRDBA itself is NOT HELD; the ruling text is estate content.

Determinism: pure; the caller supplies the evidence records.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

from .finding import FindingMalformed

#: The five checks, in decision order.
FIVE_CHECKS = (
    "catches_original",       # the inspiring event
    "holds_on_adjacent",      # adjacent historical events of the class
    "quiet_on_non_events",    # stays silent where nothing happened
    "prospective_pass",       # unseen data, not the tuning set
    "alarm_cost_fits",        # H12 floor + H31 budget arithmetic
)


@dataclass(frozen=True)
class DetectorChange:
    """A proposed change to the checker's own senses."""
    change_id: str
    detector: str
    inspiring_event: str
    description: str


@dataclass(frozen=True)
class GateEvidence:
    """The five checks' evidence, supplied by the proposer's harness runs
    — each a (passed, basis) pair; a blank basis on a claimed pass is
    manufactured evidence (H47) and refused."""
    catches_original: Tuple[bool, str]
    holds_on_adjacent: Tuple[bool, str]
    quiet_on_non_events: Tuple[bool, str]
    prospective_pass: Tuple[bool, str]
    alarm_cost_fits: Tuple[bool, str]

    def __post_init__(self):
        for name in FIVE_CHECKS:
            passed, basis = getattr(self, name)
            if passed and not basis.strip():
                raise FindingMalformed(
                    f"check {name} claimed PASS with a blank basis — "
                    "manufactured evidence class (H47/H68)")


@dataclass(frozen=True)
class GateVerdict:
    adopted: bool
    failed_checks: Tuple[str, ...]
    detail: str


def detector_change_gate(change: DetectorChange,
                         evidence: GateEvidence) -> GateVerdict:
    """H68 in one function. A change that passes ONLY its inspiring
    event fails four fences and the verdict names them — no detection
    improvement is adopted because it explains the event that inspired
    it."""
    failed = tuple(name for name in FIVE_CHECKS
                   if not getattr(evidence, name)[0])
    if failed:
        return GateVerdict(
            adopted=False, failed_checks=failed,
            detail=(f"{change.change_id} REFUSED: fails "
                    f"{', '.join(failed)} — explaining "
                    f"{change.inspiring_event!r} is necessary, never "
                    "sufficient (H68)"))
    return GateVerdict(
        adopted=True, failed_checks=(),
        detail=f"{change.change_id} passes all five checks; adoption "
               "may proceed through the normal change route (the gate "
               "gates, it does not deploy)")
