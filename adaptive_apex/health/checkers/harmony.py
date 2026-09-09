"""HARMONY — cross-loop hand-off integrity, and the S-R5 concurrency
questions. Build step 12.

Three loops that fire each other desynchronise silently at the joints;
nothing else owned them (H21 basis). The four joints, verbatim:

* Look -> Make: targeting rows become spawns within one batch;
* Make -> Prove: passes become paper strategies within one tick;
* Prove -> Look: matured verdicts reach the router at the next boundary —
  NEVER BEFORE (early arrival is chasing, and it is a red the same as
  lateness);
* Pay -> Prove: sign-offs and envelope lines reflected the same day.

RECONCILIATION: spawns = registry rows = paper strategies + rejections;
verdicts issued = ledger entries. A count that does not reconcile is a
finding on the JOINT, and a red freezes only the downstream hand-off of
the failing joint, never the loops themselves.

S-R5 lives here for the race half: task B starting before a task it
depends on finished is a RED on the joint (fix class C); serialised-
without-dependency is the waste half (Alive/Productive, work order).
Both read the MEASURED dependency graph — never a declared one.

The weekly heavy suite re-runs the harmony simulation with live
parameters; a DIRECTION flip (matured learning no longer beats none;
chasing no longer worse; coverage quota no longer opens families) is RED
on the joint concerned. The sim is design_sims/harmony3.py — the standing
suite, wired, not copied.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from ..graphs import MeasuredDependencyGraph
from ..ledger import CheckReceipt

JOINTS = ("look_to_make", "make_to_prove", "prove_to_look", "pay_to_prove")


@dataclass(frozen=True)
class JointObservation:
    run_on: str
    joint: str
    latency_ticks: float          #: Hand-off latency observed.
    deadline_ticks: Optional[float]  #: Measured deadline; None = unmeasured.
    early: bool = False           #: Prove->Look arriving BEFORE boundary.


def check_joint(obs: JointObservation) -> CheckReceipt:
    if obs.joint not in JOINTS:
        raise ValueError(f"unknown joint {obs.joint!r}")
    if obs.early:
        outcome, detail = "RED", (
            f"{obs.joint}: hand-off arrived BEFORE its boundary — early "
            "is chasing, exactly as red as late")
    elif obs.deadline_ticks is None:
        outcome, detail = "SKIPPED", (
            f"{obs.joint}: deadline UNMEASURED — measuring, not passing")
    elif obs.latency_ticks > obs.deadline_ticks:
        outcome, detail = "RED", (
            f"{obs.joint}: latency {obs.latency_ticks:.1f} > measured "
            f"deadline {obs.deadline_ticks:.1f}; freeze scoped to this "
            "joint's downstream hand-off only")
    else:
        outcome, detail = "GREEN", f"{obs.joint}: inside deadline"
    return CheckReceipt(
        run_on=obs.run_on, checker="HARMONY", component_no=49,
        component_label="Two-lane cadence", question_id=f"SYS.{obs.joint}",
        outcome=outcome, seed=None,
        inputs_note=f"latency={obs.latency_ticks} early={obs.early}",
        detail=detail)


def reconcile(run_on: str, *, spawns: int, registry_rows: int,
              paper_strategies: int, rejections: int,
              verdicts_issued: int, ledger_entries: int) -> CheckReceipt:
    """The three-way count. Every mismatch named; one receipt."""
    problems = []
    if spawns != registry_rows:
        problems.append(f"spawns {spawns} != registry rows {registry_rows}")
    if spawns != paper_strategies + rejections:
        problems.append(
            f"spawns {spawns} != paper {paper_strategies} + "
            f"rejections {rejections}")
    if verdicts_issued != ledger_entries:
        problems.append(
            f"verdicts {verdicts_issued} != ledger entries {ledger_entries}")
    return CheckReceipt(
        run_on=run_on, checker="HARMONY", component_no=48,
        component_label="Shared truth layer", question_id="SYS.reconcile",
        outcome="GREEN" if not problems else "RED", seed=None,
        inputs_note=(f"spawns={spawns} registry={registry_rows} "
                     f"paper={paper_strategies} rej={rejections}"),
        detail="ledgers reconcile" if not problems else "; ".join(problems))


# --------------------------------------------------------------------------
# S-R5: the two concurrency questions over the measured graph.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class TaskSpan:
    task: str
    start_tick: float
    end_tick: float


def concurrency_findings(spans: Sequence[TaskSpan],
                         graph: MeasuredDependencyGraph,
                         ) -> Dict[str, List[str]]:
    """Both S-R5 checks from trace timestamps + the measured graph.

    race: B started before a task it depends on finished -> RED (joint).
    serialised_without_dependency: B started only after A finished with no
    edge A->B -> waste, work order fix class C, both tasks and the missing
    edge named."""
    by_name = {s.task: s for s in spans}
    races: List[str] = []
    waste: List[str] = []
    for s in spans:
        for dep in graph.depends_on(s.task):
            d = by_name.get(dep)
            if d and s.start_tick < d.end_tick:
                races.append(
                    f"race: {s.task} started {s.start_tick} before "
                    f"dependency {dep} finished {d.end_tick}")
    ordered = sorted(spans, key=lambda s: s.start_tick)
    for i, b in enumerate(ordered):
        for a in ordered[:i]:
            strictly_after = b.start_tick >= a.end_tick
            no_edge = a.task not in graph.depends_on(b.task) \
                and b.task not in graph.depends_on(a.task)
            if strictly_after and no_edge and a.task != b.task:
                waste.append(
                    f"serialised without dependency: {b.task} waited for "
                    f"{a.task} (no edge {a.task}->{b.task}); cite the "
                    "dependency or run them simultaneously (fix class C)")
    return {"races": races, "serialised_without_dependency": waste}


# --------------------------------------------------------------------------
# The weekly harmony re-run: direction checks, wired to the standing sim.
# --------------------------------------------------------------------------

def direction_receipt(run_on: str, *, matured_gain: float,
                      chasing_false_multiple: float,
                      coverage_with_quota: float,
                      coverage_without_quota: float) -> CheckReceipt:
    """The three directions the sim ratified must still hold with live
    parameters: matured learning beats none (> 0); chasing is worse
    (multiple > 1); the quota opens families (with > without). A flip is
    RED on the joint concerned."""
    flips = []
    if matured_gain <= 0:
        flips.append(f"matured learning no longer beats none "
                     f"({matured_gain:+.3f})")
    if chasing_false_multiple <= 1:
        flips.append(f"chasing no longer worse (x{chasing_false_multiple:.2f})")
    if coverage_with_quota <= coverage_without_quota:
        flips.append("coverage quota no longer opens families")
    return CheckReceipt(
        run_on=run_on, checker="HARMONY", component_no=16,
        component_label="Frontier, fabric ledger, return router",
        question_id="SYS.harmony_rerun",
        outcome="GREEN" if not flips else "RED", seed=None,
        inputs_note=(f"matured={matured_gain:+.3f} "
                     f"chasing=x{chasing_false_multiple:.2f} "
                     f"quota={coverage_with_quota:.2f}/"
                     f"{coverage_without_quota:.2f}"),
        detail="all three directions hold" if not flips else "; ".join(flips))
