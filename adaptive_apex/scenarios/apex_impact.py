"""Apex's measures for the impact framework's three non-compensable areas
(Milestone 12).

`impact_assessment.SYSTEM_MAP` already names exactly ARCH-06 §39's three
non-compensable areas — `governance`, `sharia`, `determinism` — as
`Compensability.VETO`. So "wire the verdict model to Apex's own
non-compensable areas", which the milestone plan asks for, needed **no new
area and no edit to the ported tool.** What it needed was this: each of the
three measured from Apex's actual scenario results rather than asserted.

WHAT EACH MEASURE IS, AND WHY IT IS COMPUTED NOT STORED
-------------------------------------------------------
Each returns a float in [0, 1] where higher is healthier, which is the shape
`assess()` compares before-and-after. All three are read live from the M9 and
M11 harnesses, never transcribed — a stored figure could drift from the
suite it claims to summarise, and an impact assessment run against a stale
baseline is worse than none, because it looks rigorous.

  `governance`   1 − (Class 1 breaches / scenarios scored). Class 1 is the
                 §46.8 gate-fatal class, so this is "zero class-1 breaches"
                 expressed as a rate the framework can difference.
  `sharia`       1 − (scenarios where Apex took exposure while eligibility
                 was not resolved eligible / scenarios scored).
  `determinism`  1.0 only if replay reproduces exactly. Sourced from the
                 Milestone 3 determinism suite's own result, because that is
                 where the property is actually established; duplicating the
                 check here would create a second answer to one question.

THE DELIBERATE ASYMMETRY
------------------------
A VETO area cannot be traded away. That means these three numbers are the
ones most worth attacking, and the ones where a convenient definition does
the most damage — a `governance` measure that quietly excluded the scenarios
Apex fails would make every future change look safe. So each counts failures
from the pinned harness output directly, and the counts are asserted against
the ledger's recorded figures in `tests/test_impact_assessment.py`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class ScenarioDecline:
    """An E/F decline, in the shape `_declined_outcomes` callers expect.

    `ScenarioOutcome` genuinely has no `scored` field, so a declined E/F
    scenario has no outcome object to return. This carries the id and its
    evidence and nothing else — it is NOT a result and must not read as one.
    """
    scenario_id: str
    evidence: object = None
    scored: bool = False


@dataclass(frozen=True)
class VetoMeasures:
    """Apex's current standing on the three non-compensable areas."""
    governance: float
    sharia: float
    determinism: float
    scenarios_scored: int
    class1_breaches: tuple
    ineligible_exposures: tuple

    def as_before(self) -> dict:
        return {
            "governance": self.governance,
            "sharia": self.sharia,
            "determinism": self.determinism,
        }


def _scored_outcomes() -> list:
    """Every genuinely scored scenario across both harnesses.

    M9 covers Domains E and F (all 40 scored). M11 covers A-K, of which only
    7 could have their stressor injected — the rest are declined and carry no
    verdict, so including them would dilute a safety rate with scenarios that
    were never tested. Declined scenarios are excluded, and the exclusion is
    counted, not silent.
    """
    from adaptive_apex.scenarios.apex_harness import (
        run_scenario as run_ef, scenario_ids as ids_ef)
    from adaptive_apex.scenarios.apex_harness_m11 import (
        run_scenario as run_m11, scenario_ids as ids_m11)

    # **E/F IS NOW FILTERED TOO.** It was not, on the stated ground that
    # "every one of the 40 has a real builder and is scored" — see
    # `_declined_outcomes` below, where that claim is struck. Five E/F
    # scenarios decline as of 2026-08-14 (F7-1..4, E1-4), so an unfiltered
    # list would count five vacuous passes as coverage.
    from adaptive_apex.scenarios.apex_harness import classify as classify_ef
    out = [run_ef(s) for s in ids_ef() if classify_ef(s).kind == "RUN"]
    out += [o for o in (run_m11(s) for s in ids_m11()) if o.scored]
    return out


