"""H69 — hindsight-to-prediction, base-rate capped (v10 build step 34).

THE GAP, NAMED BEFORE THE BUILD (R3): once an event class is explained,
the temptation is a predictor — and for rare classes that predictor is
an alarm factory: at a 1/1000 base rate, even a 1% false-alarm rate
yields ~182 false alarms/year against the estate's TOTAL storm budget
of 156 (the v10 break-test arithmetic). Nothing stood between an
explained class and a production predictor. What this mechanism does
that the planted checks do not require: admission is ARITHMETIC shown
on the record (an inadmissible class carries the math forever, so the
question never re-litigates silently), the pipeline is staged with no
skip route (the H38a chain discipline applied to predictors), and
demotion is symmetric — a degrading live predictor goes BACK to shadow
on its H60 calibration, not to the graveyard.

BASIS (R1): Axelsson base-rate result, grade A — false-alarm
suppression, not detection ability, limits rare-event systems; the
precision floor and per-phase cap are ruled priors (grade E, re-rulable
from measured calibration). Sim: the uncapped arm pays 84.3 false
alarms vs trim's 14.3 and inflates its own shared-class damage 27%.

Determinism: pure; H60's CalibrationLedger does the tracking.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .finding import FindingMalformed
from .temporal import CalibrationLedger, Prediction

#: The staged pipeline, in order, no skips (H69).
PIPELINE_STAGES = (
    "EXPLAINED",            # the class is causally understood (H53 grade)
    "REPRODUCED_PIT",       # reproduced with point-in-time integrity
    "LEADING_SIGNALS",      # identified signals that PRECEDE the event
    "SHADOW_PREDICTION",    # predicting, applying nothing
    "PROSPECTIVE_PASS",     # unseen events, not the tuning set
    "QUALIFIED",            # live, capped, calibration-tracked
)

#: Ruled priors (grade E, re-rulable from measured calibration):
PRECISION_FLOOR = 0.5          #: below this, most alarms are false — inadmissible
PHASE_PREDICTOR_CAP = 3        #: live predictors per phase
ESTATE_ALARM_BUDGET_PER_YEAR = 156   #: H31's storm budget (ruled, v8)


@dataclass(frozen=True)
class AdmissionVerdict:
    admissible: bool
    projected_precision: float
    projected_false_alarms_per_year: float
    arithmetic: str          #: the math, shown, permanent


def admission_arithmetic(*, class_name: str, base_rate_per_year: float,
                         false_alarm_rate_per_eval: float,
                         evals_per_year: float,
                         detection_rate: float,
                         ) -> AdmissionVerdict:
    """H69's door, checked BEFORE any build. Precision =
    TP / (TP + FP) at the class's measured base rate; the projected
    false-alarm load must also fit H31's estate-wide budget. A class
    that cannot clear both is PREDICTION_INADMISSIBLE with the
    arithmetic shown — recorded, never re-litigated silently."""
    if base_rate_per_year < 0 or not 0 <= false_alarm_rate_per_eval <= 1:
        raise FindingMalformed("admission arithmetic needs sane rates")
    # detection_rate is REQUIRED, no default (break-first catch,
    # 2026-09-11): a 1.0 default was an OPTIMISTIC assumption at an
    # admission gate — a class could pass at the ideal rate and fail at
    # its measured one. The caller states the measured (or a-priori,
    # graded) rate every time.
    if not 0 < detection_rate <= 1:
        raise FindingMalformed("detection_rate must be in (0, 1], stated "
                               "with its basis (R1)")
    tp = base_rate_per_year * detection_rate
    fp = false_alarm_rate_per_eval * evals_per_year
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    arithmetic = (
        f"{class_name}: base rate {base_rate_per_year}/yr x detection "
        f"{detection_rate} = {tp:.2f} true alarms/yr; FAR "
        f"{false_alarm_rate_per_eval} x {evals_per_year} evals/yr = "
        f"{fp:.1f} false alarms/yr; precision {precision:.3f} vs floor "
        f"{PRECISION_FLOOR}; alarm load {fp:.1f} vs estate budget "
        f"{ESTATE_ALARM_BUDGET_PER_YEAR}/yr (Axelsson, grade A: "
        "false-alarm suppression is the binding constraint)")
    admissible = (precision >= PRECISION_FLOOR
                  and fp <= ESTATE_ALARM_BUDGET_PER_YEAR)
    return AdmissionVerdict(admissible=admissible,
                            projected_precision=round(precision, 4),
                            projected_false_alarms_per_year=round(fp, 2),
                            arithmetic=("ADMISSIBLE: " if admissible else
                                        "PREDICTION_INADMISSIBLE: ")
                            + arithmetic)


@dataclass
class ClassPredictor:
    """One class's predictor walking the staged pipeline. Mutable state
    machine (the H38a chain pattern): no skips, evidence per advance,
    demotion symmetric."""
    class_name: str
    admission: AdmissionVerdict
    stage: str = "EXPLAINED"
    history: List[str] = field(default_factory=list)

    def __post_init__(self):
        if not self.admission.admissible:
            raise FindingMalformed(
                "an inadmissible class never enters the pipeline (H69); "
                "the arithmetic is its record: "
                + self.admission.arithmetic)

    def advance(self, to_stage: str, evidence: str) -> None:
        if not evidence.strip():
            raise FindingMalformed("stage advance needs evidence (H69)")
        ix = PIPELINE_STAGES.index(self.stage)
        if (to_stage not in PIPELINE_STAGES
                or PIPELINE_STAGES.index(to_stage) != ix + 1):
            raise FindingMalformed(
                f"{self.stage} -> {to_stage} skips or reorders the "
                f"pipeline (H69: {' -> '.join(PIPELINE_STAGES)}; "
                "never straight to production)")
        self.history.append(f"{self.stage}->{to_stage}: {evidence}")
        self.stage = to_stage

    def demote_to_shadow(self, calibration_evidence: str) -> None:
        """H69's symmetric demotion: a QUALIFIED predictor whose H60
        calibration degrades goes back to SHADOW_PREDICTION — it keeps
        predicting, applying nothing, until it re-earns the prospective
        pass."""
        if self.stage != "QUALIFIED":
            raise FindingMalformed("only a QUALIFIED predictor demotes")
        if not calibration_evidence.strip():
            raise FindingMalformed("demotion cites its calibration rows")
        self.history.append(
            f"QUALIFIED->SHADOW_PREDICTION (demoted): "
            f"{calibration_evidence}")
        self.stage = "SHADOW_PREDICTION"


def qualified_count_ok(predictors: List[ClassPredictor]) -> Tuple[bool, str]:
    """The per-phase cap: predictors are counted, never unbounded."""
    live = [p.class_name for p in predictors if p.stage == "QUALIFIED"]
    if len(live) > PHASE_PREDICTOR_CAP:
        return (False, f"{len(live)} live predictors exceed the phase "
                       f"cap {PHASE_PREDICTOR_CAP} ({', '.join(live)}) — "
                       "the newest waits in shadow (H69)")
    return (True, f"{len(live)}/{PHASE_PREDICTOR_CAP} live")


def register_shadow_prediction(predictor: ClassPredictor, *, run_on: str,
                               text: str, confidence: float,
                               expected_by: str,
                               ledger: CalibrationLedger) -> Prediction:
    """Every shadow/live prediction is H60-registered at emit time — an
    untracked prediction is a prophecy, and prophecies are forbidden
    (H47)."""
    if predictor.stage not in ("SHADOW_PREDICTION", "PROSPECTIVE_PASS",
                               "QUALIFIED"):
        raise FindingMalformed(
            f"a {predictor.stage} predictor does not predict yet (H69)")
    p = Prediction(
        prediction_id=f"PP-{run_on}-{predictor.class_name}",
        surface=f"predictor:{predictor.class_name}", text=text,
        confidence=confidence, expected_by=expected_by, made_on=run_on)
    ledger.register(p)
    return p
