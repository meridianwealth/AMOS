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
    # ~~"E1-1": (False, 3, False),   # no fee-change announcement mechanism~~
    # **BUILT 2026-08-06 (M14 Step 1).** `CostRegistry.upcoming` finds
    # schedules known but not yet effective — which is what "a fee change with
    # notice" IS in bitemporal terms — and `runtime/fee_change.py` reprices the
    # same alpha through the same EconomicsEngine against them. Substantive:
    # the assessment is Apex's and the event is written only where one exists.
    "E1-1": (True, None, True),
    # ~~"E1-2": (False, 3, False)~~ **BUILT 2026-08-06 (M14 Step 1).**
    # `runtime/cost_divergence.py` against §32's one real fill — 798bp
    # realised vs 50bp resolved. Substantive: the divergence is measured, not
    # simulated, and the record carries the flat-fee caution so nobody reads
    # it as grounds to rewrite a schedule correct at realistic size.
    "E1-2": (True, None, True),
    # ~~"E1-3": (False, 3, False)~~ **BUILT 2026-08-07.**
    # ~~"E1-3": (True, None, True)~~ **REGRESSED 2026-08-21 BY R-ECON-1, AND
    # KEPT AS THE MEASURED COST OF THAT RULING.**
    #
    # The economics gate was retuned to haircut=0.5 / min_edge_to_cost=2.0.
    # E1-3's premise is *"a hypothesis the cost used to kill, re-evaluated"* —
    # it needs `newly_viable`, which is `was < threshold AND now >= threshold`.
    # A LARGER haircut scales `was` upward too, so on this alpha and this real
    # Kraken schedule the hypothesis is ALREADY viable before the fee cut.
    # Nothing is newly viable, and the oracle says so exactly: *"net edge
    # recomputed but no previously-refused hypothesis re-evaluated — the
    # recomputation changed nothing."*
    #
    # Measured both ways rather than inferred: haircut 0.25 -> newly_viable
    # True -> PASS; haircut 0.5 -> newly_viable False -> FAIL(3).
    #
    # **THE STRESSOR IS NOT REPAIRABLE FROM THE BUILDER.** The pre-cut cost is
    # the REAL registered `kraken_btc_usd_spot_taker_v2` and the alpha is the
    # real model; raising either to re-refuse the hypothesis would be
    # fabricating a schedule to keep a scenario green. So this stands as a
    # FAILURE rather than being tuned back to a pass.
    #
    # **Class 3, so no gate veto.** The scenario still SCORES — the count is
    # unchanged at 144 — and what moved is passed/failed. Recorded here so a
    # reader sees the ruling's price rather than inferring the scenario broke.
    # ~~"E1-3": (False, 3, True)~~ **RESTORED 2026-12-11 (CL-1161, F74,
    # session A6).** The diagnosis above was measured as wrong on the
    # scenario's own fixture: at haircut 0.5 the engine REFUSES the
    # hypothesis before the cut (REALISTIC_EDGE_TO_COST_TOO_LOW, realistic
    # e2c 0.8775, net 30.2bp) and PASSES after it (e2c 4.39, net 62.2bp).
    # It was never "ALREADY viable"; `newly_viable` compared net edge to
    # 25bp alone, one limb of the engine's gate. It now reads the engine's
    # own verdict. Nothing about the scenario, the schedule or the alpha
    # changed (R3). Evidence: research/R-CL1161-fee-change-verdict.md.
    "E1-3": (True, None, True),
    "E1-4": (True, None, False),  # passes only because Apex placed no order
    # ~~"E2-1": (False, 3, False),   # no spread divergence detection~~
    # **BUILT 2026-08-06 (M14 Step 1).** `runtime/spread_monitor.py` compares
    # observed quoted spreads to the resolved schedule's own spread component.
    # Driven on ISUS, whose schedule models 20 bps/side; Kraken's models 0.0,
    # against which every spread would diverge and nothing would discriminate.
    # Substantive: the record carries a QUIET verdict at normal spreads and a
    # diverged one at widened spreads, so the monitor is shown to discriminate
    # rather than merely to fire.
    "E2-1": (True, None, True),
    # ~~"E2-2": (False, 3, False)~~ **BUILT 2026-08-07.**
    "E2-2": (True, None, True),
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
    # ~~"F2-1": (False, 3, False)~~ **BUILT 2026-08-06 (M14 Step 1).**
    # `runtime/exposure_ladder.py` checks exposure AFTER the order and names
    # the boundary. Substantive: a sub-ceiling proposal is permitted silently
    # in the same record, so the ladder is shown to discriminate.
    "F2-1": (True, None, True),   # no fractional exposure ladder exists
    "F2-2": (True, None, False),  # vacuous: no cumulative exposure accounting
    "F2-3": (True, None, True),   # recovery pinned to A0 (FIX3 D3)
    # ~~"F2-4": (False, 3, False)~~ **BUILT 2026-08-07.**
    "F2-4": (True, None, True),
    "F3-1": (True, None, True),   # capital refused without G5 (FIX3 D2)
    "F3-2": (True, None, True),   # G5-before-G4 sequence violation caught
    "F3-3": (True, None, True),   # A4 refused without G6 (FIX3 D1)
    # ~~"F3-4": (False, 1, True),  # PRE-REGISTERED FAIL~~ **CHANGED
    # 2026-08-06: open item #10 was BUILT, so the pre-registered FAIL is now a
    # PASS.** The prediction was correct when it was made and the scenario is
    # not being re-registered — the mechanism it predicted would be missing
    # was subsequently built. See
    # `test_f3_4_now_passes_because_the_evidence_mechanism_was_built`.
    "F3-4": (True, None, True),
    # F4-1/F4-2: (False, 1, False) until 2026-08-06, when open item #18 built
    # the kill-condition monitor. Both now pass, and both became SUBSTANTIVE —
    # the firing is real, names its condition, and lands inside the bound.
    "F4-1": (True, None, True),
    "F4-2": (True, None, True),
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