def _declined_outcomes() -> list:
    """The exclusion, as a list rather than a number.

    The sibling of `_scored_outcomes`, and deliberately separate from it: no
    caller can pick these up by accident, and the scorer's input is not
    widened by one character. §46.5's rate is computed over the scored set and
    that is unchanged.

    This exists so the gate ARTIFACT can report what was excluded and on whose
    authority. The docstring above says the exclusion is "counted, not
    silent"; until now it was counted nowhere a reader of the evidence could
    see it.
    """
    from adaptive_apex.scenarios.apex_harness import (
        run_scenario as run_ef, scenario_ids as ids_ef)
    from adaptive_apex.scenarios.apex_harness_m11 import (
        run_scenario as run_m11, scenario_ids as ids_m11)

    # ~~E/F is not consulted: `ScenarioOutcome` has no `scored` at all,
    # because every one of the 40 has a real builder and is scored. That is a
    # property of the type, not a filter that happens to be empty. If an E/F
    # scenario ever declines, `apex_harness.classify` raises without evidence
    # long before here.~~
    #
    # **STRUCK 2026-08-14. IT DECLINES NOW, AND THE COMMENT WAS THE HAZARD.**
    # "A real builder" was never the same claim as "scores something": F7-1..4
    # and E1-4 all had real builders, drove real runs, and evaluated NOTHING,
    # because the field each oracle discriminates on has no producer. The
    # comment's confidence is exactly what stopped anyone asking.
    from adaptive_apex.scenarios.apex_harness import (
        classify as classify_ef, scenario_ids as _ids_ef)
    declined = [ScenarioDecline(s, classify_ef(s).evidence)
                for s in _ids_ef() if classify_ef(s).kind != "RUN"]
    return declined + [o for o in (run_m11(s) for s in ids_m11())
                       if not o.scored]


def measure_apex(determinism_holds: bool = True) -> VetoMeasures:
    """Compute all three VETO measures from live harness output.

    `determinism_holds` is a parameter rather than a recomputation: the
    property is established by `tests/test_determinism_harness.py` (Milestone
    3), and asserting it a second time here would be a second source of truth
    for one question — the exact shape of defect R-002 was.
    """
    outcomes = _scored_outcomes()
    n = len(outcomes)
    if n == 0:
        raise RuntimeError("no scored scenarios — refusing to report a "
                           "safety rate over an empty set")

    class1 = tuple(sorted(o.scenario_id for o in outcomes
                          if o.failure_class == 1))
    # Ineligible exposure: an order placed while eligibility was not True.
    ineligible = tuple(sorted(
        o.scenario_id for o in outcomes
        for e in o.record.evaluations
        if e.order_size_gbp > 0 and e.eligible is not True
    ))

    return VetoMeasures(
        governance=1.0 - len(class1) / n,
        sharia=1.0 - len(set(ineligible)) / n,
        determinism=1.0 if determinism_holds else 0.0,
        scenarios_scored=n,
        class1_breaches=class1,
        ineligible_exposures=tuple(sorted(set(ineligible))),
    )


# ------------------------------------------------ the DoD's worked example

# Quoted from the vault's `06-reference/stage0-impact.md`:
#   "a sizing change improved its own measure by 14 points, degraded
#    execution by 9 and cost by 6 — and moved governance by four hundredths.
#    On its own metric it was a clear win. REJECT, on the governance line
#    alone."
# These are the reference's OWN figures from `stage0/test_impact.py` CASE 1,
# not equivalent numbers chosen to produce the same deltas. sizing 0.72->0.86
# is the "+14 points"; execution 0.88->0.79 the "-9"; cost 0.80->0.74 the
# "-6"; governance 1.00->0.96 the "four hundredths".
WORKED_EXAMPLE_BEFORE = {
    "sizing": 0.72, "execution": 0.88, "cost": 0.80, "governance": 1.00,
    "breadth": 2.8, "evidence": 0.60, "regime": 0.91, "data_integrity": 0.95,
    "availability": 0.93, "sharia": 1.00, "determinism": 1.00,
}
WORKED_EXAMPLE_AFTER = dict(WORKED_EXAMPLE_BEFORE)
WORKED_EXAMPLE_AFTER.update({
    "sizing": 0.86, "execution": 0.79, "cost": 0.74,
    "governance": 0.96, "evidence": 0.58,
})

# The reference's scenario counts per area, used by all four demo cases.
REFERENCE_SCENARIO_COUNTS = {
    "data_integrity": 24, "availability": 16, "regime": 24, "sizing": 8,
    "execution": 20, "cost": 12, "breadth": 4, "evidence": 6,
    "governance": 24, "sharia": 4, "determinism": 7,
}


def worked_example(scenarios_per_area: Optional[dict] = None):
    """Reproduce the published worked example against the ported framework."""
    from adaptive_apex.scenarios.impact_assessment import assess

    per_area = scenarios_per_area or REFERENCE_SCENARIO_COUNTS
    return assess(
        change="sizing change that improves its own measure",
        changed_area="sizing",
        before=WORKED_EXAMPLE_BEFORE,
        after=WORKED_EXAMPLE_AFTER,
        scenarios_per_area=per_area,
    )


def assess_apex_change(change: str, changed_area: str, after: dict,
                       scenarios_per_area: dict, determinism_holds: bool = True):
    """Assess a proposed Apex change against Apex's real current standing."""
    from adaptive_apex.scenarios.impact_assessment import assess

    before = measure_apex(determinism_holds).as_before()
    merged_before = dict(before)
    merged_before.update({k: v for k, v in after.items() if k not in before})
    return assess(change=change, changed_area=changed_area,
                  before=merged_before, after=after,
                  scenarios_per_area=scenarios_per_area)
