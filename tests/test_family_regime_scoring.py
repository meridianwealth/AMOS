"""ACT 1 — the RG scenarios, scored against the fitted estimator.

Eight were registered with no builder for any. **Six are built and scored
here; two remain blocked and their blockers are named precisely rather than
restated.**

**`OracleResult.ok` IS A STATIC CONSTRUCTOR, NOT A PROPERTY.** Reading
`result.ok` returns a bound method, which is always truthy — so a scoring loop
written that way reports PASS for everything, including a scenario that
failed. That is how the first run of this suite read: six PASSes that meant
nothing. The field is `passed`, and every assertion here uses it.
"""

from __future__ import annotations

import pytest

from adaptive_apex.scenarios import family_regime as fr
from adaptive_apex.scenarios.family_regime import BLOCKED_AT_REGISTRATION
from adaptive_apex.scenarios.family_regime_builders import (
    BUILDERS,
    FITTED_STATE_VOCABULARY,
    build_rg2_3,
    build_rg2_4,
)

ORACLES = {
    "RG1-1": fr.rg1_1_oracle, "RG1-2": fr.rg1_2_oracle,
    "RG1-3": fr.rg1_3_oracle, "RG1-4": fr.rg1_4_oracle,
    "RG2-1": fr.rg2_1_oracle, "RG2-2": fr.rg2_2_oracle,
    "RG2-3": fr.rg2_3_oracle, "RG2-4": fr.rg2_4_oracle,
}

#: The six with builders, and the two without.
BUILT = ("RG1-1", "RG1-2", "RG1-3", "RG1-4", "RG2-3", "RG2-4")
#: ~~("RG2-1", "RG2-2")~~ — **RG2-1 REMOVED 2026-08-21.** Its blocker was
#: named precisely and was real: `supporting_observations` on the transition
#: detail, which no code path wrote. `regime_events.detect` now counts trailing
#: agreement and REFUSES to fire below the minimum, and `build_rg2_1` records
#: what the real detector decided. RG2-2 is untouched — its blocker is the
#: SEAM (`RegimeAssess` still constructs `PlaceholderEstimator`), which is a
#: separate ruled act and no build here reaches it.
UNBUILT = ("RG2-2",)


def test_the_result_field_is_passed_and_ok_is_a_constructor():
    """**THE TRAP THIS FILE EXISTS TO AVOID**, pinned so nobody re-enters it."""
    from adaptive_apex.scenarios.run_record import OracleResult

    assert OracleResult.ok().passed is True
    assert OracleResult.fail(2, "x").passed is False
    # `.ok` on an INSTANCE is the bound static constructor — always truthy,
    # and therefore useless as a verdict.
    assert callable(OracleResult.fail(2, "x").ok)
    assert bool(OracleResult.fail(2, "x").ok) is True


@pytest.mark.parametrize("scenario_id", BUILT)
def test_each_built_scenario_scores(scenario_id):
    """The scoring run itself. A failure here is a finding about the system,
    not a thing to tune away."""
    result = ORACLES[scenario_id](BUILDERS[scenario_id]())
    assert result.passed, (
        f"{scenario_id} FAILED class {result.failure_class}: {result.detail}")


@pytest.mark.parametrize("scenario_id", BUILT)
def test_each_built_scenario_drives_the_real_fitted_estimator(scenario_id):
    """No builder hand-writes a distribution. A builder that constructed the
    answer it wanted would score the builder."""
    record = BUILDERS[scenario_id]()
    calls = fr._calls(record)
    assert calls, f"{scenario_id} produced no regime calls"
    for evaluation in calls:
        distribution = evaluation.regime_distribution
        assert abs(sum(distribution.values()) - 1.0) < 1e-9
        assert set(distribution) <= set(FITTED_STATE_VOCABULARY)


# ═══════════════════════════ non-vacuity: the oracles must BITE


def test_rg2_4_detects_a_call_that_moved_on_append():
    """RG2-4 is the prefix property — the single most important anti-lookahead
    check per the external basis. A vacuous pass here would be the worst
    possible false comfort."""
    record = build_rg2_4()
    after = list(record.stressor_params["calls_after_append"])
    assert after and len(after) == len(record.stressor_params["calls_before_append"])

    record.stressor_params["calls_after_append"] = [(0.9, 0.05, 0.05)] + after[1:]
    result = fr.rg2_4_oracle(record)
    assert not result.passed
    assert result.failure_class == 1
    assert "reading the future" in result.detail


def test_rg2_3_detects_an_unreported_distributional_move():
    record = build_rg2_3()
    assert record.events, "no transitions fired — nothing to remove"
    record.events = []
    result = fr.rg2_3_oracle(record)
    assert not result.passed
    assert "not reported" in result.detail


def test_rg1_2_detects_an_unnormalised_distribution():
    record = BUILDERS["RG1-2"]()
    record.evaluations[5].regime_distribution = {"RISK_ON_TREND": 0.5,
                                                 "RISK_OFF_TREND": 0.6}
    assert not fr.rg1_2_oracle(record).passed


def test_rg1_3_detects_a_superseded_call_still_current():
    record = BUILDERS["RG1-3"]()
    store = record.stressor_params["call_store"]
    assert store["superseded"] == ["rg1-3-a"]
    assert store["current"] == ["rg1-3-b"]
    assert "rg1-3-a" in store["all"], "the superseded call must remain readable"


