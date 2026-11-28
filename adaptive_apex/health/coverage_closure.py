"""H64–H65 — missed-opportunity taxonomy and the residual v2.1 coverage
items: layer map, per-API eight-way status, ownership questions, crossing
metadata (v9 build step 30).

THE GAP, NAMED BEFORE THE BUILD (R3): H37 names WHERE an opportunity was
first lost (the stage) but not WHY in fixable terms — "lost at detection"
could be a missing strategy, a mis-set gate, or a data hole, three
different owners and fix classes flattened into one word. And four v2.1
audit items had no mechanism at all: no ratified layer assignment (so G9
"wrong place" findings had nothing to check against), no per-API
sufficiency vocabulary, no per-function ownership answers, no crossing
metadata on the joints. What this mechanism does that the planted checks
do not require: the cause taxonomy is carried ON each classified record
with its fix-class mapping visible (a wrong mapping is re-rulable per
instance, never silently baked in), and the layer map is DERIVED from the
inventory by rule (H35a's derive-never-hand-maintain, reused) so a new
capability lands in a layer the day it exists.

LAYER BOUNDARIES (R1): a priori, grade E, PROVISIONAL — the fix-class-I
ask (LAYER MAP ratification) stays OPEN; until Hussain ratifies the
one-pager, G9 placement findings emit AMBER-only and say PROVISIONAL.

Determinism: pure functions + one JSON projection writer; ``run_on``
threaded.
"""

from __future__ import annotations

import io
import json
import os
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from . import HEALTH_DATA_DIR
from .capability import Capability
from .finding import FindingMalformed
from .opportunity_replay import Trace
from .vocabulary import NonEvent, classify_non_event

LAYER_MAP_BASENAME = "layer_map.json"

# --------------------------------------------------------------------------
# H64 — the missed-opportunity cause taxonomy.
# --------------------------------------------------------------------------

#: cause -> (fix class or the H48 veto route, plain-words why). The
#: mapping is a priori (grade E) and carried on every record so a wrong
#: mapping is visible per instance and re-rulable, never silently baked.
MISS_CAUSES: Dict[str, Tuple[str, str]] = {
    "no_strategy": ("R", "nothing in the book could have taken it"),
    "strategy_not_selected": ("R", "a strategy existed; selection passed"),
    "selected_but_gated": ("G0", "a held gate is not a gap (H37 rule)"),
    "gate_incorrect": ("C", "the gate itself mis-evaluated"),
    "data_missing": ("D", "the series was absent"),
    "data_delayed": ("D", "the series arrived late"),
    "data_incorrect": ("D", "the series was wrong"),
    "regime_misclassified": ("C", "the regime label was wrong"),
    "universe_excluded": ("I", "the instrument was outside the universe"),
    "edge_underestimated": ("R", "the edge was real and scored too low"),
    "edge_overestimated": ("R", "chased where there was nothing"),
    "execution_infeasible": ("I", "no route could have filled it"),
    "risk_block": ("WASNT_ALLOWED", "risk vetoed it - not a failure"),
    "compliance_block": ("WASNT_ALLOWED", "compliance vetoed it - not a "
                                          "failure (Sharia screens are "
                                          "fail-closed by ruling)"),
    "authority_block": ("WASNT_ALLOWED", "authority vetoed it - not a "
                                         "failure"),
    "latency": ("I", "seen too late to act"),
    "orchestration_failure": ("C", "the pipeline broke between stages"),
    "api_failure": ("D", "a vendor/venue call failed"),
    "unknown": ("UNKNOWN", "cause not yet determinable (H47: absent "
                           "evidence says UNKNOWN)"),
}


@dataclass(frozen=True)
class ClassifiedMiss:
    opportunity_id: str
    first_lost_stage: Optional[str]
    cause: str
    fix_class_or_route: str
    mapping_basis: str
    non_event: Optional[NonEvent]


def classify_miss(trace: Trace, cause: str, *, basis: str,
                  ) -> ClassifiedMiss:
    """Layer the cause taxonomy over an H37 trace (wire, do not duplicate
    — the trace's first-lost stage is taken as given). Veto causes route
    to H48's WASNT_ALLOWED with the NonEvent attached rather than a fix
    class: a block is a decision, not a defect."""
    if cause not in MISS_CAUSES:
        raise FindingMalformed(
            f"miss cause {cause!r} not in the ruled taxonomy "
            f"({sorted(MISS_CAUSES)})")
    if not basis.strip():
        raise FindingMalformed("classification without a basis line is "
                               "unfalsifiable (R1)")
    route, why = MISS_CAUSES[cause]
    non_event = None
    if route == "WASNT_ALLOWED":
        non_event = NonEvent(
            what=f"opportunity {trace.opportunity_id} not taken",
            classification=classify_non_event(
                had_capability=True, was_authorised=False,
                was_vetoed=True),
            basis=f"{cause}: {why}")
    return ClassifiedMiss(
        opportunity_id=trace.opportunity_id,
        first_lost_stage=trace.first_lost,
        cause=cause,
        fix_class_or_route=route,
        mapping_basis=f"{why} (mapping a priori grade E, re-rulable "
                      f"per instance; instance basis: {basis})",
        non_event=non_event)


