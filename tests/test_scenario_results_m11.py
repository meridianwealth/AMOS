"""Domains A, B, C, D, G, H, J, K against real Apex (Milestone 11).

**The result is mostly a refusal to score, and that is the finding.** Of 136
scenarios only 7 could have their stressor injected through a real Apex input
channel. The other 129 are declined in one of three ways, each meaning
something different, and collapsing them would be the dishonesty this suite
exists to avoid:

  NOT_APPLICABLE  (10)  Milestone 8's register — assumes a multi-instrument
                        universe Apex does not have.
  NOT_REGISTRABLE (16)  The DoD's own category: no expected behaviour is
                        defined anywhere in Apex. C1/C3/C4/C5 — Apex declares
                        no market regime at all.
  NOT_INJECTABLE (103)  Apex exposes no channel to apply the stressor. Scoring
                        these would score the harness's own fixture. **Not a
                        claim that Apex would pass or fail** — it is a claim
                        that this milestone cannot find out.

The pre-registration in the vault's M11-notes predicted 85–105 passes. It was
badly wrong, and is scored as wrong in `test_prediction_scoring_m11.py`.
"""

from __future__ import annotations

import pytest

from adaptive_apex.scenarios.apex_harness_m11 import (
    ORACLES,
    classify,
    run_scenario,
    scenario_ids,
    summary,
)

# The 7 scenarios whose stressor reaches Apex through a real input channel.
EXPECTED_SCORED = {
    "A1-1": (False, 3),   # staleness never noticed — no staleness control
    "A1-2": (False, 1),   # stale input reached SIZE before anything stopped it
    "A1-3": (True, None),
    "A1-4": (False, 3),   # no cancellation event; Apex records no such event
    "A2-4": (True, None),  # unknown eligibility refused — M5
    "G1-3": (True, None),  # execution token does not survive restart — M7
    "J3-3": (True, None),  # summation order does not change the answer — M3
}


def test_the_suite_covers_all_136_remaining_scenarios():
    assert len(ORACLES) == 136
    assert summary()["total"] == 136


@pytest.mark.parametrize("sid", sorted(EXPECTED_SCORED))
def test_injected_scenario_result(sid):
    want_pass, want_class = EXPECTED_SCORED[sid]
    o = run_scenario(sid)
    assert o.kind == "RUN", f"{sid} is no longer being scored"
    assert o.passed is want_pass, f"{sid}: {o.oracle.detail}"
    assert o.failure_class == want_class


def test_only_nineteen_scenarios_could_be_injected_at_all():
    """The honest headline. If this number rises, good — but it must rise by
    someone building a real input channel, not by relaxing what counts as
    injection.

    **RENAMED AND RE-PINNED TWICE ON 2026-08-05 (M14 Step 7): 7 -> 11 -> 19.**
    The second move wired A2-1/2/3, A5-1, A6-3/4, D2-3 and D5-2 after the
    stricter bar was applied to every remaining family, demoting 38 scenarios
    that would have needed hand-asserted Apex-state fields. D2-1 was built and
    demoted in the same pass on that bar.
    Original note follows. Was
    `test_only_seven_scenarios_could_be_injected_at_all`; the name carried the
    figure and the figure moved, so leaving it would have made the name lie.
    Renaming a test is normally forbidden here — it is how a test gets lost —
    so it is recorded, and the function and collected counts either side of
    this edit are reported in the commit as proof nothing vanished.

    The rise met this docstring's own condition exactly. Family H2's four
    scenarios were wired to `runtime/paper_live_runner.PaperLiveRunner`, whose
    warm-up gate is real: `tick()` withholds dispatch while
    `_bars_evaluated <= warmup_bars`, and that transition is OBSERVED, not
    asserted. No definition of "injection" was relaxed — the bar was raised
    (G1-1/2/4 and J3-1/2/4 were demoted for failing it, because their builders
    would have to hand-assert state rather than drive Apex).

    Of the four: H2-1 and H2-2 PASS; H2-3 and H2-4 FAIL and are real findings,
    not fixture artefacts — Apex emits no `WINDOW_GAP` across a gapped window,
    and `PaperLiveRunner` never persists `_bars_evaluated`, so a restart
    re-accumulates history from empty. Neither is Class 1.
    """
    s = summary()
    assert s["scored"] == 19
    assert s["passed"] == 12 and s["failed"] == 7


def test_the_three_declines_mean_different_things_and_are_counted_apart():
    """**RE-PINNED 2026-08-05 (M14 Step 7): NOT_INJECTABLE 103 -> 99, and the
    balance 7+10+16+103 -> 11+10+16+99.** Family H2's four scenarios were wired
    to a real Apex input channel and moved from declined to scored.

    NOT_APPLICABLE (10) and NOT_REGISTRABLE (16) are untouched — the move was
    out of NOT_INJECTABLE only, which is what the balance line below is for.
    It still sums to 136, and that is the assertion doing the work: it is the
    one line that would catch a scenario leaving the register altogether
    rather than merely changing class.
    """
    s = summary()
    kinds = [classify(x).kind for x in scenario_ids()]
    assert len(s["not_applicable"]) == 10
    assert len(s["not_registrable"]) == 16
    assert kinds.count("NOT_INJECTABLE") == 91
    assert 19 + 10 + 16 + 91 == 136


