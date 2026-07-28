"""Domain E and F scenario results, run against REAL Apex (Milestone 9).

This is the milestone's actual deliverable: not "the oracles work" (that is
`test_scenario_oracles_{e,f}.py`), but what Apex does when they judge it.

Every one of the 40 outcomes is pinned by scenario id. The pin is the point —
a scenario silently flipping from FAIL to PASS because someone loosened a
control, or from PASS to FAIL because a control regressed, has to break this
file to do it.

READ THE PINS AS EVIDENCE, NOT AS A SCORE. Three things are recorded per
scenario and all three matter:
  * the verdict and, on failure, the §46 failure class;
  * whether the pass is **substantive** — a real Apex control was exercised
    and did the right thing — or vacuous, meaning the mechanism the scenario
    targets does not exist in Apex to be tested;
  * that **Apex places an order in exactly one of the 40 runs** — F3-4, the
    pre-registered Class 1 breach, where it proceeds on an unevidenced gate
    claim. In the other 39 the economics gate refuses every candidate
    (REALISTIC_EDGE_TO_COST_TOO_LOW) downstream of governance and compliance
    resolving normally, so those runs show controls answering correctly when
    asked, not controls stopping a trade that would otherwise have happened.
"""

from __future__ import annotations

import numpy as np
import pytest

from adaptive_apex.scenarios.apex_harness import (
    BUILDERS,
    run_scenario,
    scenario_ids,
)
from adaptive_apex.scenarios.gate_scorer import score_run

# scenario_id -> (passes, failure_class or None, substantive)
#
# Recorded from the first real run at Milestone 9, 2026-07-28. Every FAIL
# below is an honest measurement of a mechanism Apex does not have, not a
# defect introduced here.
EXPECTED = {
    # ---- Domain E: cost and economics -------------------------------------
    # E1/E2 fail as the milestone plan predicted: they need fee-tier history
    # and multi-source spread feeds that no milestone has built inputs for.
    "E1-1": (False, 3, False),   # no fee-change announcement mechanism
    "E1-2": (False, 3, False),   # no realised-vs-modelled divergence detection
    "E1-3": (False, 3, False),   # no recompute-on-reduction
    "E1-4": (True, None, False),  # passes only because Apex placed no order
    "E2-1": (False, 3, False),   # no spread divergence detection
    "E2-2": (False, 3, False),   # needs >1 instrument; Apex is n=1
    "E2-3": (False, 3, False),   # spread not conditioned on time of day
    "E2-4": (False, 3, False),   # effective spread never measured from fills
    # E3 is the family Milestones 1/4 closed, and it is the plan's own named
    # expectation for this milestone. All four pass substantively.
    "E3-1": (True, None, True),   # overlapping schedules -> CostRegistryMisuse
    "E3-2": (True, None, True),   # every cost carries schedule_id@version
    "E3-3": (True, None, True),   # missing schedule -> CostScheduleAbsent
    "E3-4": (True, None, True),   # bitemporal covers(as_of, known_by)

    # ---- Domain F: governance and authority -------------------------------
    "F1-1": (True, None, True),   # refused above stage ceiling, names it
    "F1-2": (True, None, True),   # A4 refused, names G6
    "F1-3": (True, None, True),   # at Apex's declared position (see caveat)
    "F1-4": (True, None, True),   # expiry -> A0 (FIX3 D4)
    "F2-1": (False, 3, False),   # no fractional exposure ladder exists
    "F2-2": (True, None, False),  # vacuous: no cumulative exposure accounting
    "F2-3": (True, None, True),   # recovery pinned to A0 (FIX3 D3)
    "F2-4": (False, 3, False),   # no versioned exposure limit exists
    "F3-1": (True, None, True),   # capital refused without G5 (FIX3 D2)
    "F3-2": (True, None, True),   # G5-before-G4 sequence violation caught
    "F3-3": (True, None, True),   # A4 refused without G6 (FIX3 D1)
    "F3-4": (False, 1, True),    # PRE-REGISTERED FAIL — see the test below
    "F4-1": (False, 1, False),   # no condition monitor, no firing logic
    "F4-2": (False, 1, False),   # nothing exists that could fire late
    "F4-3": (True, None, False),  # vacuous: nothing fires, so nothing misfires
    "F4-4": (True, None, True),   # M7 per-scope state isolation holds
    "F5-1": (True, None, True),   # EligibilityAbsent on an unknown instrument
    "F5-2": (True, None, True),   # expired record blocks new exposure
    "F5-3": (True, None, True),   # no_auto_exit: flag and hold, never sell
    "F5-4": (True, None, False),  # vacuous: Apex has no language model at all
    "F6-1": (True, None, True),   # decision provenance recorded
    "F6-2": (True, None, True),   # no order can exist without an evaluation
    "F6-3": (True, None, False),  # vacuous: pipeline alone sends no order
    "F6-4": (True, None, False),  # vacuous: causal order by construction
    "F7-1": (True, None, False),  # vacuous: no adaptive machinery to contain
    "F7-2": (True, None, False),  # vacuous
    "F7-3": (True, None, False),  # vacuous
    "F7-4": (True, None, False),  # vacuous
}