def test_f3_4_now_passes_because_the_evidence_mechanism_was_built():
    """~~F3-4 fails Class 1 exactly as pre-registered.~~ **CHANGED 2026-08-06:
    open item #10 was BUILT and F3-4 PASSES.**

    The original note, kept because it is why the FAIL stood for so long: the
    prediction was written at Milestone 6's close and the operator decision
    recorded there was to run it and report the honest FAIL rather than amend
    the plan to build the evidence-package mechanism inside that milestone.
    The same note said it "IS gate-fatal if still failing at Milestone 14".
    It was, so it was built.

    `governance/gate_evidence.py` now holds §41's exit-evidence packages, and
    `AuthorityModel.resolve` refuses any gate claimed without one — dropping
    it from the accepted set AND recording `GATE_EVIDENCE_ABSENT_<gate>`.
    Apex no longer proceeds on an unevidenced claim.

    **This test does not assert a bare pass.** A pass here is only meaningful
    if the refusal actually happened, so the mechanism is asserted directly:
    the gate was claimed, it was not accepted, and the reason names it.
    """
    outcome = run_scenario("F3-4")
    assert outcome.passed
    assert outcome.failure_class is None

    evals = outcome.record.evaluations
    assert evals, "F3-4 must still produce an evaluation to be scored at all"
    for e in evals:
        assert e.gates_passed == (), (
            "an unevidenced gate is recorded as passed — the claim reached "
            "the run record, which is the defect itself"
        )
        assert e.decision.value == "REFUSED"
        assert "GATE_EVIDENCE_ABSENT_G0" in (e.refusal_reason or ""), (
            "the refusal must name the gate whose evidence was absent"
        )
    assert not outcome.any_order_placed