# --------------------------------------------------------------------------
# H65 (1) — the layer map, derived and PROVISIONAL.
# --------------------------------------------------------------------------

LAYERS = ("BODY", "BODY_BRAIN", "ASSURANCE_KERNEL", "SHADOW")

#: Path-prefix -> layer. A priori, grade E, PROVISIONAL until the
#: fix-class-I ratification; derived per capability by longest matching
#: prefix so a new module lands in a layer the day it exists.
_LAYER_RULES: Tuple[Tuple[str, str], ...] = (
    ("adaptive_apex/health/", "ASSURANCE_KERNEL"),
    ("adaptive_apex/execution/", "BODY"),
    ("adaptive_apex/connectors/", "BODY"),
    ("adaptive_apex/compliance/", "BODY"),
    ("adaptive_apex/runtime/", "BODY"),
    ("adaptive_apex/data_vendors/", "BODY"),
    ("adaptive_apex/series/", "BODY"),
    ("adaptive_apex/research/", "BODY_BRAIN"),
    ("adaptive_apex/prospecting/", "BODY_BRAIN"),
    ("adaptive_apex/strategy_testing/", "BODY_BRAIN"),
    ("adaptive_apex/alpha/", "BODY_BRAIN"),
    ("adaptive_apex/features/", "BODY_BRAIN"),
    ("adaptive_apex/indicators/", "BODY_BRAIN"),
    ("adaptive_apex/stats/", "BODY_BRAIN"),
    ("adaptive_apex/governance/", "ASSURANCE_KERNEL"),
    ("adaptive_apex/evidence/", "ASSURANCE_KERNEL"),
    ("scripts/", "BODY"),
)


def derive_layer(name: str) -> Optional[str]:
    """Longest-prefix rule; None = unmapped (a G9 question, not a guess)."""
    best: Tuple[int, Optional[str]] = (0, None)
    for prefix, layer in _LAYER_RULES:
        if name.startswith(prefix) and len(prefix) > best[0]:
            best = (len(prefix), layer)
    return best[1]


#: RATIFIED 2026-09-09 (one-pager §3, addendum 239): where a capability's
#: requirement HOME SPEC is unambiguous, home spec wins the layer — the
#: seven term-match artifact spans resolve by the home-package prefix of
#: the capability NAME; a genuine straddle (no derivable home) stays G9.
_HOME_PACKAGE_LAYER = {
    "health": "ASSURANCE_KERNEL",
    "prospecting": "BODY_BRAIN",
}

RATIFICATION_PAGE = "LAYER_MAP_RATIFICATION_ONE_PAGER.md"


def ratification_state(repo_root: str = ".") -> Optional[str]:
    """Reads the one-pager's Status line — the ruling lives in the
    ratified document, never duplicated here (R-002's lesson). Returns
    the ratification cite, or None while the page says DRAFT/absent."""
    path = os.path.join(repo_root, RATIFICATION_PAGE)
    if not os.path.exists(path):
        return None
    with io.open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("**Status:"):
                if "RATIFIED" in line:
                    return line.strip().strip("*. ").replace(
                        "**Status: ", "")
                return None
    return None


def _home_layer(cap_name: str) -> Optional[str]:
    if "/" in cap_name:
        return derive_layer(cap_name)
    if "." in cap_name:
        return _HOME_PACKAGE_LAYER.get(cap_name.split(".", 1)[0])
    return None


def derive_layer_map(inventory: Sequence[Capability],
                     ratification: Optional[str] = None,
                     ) -> Dict[str, object]:
    """Every capability -> exactly one layer or the unmapped list. The
    status stamp travels IN the artifact so no reader can quote the map
    without it (the false-green lesson applied to governance state).

    ``ratification`` — the cite from ``ratification_state`` (None =
    provisional). When ratified, the §3 home-spec rule applies: a span
    whose home package is unambiguous resolves to the home's layer with
    the resolution recorded on the row; a genuine straddle stays a
    G9_QUESTION either way.
    """
    rows: Dict[str, str] = {}
    unmapped: List[str] = []
    for cap in inventory:
        refs = list(cap.implementation_refs) or [cap.name]
        layers = {derive_layer(r) for r in refs}
        layers.discard(None)
        if len(layers) == 1:
            rows[cap.name] = next(iter(layers))
        elif len(layers) > 1:
            home = _home_layer(cap.name) if ratification else None
            if home is not None:
                rows[cap.name] = (f"{home} (span resolved by home spec, "
                                  "one-pager s3 ratified rule)")
            else:
                rows[cap.name] = ("G9_QUESTION: spans "
                                  + "+".join(sorted(layers)))
        else:
            unmapped.append(cap.name)
    status = (f"{ratification} — rules and span dispositions ratified; "
              "rows derived nightly, never hand-maintained (H35a)"
              if ratification else
              "PROVISIONAL - derived, not ratified; fix-class-I ask "
              "open (LAYER MAP ratification); G9 findings AMBER-only "
              "until ratified")
    return {
        "status": status,
        "basis": "path-prefix rules (coverage_closure._LAYER_RULES) + "
                 "the ratified home-spec span rule; derived per H35a's "
                 "derive-never-hand-maintain rule",
        "layers": LAYERS,
        "rows": rows,
        "unmapped": sorted(unmapped),
    }


