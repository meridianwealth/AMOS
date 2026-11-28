"""H61–H63 — the architecture-honesty ledgers: blind spots, observability,
complexity debt, the external-discovery penalty (v9 build step 29).

THE GAP, NAMED BEFORE THE BUILD (R3): the assurance system reported on
everything except ITSELF as a lens-holder — nothing recorded what it
structurally could not see (so every report implied completeness), nothing
priced components against their complexity (so H36's quarterly
simplification pass had no feed), and a human finding a failure first was
an anecdote rather than a scored miss (the H35a vendor-catalogue discovery
had nowhere to LAND until this module). What this mechanism does that the
planted checks do not require: all three surfaces are standing ledgers
under ``data/health/`` with append/read APIs any pass can write, and the
self-vs-external ratio is computable at any date from the ledger alone.

Determinism: ``run_on`` threaded; append-only JSONL, same posture as
ATTESTED.
"""

from __future__ import annotations

import io
import json
import os
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from . import HEALTH_DATA_DIR
from .finding import FindingMalformed
from adaptive_apex.governance.locked_append import open_append

BLIND_SPOTS_BASENAME = "blind_spot_register.jsonl"
OBSERVABILITY_BASENAME = "observability_ledger.jsonl"
COMPLEXITY_BASENAME = "complexity_debt.jsonl"
EXTERNAL_BASENAME = "external_discoveries.jsonl"


def _append_jsonl(path: str, row: Dict[str, object]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open_append(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, sort_keys=True) + "\n")


def _read_jsonl(path: str) -> List[Dict[str, object]]:
    if not os.path.exists(path):
        return []
    from adaptive_apex.governance import jsonl_rows as _jr
    return _jr.rows(path)


# --------------------------------------------------------------------------
# H61 — blind spots and observability.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class BlindSpot:
    blind_spot: str
    why_it_exists: str
    impact: str
    probability: str          #: words or a graded figure — never invented
    detectability: str
    current_mitigation: str
    required_capability: str
    owner: str
    next_test: str
    human_decision_required: str

    def __post_init__(self):
        for name in ("blind_spot", "why_it_exists", "impact", "owner",
                     "next_test"):
            if not getattr(self, name).strip():
                raise FindingMalformed(
                    f"blind spot field {name} may not be blank (H61): a "
                    "blind spot without an owner and a next test is a "
                    "confession, not a register entry")


@dataclass(frozen=True)
class ObservabilityEntry:
    subject: str
    can_observe: str
    is_observed: str
    cannot_observe: str
    why_not: str
    proxy: str
    proxy_confidence: str
    capability_to_close: str

    def __post_init__(self):
        if not self.subject.strip():
            raise FindingMalformed("observability entry needs a subject")
        if self.cannot_observe.strip() and not self.why_not.strip():
            raise FindingMalformed(
                "an unobservable named without its why is a shrug (H61)")


class HonestyLedgers:
    """The two H61 surfaces + H62's complexity ledger, one root."""

    def __init__(self, root: str = HEALTH_DATA_DIR) -> None:
        self.root = root

    # -- blind spots --
    def add_blind_spot(self, run_on: str, spot: BlindSpot) -> None:
        _append_jsonl(os.path.join(self.root, BLIND_SPOTS_BASENAME),
                      {"run_on": run_on, **asdict(spot)})

    def blind_spots(self) -> List[Dict[str, object]]:
        return _read_jsonl(os.path.join(self.root, BLIND_SPOTS_BASENAME))

    # -- observability --
    def add_observability(self, run_on: str,
                          entry: ObservabilityEntry) -> None:
        _append_jsonl(os.path.join(self.root, OBSERVABILITY_BASENAME),
                      {"run_on": run_on, **asdict(entry)})

    def observability(self) -> List[Dict[str, object]]:
        return _read_jsonl(os.path.join(self.root,
                                        OBSERVABILITY_BASENAME))

    def render(self) -> List[str]:
        """The assurance-of-assurance report surface: plain words, one
        line per entry, owners and next tests visible — the DoD's
        'render with owners and next tests'."""
        lines: List[str] = []
        for row in self.blind_spots():
            lines.append(
                f"BLIND SPOT: {row['blind_spot']} — owner {row['owner']}; "
                f"next test: {row['next_test']}; mitigation: "
                f"{row['current_mitigation'] or 'none'}")
        for row in self.observability():
            if str(row.get("cannot_observe", "")).strip():
                lines.append(
                    f"CANNOT OBSERVE: {row['subject']}: "
                    f"{row['cannot_observe']} (why: {row['why_not']}; "
                    f"proxy: {row['proxy'] or 'none'} at "
                    f"{row['proxy_confidence'] or 'n/a'})")
        return lines


# --------------------------------------------------------------------------
# H62 — complexity debt and over-simplification.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class ComplexityEntry:
    component: str
    purpose: str
    cost: str                 #: plain words + figures where measured
    dependencies: Tuple[str, ...]
    value: str
    value_band: str           #: low | medium | high — declared, re-rulable
    complexity_band: str      #: low | medium | high
    usage: str
    failure_surface: str
    alternative: str
    retirement_condition: str

    def __post_init__(self):
        for name in ("value_band", "complexity_band"):
            if getattr(self, name) not in ("low", "medium", "high"):
                raise FindingMalformed(
                    f"{name} must be low|medium|high (H62); bands are "
                    "declared and re-rulable, not free text")
        if not self.retirement_condition.strip():
            raise FindingMalformed(
                "a component without a retirement condition is immortal "
                "by accident (H62)")


