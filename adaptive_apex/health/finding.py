"""The H27 finding record — a finding IS a work order. Build step 1.

Spec ``report_record_H27_H28.purpose``: *"a finding without a locator is a
complaint; with one it is a work order the agent can act on without breaking
something else."*

Field-for-field from the spec's ``fields`` block. The locator is generated,
never hand-typed (``source_of_truth``) — so this module DEFINES the record
and validates it; ``graphs.py`` (build step 2) is what fills a locator in,
from the traceability matrix at HEAD. A Finding constructed before step 2's
graphs exist carries ``locator=None`` and is BLOCKED for the agent: that is
the honest state, not a defect.

Basis: change-impact analysis and spectrum-based fault localisation (grade
A/B — the spec's own citation), plus the estate's rule that a reference must
exist before it is cited.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, asdict
from typing import List, Optional

from . import CHECKERS, HEALTH_DATA_DIR

#: Fix classes, verbatim from the spec's runbooks block.
FIX_CLASSES = ("I", "D", "R", "C", "G")

#: H35 gap classes (v8, 2026-09-09). Every CAPABILITY finding carries
#: exactly one, classified BEFORE a work order is cut — preventing every
#: problem being read as "build a new component".
GAP_CLASSES = {
    "G0": "no gap", "G1": "configuration", "G2": "data", "G3": "interface",
    "G4": "code / implementation", "G5": "ownership", "G6": "orchestration",
    "G7": "capability sufficiency", "G8": "capability absence",
    "G9": "architectural placement", "G10": "architectural design",
    "G11": "assurance", "G12": "meta-capability",
}

#: H43 decision taxonomy (v8). Every CAPABILITY finding carries one, with
#: what-why-how-next-test; a bare "review required" is a malformed finding.
DECISION_TAXONOMY = (
    "keep", "fix", "adapt", "reconfigure", "merge", "separate", "relocate",
    "connect", "shadow", "replace", "retire", "create", "escalate")

#: The four lines a decision must carry (H43). "review required" names none
#: of them, which is exactly why it is rejected.
DECISION_KEYS = ("choice", "what", "why", "how", "next_test")

#: Two-lane cadence: decides whether a fix may land today (measurement) or
#: only at the boundary (research).
LANES = ("measurement", "research")

FINDINGS_BASENAME = "findings.jsonl"


class FindingMalformed(Exception):
    """A finding was constructed that the agent could not safely act on."""


@dataclass(frozen=True)
class Locator:
    """Where the fix goes and what it must not break. Generated at HEAD.

    ``at_commit`` pins freshness (H28): an order whose locator predates the
    code it points to is BLOCKED until regenerated.
    """

    files: List[str]              #: Module paths + functions implicated.
    spec_node: str                #: YAML anchor in the governing spec.
    rulings_in_force: List[str]   #: Register ids constraining any fix.
    tests_that_pin_it: List[str]  #: Must stay green.
    tests_to_turn_green: List[str]  #: Must go red -> green.
    dependents: List[str]         #: Blast radius from the dependency graph.
    lane: str                     #: measurement | research.
    at_commit: str                #: HEAD when generated (freshness pin).

    def __post_init__(self) -> None:
        if self.lane not in LANES:
            raise FindingMalformed(
                f"lane {self.lane!r} is not one of {LANES}. Without a lane "
                "nobody can say whether the fix may land today.")
        if not self.files:
            raise FindingMalformed(
                "locator with no files: that is a complaint, not a work "
                "order (H27).")
        if not self.at_commit:
            raise FindingMalformed(
                "locator with no commit pin: freshness (H28) cannot be "
                "checked, so staleness cannot be detected.")


@dataclass(frozen=True)
class Finding:
    """One finding, every H27 field. Frozen: corrections are new findings."""

    finding_id: str          #: Stable id, e.g. "F-2026-09-04-0001".
    run_on: str              #: Date of the harness run that produced it.
    seed: Optional[int]      #: Seed of the run (None for record checks).
    component_no: int        #: 1-50.
    component_label: str     #: Canonical glossary label.
    loop: str                #: PROSPECTING | CREATION | TESTING | CROSS-CUTTING.
    lens: str                #: Which checker raised it (one of CHECKERS).
    symptom: str             #: One plain sentence.
    question_ids: List[str]  #: The bank question id(s) that failed.
    evidence: List[str]      #: Trace lines / ledger entries / chart points, with hashes.
    likely_cause: str        #: From the runbook, with its vindication rate.
    fix_class: str           #: I / D / R / C / G.
    safe_change_envelope: str  #: What may be touched and what may not.
    verification_required: List[str]  #: Always the full set — see validator.
    do_not: List[str]        #: Known traps for this component.
    locator: Optional[Locator] = None  #: None => BLOCKED for the agent.
    origin_component_no: Optional[int] = None  #: H30 lineage origin, set by grouping.
    money_path: bool = False  #: Severity input: does this touch a money path?
    gap_class: Optional[str] = None    #: H35 G0-G12; mandatory for CAPABILITY.
    decision: Optional[dict] = None    #: H43 {choice, what, why, how, next_test}; mandatory for CAPABILITY.
    #: H74 (v10 step 35, 2026-09-11, amend-forward with defaults so every
    #: existing row replays): organism-traversal fields — external reality,
    #: point-in-time information context, expected-vs-actual per transition,
    #: candidate causes with evidence both ways. Optional on every finding.
    external_reality: Optional[str] = None
    pit_context: Optional[str] = None
    expected_vs_actual: Optional[list] = None
    candidate_causes: Optional[list] = None

    def __post_init__(self) -> None:
        if self.lens not in CHECKERS:
            raise FindingMalformed(
                f"lens {self.lens!r} is not one of {CHECKERS}.")
        if self.fix_class not in FIX_CLASSES:
            raise FindingMalformed(
                f"fix_class {self.fix_class!r} is not one of {FIX_CLASSES}.")
        if self.gap_class is not None and self.gap_class not in GAP_CLASSES:
            raise FindingMalformed(
                f"gap_class {self.gap_class!r} is not one of G0-G12 (H35).")
        if self.lens == "CAPABILITY":
            if self.gap_class is None:
                raise FindingMalformed(
                    "a CAPABILITY finding without a gap class reads every "
                    "problem as 'build a new component' — classify G0-G12 "
                    "before the work order is cut (H35).")
            _validate_decision(self.decision)
        elif self.decision is not None:
            _validate_decision(self.decision)
        if not self.symptom or not self.evidence:
            raise FindingMalformed(
                "a finding needs a symptom and evidence — an evidence-free "
                "finding is the hallucination class the GROUNDED checker "
                "exists to catch, coming from the harness itself.")
        missing = REQUIRED_VERIFICATION - set(self.verification_required)
        if missing:
            raise FindingMalformed(
                f"verification_required is missing {sorted(missing)}. "
                "Verifying only the failing test is forbidden — 5.5 escaped "
                "breaks per 24 weeks in simulation (workordersim.py).")

    @property
    def actionable(self) -> bool:
        """An agent may open this only when the locator exists and is fresh
        (freshness itself is checked by work_orders against current HEAD)."""
        return self.locator is not None


def _validate_decision(decision: Optional[dict]) -> None:
    """H43: a decision names its choice from the taxonomy and carries
    what-why-how-next-test. A bare 'review required' — or any decision
    missing one of the four lines — is a MALFORMED finding and is refused
    at construction (the constructor-refusal pattern; the Grounded pass
    audits stored records with the same rule)."""
    if decision is None:
        raise FindingMalformed(
            "a CAPABILITY finding without a decision is 'review required' "
            "in disguise — name one of the thirteen (H43) with "
            "what-why-how-next-test.")
    choice = decision.get("choice")
    if choice not in DECISION_TAXONOMY:
        raise FindingMalformed(
            f"decision choice {choice!r} is not in the s49 taxonomy "
            f"{DECISION_TAXONOMY}.")
    missing = [k for k in DECISION_KEYS
               if not str(decision.get(k, "")).strip()]
    if missing:
        raise FindingMalformed(
            f"decision is missing {missing} — a decision without "
            "what-why-how-next-test is a malformed finding (H43).")


#: The verification set that every finding must carry, verbatim from the
#: spec's ``verification_mode``. A finding may add checks, never drop these.
REQUIRED_VERIFICATION = {
    "failing test green",
    "pinning tests green",
    "dependents' contract tests green",
    "full suite",
    "raw git verification",
}


class FindingStore:
    """Append-only findings ledger under data/health/. Same posture as
    HarnessLedger: append is the only mutation; state changes (grouping,
    closure) are recorded by work_orders.py as events, not edits."""

    def __init__(self, root: str = HEALTH_DATA_DIR) -> None:
        self.root = root
        self.path = os.path.join(root, FINDINGS_BASENAME)

    def append(self, finding: Finding) -> None:
        os.makedirs(self.root, exist_ok=True)
        record = asdict(finding)
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")

    def findings(self) -> List[Finding]:
        if not os.path.exists(self.path):
            return []
        out: List[Finding] = []
        with open(self.path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                raw = json.loads(line)
                loc = raw.pop("locator", None)
                out.append(Finding(
                    locator=Locator(**loc) if loc else None, **raw))
        return out
