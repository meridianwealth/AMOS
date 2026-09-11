"""H72–H75 — class maturity, blind-space fields, organism traversal,
learning compounding (v10 build step 35).

THE GAP, NAMED BEFORE THE BUILD (R3): the estate closed INCIDENTS and
never matured CLASSES — a finding class could recur forever at
"explained" with nobody noticing it never became predictable or
prevented; an investigation could stop at the first component that
reported healthy (exactly where a propagated fault hides); a user's
stated diagnosis could quietly become the conclusion; and a class whose
investigations never produced durable gain looked identical to one that
learned. What this mechanism does that the planted checks do not
require: maturity is a FIELD on the existing H33 charts (no new
surface), the twelve sufficiency questions fire at class creation and
H41 escalation ONLY (the ask-at-creation trim — the standing 25x12
matrix measured +150% bank), traversal is a pure function any
investigation can call, and the compounding check is one meta-question
over charts that already exist.

TRIM BASIS (R1): FRDBA's twelve maturity stages collapsed to FIVE
labels; active unknown-unknown search DEFERRED, evidence-triggered on
H63's external-discovery rate (threshold provisional, ruled from the
first two phases' data — the open fix-class-I ask). FRDBA NOT HELD;
these texts are estate content.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from . import HEALTH_DATA_DIR
from .finding import FindingMalformed
from .honesty import BLIND_SPOTS_BASENAME, _append_jsonl, _read_jsonl

# --------------------------------------------------------------------------
# H73 — maturity labels and the twelve questions.
# --------------------------------------------------------------------------

MATURITY_LABELS = ("UNKNOWN", "OBSERVED", "EXPLAINED", "PREDICTED",
                   "PREVENTED")

TWELVE_QUESTIONS = (
    "observe", "detect", "explain", "reproduce", "predict",
    "distinguish_from_non_events", "decide", "execute", "verify",
    "learn", "prevent", "recognise_degradation",
)


def maturity_label(*, observed: bool, explained: bool, predicted: bool,
                   prevented: bool) -> str:
    """One label per class, monotone by capability — the goal is
    MATURING CLASSES, not closing incidents (H73)."""
    if prevented:
        return "PREVENTED"
    if predicted:
        return "PREDICTED"
    if explained:
        return "EXPLAINED"
    if observed:
        return "OBSERVED"
    return "UNKNOWN"


def sufficiency_at_creation(class_name: str,
                            answers: Dict[str, bool],
                            ) -> List[Dict[str, str]]:
    """The twelve can-AMOS questions, asked ONCE at class creation (and
    re-asked only on H41 escalation — never a standing nightly matrix,
    the measured +150%-bank trim). Every NO becomes a capability-gap
    object (G7 insufficiency / G8 absence)."""
    missing = set(TWELVE_QUESTIONS) - set(answers)
    if missing:
        raise FindingMalformed(
            f"all twelve questions are asked at creation (H73); "
            f"unanswered: {sorted(missing)}")
    gaps = []
    for q in TWELVE_QUESTIONS:
        if not answers[q]:
            gaps.append({
                "class_name": class_name, "question": q,
                "gap_class": "G8" if q in ("observe", "detect") else "G7",
                "line": f"class {class_name}: AMOS cannot {q} this class "
                        "— capability gap object cut at creation (H73)"})
    return gaps


# --------------------------------------------------------------------------
# H72 — blind-space fields (H61's register, one register only).
# --------------------------------------------------------------------------

def add_blind_space(run_on: str, *, area: str, searched: str,
                    not_searched: str, why_not: str,
                    what_would_make_searchable: str,
                    expected_information_gain: str,
                    next_search_date: str,
                    root: str = HEALTH_DATA_DIR) -> Dict[str, object]:
    """The blind-space fields join H61's register as rows of their own
    kind. The ACTIVE unknown-unknown expansion machinery is DEFERRED,
    evidence-triggered (H72) — this function records where the estate
    has and has not looked; it never launches a search."""
    for name, val in [("area", area), ("not_searched", not_searched),
                      ("next_search_date", next_search_date)]:
        if not val.strip():
            raise FindingMalformed(f"blind-space field {name} may not be "
                                   "blank (H72)")
    row = {"kind": "blind_space", "run_on": run_on, "area": area,
           "searched": searched, "not_searched": not_searched,
           "why_not": why_not,
           "what_would_make_searchable": what_would_make_searchable,
           "expected_information_gain": expected_information_gain,
           "next_search_date": next_search_date}
    _append_jsonl(os.path.join(root, BLIND_SPOTS_BASENAME), row)
    return row


QUARTERLY_QUESTION = ("where has the estate never looked: dimensions, "
                      "regimes, entities, combinations, components with "
                      "no independent verification (H72 — one standing "
                      "question, quarterly)")


# --------------------------------------------------------------------------
# H74 — organism traversal.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class TraversalResult:
    earliest_divergence: Optional[str]
    components_walked: Tuple[str, ...]
    healthy_passed_through: Tuple[str, ...]
    human_diagnosis_adopted: bool          #: ALWAYS False — pinned
    detail: str


def traverse(causal_chain: Sequence[str],
             diverges: Callable[[str], bool],
             human_stated_diagnosis: str = "") -> TraversalResult:
    """H74's two rules as one function. The chain is walked in CAUSAL
    ORDER from the earliest component; ``diverges(component)`` answers
    "does expected-vs-actual diverge materially HERE". The walk NEVER
    stops at a component that reports healthy — it runs the whole chain
    and returns the EARLIEST material divergence. The human's stated
    diagnosis is recorded as the trigger and NEVER adopted as the
    conclusion: even when the walk confirms the same component, the
    conclusion cites the walk's evidence, not the statement."""
    if not causal_chain:
        raise FindingMalformed("traversal needs a causal chain (H74)")
    walked: List[str] = []
    healthy: List[str] = []
    earliest: Optional[str] = None
    for component in causal_chain:
        walked.append(component)
        if diverges(component):
            if earliest is None:
                earliest = component
        else:
            healthy.append(component)
        # deliberately NO break on healthy — and none on divergence
        # either: later divergences are downstream symptoms worth
        # recording, but the EARLIEST is the answer.
    trigger = (f"triggered by the human's statement "
               f"({human_stated_diagnosis!r}) — the statement is the "
               "trigger, never the conclusion (H74)"
               if human_stated_diagnosis.strip() else
               "triggered by the finding route")
    if earliest is None:
        detail = (f"no material divergence on the {len(walked)}-component "
                  f"chain; {trigger}; the investigation continues "
                  "upstream of the stated chain or reclassifies")
    else:
        detail = (f"earliest material divergence: {earliest} (walked "
                  f"ALL {len(walked)} components, passed THROUGH "
                  f"{len(healthy)} healthy ones); {trigger}")
    return TraversalResult(
        earliest_divergence=earliest, components_walked=tuple(walked),
        healthy_passed_through=tuple(healthy),
        human_diagnosis_adopted=False, detail=detail)


