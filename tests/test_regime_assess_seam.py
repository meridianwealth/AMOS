"""The estimator seam (R-EST-1, R-EST-2) and observation-side FILTERED.

**The FILTERED mark is HALF VERIFIED and HALF ASSERTED**, and these tests are
written so that reading them cannot leave the opposite impression. The
observation side is checked; the parameter side is not, and
`test_the_parameter_side_of_filtered_is_still_asserted` says so in an
assertion rather than a comment.
"""

import pytest

from adaptive_apex.runtime.regime_assess import (
    PlaceholderEstimator,
    RegimeAssess,
    RegimeCall,
    RegimeCallInvalid,
)


def _ev(ts, **kw):
    return dict(ts=ts, **kw)


# ───────────────────────────── R-EST-1: the seam takes a window

def test_the_seam_takes_a_window_not_a_single_event():
    """R-EST-1: a fitted approach needs prefix access a single-event seam
    cannot provide. Widened while SVC-024 has no callers, which is what makes
    it cheap."""
    call = RegimeAssess().assess(
        [_ev("T1"), _ev("T2"), _ev("T3", trend_up_d=True, trend_strength_d=0.8)],
        computed_at="T3", effective_at="T3")
    assert call.information_set == "FILTERED"


def test_the_placeholder_may_ignore_depth_it_does_not_use():
    """R-EST-1 anticipates this: a stateless rules estimator is unaffected by
    the widened seam. One event and three produce the same call, because the
    placeholder reads only the latest."""
    est = PlaceholderEstimator()
    latest = _ev("T3", trend_up_d=True, trend_strength_d=0.8)
    one = est.estimate([latest], computed_at="T3")
    three = est.estimate([_ev("T1"), _ev("T2"), latest], computed_at="T3")
    assert one == three


def test_an_empty_window_yields_a_well_formed_uncertain_call():
    """No basis is not an error. The call is still valid, and says why."""
    call = RegimeAssess().assess([], computed_at="T1")
    assert call.declared_regime == "MIXED_OR_UNCERTAIN"
    assert call.uncertainty_reason == "INSUFFICIENT_HISTORY"
    assert call.conviction == 0.0


# ───────────────────────────── R-EST-2: computed_at is threaded

def test_computed_at_is_required_and_has_no_default():
    """R-EST-2, and the ruling's threaded-not-derived half.

    Deriving the moment from the window's last `ts` would be SILENTLY WRONG on
    an empty window or an element without one; a threaded parameter forces the
    caller to decide. Mirrors `CapitalState.observe(*, equity, computed_at)`.
    """
    with pytest.raises(TypeError, match="computed_at"):
        RegimeAssess().assess([_ev("T1")])
    with pytest.raises(TypeError, match="computed_at"):
        PlaceholderEstimator().estimate([_ev("T1")])


def test_computed_at_reaches_the_estimator():
    """The seam carries it — a stateful estimator could not stamp, order or
    replay its transitions without it."""
    seen = {}

    class Spy(PlaceholderEstimator):
        def estimate(self, window, *, computed_at):
            seen["computed_at"] = computed_at
            seen["window_len"] = len(window)
            return {"RISK_ON_TREND": 1.0}, None

    RegimeAssess(estimator=Spy()).assess(
        [_ev("T1"), _ev("T2")], computed_at="T2", effective_at="T2")
    assert seen == {"computed_at": "T2", "window_len": 2}


# ───────────────────────────── the observation side, VERIFIED

def test_a_window_element_after_the_call_moment_is_refused():
    """THE HALF THIS TURN MAKES CHECKABLE."""
    with pytest.raises(RegimeCallInvalid, match="handed the future"):
        RegimeAssess().assess([_ev("T1"), _ev("T9")],
                              computed_at="T5", effective_at="T5")


def test_an_element_at_the_call_moment_is_permitted():
    """`effective_at` is the moment described, so an observation AT it was
    available. Only a LATER one is lookahead."""
    call = RegimeAssess().assess([_ev("T5")], computed_at="T5", effective_at="T5")
    assert call.effective_at == "T5"


def test_an_element_without_a_timestamp_is_skipped_not_refused():
    """A stated limit of the observation-side half, not a gap in it: an event
    with no readable `ts` cannot be SHOWN to postdate anything, and refusing it
    would reject windows there is no evidence against."""
    call = RegimeAssess().assess([{"trend_up_d": True, "trend_strength_d": 0.8}],
                                 computed_at="T5", effective_at="T5")
    assert call.information_set == "FILTERED"


# ───────────────────────────── the parameter side, STILL ASSERTED

def test_the_parameter_side_of_filtered_is_still_asserted():
    """**THE OVERCLAIM GUARD.** Asserted rather than commented, so that a
    later reader cannot conclude from green tests that FILTERED is verified.

    A model fitted on data from after `effective_at` produces a call stamped
    FILTERED where the mark is false. `RegimeCall` cannot express parameter
    knowledge time: `model_version` is a bare string. Closing this needs the
    parameter set's identity, its knowledge time, a resolution rule binding it
    to `effective_at`, and a refusal on violation — §29's
    `CostSchedule.covers(as_of, known_by)` is the shape.

    This test SHOULD START FAILING and be retired deliberately once
    `RegimeCall` carries parameter knowledge time.
    """
    fields = set(RegimeCall.__dataclass_fields__)
    assert "model_version" in fields
    for absent in ("model_knowledge_time", "parameters_known_by",
                   "fitted_through"):
        assert absent not in fields, (
            f"{absent!r} exists — RegimeCall may now be able to express "
            "parameter knowledge time. If so the parameter side of FILTERED "
            "can be VERIFIED rather than asserted, and this test should be "
            "replaced by that verification rather than updated.")

    # And the call is stamped FILTERED regardless of what the estimator knew,
    # which is precisely the gap.
    call = RegimeAssess().assess([_ev("T1")], computed_at="T1")
    assert call.information_set == "FILTERED"
    assert call.model_version == "PLACEHOLDER-1"
