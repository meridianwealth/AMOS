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


#: Trailing-run length that confirms a SUSTAINED SHIFT rather than noise:
#: Nelson rule 2 / Western Electric rule 4 (grade A, standard SPC —
#: eight consecutive points on one side of the centre line). Reused here
#: as the STARVATION run for a cumulative store, because a run of
#: increments at exactly zero against a positive centre line IS that
#: signal and needs no threshold of its own. NOT a chosen number.
STARVATION_RUN = 8

#: Chart verdict states. HELD/CHANGED exist because a chart whose
#: accumulated moving range is exactly zero has NO DISPERSION ESTIMATE:
#: ``mean +- XMR_CONSTANT * 0`` is the degenerate interval ``[c, c]``,
#: not a control limit. Measured 2026-10-01 (F34): nine shipped level
#: stations were reading GREEN against such an interval and SAYING
#: "inside [133, 133]" as though a 3-sigma band had been applied.
#: The arithmetic verdict is unchanged — a point off a 25-point constant
#: IS a signal — but it is a CONSTANT-SERIES CHANGE, and the detail now
#: says which. (Wheeler is explicit that identical values yield no
#: useful limits — grade B, SPC Press; B SHAPES, so the consequence here
#: is what the detail CLAIMS, not a new outcome.)
UNMEASURED = "UNMEASURED"
HELD = "HELD"
CHANGED = "CHANGED"
INSIDE = "INSIDE"
OUTSIDE = "OUTSIDE"


def moving_range_bar(xs: Sequence[float]) -> float:
    """Mean of successive absolute differences — the XmR dispersion
    estimate. Zero exactly when every value in ``xs`` is identical."""
    mrs = [abs(b - a) for a, b in zip(xs, xs[1:])]
    return statistics.fmean(mrs) if mrs else 0.0


def tier_of(n: int) -> str:
    if n < PROVISIONAL_FLOOR:
        return UNMEASURED
    return "PROVISIONAL" if n < BASELINE_FLOOR else "FIRM"


@dataclass(frozen=True)
class ChartVerdict:
    """What the chart arithmetic says about one point, WITH its basis —
    so a caller cannot report a 3-sigma excursion that no band supports.
    ``lo``/``hi`` are None exactly when no control limits exist."""

    state: str
    value: float
    n: int
    tier: str
    centre: Optional[float] = None
    lo: Optional[float] = None
    hi: Optional[float] = None
    mr_bar: Optional[float] = None

    @property
    def is_alarm(self) -> bool:
        return self.state in (OUTSIDE, CHANGED)

    @property
    def has_limits(self) -> bool:
        """True only where a real 3-sigma band was computed. A caller
        that prints a band must check this."""
        return self.lo is not None and self.hi is not None


def judge(baseline: Sequence[float], value: float) -> ChartVerdict:
    """The ONE XmR rule in the estate. Both chart surfaces — the
    ``ControlChart`` receipt and ``monitors.MonitorContext.chart_point`` —
    judge through this, so the constant-series case cannot be honest in
    one place and vacuous in the other (it was, until 2026-10-01: the
    monitor surface re-implemented the comparison)."""
    xs = list(baseline)
    n = len(xs)
    tier = tier_of(n)
    if n < PROVISIONAL_FLOOR:
        return ChartVerdict(UNMEASURED, value, n, tier)
    mr_bar = moving_range_bar(xs)
    if mr_bar == 0.0:
        # Every value identical, so the constant is exact — taken from
        # the series, never from fmean, which does not round-trip a
        # repeated float (fmean([0.1] * 25) != 0.1).
        const = xs[-1]
        state = HELD if value == const else CHANGED
        return ChartVerdict(state, value, n, tier, centre=const, mr_bar=0.0)
    mean = statistics.fmean(xs)
    lo = mean - XMR_CONSTANT * mr_bar
    hi = mean + XMR_CONSTANT * mr_bar
    state = OUTSIDE if (value < lo or value > hi) else INSIDE
    return ChartVerdict(state, value, n, tier, centre=mean, lo=lo, hi=hi,
                        mr_bar=mr_bar)


def trailing_zero_run(xs: Sequence[float]) -> int:
    """How many of the most recent values are exactly zero."""
    run = 0
    for v in reversed(list(xs)):
        if v != 0.0:
            break
        run += 1
    return run


def _xmr_limits(xs: List[float]) -> Tuple[float, float]:
    mean = statistics.fmean(xs)
    mr_bar = moving_range_bar(xs)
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
        return tier_of(len(self.baseline))

    def _tag(self, noun: str) -> str:
        """The PROVISIONAL/UNMEASURED flag, worded for what the verdict
        actually rests on — "limits" where a band exists, "basis" where
        the series is constant and none does."""
        if self.tier == "FIRM":
            return ""
        return f" [{self.tier} {noun}, n={len(self.baseline)}]"

    def point(self, run_on: str, value: float, component_no: int,
              component_label: str) -> CheckReceipt:
        """Add a point; judge it against the limits that existed BEFORE it
        arrived (a point must not move the limits it is judged by), then
        fold it into the baseline."""
        label = f"{self.station}.{self.metric}"
        v = judge(self.baseline, value)
        n = len(self.baseline)
        if v.state == UNMEASURED:
            outcome = "SKIPPED"
            detail = (f"{label}: limits UNMEASURED "
                      f"({n}/{PROVISIONAL_FLOOR})")
        elif v.state == HELD:
            outcome = "GREEN"
            detail = (f"{label}: {value:.3f} holds a series CONSTANT at "
                      f"{v.centre:.3f} over {n} points; mR-bar is 0, so no "
                      f"dispersion estimate and no 3-sigma band exists"
                      f"{self._tag('basis')}")
        elif v.state == CHANGED:
            # a chart alarm is amber; authority to red is EARNED (H12)
            # and applied by the authority ladder.
            outcome = "AMBER"
            detail = (f"{label}: {value:.3f} differs from a series CONSTANT "
                      f"at {v.centre:.3f} held over {n} points — a "
                      f"constant-series CHANGE, not a 3-sigma excursion "
                      f"(mR-bar is 0, no band exists){self._tag('basis')} "
                      f"— alarm names station {self.station}")
        elif v.state == OUTSIDE:
            outcome = "AMBER"
            detail = (f"{label}: {value:.3f} "
                      f"outside XmR [{v.lo:.3f}, {v.hi:.3f}]"
                      f"{self._tag('limits')} — alarm "
                      f"names station {self.station}")
        else:
            outcome = "GREEN"
            detail = (f"{label}: {value:.3f} "
                      f"inside [{v.lo:.3f}, {v.hi:.3f}]{self._tag('limits')}")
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