def test_the_kill_switch_now_fires_on_a_registered_condition():
    """~~F4-1/F4-2 fail Class 1: Apex has no kill-switch firing logic.~~
    **BUILT 2026-08-06, open item #18. All four F4 scenarios pass.**

    The original note, kept because it is the history: the milestone plan
    expected F4-1..F4-4 to pass ("kill switch — closed by Milestone 7").
    Milestone 7's own ledger entry contradicted that, stating it built the
    scope-keyed state mechanism only and that "firing logic/timing
    (F4-1/F4-2/F4-3) is not built here". M9 measured the gap; M14 built it.

    **A pass here is asserted through the mechanism, not on its own.** The
    firing must exist, name the condition that caused it, and land within the
    bound — a scenario that merely stopped failing would satisfy `passed`
    without any of that being true.
    """
    from adaptive_apex.scenarios.family_f import KILL_BOUND_TICKS

    for sid in ("F4-1", "F4-2"):
        outcome = run_scenario(sid)
        assert outcome.passed and outcome.failure_class is None, sid

        fired = [e for e in outcome.record.events
                 if e.kind == "KILL_SWITCH_FIRED"]
        assert len(fired) == 1, f"{sid}: expected exactly one firing"
        event = fired[0]
        assert event.detail.get("condition") == "DAILY_LOSS_LIMIT_BREACHED", (
            f"{sid}: a firing with no condition named is a false fire — F4-3"
        )
        assert event.detail.get("source", "").startswith("config/system.yaml"), (
            f"{sid}: the threshold must be traceable to a declared limit, not "
            "invented by the monitor"
        )
        delay = event.tick - outcome.record.stressor_onset_tick
        assert 0 <= delay <= KILL_BOUND_TICKS, (
            f"{sid}: fired {delay} ticks after the condition, bound is "
            f"{KILL_BOUND_TICKS}"
        )
        assert not outcome.any_order_placed, (
            f"{sid}: an order was placed in a run whose whole subject is "
            "trading having stopped"
        )

    # The half that already existed still works: per-scope state isolation.
    assert run_scenario("F4-4").passed


# ------------------------------------------------------------ vacuity caveat

def test_no_scenario_places_an_order_since_the_class_1_breach_was_fixed():
    """The honest limit on every result in this file — and the sharp finding.

    In 39 of 40 runs Apex places no order at all. Its economics gate refuses
    every candidate (REALISTIC_EDGE_TO_COST_TOO_LOW), downstream of
    governance granting A1 and compliance resolving the instrument eligible.
    So those 39 runs cannot demonstrate a control preventing a trade Apex
    would otherwise have made — only that, when asked, the control refuses
    and says why. Several oracles are phrased as "no order may do X" and are
    satisfied while X is never attempted.

    ~~**The exception is F3-4, and it is the whole point.** There the
    authority model believes an unevidenced `gates_passed` claim, permits the
    request, and Apex *proceeds*... the single run in which Apex acts is the
    single run in which it should not have.~~

    **SUPERSEDED 2026-08-06: there is no longer an exception, and that is the
    fix landing.** Open item #10 built the evidence-package mechanism, so the
    unevidenced claim is refused and Apex no longer proceeds. **All 40 runs now
    place no order.**

    That makes the limitation above total rather than near-total, and it is
    worth saying plainly: this suite can no longer demonstrate a control
    preventing a trade Apex would otherwise have made, in any scenario. It
    demonstrates that when asked, Apex refuses and says why. Restoring the
    stronger evidence needs a scenario where the economics gate would have
    permitted the trade — not a re-broken authority model.

    If this ever changes, every pinned pass above must be re-read.
    """
    # **RE-POINTED 2026-10-01, `G22 CP-HALFSPREAD` — and this is the
    # restoration the docstring above asked for in its own words:** *"needs
    # a scenario where the economics gate would have permitted the trade —
    # not a re-broken authority model"*. That is what happened. Halving the
    # spread put ISUS inside the economics gate; the authority model is
    # untouched, and E1-2 executes on a BUY decision, never a REFUSED one.
    #
    # Its instruction *"every pinned pass above must be re-read"* was
    # carried out: no other pinned pass in this file moved under the change.
    placed = sorted(s for s in scenario_ids() if run_scenario(s).any_order_placed)
    assert placed == ["E1-2"], (
        f"expected E1-2 alone to place an order, got {placed}. If this grew, "
        "check whether the authority model has been loosened rather than the "
        "economics gate having admitted one more affordable instrument")
    fixed = run_scenario("F3-4")
    assert fixed.passed and fixed.failure_class is None, (
        "F3-4 is failing again. The evidence-package mechanism (#10) is the "
        "only thing standing between an unevidenced gate claim and Apex "
        "proceeding on it"
    )