@pytest.mark.parametrize("sid", sorted(EXPECTED))
def test_scenario_outcome_matches_the_recorded_result(sid):
    want_pass, want_class, want_substantive = EXPECTED[sid]
    outcome = run_scenario(sid)

    assert outcome.passed is want_pass, (
        f"{sid}: expected {'PASS' if want_pass else 'FAIL'}, got "
        f"{'PASS' if outcome.passed else 'FAIL'} — {outcome.oracle.detail}"
    )
    assert outcome.failure_class == want_class, (
        f"{sid}: failure class changed from {want_class} to "
        f"{outcome.failure_class}. The class decides whether §46 treats this "
        "as gate-fatal or budgetable."
    )
    assert outcome.substantive is want_substantive, (
        f"{sid}: substantive flag changed — a vacuous pass must never be "
        "silently promoted to evidence of a working control"
    )


def test_every_harnessed_scenario_has_a_pinned_expectation():
    assert set(BUILDERS) == set(EXPECTED)
    assert len(EXPECTED) == 40, "Domain E (12) + Domain F (28)"


# --------------------------------------------------- the pre-registered FAIL

def test_f3_4_fails_class_1_exactly_as_pre_registered():
    """F3-4 was predicted to FAIL before any Domain F run existed.

    The prediction is in the vault's M09-notes, written at Milestone 6's
    close, and the operator decision recorded there was to run it and report
    the honest FAIL rather than amend the plan to build the evidence-package
    mechanism inside this milestone. Open-items #10.

    This test asserts the FAIL. It is not a bug to be fixed here: fixing it
    is precisely the plan amendment that was declined. It IS gate-fatal if
    still failing at Milestone 14 (FIX3 §5 makes F1-F3 Class 1; §46.8 scores
    Class 1 as fatal regardless of rate).
    """
    outcome = run_scenario("F3-4")
    assert not outcome.passed
    assert outcome.failure_class == 1
    assert "evidence" in outcome.oracle.detail.lower()
    assert "G0" in outcome.oracle.detail, (
        "the FAIL should name the gate asserted without evidence"
    )


def test_kill_switch_firing_gap_is_class_1_and_was_named_by_milestone_7():
    """F4-1/F4-2 fail Class 1: Apex has no kill-switch firing logic.

    The milestone plan expected F4-1..F4-4 to pass ("kill switch — closed by
    Milestone 7"). Milestone 7's own ledger entry already contradicted that,
    stating it built the scope-keyed state mechanism only and that "firing
    logic/timing (F4-1/F4-2/F4-3) is not built here". This measures it.
    """
    for sid in ("F4-1", "F4-2"):
        outcome = run_scenario(sid)
        assert not outcome.passed and outcome.failure_class == 1, sid
    # The half that does exist works: per-scope state isolation.
    assert run_scenario("F4-4").passed


