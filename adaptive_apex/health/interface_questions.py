"""Interface sufficiency and minimum information. Build step 18 (H40).

THE NINE QUESTIONS (H40's ruled text) become checker questions on every
MATERIAL JOINT — an edge of the measured dependency graph — asked over the
evidence the estate already writes. HARMONY owns the timing half it
already watches; ARCHITECTURE owns the sufficiency half; this module is
the sufficiency half's engine and emits under the CAPABILITY/ARCHITECTURE
receipts the runner routes.

WIRE, DO NOT DUPLICATE (the ruling's own words): both boundary questions
are detectable from lineage records the truth layer already writes —
* a component reading facts with no declared need is a KNOWLEDGE BOUNDARY
  VIOLATION (AMBER, G3): lineage shows the read, the declared-needs map
  does not contain it. This is graphs.reconcile_declared's
  ``observed_without_declaration`` set read from the boundary side.
* a component lacking a fact its responsibility requires is an
  INFORMATION SUFFICIENCY GAP (AMBER, G3): the declared need exists, the
  lineage shows no satisfying read ever happened.

WHAT IS MEASURABLE TONIGHT vs NAMED-WAITING: of the nine questions, four
are answerable from lineage alone (request/information sendable — the
write exists; replayable + auditable — every crossing reconstructs from
recorded events); the other five (interpretable, response returns,
verifiable, failure detectable, safely terminable) need joint-level
contract records the estate does not yet write — those SKIP naming that
input, per the monitors.py discipline. None may pass unmeasured.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .finding import Finding, REQUIRED_VERIFICATION, stable_finding_id
from .graphs import LineageEvent, MeasuredDependencyGraph
from .ledger import CheckReceipt

#: H40's nine, canonical order and spelling (v8 YAML nine_questions).
NINE_QUESTIONS = (
    "request sendable", "information sendable", "receiver interprets",
    "response returns", "response verifiable", "failure detectable",
    "replayable", "auditable", "safely terminable")

#: The five that need joint contract records the estate does not write
#: yet. They SKIP with this named input — the moment such records exist,
#: they evaluate (the monitors.py discipline).
NEEDS_CONTRACT_RECORDS = (
    "receiver interprets", "response returns", "response verifiable",
    "failure detectable", "safely terminable")


@dataclass(frozen=True)
class Joint:
    """One material joint: producer -> consumer over a fact type."""
    producer: str
    consumer: str
    fact_type: str


def material_joints(graph: MeasuredDependencyGraph) -> List[Joint]:
    """Every measured edge, factored by the fact type that carries it."""
    joints: List[Joint] = []
    for fact, readers in graph.readers.items():
        writers = graph.writers.get(fact, set())
        for w in sorted(writers):
            for r in sorted(readers):
                if w != r:
                    joints.append(Joint(w, r, fact))
    return joints


def audit_joint(run_on: str, joint: Joint,
                graph: MeasuredDependencyGraph) -> List[CheckReceipt]:
    """The nine questions for one joint. Four evaluate from lineage; five
    SKIP naming the missing contract records. An un-auditable crossing —
    a consumer read with NO recorded producer write — fails 'auditable'
    and 'replayable' (the crossing cannot be reconstructed)."""
    receipts: List[CheckReceipt] = []
    writes = [e for e in graph.events
              if e.action == "write" and e.fact_type == joint.fact_type
              and e.task == joint.producer]
    reads = [e for e in graph.events
             if e.action == "read" and e.fact_type == joint.fact_type
             and e.task == joint.consumer]
    auditable = bool(writes) and bool(reads)
    replay_ok = auditable and all(
        any(w.tick <= r.tick for w in writes) for r in reads)

    def rec(q: str, outcome: str, detail: str) -> None:
        receipts.append(CheckReceipt(
            run_on=run_on, checker="CAPABILITY", component_no=48,
            component_label="Shared truth layer",
            question_id=f"H40.{joint.producer}->{joint.consumer}"
                        f".{q.replace(' ', '_')}",
            outcome=outcome, seed=None,
            inputs_note=f"fact={joint.fact_type} writes={len(writes)} "
                        f"reads={len(reads)}",
            detail=detail))

    rec("request sendable", "GREEN" if reads else "AMBER",
        "consumer's read is on the lineage record" if reads else
        "no recorded read — the request may not be reaching the joint")
    rec("information sendable", "GREEN" if writes else "AMBER",
        "producer's write is on the lineage record" if writes else
        "no recorded write from the producer on this fact type")
    rec("auditable", "GREEN" if auditable else "AMBER",
        "crossing reconstructs from recorded events" if auditable else
        f"UN-AUDITABLE crossing: {joint.consumer} reads "
        f"{joint.fact_type!r} with no recorded producer write — the "
        "crossing cannot be reconstructed (H40)")
    rec("replayable", "GREEN" if replay_ok else "AMBER",
        "every read has a preceding recorded write" if replay_ok else
        "a read precedes every recorded write — replay would not "
        "reproduce the crossing")
    for q in NEEDS_CONTRACT_RECORDS:
        rec(q, "SKIPPED",
            f"UNMEASURED — waiting on: joint contract records for "
            f"{joint.fact_type!r} (none written yet; evaluates without a "
            "registry change when they exist)")
    return receipts


# --------------------------------------------------------------------------
# The two boundary questions (H40, ss18/20).
# --------------------------------------------------------------------------

def boundary_findings(run_on: str, graph: MeasuredDependencyGraph,
                      declared_needs: Dict[str, Set[str]],
                      ) -> Tuple[List[CheckReceipt], List[Finding]]:
    """``declared_needs`` maps task -> fact types it declares it needs.
    Reads outside the declaration are KNOWLEDGE BOUNDARY VIOLATIONS;
    declared needs with no satisfying read are INFORMATION SUFFICIENCY
    GAPS. Both AMBER, both G3 (never freezes)."""
    receipts: List[CheckReceipt] = []
    findings: List[Finding] = []

    observed: Dict[str, Set[str]] = {}
    for e in graph.events:
        if e.action == "read":
            observed.setdefault(e.task, set()).add(e.fact_type)

    def add(kind: str, task: str, fact: str, symptom: str,
            decision: dict) -> None:
        f = Finding(
            finding_id=stable_finding_id("CAP", kind, task, fact),
            run_on=run_on, seed=None, component_no=48,
            component_label="Shared truth layer", loop="CROSS-CUTTING",
            lens="CAPABILITY", symptom=symptom,
            question_ids=[f"H40.boundary.{kind}"],
            evidence=[f"lineage: task={task} fact={fact}; declared="
                      f"{sorted(declared_needs.get(task, set()))}"],
            likely_cause=f"{kind} (G3, runbook 21)",
            fix_class="C" if kind == "knowledge_boundary_violation" else "D",
            safe_change_envelope="the declaration or the read path; "
                                 "never the record store",
            verification_required=sorted(REQUIRED_VERIFICATION),
            do_not=["do not widen the declaration to silence the finding "
                    "without the owner's reason on record"],
            gap_class="G3", decision=decision)
        findings.append(f)
        receipts.append(CheckReceipt(
            run_on=run_on, checker="CAPABILITY", component_no=48,
            component_label="Shared truth layer",
            question_id=f"H40.boundary.{kind}.{task}",
            outcome="AMBER", seed=None,
            inputs_note=f"task={task} fact={fact}",
            detail=symptom, finding_id=f.finding_id))

    for task, facts in sorted(observed.items()):
        if task not in declared_needs:
            continue    # no declaration on file: reported by coverage, not
            # guessed into a violation (absence of declaration is not
            # evidence of boundary breach)
        undeclared = sorted(facts - declared_needs[task])
        for fact in undeclared:
            add("knowledge_boundary_violation", task, fact,
                f"KNOWLEDGE BOUNDARY VIOLATION: {task} reads {fact!r} "
                "with no declared need (H40 s20)",
                {"choice": "reconfigure",
                 "what": f"either declare {task}'s need for {fact!r} with "
                         "its reason, or remove the read",
                 "why": "a component reading facts with no declared need "
                        "is how hidden coupling grows",
                 "how": "owner states the need; else fix class C removes "
                        "the read",
                 "next_test": "boundary pass shows no undeclared read "
                              f"for {task}"})
    for task, needs in sorted(declared_needs.items()):
        unsatisfied = sorted(needs - observed.get(task, set()))
        for fact in unsatisfied:
            add("information_sufficiency_gap", task, fact,
                f"INFORMATION SUFFICIENCY GAP: {task} declares it needs "
                f"{fact!r} and no satisfying read is on record (H40 s18)",
                {"choice": "connect",
                 "what": f"wire {fact!r} to {task} or retire the "
                         "declaration",
                 "why": "a responsibility without its required fact "
                        "operates blind",
                 "how": "producer identified from the single-writer map; "
                        "read path added, or the declaration is stale",
                 "next_test": "boundary pass shows the declared need "
                              "satisfied"})

    coverage = CheckReceipt(
        run_on=run_on, checker="CAPABILITY", component_no=48,
        component_label="Shared truth layer", question_id="H40.boundary",
        outcome="GREEN" if not findings else "AMBER", seed=None,
        inputs_note=f"declared_tasks={len(declared_needs)} "
                    f"observed_tasks={len(observed)}",
        detail=(f"{len(findings)} boundary finding(s); tasks with no "
                "declaration on file are counted, not judged: "
                f"{sorted(set(observed) - set(declared_needs))}"))
    receipts.append(coverage)
    return receipts, findings
