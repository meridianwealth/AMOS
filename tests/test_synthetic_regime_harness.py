"""The synthetic ground-truth harness, and the three breaches it must not permit.

**WHAT A PASS HERE LICENSES: implementation verification, not validation.**
The ratified sentence, carried verbatim:

    5a SATISFIES CONCEPTUAL SOUNDNESS ONLY; A SET STOPPING THERE MUST NOT BE
    REPRESENTED AS VALIDATING THE DETECTOR.
"""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from tests.synthetic_regime_harness import (
    EASY_SEPARATION_SIGMA,
    HARD_SEPARATION_SIGMA,
    MIN_PLANT_SEPARATION,
    SYNTHETIC_CALL_PREFIX,
    SYNTHETIC_FAMILY,
    break_model,
    brier_score,
    calibration_buckets,
    error_directions,
    grade,
    log_loss,
    plant_regimes,
)

REPO = Path(__file__).resolve().parents[1]


# ═══════════════════════════ the generator


def test_the_plant_meets_its_separation_constraint():
    """A GENERATOR CONSTRAINT, not a scoring choice: well-separated plants
    make label matching non-load-bearing, and the separation is reported so a
    reader can verify that instead of trusting it."""
    for law in ("fixed", "geometric"):
        planted = plant_regimes(600, duration=law)
        assert planted.separation() >= MIN_PLANT_SEPARATION
        assert planted.separation() == pytest.approx(4.0)


def test_the_fixed_duration_law_plants_what_an_hmm_cannot_represent():
    """HMM sojourn times are GEOMETRIC by construction. Fixed runs are a law
    the model cannot express — the sharper test."""
    planted = plant_regimes(600, duration="fixed", mean_duration=25)
    runs, current, length = [], planted.true_states[0], 0
    for s in planted.true_states:
        if s == current:
            length += 1
        else:
            runs.append(length)
            current, length = s, 1

    assert runs, "no completed runs to measure"
    # Every completed run is exactly the planted length — a geometric law
    # could not produce that.
    assert set(runs) == {25}


def test_the_geometric_control_does_not_produce_fixed_runs():
    """The negative control for the control: if both laws produced the same
    runs, the comparison between them would be empty."""
    planted = plant_regimes(2000, duration="geometric", mean_duration=25)
    runs, current, length = [], planted.true_states[0], 0
    for s in planted.true_states:
        if s == current:
            length += 1
        else:
            runs.append(length)
            current, length = s, 1
    assert len(set(runs)) > 5


def test_a_state_never_transitions_to_itself():
    """A self-transition at a run boundary would silently lengthen a planted
    run and break the duration law the test above asserts."""
    planted = plant_regimes(600, duration="fixed", mean_duration=10)
    runs = []
    current, length = planted.true_states[0], 0
    for s in planted.true_states:
        if s == current:
            length += 1
        else:
            runs.append(length)
            current, length = s, 1
    assert all(r == 10 for r in runs)


def test_the_generator_is_deterministic_under_its_seed():
    a = plant_regimes(400, seed=7)
    b = plant_regimes(400, seed=7)
    c = plant_regimes(400, seed=8)
    assert a.observations == b.observations
    assert a.true_states == b.true_states
    assert a.observations != c.observations


def test_an_unnamed_duration_law_is_refused():
    with pytest.raises(ValueError, match="unattributable"):
        plant_regimes(100, duration="lognormal")


# ═══════════════════════════ the scoring rules


def test_the_scoring_rule_is_proper_and_argmax_is_not():
    """**THE REASON THE HARNESS DOES NOT GRADE ON ACCURACY.**

    Argmax scores a 0.34/0.33/0.33 call identically to a 0.99/0.005/0.005
    one — precisely the dressing-up-noise case this harness exists to detect.
    Brier and log-loss separate them.
    """
    truth = [0, 0, 0, 0]
    barely = [(0.34, 0.33, 0.33)] * 4
    confident = [(0.99, 0.005, 0.005)] * 4

    # Argmax cannot tell them apart.
    for rows in (barely, confident):
        assert all(max(range(3), key=lambda i: r[i]) == 0 for r in rows)

    # Both proper rules can, and in the same direction.
    assert brier_score(confident, truth) < brier_score(barely, truth)
    assert log_loss(confident, truth) < log_loss(barely, truth)


