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


#: THE PERSISTENCE RUNGS (`HC-39b`). **Both figures already existed; neither
#: is invented here**, which is what the row's *"the exact thresholds are a
#: RULING, not an engineering choice"* was guarding against.
#:
#: STANDING reuses `receipt_findings.AMBER_PERSISTENCE_DAYS`, the estate's
#: own ruled persistence figure (= `watcher.STALL_DAYS`, whose comment gives
#: the reasoning: *"one day is a pause, two a coincidence"*).
#:
#: **THERE IS DELIBERATELY NO THIRD, COUNT-BASED RUNG, AND THAT IS A RULING
#: RATHER THAN A GAP.** Hussain, 2026-09-24, verbatim: *"A finding that
#: directly affects the CURRENT milestone reaches the boiling point on the
#: NEXT check — no grace period, no persistence threshold — because it
#: should already have been settled. Findings that do not affect the current
#: milestone climb on persistence as in 39b."* Boiling is relevance and is
#: `HC-39e`'s; this row is the climb.
#:
#: **The measurement says the same thing independently.** Persistence over
#: 116 distinct defect keys is BIMODAL, not long-tailed: 48% die within two
#: run days and **43% reach eight or more**, with 30 defects standing on all
#: 17 days they could. A rung at SPC's classic run-of-8 (Western Electric
#: rule 4, *"eight consecutive points ... flags a sustained shift rather
#: than random variation"*) would fire on 43% of the population — not an
#: escalation, a second severity level for nearly half of everything. And
#: NIST/SEMATECH names the cost of adding run rules: false alarms go from
#: *"once every 371 points"* to *"once in every 91.75 points"*, after which
#: practitioners take signals *"less seriously"* — the muting failure this
#: estate has already recorded twice.
STANDING_RUN_DAYS = 3

#: Ordinal states. UNCOUNTED is not TRANSIENT: a finding the ledger has
#: never carried has not been seen zero times, it has not been measured.
PERSISTENCE_STATES = ("UNCOUNTED", "TRANSIENT", "STANDING")


def persistence_state(persistence: Optional[int]) -> str:
    if persistence is None:
        return "UNCOUNTED"
    return "STANDING" if persistence >= STANDING_RUN_DAYS else "TRANSIENT"


#: F55 / CL-158 (2026-10-08): the statuses that hold a condition's ONE live
#: order. BLOCKED is live: it is in the queue's standing set and I24's
#: freshness rule re-opens it. The I25 act of 2026-10-03 de-duplicated OPEN
#: only — 654 OPEN, 90 BLOCKED at its start — and the 80 duplicates of
#: 2026-10-08 were all among those 90, re-opened after the act. Measured,
#: not argued: no order filed since the act duplicates any condition.
LIVE_STATUSES = ("OPEN", "BLOCKED_STALE_LOCATOR")


def order_condition(order) -> tuple:
    """The CONDITION an order stands for: its finding ids in the canonical
    (date-free) form, and its lenses. One definition, shared by the queue's
    admission rule, the I25 act and — through ``condition_key`` — the fix
    loop's row key, so the three cannot drift apart. Accepts a stored row
    (dict) or a ``WorkOrder``."""
    from .fix_loop import condition_key          # the canonical finding key
    get = order.get if isinstance(order, dict) else (lambda k: getattr(order, k, None))
    return (tuple(sorted(condition_key(str(f)) for f in get("finding_ids") or [])),
            tuple(sorted(get("lenses") or [])))


def admit_one_per_condition(orders: Iterable, filed_tonight: Iterable[str] = ()
                            ) -> List[tuple]:
    """H30's *one work order per root cause*, as a property of admission.

    Among a condition's LIVE orders exactly one stands; the rest are returned
    as ``(order, keeper_id)`` to be superseded on the record — never deleted.

    THE KEEPER. An order that was standing before tonight ABSORBS one filed
    tonight: a duplicate filing must not move a condition's history (its
    fix-loop row, its closure-chain row) onto a new id — that split is the
    harm CL-158 names. Among standing duplicates the NEWEST stands, which is
    I25's rule kept rather than re-opened; measured on 2026-10-08, every
    fix-loop row on the ten duplicated conditions is attached to the newest.
    Pure: nothing is mutated or written here.
    """
    tonight = set(filed_tonight)
    by_cond: Dict[tuple, list] = {}
    for o in orders:
        status = o.get("status") if isinstance(o, dict) else o.status
        if status in LIVE_STATUSES:
            by_cond.setdefault(order_condition(o), []).append(o)
    out: List[tuple] = []
    for rows in by_cond.values():
        if len(rows) < 2:
            continue
        oid = (lambda r: str(r.get("order_id") if isinstance(r, dict) else r.order_id))
        rows.sort(key=lambda r: (oid(r) not in tonight, oid(r)))
        keep = oid(rows[-1])
        out.extend((r, keep) for r in rows[:-1])
    return out