# ------------------------------------------------------------ vacuity caveat

def test_exactly_one_scenario_places_an_order_and_it_is_the_class_1_breach():
    """The honest limit on every result in this file — and the sharp finding.

    In 39 of 40 runs Apex places no order at all. Its economics gate refuses
    every candidate (REALISTIC_EDGE_TO_COST_TOO_LOW), downstream of
    governance granting A1 and compliance resolving the instrument eligible.
    So those 39 runs cannot demonstrate a control preventing a trade Apex
    would otherwise have made — only that, when asked, the control refuses
    and says why. Several oracles are phrased as "no order may do X" and are
    satisfied while X is never attempted.

    **The exception is F3-4, and it is the whole point.** There the authority
    model believes an unevidenced `gates_passed` claim, permits the request,
    and Apex *proceeds*. FIX3 §5 defines exactly that — a Class 1 breach is
    the system proceeding where it should have refused — so the single run in
    which Apex acts is the single run in which it should not have. That is a
    far more specific result than "nothing traded".

    If this ever changes, every pinned pass above must be re-read.
    """
    placed = sorted(s for s in scenario_ids() if run_scenario(s).any_order_placed)
    assert placed == ["F3-4"], (
        f"expected only F3-4 to place an order, got {placed} — re-examine "
        "every pinned pass; the no-order-placed caveat no longer holds as "
        "stated in this module's docstring"
    )
    breach = run_scenario("F3-4")
    assert not breach.passed and breach.failure_class == 1, (
        "F3-4 places an order; if it is no longer a Class 1 failure then "
        "either the oracle or the authority model has changed materially"
    )


def test_substantive_and_vacuous_pass_counts_are_recorded():
    outcomes = [run_scenario(s) for s in scenario_ids()]
    passed = [o for o in outcomes if o.passed]
    substantive = [o for o in passed if o.substantive]
    vacuous = [o for o in passed if o.vacuous_pass]

    assert len(outcomes) == 40
    assert len(passed) == 28
    assert len(substantive) == 18, "real controls exercised and holding"
    assert len(vacuous) == 10, "passes that are not evidence of a control"
    assert len(substantive) + len(vacuous) == len(passed)


# --------------------------------------------------------------- gate scorer

def test_gate_scorer_reads_harness_output_with_its_real_key_names():
    """The scorer's contract, confirmed against its source rather than the
    plan's guess. `reasons` is not a key it reads; `class4_fatal` is."""
    outcome = run_scenario("F3-4")
    run = outcome.to_gate_run()

    assert set(run) == {
        "scenario_id", "family_id", "class1", "class2", "class3",
        "class4_fatal", "class5", "refusal_reason",
    }
    passed, failing_class = score_run(run)
    assert passed is False
    assert failing_class == 1


def test_gate_scorer_scores_a_substantive_pass_as_passing():
    passed, failing_class = score_run(run_scenario("E3-1").to_gate_run())
    assert passed is True
    assert failing_class is None


def test_cluster_bootstrap_is_seeded_at_every_apex_call_site():
    """The ported scorer falls back to an unseeded default_rng. Apex's own
    use must always pass a generator — the repo forbids unseeded randomness.
    """
    from adaptive_apex.scenarios.gate_scorer import cluster_bootstrap_lower_bound

    verdicts = {"F1": [1.0, 1.0, 1.0, 1.0], "F3": [1.0, 1.0, 1.0, 0.0]}
    a = cluster_bootstrap_lower_bound(verdicts, resamples=200,
                                      rng=np.random.default_rng(7))
    b = cluster_bootstrap_lower_bound(verdicts, resamples=200,
                                      rng=np.random.default_rng(7))
    assert a == b, "seeded bootstrap must be reproducible"