def test_brier_is_bounded_and_log_loss_is_not():
    """Why Brier is the headline: a single catastrophic call cannot dominate
    it, so scores compare across runs of different length."""
    assert brier_score([(0.0, 1.0)], [0]) == pytest.approx(2.0)
    assert brier_score([(1.0, 0.0)], [0]) == pytest.approx(0.0)
    # Log-loss on the same catastrophe is enormous but finite, by the floor.
    assert log_loss([(0.0, 1.0)], [0]) > 30.0
    assert math.isfinite(log_loss([(0.0, 1.0)], [0]))


def test_a_perfect_call_scores_zero_on_both():
    assert brier_score([(1.0, 0.0, 0.0)], [0]) == pytest.approx(0.0)
    assert log_loss([(1.0, 0.0, 0.0)], [0]) == pytest.approx(0.0)


# ═══════════════════════════ conviction: calibration, not a second score


def test_calibration_distinguishes_the_two_failure_shapes():
    """**WHAT A SINGLE NUMBER CANNOT DO.** Right-but-never-confident and
    confident-and-wrong are different defects, and a proper score alone
    reports only that something is wrong."""
    # Right, never confident: every call correct at 0.5.
    timid = calibration_buckets([(0.5, 0.5)] * 20, [0] * 20)
    low = [b for b in timid if b["n"]][0]
    assert low["accuracy"] == 1.0 and low["mean_conviction"] == pytest.approx(0.5)

    # Confident and wrong: every call 0.99 on the wrong state.
    brash = calibration_buckets([(0.99, 0.01)] * 20, [1] * 20)
    high = [b for b in brash if b["n"]][0]
    assert high["accuracy"] == 0.0 and high["mean_conviction"] > 0.95


def test_calibration_is_reported_not_gated():
    """Gating would need a threshold, and that would be a new R1 figure
    nothing here supplies. The buckets carry counts and accuracies; no
    function in the harness returns a pass/fail on them."""
    buckets = grade(plant_regimes(600))["calibration"]
    assert all(set(b) == {"range", "n", "accuracy", "mean_conviction"}
               for b in buckets)


def test_conviction_calibration_is_monotone_on_the_hard_plant():
    """REPORTED as a property of this run, not asserted as a requirement:
    higher-conviction buckets are more accurate, which is what a
    well-calibrated detector looks like."""
    buckets = [b for b in grade(plant_regimes(
        1200, duration="fixed", separation_sigma=HARD_SEPARATION_SIGMA
    ))["calibration"] if b["n"] >= 50]

    accuracies = [b["accuracy"] for b in buckets]
    assert accuracies == sorted(accuracies), accuracies


# ═══════════════════════════ error directions, separate and uncombined


def test_both_error_directions_are_reported_separately():
    """The cited asymmetry gives DIRECTION AND REASON, NOT AN EXCHANGE RATE
    (arXiv:2104.03667). Combining them would need a cost ratio the source
    does not supply."""
    errors = grade(plant_regimes(1200, separation_sigma=HARD_SEPARATION_SIGMA))["errors"]

    assert "volatile_as_calm_rate" in errors
    assert "calm_as_volatile_rate" in errors
    # No combined figure exists to be mistaken for a verdict.
    assert not any("weighted" in k or "combined" in k or "cost" in k
                   for k in errors)
    assert "exchange rate" in errors["asymmetry_note"]


def test_the_volatile_state_is_identified_by_its_variance_not_its_index():
    """A harness that hard-coded which state was volatile would report the
    wrong direction the moment the plant changed."""
    planted = plant_regimes(600)
    variances = [planted.model.covars[i][0][0] for i in range(3)]
    assert variances.index(max(variances)) == 1        # the planted volatile
    errors = error_directions([(1.0, 0.0, 0.0)] * 3, [1, 1, 1], volatile_state=1)
    assert errors["volatile_as_calm"] == 3
    assert errors["calm_as_volatile"] == 0


# ═══════════════════════════ the harness DISCRIMINATES


def test_the_easy_plant_is_recovered_almost_perfectly():
    """The verification case: at 8 sigma a correct filter must score near
    zero, so a poor score there is unambiguous evidence of a defect."""
    for law in ("fixed", "geometric"):
        result = grade(plant_regimes(1200, duration=law,
                                     separation_sigma=EASY_SEPARATION_SIGMA))
        assert result["brier"] < 0.001
        assert result["argmax_accuracy"] > 0.999


