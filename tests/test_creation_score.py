"""The creation score: one N for both numbers, and a haircut that is nonlinear.

The one-N test leads because it is the ruling's coherence condition: the DSR
and the haircut answering different questions about how much searching
happened would be two records of one act disagreeing.
"""

from __future__ import annotations

import math
import random

import pytest

from adaptive_apex.research.creation_score import (
    CreationScoreMisuse, compute, haircut_sharpe)


def _returns(n=600, mu=0.001, sd=0.02, seed=5):
    rng = random.Random(seed)
    return [rng.gauss(mu, sd) for _ in range(n)]


# ------------------------------------------------------------- the composition

def test_the_score_and_the_haircut_use_the_same_effective_count():
    """One question, one answer: both numbers move when N moves, in the
    conservative direction."""
    r = _returns()
    small = compute(r, effective_trials=2, trial_sr_variance=0.0004)
    large = compute(r, effective_trials=50, trial_sr_variance=0.0004)
    assert large.deflated_sharpe < small.deflated_sharpe, (
        "more trials must deflate the score harder")
    assert abs(large.haircut_sharpe) <= abs(small.haircut_sharpe), (
        "more trials must trim the haircut Sharpe harder")
    assert large.effective_trials == 50


def test_the_haircut_is_recorded_alongside_not_instead():
    """R-CL-23's wording: the DSR IS the score; the haircut rides beside it."""
    score = compute(_returns(), effective_trials=5, trial_sr_variance=0.0004)
    assert 0.0 <= score.deflated_sharpe <= 1.0, "a DSR is a probability"
    assert isinstance(score.haircut_sharpe, float)
    assert score.haircut_fraction >= 0.0


def test_more_observations_raise_confidence_in_the_same_sharpe():
    short = compute(_returns(300), effective_trials=5, trial_sr_variance=0.0004)
    long = compute(_returns(3000), effective_trials=5, trial_sr_variance=0.0004)
    assert long.observations == 3000
    # Same generating process; the longer sample supports the Sharpe better.
    assert long.probabilistic_sharpe > short.probabilistic_sharpe


# ----------------------------------------------------- the haircut's own shape

def test_the_haircut_is_nonlinear_marginal_sharpes_lose_most():
    """Harvey & Liu's central finding, asserted rather than cited: the
    marginal Sharpe is trimmed proportionally harder than the strong one."""
    weak_hsr, weak_frac = haircut_sharpe(sharpe=0.05, observations=500, trials=20)
    strong_hsr, strong_frac = haircut_sharpe(sharpe=0.25, observations=500, trials=20)
    assert weak_frac > strong_frac, (
        f"marginal Sharpe lost {weak_frac:.1%}, strong lost {strong_frac:.1%}: "
        "the nonlinearity is inverted")


def test_one_trial_means_no_haircut():
    hsr, frac = haircut_sharpe(sharpe=0.15, observations=500, trials=1)
    assert hsr == pytest.approx(0.15, rel=1e-6)
    assert frac == pytest.approx(0.0, abs=1e-6)   # norm cdf/ppf round trip


def test_an_insignificant_sharpe_under_enough_trials_is_cut_to_zero():
    hsr, frac = haircut_sharpe(sharpe=0.02, observations=200, trials=1000)
    assert hsr == 0.0
    assert frac == 1.0


def test_a_negative_sharpe_keeps_its_sign_and_shrinks_toward_zero():
    hsr, _ = haircut_sharpe(sharpe=-0.15, observations=500, trials=5)
    assert hsr <= 0.0
    assert abs(hsr) < 0.15


# ------------------------------------------------------------------ refusals

def test_zero_effective_trials_is_refused():
    """A pool that contains this strategy holds at least one trial; zero would
    claim no search happened, which recording a score itself contradicts."""
    with pytest.raises(CreationScoreMisuse, match="at least one trial"):
        compute(_returns(), effective_trials=0, trial_sr_variance=0.0004)


def test_a_negative_trial_variance_is_refused():
    with pytest.raises(CreationScoreMisuse, match="not a\\s+variance"):
        compute(_returns(), effective_trials=5, trial_sr_variance=-1.0)


def test_a_degenerate_heldout_series_is_refused_not_defaulted():
    """Constant returns have no moments; a DSR on defaulted moments would be a
    number wearing a method's name."""
    with pytest.raises((CreationScoreMisuse, Exception)):
        compute([0.01] * 300, effective_trials=5, trial_sr_variance=0.0004)


def test_there_is_no_default_for_the_pool_size():
    """Supplying the count here would be the governance act deflate's own
    docstring forbids at the module level."""
    with pytest.raises(TypeError):
        compute(_returns())          # no effective_trials, no variance


def test_it_is_deterministic():
    r = _returns()
    a = compute(r, effective_trials=5, trial_sr_variance=0.0004)
    b = compute(r, effective_trials=5, trial_sr_variance=0.0004)
    assert a == b