# --------------------------------------------------------------------------
# H75 — the learning compounding check.
# --------------------------------------------------------------------------

DURABLE_GAINS = (
    "knowledge", "observability", "detection", "causal_understanding",
    "prediction", "capability", "decision_quality", "assurance",
    "search_efficiency",
)


def compounding_check(class_name: str,
                      investigation_gains: Sequence[Sequence[str]],
                      no_gain_limit: int = 3) -> Optional[str]:
    """One meta-question over existing charts: did the class's
    investigations durably increase ANYTHING? ``investigation_gains``
    is per-investigation lists of DURABLE_GAINS members (empty = no
    durable gain). A run of >= no_gain_limit gainless investigations
    flags the INVESTIGATION PROCESS itself (H75; the H33 escalation
    route applies). Limit is the estate's ruled recurrence limit shape
    (3), grade E."""
    for gains in investigation_gains:
        unknown = set(gains) - set(DURABLE_GAINS)
        if unknown:
            raise FindingMalformed(
                f"unknown gain kind(s) {sorted(unknown)} (H75); ruled "
                f"kinds: {DURABLE_GAINS}")
    streak = 0
    for gains in investigation_gains:
        streak = 0 if gains else streak + 1
        if streak >= no_gain_limit:
            return (f"class {class_name}: {streak} consecutive "
                    "investigations produced NO durable gain — the "
                    "finding is the INVESTIGATION PROCESS itself, not "
                    "the class (H75; escalate per H33)")
    return None