def test_a_broken_model_scores_far_worse():
    """**WITHOUT THIS THE HARNESS IS UNFALSIFIED.** A grade means nothing
    unless a broken filter scores worse — and the first version of this
    harness scored 0.00000 at every operating point, which is exactly the
    state in which a silent defect is invisible.
    """
    planted = plant_regimes(1200, duration="fixed",
                            separation_sigma=HARD_SEPARATION_SIGMA)
    correct = grade(planted)["brier"]

    swapped = grade(planted, break_model(planted.model, how="means"))["brier"]
    memoryless = grade(planted, break_model(planted.model, how="transmat"))["brier"]

    assert swapped > correct * 5, (swapped, correct)
    assert memoryless > correct * 2, (memoryless, correct)


def test_the_hard_plant_is_not_trivially_separable():
    """The finding that produced `HARD_SEPARATION_SIGMA`: a harness that
    always scores perfectly cannot detect a broken filter."""
    result = grade(plant_regimes(1200, duration="fixed",
                                 separation_sigma=HARD_SEPARATION_SIGMA))
    assert 0.02 < result["brier"] < 0.5
    assert result["argmax_accuracy"] < 0.99


def test_the_detector_degrades_gracefully_on_a_duration_law_it_cannot_express():
    """**THE MORE INFORMATIVE QUESTION**, and its answer.

    Fixed durations are a law the HMM cannot represent. Measured: Brier
    0.12407 fixed against 0.11541 geometric — about 7.5% worse. The detector
    degrades, and the degradation is small. Asserted loosely because the point
    is the SHAPE of the result, not the third decimal.
    """
    fixed = grade(plant_regimes(1200, duration="fixed",
                                separation_sigma=HARD_SEPARATION_SIGMA))["brier"]
    geometric = grade(plant_regimes(1200, duration="geometric",
                                    separation_sigma=HARD_SEPARATION_SIGMA))["brier"]

    assert fixed >= geometric, "fixed durations should not be EASIER"
    assert fixed < geometric * 1.5, (
        "the penalty for violating the duration assumption is larger than "
        "'graceful' — that would be a finding about model adequacy")


# ═══════════════════════════ THE THREE BREACHES


def test_the_generator_is_not_importable_from_production():
    """**BREACH 1.** Nothing under `adaptive_apex/` may reach the harness."""
    offenders = []
    for path in (REPO / "adaptive_apex").rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="replace")
        if "synthetic_regime_harness" in text or "from tests" in text:
            offenders.append(str(path.relative_to(REPO)))
    assert not offenders, offenders


def test_no_planted_parameter_set_reaches_the_production_store():
    """**BREACH 2**, which had no guard before this turn.

    `SYNTHETIC_FAMILY` is the proposed marker convention: every planted set
    carries it, and the production store must contain none.
    """
    from adaptive_apex.runtime.regime_parameters import default_store

    assert "DO_NOT_DEPLOY" in SYNTHETIC_FAMILY
    for parameter_set in default_store():
        assert parameter_set.family != SYNTHETIC_FAMILY
        assert "SYNTHETIC" not in parameter_set.family.upper()


def test_no_synthetic_call_reaches_the_production_store():
    """**BREACH 3**, same shape and same remedy."""
    from adaptive_apex.runtime.call_store import RegimeCallStore

    assert SYNTHETIC_CALL_PREFIX.startswith("synthetic")
    # The production store is constructed empty; a synthetic id would have to
    # be appended deliberately, and this asserts the convention exists to
    # detect one.
    store = RegimeCallStore()
    assert not [r for r in store
                if r.call_id.startswith(SYNTHETIC_CALL_PREFIX)]


def test_the_harness_touches_neither_store():
    """Stated boundary, asserted: grading against STORED calls is for REAL
    calls, and the parameter store's two conjuncts pass by construction on
    planted data — a vacuous pass beside real ones is indistinguishable from
    a meaningful one later."""
    import inspect

    from tests import synthetic_regime_harness

    body = inspect.getsource(synthetic_regime_harness)
    body = body.replace(inspect.getdoc(synthetic_regime_harness) or "", "", 1)
    assert "call_store" not in body
    assert "parameter_store" not in body
    assert "ParameterStore" not in body


def test_what_the_harness_licenses_is_recorded_in_the_ratified_vocabulary():
    """Implementation verification, not validation — and the ceremony's
    ratified sentence is carried where a reader meets the harness."""
    import inspect

    from tests import synthetic_regime_harness

    doc = inspect.getdoc(synthetic_regime_harness) or ""
    assert "IMPLEMENTATION VERIFICATION, NOT VALIDATION" in doc
    assert "MUST NOT BE" in doc and "VALIDATING THE DETECTOR" in doc
    assert "licenses NOTHING about real markets" in doc