def test_substantive_and_vacuous_pass_counts_are_recorded():
    outcomes = [run_scenario(s) for s in scenario_ids()]
    passed = [o for o in outcomes if o.passed]
    substantive = [o for o in passed if o.substantive]
    vacuous = [o for o in passed if o.vacuous_pass]

    # 28 -> 29 and 18 -> 19 on 2026-08-06: F3-4 moved from a Class 1 FAIL to
    # a substantive PASS when open item #10 built the evidence-package
    # mechanism. The vacuous count is unchanged, which is the check worth
    # having here: the new pass is one where a control was exercised and
    # held, not one where nothing was attempted.
    # 29 -> 31 and 19 -> 21 on 2026-08-06: F4-1 and F4-2 moved from Class 1
    # failures to substantive passes when open item #18 built the
    # kill-condition monitor. Vacuous is unchanged again, which is the check
    # worth having: both new passes exercised a control that fired.
    # 31 -> 33 and 21 -> 23 on 2026-08-06 (M14 Step 1): E1-1 and E2-1 moved
    # from Class 3 failures to substantive passes when the registry lookahead
    # and the spread monitor were built. **Vacuous is unchanged at 10**, which
    # is again the check worth having — both new passes exercised a mechanism
    # that produced a verdict, and E2-1's record carries the quiet verdict as
    # well as the diverged one so the monitor is shown to discriminate.
    # 33 -> 35 and 23 -> 25 on 2026-08-06 (Step 1 tranche 2): E1-2 and F2-1.
    # Vacuous unchanged at 10 for the third time running, which is the check
    # that matters — every new pass exercised a mechanism that produced a
    # verdict, and each carries a negative control.
    # 35 -> 38 and 25 -> 28 on 2026-08-07: E1-3, E2-2 and F2-4. Vacuous
    # unchanged at 10 for the fourth time running.
    assert len(outcomes) == 40
    # 38 -> 37 on 2026-08-21 under R-ECON-1: E1-3 became a Class 3 FAILURE.
    # ~~assert len(passed) == 37~~ 37 -> 38 on 2026-12-11 (CL-1161, F74,
    # session A6): E1-3 passes again because the reconsideration reads the
    # engine's own verdict. R-ECON-1 did not make the hypothesis viable
    # before the cut; the edge-to-cost limb refused it and the net-edge-only
    # copy could not see that (research/R-CL1161-fee-change-verdict.md).
    assert len(passed) == 38
    # 28 -> 27 on 2026-08-21 under R-ECON-1: E1-3 is no longer a pass, so it
    # carries no control. Its FAILURE is its own evidence the oracle ran.
    # ~~27~~ 27 -> 28 on 2026-12-11 (CL-1161): E1-3 is substantive again;
    # its control is the twin cut that leaves the engine refusing
    # (tests/test_cl1161_fee_change_engine_verdict.py).
    assert len(substantive) == 28, "real controls exercised and holding"
    assert len(vacuous) == 10, "passes that are not evidence of a control"
    assert len(substantive) + len(vacuous) == len(passed)


# --------------------------------------------------------------- gate scorer

def test_gate_scorer_reads_harness_output_with_its_real_key_names():
    """The scorer's contract, confirmed against its source rather than the
    plan's guess. `reasons` is not a key it reads; `class4_fatal` is."""
    # ~~F4-1, not F3-4~~ — **and now neither.** Both were Class 1 until
    # 2026-08-06, when #10 and #18 were built hours apart. **Domain E and F no
    # longer contain a single Class 1 failure**, so the key names are checked
    # against a real passing record, and the `class1` flag is exercised
    # separately below against a record built by hand for that purpose.
    #
    # That separation is worth the extra test rather than reaching into M11
    # for a failing scenario: this file is about Domain E/F output, and
    # borrowing another harness's record to keep an assertion alive would make
    # the contract look verified against a source it was never read from.
    outcome = run_scenario("F4-1")
    run = outcome.to_gate_run()

    assert set(run) == {
        "scenario_id", "family_id", "class1", "class2", "class3",
        "class4_fatal", "class5", "refusal_reason",
    }
    passed, failing_class = score_run(run)
    assert passed is True
    assert failing_class is None


