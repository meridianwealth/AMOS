"""MinTRL: gate 1's first door, and the round trip that keeps it honest.

The round-trip test leads because it is the design. MinTRL is derived as the
inverse of this module's own PSR rather than transcribed from the paper, so
that the two cannot disagree about the variance term — and an assertion is
what makes that a guarantee rather than a claim in a docstring.
"""

from __future__ import annotations

import math

import pytest

from adaptive_apex.research.deflated_sharpe import (
    MINTRL_CONFIDENCE, DeflatedSharpeMisuse, minimum_track_record_length,
    probabilistic_sharpe)

#: A plausible daily-return shape: modest Sharpe, left skew, fat tails.
BASE = dict(sharpe=0.10, threshold=0.0, skewness=-0.5, kurtosis=6.0)


# --------------------------------------------------------------- the round trip

@pytest.mark.parametrize("sharpe,skewness,kurtosis", [
    (0.10, -0.5, 6.0),
    (0.05, 0.0, 3.0),
    (0.25, 1.2, 9.0),
    (0.02, -2.0, 12.0),
])
def test_mintrl_and_psr_are_exact_inverses(sharpe, skewness, kurtosis):
    """**THE DESIGN, ASSERTED.** At exactly MinTRL observations, PSR must equal
    the confidence MinTRL was asked for. If these ever drift apart, one of them
    has grown a second definition of the variance term."""
    t = minimum_track_record_length(
        sharpe=sharpe, threshold=0.0, skewness=skewness, kurtosis=kurtosis)
    psr = probabilistic_sharpe(
        sharpe=sharpe, threshold=0.0, observations=int(round(t)),
        skewness=skewness, kurtosis=kurtosis)
    assert psr == pytest.approx(MINTRL_CONFIDENCE, abs=2e-3), (
        f"at T={t:.1f} the PSR is {psr:.4f}, not {MINTRL_CONFIDENCE}. MinTRL "
        "and PSR have stopped being inverses.")


def test_a_sample_shorter_than_mintrl_does_not_reach_the_confidence():
    """The door's whole purpose: below MinTRL the evidence is insufficient."""
    t = minimum_track_record_length(**BASE)
    short = probabilistic_sharpe(observations=int(t * 0.5), **BASE)
    assert short < MINTRL_CONFIDENCE


def test_a_sample_longer_than_mintrl_clears_it():
    t = minimum_track_record_length(**BASE)
    long = probabilistic_sharpe(observations=int(t * 2), **BASE)
    assert long > MINTRL_CONFIDENCE


# ------------------------------------------------- what the moments do to it

def test_negative_skew_demands_a_longer_track_record():
    """The adjustment that makes this worth having. A left-tailed strategy
    needs MORE evidence for the same Sharpe, because the Sharpe flatters it."""
    left = minimum_track_record_length(
        sharpe=0.10, threshold=0.0, skewness=-1.5, kurtosis=6.0)
    right = minimum_track_record_length(
        sharpe=0.10, threshold=0.0, skewness=+1.5, kurtosis=6.0)
    assert left > right, (
        "negative skew must lengthen the required record; if it shortened it, "
        "the sign of the skew term is inverted and every negatively-skewed "
        "strategy would be admitted on too little evidence")


def test_fatter_tails_demand_a_longer_track_record():
    thin = minimum_track_record_length(
        sharpe=0.10, threshold=0.0, skewness=0.0, kurtosis=3.0)
    fat = minimum_track_record_length(
        sharpe=0.10, threshold=0.0, skewness=0.0, kurtosis=12.0)
    assert fat > thin


def test_a_higher_sharpe_needs_less_evidence():
    weak = minimum_track_record_length(
        sharpe=0.05, threshold=0.0, skewness=0.0, kurtosis=3.0)
    strong = minimum_track_record_length(
        sharpe=0.30, threshold=0.0, skewness=0.0, kurtosis=3.0)
    assert strong < weak