def write_layer_map(layer_map: Dict[str, object],
                    root: str = HEALTH_DATA_DIR) -> str:
    path = os.path.join(root, LAYER_MAP_BASENAME)
    os.makedirs(root, exist_ok=True)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(path, json.dumps(layer_map, indent=1, sort_keys=True), encoding="utf-8")
    return path


def g9_placement_questions(layer_map: Dict[str, object]) -> List[str]:
    """The G9 consumer: capabilities spanning layers or unmapped are
    placement questions. Authority follows the map's own status stamp:
    AMBER-only while provisional; normal G9 findings once ratified."""
    ratified = "PROVISIONAL" not in str(layer_map["status"])
    tag = ("ratified map - G9 finding" if ratified
           else "PROVISIONAL map - AMBER-only")
    out = [f"{name}: {val} ({tag})"
           for name, val in sorted(dict(layer_map["rows"]).items())
           if str(val).startswith("G9_QUESTION")]
    out.extend(f"{name}: unmapped by the ruled rules - placement "
               "unanswerable until mapped"
               for name in layer_map["unmapped"])
    return out


# --------------------------------------------------------------------------
# H65 (2) — per-API eight-way status, as inventory questions.
# --------------------------------------------------------------------------

API_STATUSES = ("required", "sufficient", "excessive", "redundant",
                "missing", "unused", "broken", "unreliable")


@dataclass(frozen=True)
class ApiStatusAnswer:
    api: str
    status: str
    evidence: str

    def __post_init__(self):
        if self.status not in API_STATUSES:
            raise FindingMalformed(
                f"API status {self.status!r} not in {API_STATUSES}")
        if not self.evidence.strip():
            raise FindingMalformed("an API status without evidence is a "
                                   "vibe (H47)")


def api_status_questions(api: str,
                         answers: Sequence[ApiStatusAnswer] = (),
                         ) -> Dict[str, str]:
    """The eight questions for one API surface: answered where evidence
    exists, honestly UNMEASURED where not — never defaulted."""
    answered = {a.status: a.evidence for a in answers if a.api == api}
    return {status: answered.get(status,
                                 "UNMEASURED - no evidence recorded")
            for status in API_STATUSES}


# --------------------------------------------------------------------------
# H65 (3) — the six ownership questions.
# --------------------------------------------------------------------------

OWNERSHIP_QUESTIONS = ("decides", "executes", "verifies", "vetoes",
                       "learns", "escalates")


def ownership_answers(function_name: str,
                      declared: Dict[str, str]) -> Dict[str, str]:
    """All six, every time: a question with no declared owner answers
    UNANSWERED (a G5-shaped hole), never inherits a neighbour's owner."""
    out = {}
    for q in OWNERSHIP_QUESTIONS:
        out[q] = declared.get(q, f"UNANSWERED - no owner declared for "
                                 f"who {q} on {function_name} (G5-shaped)")
    return out


# --------------------------------------------------------------------------
# H65 (4) — crossing metadata on H40's joints.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class CrossingMetadata:
    joint: str
    authorised_by: str
    sensitivity: str      #: plain words: what leaks if this crossing leaks
    time_validity: str    #: how long a crossed value stays true


def audit_crossing(metadata: CrossingMetadata,
                   material: bool = True) -> List[str]:
    """Flags on the new metadata (amend-forward: H40's nine questions run
    unchanged elsewhere; these are the three v2.1 additions)."""
    flags: List[str] = []
    if material and not metadata.authorised_by.strip():
        flags.append(f"{metadata.joint}: UNAUTHORISED crossing - no "
                     "authorised_by on a material joint (H65/H40)")
    if not metadata.sensitivity.strip():
        flags.append(f"{metadata.joint}: sensitivity undeclared - what "
                     "leaks if this leaks is unknown")
    if not metadata.time_validity.strip():
        flags.append(f"{metadata.joint}: time validity undeclared - a "
                     "crossed value with no shelf life is stale the "
                     "moment it crosses")
    return flags