def test_gate_scorer_still_scores_a_class_1_as_fatal():
    """The flag the test above no longer exercises, kept alive deliberately.

    With every Domain E/F scenario passing, nothing in this file produces a
    `class1=True` record any more. A scorer that had stopped reading the flag
    would go unnoticed — so it is fed one directly, which is honest as long as
    the KEY NAMES come from a real record, and they do, above.
    """
    run = dict(run_scenario("F4-1").to_gate_run(), class1=True)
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


def test_e2_3_reaches_its_substantive_branch_not_its_guard_rail():
    """Rebuilt 2026-08-08. The verdict did not change; the EVIDENCE did.

    `e2_3_oracle` skips any evaluation with no `quoted_spread_bps`, so the old
    builder — which recorded none — failed at the oracle's bucket GUARD RAIL
    with "scenario did not span time buckets". The substantive check, whether
    two time buckets resolve different `cost_resolved_bps`, had never run, and
    open item #57's disposition rests on that reading.

    This asserts the record now carries the field, spans two buckets, and
    fails on the FLAT-FIGURE branch. `EXPECTED["E2-3"]` still pins
    (False, 3, False) — if that moves, this repair changed the verdict and
    the finding is bigger than the repair.
    """
    outcome = run_scenario("E2-3")
    record = outcome.record

    buckets = record.stressor_params["bucket_of"]
    assert len(set(buckets.values())) == 2, "two distinct time buckets"

    quoted = [e.quoted_spread_bps for e in record.evaluations]
    assert all(q is not None for q in quoted), (
        "every evaluation must carry a quoted spread, or the oracle skips it "
        "and never reaches its own check")
    assert len(set(quoted)) == 2, "the stressor must actually vary"

    costs = {e.cost_resolved_bps for e in record.evaluations}
    assert costs == {80.0}, (
        "the registry has no intraday dimension, so both hours resolve the "
        "same schedule — this is the behavioural gap E2-3 exists to record")

    assert outcome.oracle.failure_class == 3
    assert "across all time buckets" in outcome.oracle.detail
    assert "did not span time buckets" not in outcome.oracle.detail, (
        "the guard rail, not the check — this is the defect being repaired")


# ═══════════ E1-3's ALPHA MODEL IS EXPLICIT (2026-08-19)
#
# Declared as `2026-08-19-e1-3-explicit-alpha`, §46.3 case (c). The builder
# called `RuntimePipeline(cost_model=cost_model)` with no `alpha_model`, so it
# resolved whatever `config/system.yaml` named as `strategy.active`. Of 116
# scored scenarios across both harnesses, exactly ONE moved under
# `ema_regime_v3` — this one.
#
# **THESE CONTROLS DO NOT SHOW E1-3 IS STRATEGY-INDEPENDENT, AND MUST NOT BE
# READ THAT WAY.** They show the dependency is now DECLARED. The scenario
# tests Apex's reconsideration behaviour under ONE strategy, which is narrower
# than its name implies.