def test_a_normal_sample_reduces_to_the_textbook_length():
    """With no skew and Normal kurtosis, MinTRL is `1 + (1 + SR^2/2)*(z/SR)^2`.

    *(This test first asserted `1 + (z/SR)^2`, on the assumption that the
    variance term collapses to 1 for a Normal. It does not: with NON-EXCESS
    kurtosis of 3.0 the term is `1 - 0*SR + ((3-1)/4)*SR^2 = 1 + SR^2/2`,
    which is the standard result that the Sharpe estimator's variance is
    `(1 + SR^2/2)/T` under normality. The implementation was right and the
    expectation was wrong; corrected 2026-08-27 rather than the code loosened
    to match it.)*
    """
    sharpe = 0.10
    t = minimum_track_record_length(
        sharpe=sharpe, threshold=0.0, skewness=0.0, kurtosis=3.0)
    from adaptive_apex.research.deflated_sharpe import _norm_ppf
    expected = 1.0 + (1.0 + sharpe ** 2 / 2.0) * (
        _norm_ppf(MINTRL_CONFIDENCE) / sharpe) ** 2
    assert t == pytest.approx(expected)


def test_the_normal_variance_term_is_not_one_and_that_is_not_a_bug():
    """Pinned separately because it is a live trap: a reader simplifying the
    variance term to 1 for a Normal would shorten every required track record
    and admit strategies on less evidence than the paper demands."""
    normal = minimum_track_record_length(
        sharpe=0.10, threshold=0.0, skewness=0.0, kurtosis=3.0)
    from adaptive_apex.research.deflated_sharpe import _norm_ppf
    naive = 1.0 + (_norm_ppf(MINTRL_CONFIDENCE) / 0.10) ** 2
    assert normal > naive, (
        "the Normal case must demand MORE than the naive 1 + (z/SR)^2; if it "
        "does not, the kurtosis term has been dropped")


# ------------------------------------------------------------------ refusals

@pytest.mark.parametrize("sharpe", [0.0, -0.1, 0.05])
def test_a_sharpe_at_or_below_the_threshold_is_refused_as_never_not_yet(sharpe):
    """**'Never', not 'not yet'.** Returning a large number would let a caller
    compare it against a sample size and read it as a wait."""
    with pytest.raises(DeflatedSharpeMisuse, match="never"):
        minimum_track_record_length(
            sharpe=sharpe, threshold=0.05, skewness=0.0, kurtosis=3.0)


def test_moments_inconsistent_with_the_sharpe_are_refused():
    """The same refusal PSR already makes, for the same reason: a length
    derived from a negative variance is a number with no meaning."""
    with pytest.raises(DeflatedSharpeMisuse, match="not\\s+positive"):
        minimum_track_record_length(
            sharpe=2.0, threshold=0.0, skewness=5.0, kurtosis=3.0)


@pytest.mark.parametrize("bad", [0.0, 1.0, -0.5, 1.5])
def test_a_confidence_outside_zero_to_one_is_refused(bad):
    with pytest.raises(DeflatedSharpeMisuse, match="not a probability"):
        minimum_track_record_length(confidence=bad, **BASE)


def test_the_confidence_matches_the_level_the_estate_already_uses():
    """The 95% of Bailey & Lopez de Prado (2012), adopted, the same level as the
    drawdown stop-out's. Two confidence levels in one gate would be a threshold
    nobody ruled. (Corrected 2026-12-02, F25 / CL-106, R-CL106-1 provisional:
    this docstring quoted R-CL-16 as stating the level; R-CL-16 states none.)"""
    assert MINTRL_CONFIDENCE == 0.95


def test_a_stricter_confidence_demands_more_evidence():
    lenient = minimum_track_record_length(confidence=0.90, **BASE)
    strict = minimum_track_record_length(confidence=0.99, **BASE)
    assert strict > lenient


def test_it_is_deterministic():
    assert (minimum_track_record_length(**BASE)
            == minimum_track_record_length(**BASE))