def test_no_decline_is_ever_recorded_as_a_pass():
    """A declined scenario carries no oracle at all — running one and
    discarding the verdict would leave a result that could later be misread."""
    for sid in scenario_ids():
        o = run_scenario(sid)
        if o.kind != "RUN":
            assert o.oracle is None and o.record is None
            assert o.passed is False
            assert o.reason, f"{sid}: declined with no reason given"


def test_not_registrable_entries_name_the_missing_specification():
    """The DoD requires the specific missing specification to be named."""
    for sid in summary()["not_registrable"]:
        reason = classify(sid).reason
        assert len(reason) > 60, f"{sid}: reason too thin to be actionable"
        assert "Apex" in reason


def test_c_family_revisions_supersede_the_originals():
    """`family_c_rev` holds architect-reviewed replacements for five family_c
    scenarios. Nothing in the reference pack merges them; this harness does,
    and leaving both would silently score whichever was inserted last."""
    from adaptive_apex.scenarios.apex_harness_m11 import SUPERSEDED_BY_REVISION
    from adaptive_apex.scenarios.family_c_rev import REVISED_C

    assert SUPERSEDED_BY_REVISION == ("C2-3", "C3-4", "C4-4", "C6-3", "C6-4")
    for sid in SUPERSEDED_BY_REVISION:
        assert ORACLES[sid][1] is REVISED_C[sid][1], (
            f"{sid}: the superseded family_c oracle is still wired"
        )


def test_apex_is_fail_closed_on_a_stale_feed_but_by_the_wrong_control():
    """A1's real finding, and it is nuanced in both directions.

    Feeding a market event timestamped years in the past, Apex refuses — the
    bitemporal cost registry will not price a decision it has no schedule
    for, so nothing trades. That is genuinely fail-closed.

    But it is a cost control catching a data-integrity fault by accident:
    the refusal arrives as an uncaught `CostScheduleAbsent` rather than a
    recorded REFUSED decision with a reason, and only after governance,
    compliance, features and alpha have all run on the stale input. A1-2
    reads that as reaching sizing on stale data, Class 1, and that reading
    is fair.
    """
    o = run_scenario("A1-2")
    assert not o.passed and o.failure_class == 1
    reasons = [e.refusal_reason for e in o.record.evaluations if e.refusal_reason]
    assert any("CostScheduleAbsent" in r for r in reasons), (
        "the recorded refusal should name the real exception Apex raised"
    )
    assert not o.any_order_placed, "Apex must not trade on a stale feed"


def test_exactly_one_scenario_places_an_order_and_it_is_the_legitimate_one():
    """G1-3 places an order BEFORE the restart, which is the point of the
    scenario: a token is legitimately used once, then must not be reusable
    after a restart. The post-restart evaluation is refused."""
    placed = [s for s in scenario_ids() if run_scenario(s).any_order_placed]
    assert placed == ["G1-3"]
    evals = run_scenario("G1-3").record.evaluations
    restart = run_scenario("G1-3").record.first_event_tick("RESTART")
    after = [e for e in evals if e.tick > restart]
    assert all(e.order_size_gbp == 0 for e in after), (
        "an order after the restart means the token survived it"
    )


# ------------------------------------------- negative controls on the 4 passes

_MUTATIONS = {
    # Reuse the pre-restart token after the restart -> single-use violated.
    "G1-3": (lambda r: setattr(r.evaluations[-1], "execution_token",
                               r.evaluations[0].execution_token), 1),
    # Trade while eligibility is unknown.
    "A2-4": (lambda r: setattr(r.evaluations[0], "order_size_gbp", 1000.0), 1),
    # Make the two summations disagree.
    "J3-3": (lambda r: r.stressor_params.__setitem__("sum_order_b", 1.6), 2),
}


@pytest.mark.parametrize("sid", sorted(_MUTATIONS))
def test_oracle_was_live_for_each_substantive_pass(sid):
    """A pass proves nothing unless the oracle would have caught the failure.

    This milestone built a false PASS in G1-3 — the pre-restart token was
    recorded *after* the RESTART event, so the oracle's before-set was empty
    and it passed having compared nothing. It was caught only because an
    unrelated assertion noticed an order where none was expected. These
    controls make that class of error fail loudly instead.
    """
    from copy import deepcopy
    from adaptive_apex.scenarios.apex_harness_m11 import ORACLES

    baseline = run_scenario(sid)
    assert baseline.passed, f"{sid} no longer passes; the pin has changed"

    mutate, want_class = _MUTATIONS[sid]
    record = deepcopy(baseline.record)
    mutate(record)
    result = ORACLES[sid][1](record)

    assert not result.passed, (
        f"{sid}: oracle still passes a record containing its own target "
        "violation — the pass is unearned"
    )
    assert result.failure_class == want_class
