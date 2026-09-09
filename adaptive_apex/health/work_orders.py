"""Work orders: grouping, freshness, the WIP queue. Build step 3.

H28/H30, verbatim obligations:
* one work order per ROOT CAUSE — findings sharing a lineage ORIGIN group
  into ONE order keyed by the origin component; dependents auto-close on
  re-check (workordersim.py: without grouping, 142 of 285 fixes were
  duplicates; grade D, reproduced 2026-09-04);
* locator freshness at HEAD — an order whose locator predates the code it
  points to is BLOCKED (30% stale locators raised reopens 58 -> 97);
* WIP cap 8, severity-ordered; the rest wait visibly;
* full verification always (5.5 escaped breaks per 24 weeks without it).

SEVERITY = lens weight x blast radius x money-path flag (spec
``work_in_progress``). The spec states the FORMULA and not the weights, so
the weights are CHOSEN A PRIORI here and stated: checkers whose findings
mean the record is wrong (GROUNDED) or money-path behaviour is wrong
(CORRECT) outrank liveness (ALIVE, HARMONY), which outranks conformance and
yield (ARCHITECTURE, PRODUCTIVE, DOUBLE_LOOP). Provisional under H16's
pattern: re-rule from measured fix-value when vindication data exists.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, asdict
from typing import Dict, Iterable, List, Optional, Set

from . import HEALTH_DATA_DIR
from .finding import Finding
from .graphs import MeasuredDependencyGraph

WORK_ORDERS_BASENAME = "work_orders.jsonl"

#: WIP cap — H28, ruled: at most 8 open orders in the agent's queue.
WIP_CAP = 8

#: Lens weights for severity. CHOSEN A PRIORI (see module docstring);
#: provisional, re-ruled from measured vindication when it exists.
LENS_WEIGHT = {
    "GROUNDED": 5, "CORRECT": 5,
    "ALIVE": 3, "HARMONY": 3,
    "ARCHITECTURE": 2, "PRODUCTIVE": 2, "DOUBLE_LOOP": 2,
    # CAPABILITY (v8, 2026-09-09): weighted with the conformance lenses,
    # chosen a priori — its findings are never freezes (H34) and route as
    # work orders and owner asks; urgency comes from blast radius, not lens.
    "CAPABILITY": 2,
}

#: Money-path multiplier: a finding on a money path doubles. Chosen a
#: priori: the mandate anchors and the cost registry live there.
MONEY_MULTIPLIER = 2


class WorkOrderMisuse(Exception):
    """The queue or an order was used in a way H27/H28 forbid."""


@dataclass
class WorkOrder:
    """One root cause, every lens attached. Keyed by origin component."""

    order_id: str
    origin_component_no: int
    finding_ids: List[str]
    lenses: List[str]
    severity: float
    money_path: bool
    locator_commit: str          #: Commit the locator was generated at.
    status: str = "OPEN"         #: OPEN | BLOCKED_STALE_LOCATOR | CLOSED.
    closed_by: Optional[str] = None  #: Git evidence on close.

    def freshness(self, head_commit: str) -> str:
        """H28: stale until regenerated. Pure — HEAD is threaded in."""
        return "FRESH" if self.locator_commit == head_commit else "STALE"


def severity_of(finding: Finding, blast_radius: int) -> float:
    w = LENS_WEIGHT[finding.lens]
    money = MONEY_MULTIPLIER if finding.money_path else 1
    # +1 so a finding with no known dependents still ranks by lens.
    return float(w * (1 + blast_radius) * money)


def group_by_origin(findings: List[Finding],
                    graph: MeasuredDependencyGraph,
                    component_tasks: Dict[int, str],
                    head_commit: str) -> List[WorkOrder]:
    """H30: findings whose components share a lineage are ONE work order,
    keyed by the origin. ``component_tasks`` maps component_no -> task name
    in the lineage graph (the glossary's canonical spelling).

    Findings on components with no lineage relationship stay separate
    orders — grouping unrelated findings would hide causes, the opposite
    defect.
    """
    remaining = list(findings)
    orders: List[WorkOrder] = []
    counter = 0
    while remaining:
        seedf = remaining.pop(0)
        seed_task = component_tasks.get(seedf.component_no)
        related = [seedf]
        if seed_task:
            lineage_pool = ({seed_task}
                            | graph._transitive_upstream(seed_task)
                            | _transitive_down(graph, seed_task))
            still: List[Finding] = []
            for f in remaining:
                t = component_tasks.get(f.component_no)
                if t and t in lineage_pool:
                    related.append(f)
                else:
                    still.append(f)
            remaining = still
        pool_tasks = {component_tasks[f.component_no] for f in related
                      if f.component_no in component_tasks}
        origin_task = graph.origin_of(pool_tasks) if pool_tasks else None
        origin_no = seedf.component_no
        if origin_task:
            for no, t in component_tasks.items():
                if t == origin_task:
                    origin_no = no
                    break
        counter += 1
        blast = max((len(graph.dependents_of(component_tasks[f.component_no]))
                     for f in related if f.component_no in component_tasks),
                    default=0)
        sev = max(severity_of(f, blast) for f in related)
        locator_commits = {f.locator.at_commit for f in related if f.locator}
        orders.append(WorkOrder(
            order_id=f"WO-{seedf.run_on}-{counter:04d}",
            origin_component_no=origin_no,
            finding_ids=[f.finding_id for f in related],
            lenses=sorted({f.lens for f in related}),
            severity=sev,
            money_path=any(f.money_path for f in related),
            locator_commit=(locator_commits.pop() if len(locator_commits) == 1
                            else head_commit if not locator_commits else "MIXED"),
        ))
    return orders


def _transitive_down(graph: MeasuredDependencyGraph, task: str) -> Set[str]:
    seen: Set[str] = set()
    frontier = graph.dependents_of(task)
    while frontier:
        nxt: Set[str] = set()
        for t in frontier:
            if t not in seen:
                seen.add(t)
                nxt |= graph.dependents_of(t)
        frontier = nxt
    return seen


class WorkOrderQueue:
    """The agent's queue: at most WIP_CAP open, severity-ordered; the rest
    wait VISIBLY (returned by ``waiting``, never dropped). Stale locators
    block the order, not the queue."""

    def __init__(self, orders: Iterable[WorkOrder], head_commit: str) -> None:
        self.head = head_commit
        self.orders = sorted(orders, key=lambda o: -o.severity)
        for o in self.orders:
            if o.status == "OPEN" and o.freshness(head_commit) == "STALE" \
                    and o.locator_commit != "MIXED":
                o.status = "BLOCKED_STALE_LOCATOR"

    def open_slots(self) -> List[WorkOrder]:
        return [o for o in self.orders if o.status == "OPEN"][:WIP_CAP]

    def waiting(self) -> List[WorkOrder]:
        openers = self.open_slots()
        return [o for o in self.orders
                if o.status == "OPEN" and o not in openers]

    def blocked(self) -> List[WorkOrder]:
        return [o for o in self.orders
                if o.status == "BLOCKED_STALE_LOCATOR"]

    def close(self, order_id: str, git_evidence: str,
              verification_passed: bool) -> None:
        """Close only with git evidence AND full verification. Anything
        else raises — verifying only the failing test is forbidden."""
        if not verification_passed:
            raise WorkOrderMisuse(
                "close refused: verification_required did not pass in full. "
                "Failing-test-only verification leaks 5.5 breaks per 24 "
                "weeks (workordersim.py).")
        if not git_evidence:
            raise WorkOrderMisuse(
                "close refused: no git evidence. A fix that cannot show its "
                "diff did not verifiably happen.")
        for o in self.orders:
            if o.order_id == order_id:
                o.status = "CLOSED"
                o.closed_by = git_evidence
                return
        raise WorkOrderMisuse(f"no order {order_id!r} in the queue")

    def persist(self, root: str = HEALTH_DATA_DIR) -> str:
        os.makedirs(root, exist_ok=True)
        path = os.path.join(root, WORK_ORDERS_BASENAME)
        with open(path, "a", encoding="utf-8") as fh:
            for o in self.orders:
                fh.write(json.dumps(asdict(o), sort_keys=True) + "\n")
        return path
