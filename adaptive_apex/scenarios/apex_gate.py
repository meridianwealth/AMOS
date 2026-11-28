"""Apex's Stage-1 gate — the ported scorer, with §46.2's amended effective N.

**Amendment ratified by Hussain, 2026-08-07** (open item #58), recorded in
`MILESTONE_LEDGER.md`. §46.2's effective N is computed on the PLANNING ICC and
the measured ICC becomes a reported diagnostic, with a clustering review taking
over the condition the measured figure was meant to catch.

WHY THIS IS A WRAPPER AND NOT AN EDIT
--------------------------------------
`gate_scorer.py` is a **ported reference file**. It is pinned byte-for-byte
against `meridian-reference/` by
`tests/test_scenario_oracle_fidelity.py`, including
`test_gate_scorer_was_not_rewritten_at_all`, which fails the moment its body so
much as mentions `adaptive_apex`.

Applying the amendment inside it was tried and those tests refused it, correctly
— the port's value is that it is verifiably unchanged, and an amendment is Apex
policy rather than a defect in the port. So the ported scorer keeps computing
exactly what it always computed, and everything Apex-specific lives here.

WHAT IS TAKEN FROM THE PORT, AND WHAT IS SUBSTITUTED
-----------------------------------------------------
Taken unchanged: the cluster bootstrap lower bound, the per-scenario floor,
Class-1 fatality, the indeterminate-after-escalation rule, the central rate, and
the measured ICC.

Substituted: **effective N and the design effect**, which are recomputed as
`nominal / (1 + (m-1) * PLANNING_ICC)` at the register's family size of 4.

Added: the **clustering review**, and its blocking reason where one applies.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from adaptive_apex.scenarios.determinism import (
    RUN_COUNT_DETERMINISTIC, SuiteDemonstration, assert_run_counts_agree)
from adaptive_apex.scenarios.gate_review import (
    MIN_EFFECTIVE_N, PLANNING_ICC, ClusteringReview,
    effective_n_on_planning_basis, review_clustering, verdicts_by_family)
from adaptive_apex.scenarios.gate_scorer import evaluate_gate

#: The REGISTER's family size. §46.2 specifies 44 families of exactly 4, pinned
#: by `test_gate_effective_n_ceiling.py::test_the_register_is_44_families_of_exactly_4`.
#: The design effect uses this rather than the scored subset's mean, so it
#: cannot drift with harvest progress — the same defect one level down.
REGISTER_FAMILY_SIZE = 4.0

#: The substring identifying the port's own effective-N reason, which this
#: module replaces. Pinned by a test: if the port's wording changes, that test
#: fails rather than this filter silently keeping both reasons or neither.
PORTED_EFFECTIVE_N_REASON = "effective N"

#: The substring identifying the port's per-scenario-floor reason. The port
#: computes the failing scenario IDs and formats only their COUNT; this module
#: puts them back. Pinned by a test for exactly the reason
#: `PORTED_EFFECTIVE_N_REASON` is: if the port's wording changes, that test
#: fails loudly rather than this rewrite silently doing nothing.
PORTED_FLOOR_REASON = "PER-SCENARIO FLOOR"


@dataclass
class AmendedGateResult:
    """The gate verdict under the amended §46.2."""
    passed: bool
    reasons: list
    nominal_n: int
    #: Amended basis. A pure function of coverage.
    effective_n: float
    design_effect: float
    #: The ICC the criterion used — `PLANNING_ICC` by the amendment.
    icc: float
    #: Measured from this run's own rates. **Diagnostic only.** §46.2 v1.2
    #: requires the estimate to be reported with its method stated; the
    #: amendment bars it from the criterion.
    measured_icc: float
    central_rate: float
    lower_bound: float
    class1_occurrences: int
    concentration: float
    clustering_review: Optional[ClusteringReview] = None
    #: §3.1 — the run count each scenario was scored at. Reported because the
    #: amendment requires it: "the report states which scenarios were run at
    #: which". Empty when no demonstration was supplied.
    run_counts: dict = field(default_factory=dict)
    scenarios: list = field(default_factory=list)
    #: What the port would have reported, kept so the change is auditable
    #: rather than invisible.
    measured_basis_effective_n: float = 0.0

    def summary(self) -> str:
        lines = [
            f"GATE PASSED = {self.passed}",
            f"  nominal N        {self.nominal_n}",
            f"  effective N      {self.effective_n:.2f}  (floor "
            f"{MIN_EFFECTIVE_N}, planning ICC {self.icc})",
            f"  design effect    {self.design_effect:.4f}",
            f"  lower 95% bound  {self.lower_bound:.4f}",
            f"  central rate     {self.central_rate:.4f}  (descriptive only)",
            f"  measured ICC     {self.measured_icc:.4f}  (DIAGNOSTIC — not a "
            "criterion input)",
            f"  concentration    {self.concentration:.2f}",
        ]
        if self.run_counts:
            counts = sorted(set(self.run_counts.values()))
            lines.append(
                f"  run counts       {counts} over "
                f"{len(self.run_counts)} scenario(s) — §3.1, demonstrated")
        for reason in self.reasons:
            lines.append(f"  ! {reason}")
        if self.clustering_review is not None:
            lines.append(f"  review: {self.clustering_review.summary()}")
        return "\n".join(lines)


def _name_the_floor_failures(reason: str, scenario_results: list) -> str:
    """Put the failing scenario IDs back into the port's floor reason.

    §46.5's floor is the criterion most often read out of a report rather than
    re-derived, and the port reports it as a bare count. On 2026-08-08 that
    count was the only durable trace of WHICH scenarios failed: the IDs existed
    in memory, were formatted away, and had to be recovered by re-running the
    harness. Naming them costs nothing and closes that.
    """
    below = sorted(s.scenario_id for s in scenario_results if s.below_floor)
    if not below:
        return reason
    return f"{reason} — {', '.join(below)}"


def evaluate_apex_gate(scenario_results: list, *, rng=None,
                       dependencies=None,
                       open_milestones=(),
                       demonstration: Optional[SuiteDemonstration] = None
                       ) -> AmendedGateResult:
    """Score the gate under the amended §46.2.

    `dependencies` maps a milestone to the scenario families it declares it
    needs; `open_milestones` names those not yet complete. **Absent, a
    triggered review FLAGS and says blocking is not known** — it does not
    report a quiet pass.
    """
    # §5.2 of the §46 deterministic-oracles amendment: "The gate scorer shall
    # refuse to score a suite in which any scenario's run count and demonstrated
    # determinism disagree." Every scenario here is scored from a single run, so
    # the claim is 1 across the board and the evidence must support it. Raises
    # rather than warns — a suite scored at one run per scenario on scenarios
    # never shown to be deterministic reports a verdict it did not establish.
    run_counts = {}
    if demonstration is not None:
        run_counts = {s.scenario_id: RUN_COUNT_DETERMINISTIC
                      for s in scenario_results}
        assert_run_counts_agree(demonstration, run_counts)

    base = evaluate_gate(scenario_results, rng=rng)

    eff_n, deff = effective_n_on_planning_basis(base.nominal_n,
                                                REGISTER_FAMILY_SIZE)
    review = review_clustering(verdicts_by_family(scenario_results),
                               dependencies=dependencies,
                               open_milestones=open_milestones)

    # Every reason the port raised EXCEPT its effective-N clause, which is the
    # one thing the amendment replaces. Dropping it silently would be a way to
    # lose a real failure, so the substring is pinned by a test.
    reasons = [_name_the_floor_failures(r, scenario_results)
               if PORTED_FLOOR_REASON in r else r
               for r in base.reasons
               if PORTED_EFFECTIVE_N_REASON not in r]
    if eff_n < MIN_EFFECTIVE_N:
        reasons.append(
            f"effective N {eff_n:.1f} < {MIN_EFFECTIVE_N} — §46.2 "
            f"(planning ICC {PLANNING_ICC})")
    if review.blocking:
        reasons.append(
            "CLUSTERING REVIEW BLOCKS: " + ", ".join(review.blocking_families)
            + " failed entirely and are declared by an open milestone — §46.2")

    return AmendedGateResult(
        passed=not reasons, reasons=reasons, nominal_n=base.nominal_n,
        effective_n=eff_n, design_effect=deff, icc=PLANNING_ICC,
        measured_icc=base.icc, central_rate=base.central_rate,
        lower_bound=base.lower_bound,
        class1_occurrences=base.class1_occurrences,
        concentration=review.concentration, clustering_review=review,
        run_counts=run_counts, scenarios=list(scenario_results),
        measured_basis_effective_n=base.effective_n,
    )
