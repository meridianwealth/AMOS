"""H66–H67 — observability states, active unobservability, instrument debt
(v10 build step 31).

THE GAP, NAMED BEFORE THE BUILD (R3): "we can't see that" was a terminal
sentence in this estate. The H49 unknown object records WHAT is unknown
and the next best test, but nothing classified whether a state COULD be
seen, what instrument would make it seeable, what that costs, or when
"cannot observe" has actually been earned rather than assumed — the
sim's B1 class (unobservable-state faults) cost v9 290 damage-days
against v10's 18 precisely because detection waited on downstream
damage. What this mechanism does that the planted checks do not
require: the four states are importable vocabulary for any surface, the
debt fields join H61's EXISTING register (one register, never a second
ledger — H67's own words), and instrument proposals are work-order
shaped so the estate's queue machinery carries them unchanged.

TRIM BASIS (R1): FRDBA's ten observability grades collapsed to FOUR
decision-relevant states (ruled trim, v10 design; the ten-grade
state-space cost finding). Instrument cost-gating: start minimal, add
as needed (grade B — over-instrumentation economics; alert fatigue is
the top obstacle to response). FRDBA itself is NOT HELD (v10 master's
marked correction); these ruling texts are the estate's own content.

Determinism: pure functions + the H61 jsonl surfaces; ``run_on``
threaded by callers.
"""

from __future__ import annotations

import io
import json
import os
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from . import HEALTH_DATA_DIR
from .finding import FindingMalformed
from .honesty import BLIND_SPOTS_BASENAME, _append_jsonl, _read_jsonl

#: H66's four observability states — the decision-relevant distinctions.
OBSERVABILITY_STATES = (
    "OBSERVABLE",                   # directly or via existing signals
    "INFERABLE",                    # from multiple observables / reconstruction
    "INSTRUMENTABLE",               # a named instrument would make it observable
    "UNRESOLVED_AFTER_EXHAUSTION",  # claimable only after demonstrated exhaustion
)

#: H66's why-unobservable taxonomy (the H49 unknown-object extension).
WHY_UNOBSERVABLE = (
    "data", "instrumentation", "timing", "resolution", "access",
    "capability", "authority", "external", "fundamental",
)


@dataclass(frozen=True)
class ObservabilityClassification:
    """One material state's observability answer. Cannot-observe is an
    investigation, never a terminal answer: every non-OBSERVABLE state
    carries its why, its proxies, and the ROUTE to the next state; the
    fourth state additionally proves the envelope was exhausted and
    carries its quarterly re-challenge date."""
    state_name: str
    observability: str
    why_unobservable: str = ""            #: from WHY_UNOBSERVABLE, "" if OBSERVABLE
    proxy_signals: Tuple[str, ...] = ()
    route_to_next_state: str = ""
    exhaustion_evidence: str = ""          #: required for the fourth state
    requalify_on: str = ""                 #: ISO date, quarterly re-challenge

    def __post_init__(self):
        if self.observability not in OBSERVABILITY_STATES:
            raise FindingMalformed(
                f"observability {self.observability!r} not in "
                f"{OBSERVABILITY_STATES} (H66)")
        if self.observability != "OBSERVABLE":
            if self.why_unobservable not in WHY_UNOBSERVABLE:
                raise FindingMalformed(
                    f"non-observable state needs a why from "
                    f"{WHY_UNOBSERVABLE} (H66); got "
                    f"{self.why_unobservable!r}")
            if not self.route_to_next_state.strip():
                raise FindingMalformed(
                    "cannot-observe is an investigation, never a terminal "
                    "answer (H66): the route to the next state may not be "
                    "blank")
        if self.observability == "UNRESOLVED_AFTER_EXHAUSTION":
            if not self.exhaustion_evidence.strip():
                raise FindingMalformed(
                    "the fourth state is CLAIMED only after the "
                    "investigation envelope is demonstrably exhausted "
                    "(H66); evidence blank")
            if not self.requalify_on.strip():
                raise FindingMalformed(
                    "the fourth state is re-challenged quarterly (H66); "
                    "requalify_on blank")


