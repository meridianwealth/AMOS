"""Gate adaptability — measure everything, recommend only, change nothing.
Build step 22's H45 surface.

H45 STATUS: RATIFIED by Hussain 2026-09-09 (ledger addendum 222) — the
research resolution below was confirmed the same day it was made; the
provisional marker came off in that act. The research record stays here
verbatim because it is the ruling's basis (R1):

FOR the conservative default (decide-grade sources):
* ANSI/ISA-18.2 and IEC 62682 (standards in force — grade A): mature
  safety practice separates continuous automated DETECTION from setpoint
  CHANGE; an alarm setpoint changes only through rationalization against
  the philosophy document plus authorized management-of-change — never by
  the monitoring system that observes it.
* White 2000 (Reality Check) / Hansen 2005 (SPA) — grade A, already wired
  in this estate (research/hansen_spa.py): evaluation criteria adapted
  after seeing outcomes invalidate the inference; a gate that self-weakens
  on observed results is data snooping by construction.
* Estate rulings in force (binding): never-lower-a-floor;
  evidence-parameters-untouchable.

CONTRARY, read and graded (the instruction's own requirement):
* Gama et al. 2014, "A survey on concept drift adaptation", ACM Computing
  Surveys (peer-reviewed, heavily replicated — grade A): static thresholds
  genuinely fail under drift; adaptive detection is necessary in
  nonstationary streams.
* Parasuraman-Sheridan-Wickens 2000; Calhoun 2011 (grade A, on file from
  the H38 research pass): adaptive automation beats static allocation.

SYNTHESIS (what this module implements): the contrary literature justifies
ADAPTIVE MEASUREMENT — continuously measuring each gate's validity,
false negatives, false positives, and regime dependence, so drift in a
gate's operating characteristics is DETECTED — and does not justify the
measuring system applying its own threshold changes. Adaptivity lives in
detection and recommendation; authority lives in governance. Every
recommendation this module emits routes as FIX CLASS G (owner +
governance); evidence parameters stay outside every envelope; no floor is
ever lowered here or to make a result pass; no gate is weakened to
generate trades. There is deliberately no code path from a measurement to
a threshold.

WIRE, DO NOT DUPLICATE: false-negative measurement uses passed-over
counterfactuals of the same kind the allocator already writes (M-R7's
paper-counterfactual pattern) and the planted worlds the CORRECT checker
already owns; this module consumes their outcome records, it re-implements
neither.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence

from .finding import Finding, REQUIRED_VERIFICATION, stable_finding_id
from .ledger import CheckReceipt

#: The recommendation vocabulary (H45's ruled list). RECOMMENDATIONS,
#: never actions — the route is fix class G for every one of them.
GATE_MODES = ("hard", "soft", "weighted", "hybrid", "regime-conditional",
              "shadow", "removed")


@dataclass(frozen=True)
class GateObservation:
    """One decided case with known ground truth — a planted-world case or
    a matured passed-over counterfactual. ``truth_positive`` is whether
    the candidate SHOULD have passed by the ground truth; ``gate_passed``
    what the gate did; ``regime`` the label in force."""
    gate: str
    truth_positive: bool
    gate_passed: bool
    regime: str
    source: str          #: "planted:<world>" or "counterfactual:<ledger>".


@dataclass(frozen=True)
class GateMeasurement:
    gate: str
    n: int
    false_negative_rate: Optional[float]   #: None below the floor.
    false_positive_rate: Optional[float]
    regime_dependence: Dict[str, float]    #: regime -> FN rate, where measurable.
    basis: str


#: Minimum decided cases per rate before a number is quoted — the estate's
#: matured-N floor (M-R2/M-R3's 20, nothing new chosen).
MEASUREMENT_FLOOR = 20


def measure_gate(gate: str,
                 observations: Sequence[GateObservation]) -> GateMeasurement:
    obs = [o for o in observations if o.gate == gate]
    positives = [o for o in obs if o.truth_positive]
    negatives = [o for o in obs if not o.truth_positive]
    fn = (sum(1 for o in positives if not o.gate_passed) / len(positives)
          if len(positives) >= MEASUREMENT_FLOOR else None)
    fp = (sum(1 for o in negatives if o.gate_passed) / len(negatives)
          if len(negatives) >= MEASUREMENT_FLOOR else None)
    regime_dep: Dict[str, float] = {}
    for regime in sorted({o.regime for o in obs}):
        rpos = [o for o in positives if o.regime == regime]
        if len(rpos) >= MEASUREMENT_FLOOR:
            regime_dep[regime] = (sum(1 for o in rpos if not o.gate_passed)
                                  / len(rpos))
    return GateMeasurement(
        gate=gate, n=len(obs), false_negative_rate=fn,
        false_positive_rate=fp, regime_dependence=regime_dep,
        basis=f"{len(positives)} truth-positives / {len(negatives)} "
              f"truth-negatives; floor {MEASUREMENT_FLOOR} per rate; "
              "sources: " + ", ".join(sorted({o.source for o in obs})))


def gate_receipt(run_on: str, m: GateMeasurement) -> CheckReceipt:
    if m.false_negative_rate is None and m.false_positive_rate is None:
        detail = (f"gate {m.gate}: unmeasured — {m.n} decided cases "
                  f"below the {MEASUREMENT_FLOOR}-per-rate floor")
        outcome = "SKIPPED"
    else:
        parts = []
        if m.false_negative_rate is not None:
            parts.append(f"FN={m.false_negative_rate:.2f}")
        if m.false_positive_rate is not None:
            parts.append(f"FP={m.false_positive_rate:.2f}")
        for r, v in m.regime_dependence.items():
            parts.append(f"FN[{r}]={v:.2f}")
        detail = f"gate {m.gate}: " + " ".join(parts)
        outcome = "GREEN"    # a measurement is information, not an alarm
    return CheckReceipt(
        run_on=run_on, checker="CAPABILITY", component_no=30,
        component_label="Judge gates 1–5", question_id=f"H45.{m.gate}",
        outcome=outcome, seed=None, inputs_note=m.basis, detail=detail)


def recommend(run_on: str, m: GateMeasurement, mode: str,
              reasoning: str) -> Finding:
    """A recommendation is a FINDING routed fix class G — the only thing
    this surface may produce beyond measurements. It cannot change a
    gate; it cannot be constructed without measured evidence; and the
    'removed'/'soft' directions carry the no-weakening do-nots
    explicitly."""
    if mode not in GATE_MODES:
        raise ValueError(f"mode {mode!r} is not one of {GATE_MODES}")
    if m.false_negative_rate is None and m.false_positive_rate is None:
        raise ValueError(
            "recommendation refused: the gate is unmeasured — a "
            "recommendation without measurement is an opinion (H45)")
    return Finding(
        finding_id=stable_finding_id("CAP", "gate", str(m.gate), mode),
        run_on=run_on, seed=None, component_no=30,
        component_label="Judge gates 1–5", loop="CREATION LOOP",
        lens="CAPABILITY",
        symptom=f"gate {m.gate}: measured operating characteristics "
                f"support considering mode {mode!r}",
        question_ids=[f"H45.{m.gate}"],
        evidence=[m.basis,
                  f"FN={m.false_negative_rate} FP={m.false_positive_rate} "
                  f"regime={m.regime_dependence}"],
        likely_cause=reasoning,
        fix_class="G",
        safe_change_envelope="NONE here — every gate change is fix class "
                             "G (owner + governance); evidence parameters "
                             "are outside every envelope",
        verification_required=sorted(REQUIRED_VERIFICATION),
        do_not=["no floor is lowered by the checker or to make a result "
                "pass", "no gate is weakened to generate trades (H45)"],
        gap_class="G11",
        decision={"choice": "escalate",
                  "what": f"a governance ruling on gate {m.gate} mode "
                          f"{mode!r}",
                  "why": reasoning,
                  "how": "owner + governance route (fix class G); the "
                         "measurement travels with the ask",
                  "next_test": "the ruling lands (either way) and the "
                               "gate's measured rates continue on chart"})
