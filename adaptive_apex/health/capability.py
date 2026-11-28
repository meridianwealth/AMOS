"""CAPABILITY — the eighth checker: does the right architecture exist at
all. Build step 15 (H34/H35/H36), plus step 21's necessity assessments and
decision taxonomy (H43) — same module because both consume the inventory.

THE GAP, NAMED BEFORE THE BUILD (R3): the seven existing checkers grade the
health of what exists; nothing graded whether what exists is what SHOULD
exist. The 2026-08-25 incident — one session building four things the repo
already had — is what that gap costs in one day; an orphan module, a
two-owner fact type, or a missing capability could sit unflagged forever.

WHAT THIS CHECKER IS, BY RULING (H34, ratified 2026-09-08):
read-only; writes only the ATTESTED ledger; AMBER-ONLY until its suites
earn authority per H12 — and its findings are NEVER freezes, in perpetuity:
work orders and owner asks only. This module therefore emits no RED,
deliberately, and ``capability_receipt`` enforces that cap in code.

THE INVENTORY (H35): derived from the traceability matrix, the measured
dependency graph, and the spec's component list — never hand-assumed
complete. Lifecycle statuses: the ruled v8 YAML enumerates EIGHT
(current / proposed / shadow / deprecated / missing / required / optional /
experimental) while citing "v2.1 s5's fifteen" — the v2.1 document did not
travel with the fold-in bundle and is not held by the estate (ledger
addendum 219), so the eight enumerated in the ratified YAML are the
governing set and the other seven are UNHELD, named as such. When the
document lands, extending this tuple is a spec-conformance act, not a
redesign.

OWNERSHIP (H35, wire-don't-duplicate): the estate's measured ownership
record is the single-writer map the lineage graph already derives — a fact
type's owner is its writer. Zero writers with readers = unowned (G5);
two-plus writers = contested (G5, and the ARCHITECTURE checker's
single-writer breach fires on the same evidence from its own lens: that
duplication is the independent-assurance kind H36 protects, not a copy).

CREATION GATE (H36): this checker may not propose a new capability without
the s26/s27 gate answered — ``CreationGateAnswers`` refuses incomplete
proposals at construction, and the preferred-sequence field forces the
existing -> composition -> interface -> configuration -> extension -> new
walk to be recorded.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, asdict
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from . import HEALTH_DATA_DIR
from .finding import (DECISION_KEYS, DECISION_TAXONOMY, GAP_CLASSES,
                      Finding, FindingMalformed, REQUIRED_VERIFICATION,
                      stable_finding_id)
from .graphs import MeasuredDependencyGraph, TraceabilityMatrix
from .ledger import CheckReceipt

MATRIX_BASENAME = "capability_matrix.json"

#: The eight ruled lifecycle statuses (v8 YAML H35 inventory_states).
LIFECYCLE_STATUSES = (
    "current", "proposed", "shadow", "deprecated", "missing",
    "required", "optional", "experimental")

#: v2.1 s5 names fifteen; the seven beyond the ruled eight are UNHELD —
#: the document is not in the estate (addendum 219). Named, not invented.
UNHELD_STATUSES_NOTE = ("v2.1 s5 cites fifteen lifecycle statuses; the "
                        "seven beyond the ruled eight are unheld until the "
                        "v2.1 document lands (I-class ask on record)")

#: H36 s8 overlap resolutions.
OVERLAP_RESOLUTIONS = ("merge", "separate", "redefine", "route",
                       "retain-with-boundary")


@dataclass(frozen=True)
class Capability:
    """One row of the live inventory."""

    name: str                      #: Canonical label (glossary spelling).
    status: str                    #: One primary status from the eight.
    requirement_refs: List[str]    #: Spec nodes that demand it.
    implementation_refs: List[str] #: Modules that provide it.
    owners: List[str]              #: From the single-writer map (measured).
    consumed_by: List[str]         #: Dependents (connection evidence).

    def __post_init__(self) -> None:
        if self.status not in LIFECYCLE_STATUSES:
            raise ValueError(
                f"status {self.status!r} is not one of the ruled eight "
                f"{LIFECYCLE_STATUSES}. ({UNHELD_STATUSES_NOTE})")


@dataclass(frozen=True)
class SpecRequirement:
    """A spec node the inventory derives 'required' rows from."""
    node: str
    terms: Tuple[str, ...]


def derive_inventory(matrix: TraceabilityMatrix,
                     requirements: Sequence[SpecRequirement],
                     graph: Optional[MeasuredDependencyGraph] = None,
                     module_scope: str = "adaptive_apex/",
                     ) -> List[Capability]:
    """The live inventory, DERIVED (H35: never hand-assumed complete):

    * a requirement with implementations -> ``current``;
    * a requirement with none -> ``missing`` (G8 candidate);
    * a module in scope matched by NO requirement -> an ORPHAN row,
      status ``current`` but with empty requirement_refs (G0/G8 asymmetry:
      the orphan finding it feeds is the planted-orphan DoD case).

    Owners come from the measured single-writer map when a graph is given;
    without lineage the owner list is empty and the ownership pass reports
    UNMEASURED rather than inventing owners.
    """
    caps: List[Capability] = []
    matched_modules: Set[str] = set()
    fact_owner: Dict[str, List[str]] = {}
    if graph is not None:
        fact_owner = {f: sorted(w) for f, w in graph.writers.items()}
    for req in requirements:
        row = matrix.row_for(req.node, req.terms)
        matched_modules.update(row.modules)
        owners = sorted({o for f, ws in fact_owner.items()
                         for o in ws if any(t in f for t in req.terms)})
        consumers = sorted({c for f, cs in
                            (graph.readers.items() if graph else [])
                            for c in cs if any(t in f for t in req.terms)})
        caps.append(Capability(
            name=req.node,
            status="current" if row.modules else "missing",
            requirement_refs=[req.node] if row.modules else [],
            implementation_refs=list(row.modules),
            owners=owners,
            consumed_by=consumers))
    for mod in matrix.modules():
        if not mod.startswith(module_scope) or mod in matched_modules:
            continue
        if mod.endswith("__init__.py"):
            continue    # a package marker is not a capability (refined
            # 2026-09-09 when the prospecting scope joined the scan)
        caps.append(Capability(
            name=mod, status="current",
            requirement_refs=[],           # orphan: nothing demands it
            implementation_refs=[mod],
            owners=[], consumed_by=[]))
    return caps


# --------------------------------------------------------------------------
# Gap classification and the checker's findings.
# --------------------------------------------------------------------------

def classify_capability(cap: Capability,
                        graph: Optional[MeasuredDependencyGraph] = None,
                        ) -> Optional[str]:
    """One G-class per finding-worthy condition, else None (healthy).
    Ownership classes need lineage evidence; without it they are not
    guessed (absence of evidence is 'unmeasured', not G5)."""
    if cap.status == "missing":
        return "G8"
    if not cap.requirement_refs and cap.implementation_refs:
        return "G8"     # orphan: implementation whose requirement is absent
    if graph is not None and len(cap.owners) >= 2:
        return "G5"
    return None


def ownership_pass(graph: MeasuredDependencyGraph) -> Dict[str, List[str]]:
    """Fact types with zero-or-multiple owners, from MEASURED lineage.
    Returns fact_type -> owners (empty list = unowned-with-readers)."""
    problems: Dict[str, List[str]] = {}
    for fact, writers in graph.writers.items():
        if len(writers) > 1:
            problems[fact] = sorted(writers)
    for fact, readers in graph.readers.items():
        if readers and fact not in graph.writers:
            problems[fact] = []
    return problems


def capability_receipt(run_on: str, question_id: str, outcome: str,
                       detail: str, inputs_note: str,
                       component_no: int = 50,
                       component_label: str = "Harness itself",
                       finding_id: Optional[str] = None) -> CheckReceipt:
    """Every CAPABILITY receipt goes through here: the H34 cap is enforced
    in code — this checker's raw outcome NEVER exceeds AMBER, because its
    findings are never freezes. A RED requested here is a bug in the
    caller and is refused loudly rather than quietly demoted."""
    if outcome == "RED":
        raise ValueError(
            "CAPABILITY may not emit RED (H34: findings are never freezes "
            "— work orders and owner asks only). Emit AMBER with the "
            "finding attached.")
    return CheckReceipt(
        run_on=run_on, checker="CAPABILITY", component_no=component_no,
        component_label=component_label, question_id=question_id,
        outcome=outcome, seed=None, inputs_note=inputs_note, detail=detail,
        finding_id=finding_id)


def capability_vindication(root: str = HEALTH_DATA_DIR) -> str:
    """The CAPABILITY lens's vindication, as ONE line. `HC-CAP`'s pin.

    *"The CAPABILITY lens reports a measured vindication or an explicit
    unmeasured state ONCE, never per gap class per night."* Before this it
    was stamped onto every finding the lens produced — 700 of them, 95% of
    the whole ledger — and measured nowhere.

    **It READS the ledger rather than asserting.** `VindicationLedger`
    already measures resolved-over-applied per runbook entry and already
    returns `None` for UNMEASURED, *"never a default number"*. The lens had
    its own hand-written sentence beside a mechanism that would have
    measured it. The day a gap-class work order closes, this line becomes a
    number with nobody editing prose.
    """
    from .closure_chain import GAP_CLASS_RUNBOOK
    from .runbooks import RUNBOOK, VindicationLedger
    ledger = VindicationLedger(root=root)
    rate = ledger.rate(GAP_CLASS_RUNBOOK)
    entry = next((e for e in RUNBOOK if e.entry_id == GAP_CLASS_RUNBOOK),
                 None)
    counts = ledger.counts.get(str(GAP_CLASS_RUNBOOK), [0, 0])
    where = (f"runbook {GAP_CLASS_RUNBOOK}"
             + (f" ({entry.symptom[:48]})" if entry else ""))
    if rate is None:
        return (f"CAPABILITY lens vindication: UNMEASURED — {where} has "
                f"{counts[1]} closure(s) on record, so there is no rate. "
                "Not a default and not zero.")
    return (f"CAPABILITY lens vindication: {rate:.0%} — {where}, "
            f"{counts[0]} of {counts[1]} closures resolved the symptom.")


def capability_finding(run_on: str, name: str, gap_class: str,
                       symptom: str, evidence: List[str],
                       decision: dict, fix_class: str = "G",
                       component_no: int = 50,
                       component_label: str = "Harness itself",
                       loop: str = "CROSS-CUTTING") -> Finding:
    """A CAPABILITY finding: gap class and decision are MANDATORY here by
    the record layer itself (finding.py validates); this helper only fills
    the envelope every capability finding shares."""
    return Finding(
        finding_id=stable_finding_id("CAP", name[:60]),
        run_on=run_on, seed=None, component_no=component_no,
        component_label=component_label, loop=loop, lens="CAPABILITY",
        symptom=symptom, question_ids=[f"CAP.{gap_class}"],
        evidence=evidence,
        # HC-CAP: the CAUSE, and only the cause. The lens-level vindication
        # statement that used to be appended here — "(vindication unmeasured
        # — new lens)" — was written onto all 700 CAPABILITY findings, which
        # is the pin's *"never per gap class per night"*. It is now reported
        # ONCE by `capability_vindication`.
        #
        # **Removing it also un-breaks the thing it described.**
        # `closure_chain.runbook_entry_of` attributed a finding by grepping
        # `"runbook N"` out of THIS string, so the disclaimer's own sentence
        # was what made the finding unattributable — and an unattributable
        # finding can never have its diagnosis vindicated. The claim was
        # self-fulfilling.
        likely_cause=f"{gap_class}: {GAP_CLASSES[gap_class]}",
        fix_class=fix_class,
        safe_change_envelope="nothing — CAPABILITY findings are work "
                             "orders and owner asks, never direct edits",
        verification_required=sorted(REQUIRED_VERIFICATION),
        do_not=["do not treat this as a freeze (H34)",
                "do not build before the H36 creation gate is answered"],
        gap_class=gap_class, decision=decision)


def reconcile(run_on: str, inventory: Sequence[Capability],
              graph: Optional[MeasuredDependencyGraph] = None,
              ) -> Tuple[List[CheckReceipt], List[Finding]]:
    """The nightly light pass: inventory reconciliation. One receipt per
    problem class plus a summary receipt; findings for each classified gap
    (the step-15 DoD cases: a planted orphan and a planted two-owner
    function both land here, G-classified)."""
    receipts: List[CheckReceipt] = []
    findings: List[Finding] = []
    for cap in inventory:
        g = classify_capability(cap, graph)
        if g is None:
            continue
        if g == "G8" and cap.implementation_refs and not cap.requirement_refs:
            symptom = (f"orphan: {cap.name} exists with no requirement "
                       "tracing to it")
            decision = {"choice": "connect",
                        "what": f"map {cap.name} to the requirement it "
                                "serves, or open retirement (H36 s28)",
                        "why": "an implementation nothing demands is either "
                               "an unrecorded requirement or dead weight",
                        "how": "owner names the spec node; else the "
                               "quarterly retirement question takes it",
                        "next_test": "inventory reconciliation shows the "
                                     "row with a non-empty requirement_refs"}
        elif g == "G8":
            symptom = (f"missing: requirement {cap.name} has no "
                       "implementation")
            decision = {"choice": "create",
                        "what": f"capability for {cap.name}",
                        "why": "a ruled requirement with no implementation",
                        "how": "through the H36 s27 creation gate — "
                               "existing/composition/interface/"
                               "configuration each shown insufficient first",
                        "next_test": "the requirement's row shows "
                                     "implementation_refs"}
        else:  # G5
            symptom = (f"ownership: {cap.name} has "
                       f"{len(cap.owners)} owners ({cap.owners})")
            decision = {"choice": "separate",
                        "what": "name ONE primary owner for the function",
                        "why": "zero or two-plus owners is a G5 finding "
                               "(H35); contested writes drift",
                        "how": "owner ruling on the primary; the others "
                               "become consumers or explicit delegates",
                        "next_test": "single-writer map shows one writer"}
        f = capability_finding(run_on, cap.name, g, symptom,
                               evidence=[f"inventory row: {asdict(cap)}"],
                               decision=decision)
        findings.append(f)
        receipts.append(capability_receipt(
            run_on, f"CAP.{g}.{cap.name[:40]}", "AMBER", symptom,
            inputs_note=f"inventory rows={len(inventory)}",
            finding_id=f.finding_id))
    if graph is not None:
        for fact, owners in ownership_pass(graph).items():
            symptom = (f"fact type {fact!r}: "
                       + (f"{len(owners)} writers {owners}" if owners
                          else "readers exist, no writer on record"))
            f = capability_finding(
                run_on, f"fact:{fact}", "G5", symptom,
                evidence=[f"single-writer map: {fact} -> {owners}"],
                decision={"choice": "separate" if owners else "connect",
                          "what": f"one primary owner for {fact!r}",
                          "why": "H35 ownership rule over measured lineage",
                          "how": ("owner ruling; delegates become explicit"
                                  if owners else "name the producer whose "
                                  "writes are not being recorded, or the "
                                  "readers' source is outside the estate"),
                          "next_test": "ownership_pass returns no row for "
                                       f"{fact!r}"})
            findings.append(f)
            receipts.append(capability_receipt(
                run_on, f"CAP.G5.{fact[:40]}", "AMBER", symptom,
                inputs_note="measured single-writer map",
                finding_id=f.finding_id))
    receipts.append(capability_receipt(
        run_on, "CAP.reconcile", "GREEN" if not findings else "AMBER",
        f"{len(inventory)} rows reconciled; {len(findings)} gap "
        f"finding(s)", inputs_note="traceability matrix + measured graph"))
    return receipts, findings


def truth_level_of(cap: Capability) -> str:
    """H46 (v9, 2026-09-09): the inventory's EXISTENCE AXIS, derived —
    never asserted. From inventory evidence alone a capability can be
    shown DESIGNED (a requirement with no implementation), IMPLEMENTED
    (code at a named path), or CONNECTED (lineage shows owners/readers);
    every higher level needs run/outcome evidence the inventory does not
    hold, so the derivation STOPS here rather than flattering (no lower
    level silently represented as higher — H46's own rule applied to
    this function)."""
    if cap.status == "missing" or not cap.implementation_refs:
        return "DESIGNED"
    if cap.owners or cap.consumed_by:
        return "CONNECTED"
    return "IMPLEMENTED"


def write_matrix(inventory: Sequence[Capability],
                 root: str = HEALTH_DATA_DIR) -> str:
    """The capability matrix (v2.1 s48) as a REPORTING surface generated
    from the inventory — a projection, rebuilt each run, never edited.
    Rows carry the H46 existence axis beside the lifecycle status (the
    two axes of H35/H46), derived per row at write time."""
    os.makedirs(root, exist_ok=True)
    path = os.path.join(root, MATRIX_BASENAME)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(path, json.dumps({"statuses": LIFECYCLE_STATUSES,
                   "unheld_statuses_note": UNHELD_STATUSES_NOTE,
                   "existence_axis_note": (
                       "truth_level per H46 (v9): derived from inventory "
                       "evidence only, capped at CONNECTED — levels above "
                       "need run/outcome evidence the inventory does not "
                       "hold"),
                   "rows": [{**asdict(c), "truth_level": truth_level_of(c)}
                            for c in inventory]}, sort_keys=True, indent=1), encoding="utf-8")
    return path


# --------------------------------------------------------------------------
# H36: the creation gate. No new capability without the s26/s27 answers.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class CreationGateAnswers:
    """The s27 gate, answered in full or refused at construction. The
    preferred sequence (s30) is a WALK: each cheaper option must be named
    insufficient before 'new capability' can be proposed — complexity must
    earn its existence (R-002 stated prospectively)."""

    gap_proven: str                    #: The named gap and its evidence.
    existing_insufficient: str         #: Why no existing capability serves.
    composition_insufficient: str      #: Why composing existing ones fails.
    configuration_insufficient: str    #: Why configuration cannot close it.
    interface_change_insufficient: str #: Why an interface change cannot.
    minimum_capability: str            #: The smallest thing that closes it.
    authority: str                     #: Who rules the adoption (fix class).
    tests: str                         #: The planted case that will pin it.
    rollback: str                      #: How it comes back out.

    def __post_init__(self) -> None:
        blank = [k for k, v in asdict(self).items() if not str(v).strip()]
        if blank:
            raise FindingMalformed(
                f"creation gate refused: {blank} unanswered. No new "
                "capability may be proposed without the full s26/s27 "
                "answers (H36).")


# --------------------------------------------------------------------------
# H43 (step 21): necessity assessments — MetaBrain, Remediation Engine.
# --------------------------------------------------------------------------

#: The two components the estate report carries STANDING necessity lines
#: for (v8 YAML H43). Their function lists come from the ruled H-texts —
#: the v2.1 document that first named them is not held, so the functions
#: are those the ratified rulings describe, stated per line.
ASSESSED_COMPONENTS = ("MetaBrain", "Remediation Engine")

NOT_REQUIRED = "NOT-CURRENTLY-REQUIRED"
FUNCTIONAL_GAP = "FUNCTIONAL-GAP"


@dataclass(frozen=True)
class NecessityLine:
    component: str
    status: str                 #: NOT-CURRENTLY-REQUIRED | FUNCTIONAL-GAP.
    evidence: List[str]         #: What covers each function, per line.
    missing_functions: List[str]  #: Exact names when FUNCTIONAL-GAP.


def assess_necessity(component: str,
                     required_functions: Dict[str, Optional[str]],
                     ) -> NecessityLine:
    """The s26-style evidence rule: a component is required only when a
    function it would own is covered by NOTHING in the live inventory.
    ``required_functions`` maps function -> the existing capability that
    covers it (None = uncovered). Never 'build X': a gap names the exact
    missing functions."""
    if component not in ASSESSED_COMPONENTS:
        raise ValueError(f"{component!r} is not a standing-assessment "
                         f"subject; the two are {ASSESSED_COMPONENTS}")
    missing = sorted(f for f, covered in required_functions.items()
                     if not covered)
    evidence = [f"{f}: covered by {covered}" for f, covered
                in sorted(required_functions.items()) if covered]
    if missing:
        return NecessityLine(component, FUNCTIONAL_GAP, evidence, missing)
    return NecessityLine(component, NOT_REQUIRED, evidence, [])


def standing_necessity_lines(run_on: str) -> List[NecessityLine]:
    """The two standing lines, evaluated against what the estate holds
    TODAY. Function coverage is stated per line so a reader can check each
    claim (R1); when the estate gains or loses a capability these lines
    change, which is the point of them being standing."""
    # A function is MISSING (None) only when a RULED requirement demands
    # it and nothing covers it — the s26 evidence rule. A function nothing
    # demands, and a function REJECTED by ruling, are both named with
    # their reason as coverage: decisions and non-requirements must not
    # read as gaps (first live run of this surface, 2026-09-09, showed
    # both misreporting as FUNCTIONAL-GAP; corrected the same run).
    metabrain = assess_necessity("MetaBrain", {
        "cross-loop goal arbitration":
            "DOUBLE_LOOP checker (goal contract, attribution, drift)",
        "estate-wide anomaly synthesis":
            "H33 recurrence charts + storm mode (authority.py)",
        "self-directed replanning":
            "no ruled requirement demands this function (s26 test not "
            "passed) — named so the absence is visible, not absorbed",
    })
    remediation = assess_necessity("Remediation Engine", {
        "closure sequencing and verification":
            "remediation_controller.py (H38a, orchestrate-only)",
        "false-closure detection":
            "remediation_controller.py false-closure check (H39)",
        "counterfactual authority earning":
            "shadow ledger (H38b, shadow-first)",
        "autonomous fix application":
            "REJECTED by ruling (H38a): B_FULL breaches the mandate "
            "constraint by construction — a decision on record, not a gap",
    })
    return [metabrain, remediation]


def necessity_receipts(run_on: str,
                       lines: Sequence[NecessityLine]) -> List[CheckReceipt]:
    out = []
    for ln in lines:
        detail = f"{ln.component}: {ln.status}"
        if ln.missing_functions:
            detail += (" — exact missing functions: "
                       + "; ".join(ln.missing_functions)
                       + " (never 'build X'; the H36 gate governs any "
                         "proposal, and ruling-rejected functions are "
                         "recorded as decisions, not gaps)")
        out.append(capability_receipt(
            run_on, f"CAP.necessity.{ln.component.replace(' ', '_')}",
            "GREEN" if ln.status == NOT_REQUIRED else "AMBER",
            detail, inputs_note="; ".join(ln.evidence) or "no coverage"))
    return out