# --------------------------------------------------------------------------
# H67 — instrument proposals and observability debt.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class InstrumentProposal:
    """The cheapest-reliable-instrument answer for an INSTRUMENTABLE
    state, work-order shaped. Cost-gated at proposal; telemetry carries
    an owner and a retirement condition so instrumentation can be
    REMOVED when its question closes — instruments are debt, not
    trophies."""
    state_name: str
    instrument: str
    cost_line: str                #: what it costs to build and run (R1 basis)
    owner: str
    retirement_condition: str

    def __post_init__(self):
        for name in ("instrument", "cost_line", "owner",
                     "retirement_condition"):
            if not getattr(self, name).strip():
                raise FindingMalformed(
                    f"instrument proposal field {name} may not be blank "
                    "(H67): an uncosted or unretirable instrument is "
                    "refused at proposal")


#: H67's debt severities; CRITICAL blocks sufficiency claims while open.
DEBT_SEVERITIES = ("LOW", "MODERATE", "HIGH", "CRITICAL")


def add_observability_debt(run_on: str, *, state_name: str, owner: str,
                           materiality: str, reason: str, impact: str,
                           workaround: str,
                           proposal: Optional[InstrumentProposal],
                           severity: str, priority: str,
                           target_cadence: str,
                           root: str = HEALTH_DATA_DIR) -> Dict[str, object]:
    """H67: the debt fields join H61's EXISTING blind-spot register —
    one register, never a second ledger. Rows are distinguishable by
    the ``kind`` field; H61's own readers ignore unknown kinds and its
    rows lack the field entirely (amend-forward)."""
    if severity not in DEBT_SEVERITIES:
        raise FindingMalformed(
            f"debt severity {severity!r} not in {DEBT_SEVERITIES}")
    row = {"kind": "observability_debt", "run_on": run_on,
           "state_name": state_name, "owner": owner,
           "materiality": materiality, "reason": reason, "impact": impact,
           "workaround": workaround,
           "proposed_instrument": (asdict(proposal) if proposal else None),
           "severity": severity, "priority": priority,
           "target_cadence": target_cadence, "status": "OPEN"}
    _append_jsonl(os.path.join(root, BLIND_SPOTS_BASENAME), row)
    return row


def close_observability_debt(run_on: str, state_name: str, evidence: str,
                             root: str = HEALTH_DATA_DIR) -> None:
    """Append-only close marker (the register never rewrites)."""
    if not evidence.strip():
        raise FindingMalformed("debt closes on evidence, never on tidiness")
    _append_jsonl(os.path.join(root, BLIND_SPOTS_BASENAME),
                  {"kind": "observability_debt_close", "run_on": run_on,
                   "state_name": state_name, "evidence": evidence})


def open_critical_debt(root: str = HEALTH_DATA_DIR) -> List[str]:
    """CRITICAL debt items still open (append-only: a close row lifts)."""
    opened: Dict[str, Dict] = {}
    for row in _read_jsonl(os.path.join(root, BLIND_SPOTS_BASENAME)):
        kind = row.get("kind")
        if kind == "observability_debt" and row.get("severity") == "CRITICAL":
            opened[str(row["state_name"])] = row
        elif kind == "observability_debt_close":
            opened.pop(str(row.get("state_name")), None)
    return sorted(opened)


def sufficiency_claim(root: str = HEALTH_DATA_DIR) -> Tuple[bool, str]:
    """H67's teeth: CRITICAL observability debt BLOCKS any claim of
    system sufficiency while open. Returns (allowed, plain words)."""
    crit = open_critical_debt(root)
    if crit:
        return (False,
                f"sufficiency claim BLOCKED: {len(crit)} CRITICAL "
                f"observability debt item(s) open ({', '.join(crit[:5])}"
                + ("..." if len(crit) > 5 else "") + ") — a system that "
                "cannot see a critical state may not claim sufficiency "
                "(H67)")
    return (True, "no critical observability debt open")