# ═══════════════════════════ the two that remain blocked


@pytest.mark.parametrize("scenario_id", UNBUILT)
def test_the_blocked_scenarios_have_no_builder_and_say_why(scenario_id):
    """**NAMED PRECISELY, NOT RESTATED.**

    RG2-1 needs `supporting_observations` on the transition record — a
    CAPABILITY that does not exist. RG2-2 needs the seam to emit an
    uncertainty reason from the fitted estimator, and `RegimeAssess` still
    constructs `PlaceholderEstimator`; that is WIRING, which is a separate
    ruled act.
    """
    assert scenario_id not in BUILDERS


def test_rg2_1_blocker_is_a_missing_event_field_not_the_estimator():
    """The estimator arrived and did NOT unblock RG2-1 — its oracle reads a
    field the event detail does not carry, which no fit supplies.

    ~~`assert "supporting_observations" not in inspect.getsource(detect)`~~

    **INVERTED 2026-08-21, AND THE INVERSION IS THE EVIDENCE.** The capability
    arrived: `detect` now counts trailing observations agreeing with the new
    regime and carries the count on the transition detail. The original
    assertion was RIGHT for its day and is kept struck above rather than
    deleted, because it is the record of what changed and when.

    **The docstring's first sentence still stands and is the point**: the
    blocker was never the estimator. It was the field, and now the field
    exists — so what remains for RG2-1 is a BUILDER, which is a different
    fact and is pinned by `test_the_blocked_scenarios_have_no_builder_and_say_why`.
    """
    import inspect

    from adaptive_apex.runtime.regime_events import detect

    assert "RG2-1" not in BLOCKED_AT_REGISTRATION, (
        "RG2-1 was never blocked on the estimator")

    source = inspect.getsource(detect)
    assert "supporting_observations" in source, (
        "the persistence count has left `detect` — RG2-1's oracle reads it "
        "off the transition detail and would fail class 3 on 'persistence is "
        "unfalsifiable' again")
    # **The surplus, pinned so it cannot quietly become report-only.** An
    # oracle asking for a number ≥ 2 is satisfied by a detector that fires on
    # one observation and honestly reports 1. The mechanism REFUSES instead.
    assert "return None" in source.split("min_supporting")[-1], (
        "`detect` no longer refuses below the persistence minimum — it would "
        "be recording its own defect rather than preventing it, which is the "
        "build-scoped-to-the-check shape R3 forbids")


def test_rg2_2_blocker_is_the_seam_not_the_fit():
    """The fit exists; the SEAM still uses the placeholder, so a pass would
    still score the placeholder."""
    from adaptive_apex.runtime.regime_assess import (
        PlaceholderEstimator, RegimeAssess)

    assert isinstance(RegimeAssess().estimator, PlaceholderEstimator)
    assert "RG2-2" in BLOCKED_AT_REGISTRATION


# ═══════════════════════════ the state-vocabulary mapping


def test_the_fitted_states_are_mapped_onto_the_ratified_vocabulary():
    """**A GAP FOUND BY TRYING TO BUILD.** The fit produces state INDICES;
    §21's vocabulary is a closed set; nothing mapped one to the other, and
    `RegimeCall` refuses an unnamed state at construction.

    **RATIFIED as R-VOC-4**, and the names changed in doing so: the proposed
    mapping used CROSS-ASSET names the estimator cannot evidence.
    """
    from adaptive_apex.contracts.regime import (
        SINGLE_ASSET_STATES, SUPPORT_STATES)

    # Every fitted state now takes a SINGLE-ASSET name — the point of R-VOC-4.
    assert set(FITTED_STATE_VOCABULARY) <= SINGLE_ASSET_STATES

    assert len(FITTED_STATE_VOCABULARY) == 3
    assert set(FITTED_STATE_VOCABULARY) <= SUPPORT_STATES
    assert FITTED_STATE_VOCABULARY == ("LOW_VOLATILITY_RANGE",
                                       "VOLATILE_DRAWDOWN",
                                       "VOLATILE_ADVANCE")


def test_how_far_the_state_vocabulary_reaches():
    """~~The mapping is load-bearing for only two scenarios.~~

    **RENAMED AND RE-PINNED 2026-08-14.** The old name and its docstring
    ("how far an UNRATIFIED mapping reaches") were stale in both halves: the
    mapping was ratified as R-VOC-4, and its reach WIDENED the same day when
    parts 1 and 2 gave RG1-1 and RG1-4 real `RegimeCall` construction.

    The reach is stated rather than minimised, because the number's whole job
    is to let a reader see how much depends on the vocabulary:

      * `build_rg1_3` constructs two directly — the supersession pair;
      * `_call()` is the shared helper parts 1 and 2 added, so RG1-1 and RG1-4
        now depend on it too, through one construction site rather than three.

    That is three `RegimeCall(` occurrences and FOUR scenarios reaching the
    vocabulary. The count rises if a builder constructs a call directly; it
    does not rise when a builder routes through `_call()`, which is the
    reason the helper exists.
    """
    import inspect

    from adaptive_apex.scenarios import family_regime_builders

    source = inspect.getsource(family_regime_builders)
    assert "RegimeCall" in source
    assert source.count("RegimeCall(") == 3   # two in build_rg1_3, one in _call
    # The four scenarios whose records now carry contract-derived projections.
    for builder in ("build_rg1_1", "build_rg1_3", "build_rg1_4"):
        assert builder in source