def add_complexity_entry(run_on: str, entry: ComplexityEntry,
                         root: str = HEALTH_DATA_DIR) -> None:
    _append_jsonl(os.path.join(root, COMPLEXITY_BASENAME),
                  {"run_on": run_on, **asdict(entry)})


def simplification_candidates(entries: Sequence[ComplexityEntry],
                              ) -> List[str]:
    """Low value + high complexity -> candidate for H36's quarterly pass.
    A candidate is a QUESTION for the pass, never an act."""
    return [e.component for e in entries
            if e.value_band == "low" and e.complexity_band == "high"]


@dataclass(frozen=True)
class SimplificationTest:
    """H62's symmetric control: every simplification answers these before
    it lands; a degraded answer is an over-simplification finding."""
    removed: str
    why: str
    what_depended_on_it: Tuple[str, ...]
    capability_it_provided: str
    degraded: str    #: "" = nothing degraded; else the plain-words loss

    def over_simplification_finding(self) -> Optional[str]:
        if self.degraded.strip():
            return (f"OVER-SIMPLIFICATION: removing {self.removed} "
                    f"degraded: {self.degraded} — symmetric finding "
                    "class with complexity (H62)")
        return None


# --------------------------------------------------------------------------
# SAS-§10 defeater register (landed 2026-09-11, v10 act; obligation
# ratified addendum 251): known-but-unrefuted doubts against a CLOSED
# claim are enumerated and explicitly accepted as residual — never
# summarized away. Rows join the blind-spot register (one register).
# --------------------------------------------------------------------------

def add_defeater(run_on: str, *, claim_id: str, doubt: str,
                 status: str, acceptance_basis: str = "",
                 root: str = HEALTH_DATA_DIR) -> Dict[str, object]:
    """``status``: REFUTED (with basis) or ACCEPTED_RESIDUAL (with the
    explicit acceptance basis — negligible-risk shown, per the
    eliminative discipline). Anything else is an open doubt and the
    claim may not present as unchallenged."""
    if status not in ("REFUTED", "ACCEPTED_RESIDUAL", "OPEN"):
        raise FindingMalformed("defeater status: REFUTED, "
                               "ACCEPTED_RESIDUAL, or OPEN")
    if status != "OPEN" and not acceptance_basis.strip():
        raise FindingMalformed(
            "a REFUTED/ACCEPTED_RESIDUAL defeater carries its basis — "
            "an unexplained disposition is summarizing away (SAS-§10)")
    row = {"kind": "defeater", "run_on": run_on, "claim_id": claim_id,
           "doubt": doubt, "status": status,
           "acceptance_basis": acceptance_basis}
    _append_jsonl(os.path.join(root, BLIND_SPOTS_BASENAME), row)
    return row


def open_defeaters(claim_id: str,
                   root: str = HEALTH_DATA_DIR) -> List[str]:
    """Doubts still OPEN against a claim (append-only: the latest row
    per doubt wins)."""
    state: Dict[str, str] = {}
    for row in _read_jsonl(os.path.join(root, BLIND_SPOTS_BASENAME)):
        if row.get("kind") == "defeater" and row.get("claim_id") == claim_id:
            state[str(row["doubt"])] = str(row["status"])
    return sorted(d for d, s in state.items() if s == "OPEN")


# --------------------------------------------------------------------------
# H63 — the external-discovery penalty.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class ExternalDiscovery:
    """A human found it first. Every field is the post-mortem the ruling
    demands; ``entry`` numbers are assigned by the ledger reader, order
    of append."""
    discovered_on: str
    discovered_by: str
    what_was_missed: str
    why_missed: str
    was_observable: bool
    why_system_missed_it: str
    required_new: str

    def __post_init__(self):
        for name in ("what_was_missed", "why_missed",
                     "why_system_missed_it", "required_new"):
            if not getattr(self, name).strip():
                raise FindingMalformed(
                    f"external-discovery field {name} may not be blank "
                    "(H63): an unexplained miss will be missed again")


def record_external_discovery(run_on: str, d: ExternalDiscovery,
                              root: str = HEALTH_DATA_DIR,
                              ) -> Dict[str, object]:
    path = os.path.join(root, EXTERNAL_BASENAME)
    entry_no = len(_read_jsonl(path)) + 1
    row = {"entry": entry_no, "recorded_on": run_on, **asdict(d),
           "basis": "H63 external-discovery penalty"}
    _append_jsonl(path, row)
    return row


def discovery_ratio(*, self_detected: int, root: str = HEALTH_DATA_DIR,
                    ) -> Dict[str, object]:
    """The standing metric: self-detected vs externally-discovered.
    ``self_detected`` comes from the caller's ledger count (findings the
    checkers raised themselves); external count comes from this ledger.
    Reported as the pair plus the share — REPORTING ONLY, no verdict."""
    external = len(_read_jsonl(os.path.join(root, EXTERNAL_BASENAME)))
    total = self_detected + external
    return {
        "self_detected": self_detected,
        "externally_discovered": external,
        "self_detected_share_reporting_only":
            (round(self_detected / total, 3) if total else
             "unmeasured (no findings yet)"),
    }