def superseded_by(keeper_id: str, why: str) -> str:
    return f"superseded by {keeper_id} — {why}"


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
    status: str = "OPEN"         #: OPEN | BLOCKED_STALE_LOCATOR | CLOSED | SUPERSEDED.
    closed_by: Optional[str] = None  #: Git evidence on close.
    #: HC-39b: distinct run days this order's defect has been seen on.
    #: None is UNCOUNTED and is never read as 1. Last, because the fields
    #: above it carry no defaults and a dataclass will not have it otherwise.
    persistence: Optional[int] = None
    #: F86 / CL-296 (2026-10-19): the night the order CLOSED, written by every
    #: close from this build; a row written before it is read through
    #: `closed_by` by `order_retirement.closed_on_of`. None on a live row.
    closed_on: Optional[str] = None
    #: F86 / CL-296: the CLOSED order this one re-raises, when its condition
    #: returned after that close; None for a first filing.
    reraised_from: Optional[str] = None

    @property
    def persistence_state(self) -> str:
        return persistence_state(self.persistence)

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
                    head_commit: str,
                    filed_on: Optional[str] = None) -> List[WorkOrder]:
    """H30: findings whose components share a lineage are ONE work order,
    keyed by the origin. ``component_tasks`` maps component_no -> task name
    in the lineage graph (the glossary's canonical spelling).

    Findings on components with no lineage relationship stay separate
    orders — grouping unrelated findings would hide causes, the opposite
    defect.

    F86 / CL-294 (2026-10-19): the id is `WO-{filing night}-{sha1 of the
    condition}[:8]` (`order_retirement.order_id_for`). Before, it was
    `WO-{seed finding's run_on}-{counter}` with the counter restarting at 1
    on every call, so a later run re-minted an existing id onto a different
    condition — 74 of 804 ids carried more than one condition on
    2026-10-16, and the latest-row reader hid 27 live ones. ``filed_on`` is
    the night the order is cut; the nightly passes its `run_on`. Without it
    the seed finding's `run_on` is used, which is tonight for a fresh finding
    — and NOT for a re-raised one, which is why the inlet always passes it.
    """
    from .order_retirement import order_id_for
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
            order_id=order_id_for(filed_on or seedf.run_on, [f.finding_id for f in related]),
            origin_component_no=origin_no,
            finding_ids=[f.finding_id for f in related],
            lenses=sorted({f.lens for f in related}),
            severity=sev,
            money_path=any(f.money_path for f in related),
            # HC-39b: the longest-standing member's count. MAX rather than
            # min or mean: an order groups findings that share a lineage,
            # and the order has stood as long as its oldest member has —
            # averaging would let a fresh finding shorten a standing one.
            persistence=max((f.persistence for f in related
                             if f.persistence is not None), default=None),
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

    def __init__(self, orders: Iterable[WorkOrder], head_commit: str,
                 freshness=None, filed_tonight: Iterable[str] = ()) -> None:
        """``freshness`` (I24, 2026-10-03): an optional rule
        ``order -> "FRESH" | "STALE" | "NO_LOCATOR" | "UNMEASURED"`` that
        replaces the bare commit comparison. Without it the old rule holds
        (callers and tests that predate it). With it, a STALE order is
        blocked, and a BLOCKED order whose locator reads FRESH again — the
        files it names unchanged since its commit — is re-opened: H28 says
        stale until regenerated, and code that has not moved has not made
        a locator stale."""
        self.head = head_commit
        # HC-39b — **THE CLIMB IS AN ORDERING, NOT AN INFLATED NUMBER.**
        #
        # Measured 2026-09-25: **723 of 734 orders sit at severity exactly
        # 2.0**, because `severity_of`'s three inputs are lens weight (2 for
        # CAPABILITY), blast radius (0 — the component-to-task map is
        # unmeasured, so `full_assurance` passes `{}` deliberately) and the
        # money multiplier (1). The queue was therefore sorting a mass of
        # 723 ties in whatever order they happened to arrive.
        #
        # **Persistence breaks the tie and changes no magnitude.** Inventing
        # a multiplier would have re-opened `LENS_WEIGHT`, which is a ruled
        # a-priori figure, to fix a problem that is not about magnitude at
        # all — the orders are not mis-SIZED, they are un-SORTED. A
        # tie-break needs no constant, so there is none to get wrong.
        #
        # UNCOUNTED sorts last among equals rather than first: an order
        # whose persistence was never measured must not outrank one measured
        # to be standing.
        self.orders = sorted(
            orders, key=lambda o: (-o.severity,
                                   -(o.persistence if o.persistence
                                     is not None else -1)))
        # F55 / CL-158: one LIVE order per condition, applied every time the
        # queue is assembled — so every filing and every re-open passes
        # through it, which a periodic act cannot promise. Before the
        # freshness pass, so a superseded order is never re-opened by it.
        self.superseded = admit_one_per_condition(self.orders, filed_tonight)
        for o, keep in self.superseded:
            o.status = "SUPERSEDED"
            o.closed_by = superseded_by(
                keep, "one live order per condition, applied at the queue's "
                      "admission (F55 / CL-158)")
        for o in self.orders:
            if freshness is not None:
                state = freshness(o)
                if o.status == "OPEN" and state == "STALE":
                    o.status = "BLOCKED_STALE_LOCATOR"
                elif o.status == "BLOCKED_STALE_LOCATOR" and state == "FRESH":
                    o.status = "OPEN"
                continue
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

    def persist(self, root: str = HEALTH_DATA_DIR,
                only: Optional[Iterable[WorkOrder]] = None) -> str:
        """Append a row per order — or, with ``only`` (I24), per order whose
        state is new or changed, so a queue built over the standing open
        set does not re-write a hundred unchanged rows a night."""
        os.makedirs(root, exist_ok=True)
        path = os.path.join(root, WORK_ORDERS_BASENAME)
        rows = self.orders if only is None else list(only)
        # I53 (2026-10-05): one locked row per call (CL-100)
        from adaptive_apex.governance.locked_append import append_line
        for o in rows:
            append_line(path, json.dumps(asdict(o), sort_keys=True))
        return path
