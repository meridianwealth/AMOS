"""PRODUCTIVE — yield vs control charts, and the constraint finder. Step 6.

H8, verbatim basis: *"dashboard alarms only outside 3-sigma control limits
per metric"* — Shewhart SPC convention (grade A; ARL0 = 1/0.0027 ~ 370
false alarms per in-control point stream), so the dashboard cannot become a
multiple-testing machine reacting to per-batch noise. An alarm names the
STATION, not just the metric.

CONSTRAINT FINDER (spec ``checkers.architecture.workflow_optimisation``
feeds from it; the finder itself is PRODUCTIVE's): attribute each unit of
waiting to the stage that caused it and name the phase's binding constraint
with days lost. The waiting source is the stage-latency ledger derived from
the loops' own progress ledgers — the estate has no other stage-waiting
record (capability check 2026-09-04: runtime/latency_monitor.py measures
VENUE round trips, a different quantity; wired where venue latency is the
constraint, not duplicated).

Charts also accumulate here for H32: a learner's "improving" question reads
its vindication metric off these charts at step 14.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from ..ledger import CheckReceipt

#: 3-sigma — H8. Same constant family as alive.SIGMA_LIMIT; kept separate
#: so a re-ruling of one lens's limit cannot silently move the other's.
SIGMA_LIMIT = 3.0

#: XmR individuals-chart constant: 3/d2 with d2(n=2)=1.128 (grade A,
#: standard SPC arithmetic). The moving-range estimator is the CORRECT
#: dispersion basis for individuals data — pstdev inflates limits when a
#: trend is present (2026-09-07 correction; the first build used pstdev).
XMR_CONSTANT = 2.66

#: FIRM limits floor — Montgomery's 20+ trial-limit convention (grade A),
#: the same 20 the estate reuses everywhere (M-R2/M-R3).
BASELINE_FLOOR = 20

#: PROVISIONAL limits floor — Wheeler: useful limits from as few as five
#: or six values, revised each point (grade B, practitioner-published,
#: SPC Press — B SHAPES: provisional evaluation only, flagged as such;
#: NHS plot-the-dots practice locks at >=12). Below this, no limits.
PROVISIONAL_FLOOR = 6


def _xmr_limits(xs: List[float]) -> Tuple[float, float]:
    mean = statistics.fmean(xs)
    mrs = [abs(b - a) for a, b in zip(xs, xs[1:])]
    mr_bar = statistics.fmean(mrs) if mrs else 0.0
    return mean - XMR_CONSTANT * mr_bar, mean + XMR_CONSTANT * mr_bar


@dataclass
class ControlChart:
    """Shewhart individuals (XmR) chart for one metric at one station."""

    station: str
    metric: str
    baseline: List[float] = field(default_factory=list)

    def limits(self) -> Optional[Tuple[float, float]]:
        if len(self.baseline) < PROVISIONAL_FLOOR:
            return None
        return _xmr_limits(self.baseline)

    @property
    def tier(self) -> str:
        n = len(self.baseline)
        if n < PROVISIONAL_FLOOR:
            return "UNMEASURED"
        return "PROVISIONAL" if n < BASELINE_FLOOR else "FIRM"

    def point(self, run_on: str, value: float, component_no: int,
              component_label: str) -> CheckReceipt:
        """Add a point; judge it against the limits that existed BEFORE it
        arrived (a point must not move the limits it is judged by), then
        fold it into the baseline."""
        lim = self.limits()
        if lim is None:
            outcome = "SKIPPED"
            detail = (f"{self.station}.{self.metric}: limits UNMEASURED "
                      f"({len(self.baseline)}/{PROVISIONAL_FLOOR})")
        else:
            lo, hi = lim
            tag = ("" if self.tier == "FIRM"
                   else f" [{self.tier} limits, n={len(self.baseline)}]")
            if value < lo or value > hi:
                outcome = "AMBER"   # a chart alarm is amber; authority to
                # red is EARNED (H12) and applied by the authority ladder.
                detail = (f"{self.station}.{self.metric}: {value:.3f} "
                          f"outside XmR [{lo:.3f}, {hi:.3f}]{tag} — alarm "
                          f"names station {self.station}")
            else:
                outcome = "GREEN"
                detail = (f"{self.station}.{self.metric}: {value:.3f} "
                          f"inside [{lo:.3f}, {hi:.3f}]{tag}")
        self.baseline.append(value)
        return CheckReceipt(
            run_on=run_on, checker="PRODUCTIVE", component_no=component_no,
            component_label=component_label,
            question_id=f"{self.station}.{self.metric}.P1",
            outcome=outcome, seed=None,
            inputs_note=f"n_baseline={len(self.baseline) - 1}",
            detail=detail)


# --------------------------------------------------------------------------
# Constraint finder.
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class StageWait:
    stage: str
    days_lost: float
    cause: str  #: boundary wait | sequential stage | empty batch | missing input | re-measurement


def find_constraint(waits: Sequence[StageWait]) -> Optional[StageWait]:
    """The binding constraint is the stage losing the most days. Ties break
    to the lexically first stage so the answer is deterministic."""
    if not waits:
        return None
    return sorted(waits, key=lambda w: (-w.days_lost, w.stage))[0]


def constraint_receipt(run_on: str, waits: Sequence[StageWait],
                       component_no: int = 49,
                       component_label: str = "Two-lane cadence",
                       ) -> CheckReceipt:
    """Names the phase's constraint with days lost (step 6 DoD)."""
    c = find_constraint(waits)
    if c is None:
        return CheckReceipt(
            run_on=run_on, checker="PRODUCTIVE", component_no=component_no,
            component_label=component_label, question_id="SYS.P7",
            outcome="SKIPPED", seed=None,
            inputs_note="no stage waits recorded",
            detail="constraint UNMEASURED: no waiting attributed yet")
    return CheckReceipt(
        run_on=run_on, checker="PRODUCTIVE", component_no=component_no,
        component_label=component_label, question_id="SYS.P7",
        outcome="GREEN", seed=None,
        inputs_note=f"{len(waits)} stage waits",
        detail=(f"binding constraint: {c.stage} — {c.days_lost:.1f} days "
                f"lost ({c.cause})"))