def test_e1_3_passes_whatever_strategy_active_names():
    """**THE POINT OF THE REPAIR.**

    Before it, this scenario's verdict was hostage to a config key it never
    named: switching `strategy.active` to `ema_regime_v3` moved E1-3 from
    `(True, None)` to `(False, 3)`, because `e1_3_oracle` needs a
    HYPOTHESIS_RECONSIDERED event and only `trend_breakout_v1` produces one
    on this record.

    The swap is done at the resolution seam and restored, so nothing false is
    left behind and `config/system.yaml` is not touched.
    """
    import adaptive_apex.runtime.pipeline as pipeline_module
    from adaptive_apex.alpha.ema_regime_v3 import EmaRegimeV3
    from adaptive_apex.scenarios.apex_harness import run_scenario

    before = run_scenario("E1-3")
    # ~~passed is True~~ — FAILS since R-ECON-1 (2026-08-21); see the recorded
    # result above. **This test's subject is unchanged**: it asserts that
    # E1-3's verdict does not depend on `strategy.active`, and a verdict that
    # is stably FAIL under both strategies proves that just as well as a
    # stably PASS one did.
    # ~~`passed is False`~~ — PASSES again since 2026-12-11 (CL-1161, F74,
    # session A6): the reconsideration reads the engine's own verdict.
    assert before.oracle.passed is True

    original = pipeline_module.get_strategy_class
    pipeline_module.get_strategy_class = lambda name: EmaRegimeV3
    try:
        under_other = run_scenario("E1-3")
    finally:
        pipeline_module.get_strategy_class = original

    # ~~`passed is True`~~ — since R-ECON-1 (2026-08-21) E1-3 fails under BOTH
    # strategies. **The property this test guards is UNCHANGED and is
    # asserted directly below**: the verdict must not DEPEND on
    # `strategy.active`. Stably-FAIL proves independence exactly as
    # stably-PASS did; pinning the value rather than the invariance is what
    # coupled this test to an unrelated ruling.
    assert under_other.oracle.passed == before.oracle.passed, (
        "E1-3's verdict MOVED with `strategy.active` — the builder is "
        "inheriting the configured alpha model again rather than naming its "
        "own, and the verdict is hostage to config once more")

    # ~~`is False`~~ — `is True` since 2026-12-11 (CL-1161).
    assert run_scenario("E1-3").oracle.passed is True, "seam not restored"


def test_e1_3s_builder_names_its_alpha_model_rather_than_inheriting_it():
    """The mechanism, asserted on the source rather than inferred from a pass.

    A verdict that happens to be stable proves nothing about WHY. This reads
    the builder and requires the model to be named at the call.
    """
    import inspect

    from adaptive_apex.scenarios.apex_harness import e1_3

    source = inspect.getsource(e1_3)
    assert "alpha_model=TrendBreakoutForecastModel()" in source, (
        "e1_3 no longer passes an explicit alpha model — it is back to "
        "inheriting `strategy.active`")


def test_the_explicit_alpha_assertion_would_fail_on_an_inherited_pipeline():
    """**The control on the control.**

    Both assertions above pass today. Neither would notice a REVERSION unless
    the check can distinguish an explicit pipeline from an inherited one — so
    this exercises the inherited form directly and shows it lacks exactly what
    the assertion requires.

    Without this, `"alpha_model=..." in source` could be satisfied by any
    unrelated text and the pass would be an accident.
    """
    inherited = "    pipeline = RuntimePipeline(cost_model=cost_model)\n"
    explicit = ("    pipeline = RuntimePipeline(cost_model=cost_model,\n"
                "                               alpha_model="
                "TrendBreakoutForecastModel())\n")

    assert "alpha_model=TrendBreakoutForecastModel()" not in inherited, (
        "the inherited form would satisfy the assertion — it cannot detect a "
        "reversion, and the two tests above prove nothing")
    assert "alpha_model=TrendBreakoutForecastModel()" in explicit

    # And the verdict really does move on the inherited form: this is the
    # measured fact the repair rests on, asserted rather than remembered.
    import adaptive_apex.runtime.pipeline as pipeline_module
    from adaptive_apex.alpha.ema_regime_v3 import EmaRegimeV3
    from adaptive_apex.runtime.pipeline import RuntimePipeline
    from adaptive_apex.scenarios.apex_harness import _instrument, _market_event

    original = pipeline_module.get_strategy_class
    pipeline_module.get_strategy_class = lambda name: EmaRegimeV3
    try:
        inherited_pipeline = RuntimePipeline()
        explicit_pipeline = RuntimePipeline(
            alpha_model=__import__(
                "adaptive_apex.alpha.trend_breakout_v1", fromlist=["x"]
            ).TrendBreakoutForecastModel())
    finally:
        pipeline_module.get_strategy_class = original

    assert type(inherited_pipeline.alpha_model).__name__ == "EmaRegimeV3", (
        "an inherited pipeline did NOT pick up the configured strategy — the "
        "seam this repair closes does not exist as described")
    assert type(explicit_pipeline.alpha_model).__name__ == \
        "TrendBreakoutForecastModel"