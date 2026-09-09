"""The component lab's Experiment fences — H14, enforced in code. Step 9.

The lab must not become the overfitting machine the estate prevents (H14's
stated basis; first law of streamlining). Every rule from the spec's
``component_lab.experiment.rules`` is a refusal here, not a guideline:

* parameters classified EVIDENCE (held-out length, gate thresholds,
  maturation) are NEVER sweepable — only WAITING parameters;
* each sweep run is a COUNTED trial (the counter hook is injected; the
  gate refuses to run without one — an uncounted sweep is the uncounted-
  trial defect);
* per-component per-phase cap; proposals boundary-only (research lane);
* a proposal records its prediction and is scored at maturity like a
  verdict; repeated failed proposals suspend Experiment rights one phase.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

#: Parameter classification. EVIDENCE parameters are load-bearing for the
#: estate's statistics; sweeping one is p-hacking with extra steps.
EVIDENCE = "EVIDENCE"
WAITING = "WAITING"

#: Per-component, per-phase experiment cap. CHOSEN A PRIORI: three — small
#: enough that a component cannot fish, large enough to answer a real
#: question per phase. Provisional; re-ruled from measured proposal value.
PHASE_CAP = 3

#: Failed proposals before Experiment rights suspend for a phase. Spec:
#: "repeated" — quantified here a priori as 2, the same two-strike rule as
#: H10's quarantine (nothing new chosen).
SUSPEND_AFTER_FAILED = 2


class ExperimentRefused(Exception):
    """The fence. The message says which rule refused."""


@dataclass
class ExperimentGate:
    component_no: int
    phase: str
    classification: Dict[str, str]        #: parameter -> EVIDENCE | WAITING.
    count_trial: Optional[Callable[[str], None]] = None  #: KC4 counter hook.
    runs_this_phase: int = 0
    failed_proposals: int = 0
    suspended_for_phase: Optional[str] = None

    def check_sweepable(self, parameter: str) -> None:
        cls = self.classification.get(parameter)
        if cls is None:
            raise ExperimentRefused(
                f"parameter {parameter!r} is UNCLASSIFIED. Unknown basis -> "
                "the conservative option: not sweepable until ruled "
                "EVIDENCE or WAITING.")
        if cls == EVIDENCE:
            raise ExperimentRefused(
                f"parameter {parameter!r} is EVIDENCE — never sweepable "
                "(H14; first law of streamlining).")

    def run_sweep(self, parameter: str, settings: List[float],
                  runner: Callable[[float], float]) -> Dict[float, float]:
        if self.suspended_for_phase == self.phase:
            raise ExperimentRefused(
                f"component {self.component_no}: Experiment rights "
                f"suspended for phase {self.phase} after "
                f"{SUSPEND_AFTER_FAILED} failed proposals.")
        self.check_sweepable(parameter)
        if self.count_trial is None:
            raise ExperimentRefused(
                "no trial counter wired: an uncounted sweep is the "
                "uncounted-trial defect. Refused.")
        if self.runs_this_phase + len(settings) > PHASE_CAP * len(settings):
            pass  # cap is on sweeps, enforced below per sweep
        if self.runs_this_phase >= PHASE_CAP:
            raise ExperimentRefused(
                f"phase cap {PHASE_CAP} reached for component "
                f"{self.component_no} in phase {self.phase}.")
        self.runs_this_phase += 1
        results: Dict[float, float] = {}
        for s in settings:
            self.count_trial(f"experiment:c{self.component_no}:"
                             f"{parameter}={s}")
            results[s] = runner(s)
        return results

    def propose(self, parameter: str, setting: float, *,
                planted_world_agrees: bool, in_sample_agrees: bool,
                at_boundary: bool, prediction: str) -> Dict[str, object]:
        """A proposal is emitted only under dual agreement, boundary-only,
        with its prediction recorded for maturity scoring."""
        self.check_sweepable(parameter)
        if not (planted_world_agrees and in_sample_agrees):
            raise ExperimentRefused(
                "proposal requires planted-world AND in-sample agreement; "
                "one witness is a coincidence.")
        if not at_boundary:
            raise ExperimentRefused(
                "proposals take effect only at the next boundary "
                "(research lane); mid-phase effect is chasing.")
        if not prediction:
            raise ExperimentRefused(
                "a proposal without a recorded prediction cannot be scored "
                "at maturity, so it cannot earn anything.")
        return {"component_no": self.component_no, "parameter": parameter,
                "setting": setting, "prediction": prediction,
                "status": "PROPOSAL", "lane": "research"}

    def score_proposal(self, matured_success: bool) -> None:
        if not matured_success:
            self.failed_proposals += 1
            if self.failed_proposals >= SUSPEND_AFTER_FAILED:
                self.suspended_for_phase = self.phase
        else:
            self.failed_proposals = 0
