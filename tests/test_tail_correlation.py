"""Lower-tail correlation: the asymmetry it exists to catch, and every refusal.

Checked in BOTH directions throughout — the state that fires and the state
that must not — because a tail estimator that silently returned the
full-sample number would pass any test that only asked "is it a correlation".
"""

from __future__ import annotations

import math

import pytest

from adaptive_apex.compliance.shortlist import mean_pairwise_correlation
from adaptive_apex.stats.alignment import SeriesMisaligned
from adaptive_apex.research.tail_correlation import (
    LOWER_TAIL_QUANTILE, MIN_TAIL_OBSERVATIONS, TailCorrelationMisuse,
    mean_lower_tail_correlation, quantile, tail_clusters, tail_correlations)


def _dates(n):
    return [f"2020-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(n)]


def _sym(values):
    return dict(zip(_dates(len(values)), values))


# ------------------------------------------------------- the asymmetry itself

def test_a_pair_correlated_only_in_the_tail_reads_higher_than_full_sample():
    """**THE WHOLE POINT.** Two streams that are independent in the body and
    move together when both fall. Full-sample correlation understates that;
    the tail estimator is the thing that does not."""
    n = 600
    a, b = [], []
    for i in range(n):
        if i % 5 == 0:                      # joint crash days
            a.append(-0.05 - 0.001 * (i % 7))
            b.append(-0.045 - 0.001 * (i % 7))
        else:                               # unrelated in the body
            a.append(0.001 * ((i % 11) - 5))
            b.append(0.001 * ((i % 13) - 6))
    series = {"A": _sym(a), "B": _sym(b)}

    pair = tail_correlations(series)[0]
    assert pair.tail_correlation is not None
    assert pair.tail_correlation > pair.full_sample_correlation, (
        "a pair that only moves together in the tail must read HIGHER in the "
        "tail than on the full sample; that difference is the estimator's "
        "entire reason to exist")
    assert pair.tail_premium > 0


def test_both_legs_must_exceed_not_either():
    """Longin & Solnik's condition is JOINT. Counting bars where only one leg
    is falling would measure something else entirely and would inflate the
    observation count, which is the direction that hides a thin estimate."""
    n = 400
    # A falls hard often; B never does. There is no JOINT tail.
    a = [-0.10 if i % 3 == 0 else 0.001 for i in range(n)]
    b = [0.001 + 0.0001 * (i % 7) for i in range(n)]
    series = {"A": _sym(a), "B": _sym(b)}

    pair = tail_correlations(series)[0]
    assert pair.joint_observations < n * LOWER_TAIL_QUANTILE, (
        "joint exceedances must be rarer than single-leg ones; a count near "
        "the single-leg rate means the AND became an OR")


# --------------------------------------------------------------- the floor

def test_below_the_floor_the_estimate_shrinks_and_says_so():
    n = 120                                  # few enough that q=0.10 is thin
    a = [0.001 * ((i % 17) - 8) for i in range(n)]
    b = [0.001 * ((i % 19) - 9) for i in range(n)]
    series = {"A": _sym(a), "B": _sym(b)}

    pair = tail_correlations(series)[0]
    assert pair.joint_observations < MIN_TAIL_OBSERVATIONS
    assert pair.shrunk_toward_full_sample is True, (
        "a thin tail must be FLAGGED, not silently reported as if measured — "
        "the clustering caller needs to know it is evidence it does not have")


def test_at_or_above_the_floor_nothing_is_shrunk():
    n = 3000
    a = [math.sin(i) * 0.01 for i in range(n)]
    b = [math.sin(i + 0.3) * 0.01 for i in range(n)]
    series = {"A": _sym(a), "B": _sym(b)}

    pair = tail_correlations(series)[0]
    assert pair.joint_observations >= MIN_TAIL_OBSERVATIONS
    assert pair.shrunk_toward_full_sample is False
    assert pair.correlation == pair.tail_correlation, (
        "above the floor the reported figure IS the tail estimate; any "
        "blending there would be shrinkage nobody asked for")


def test_the_shrinkage_is_continuous_at_the_floor():
    """A step at the floor would let one observation either side change the
    answer discontinuously, which is how a threshold becomes a cliff nobody
    can defend."""
    from adaptive_apex.research.tail_correlation import _shrink

    tail, full = 0.20, 0.80
    just_below = _shrink(tail, full, MIN_TAIL_OBSERVATIONS - 1)[0]
    at_floor = _shrink(tail, full, MIN_TAIL_OBSERVATIONS)[0]
    assert abs(just_below - at_floor) < 0.02, (
        f"{just_below} vs {at_floor}: one observation moved the estimate by "
        "more than 2 points, so the floor is a cliff")


def test_shrinking_a_thin_pair_whose_tail_exceeds_full_sample_pulls_it_DOWN():
    """**THE DIRECTION THAT WAS REASONED WRONG BEFORE IT WAS MEASURED.**

    The first reading of this estimator assumed a thin tail is a
    tail-INDEPENDENT pair, so full-sample would sit above it and shrinkage
    would tighten g4. Measured on EFA/GSG/IEF/SPY/VNQ the reverse holds: every
    shrunk pair is a bond-versus-equity pair whose correlation CHANGES SIGN in
    the tail (EFA/IEF full -0.264, tail +0.316), so shrinkage pulls the
    estimate DOWN and g4 reads the candidate as more diversifying than the
    tail says.

    Pinned synthetically so it does not depend on a data file, and pinned at
    all because the anti-conservative side is the diversification gate.
    """
    from adaptive_apex.research.tail_correlation import _shrink

    tail, full = 0.60, -0.20          # the measured shape: tail well above full
    thin = MIN_TAIL_OBSERVATIONS // 4
    reported, was_shrunk = _shrink(tail, full, thin)

    assert was_shrunk is True
    assert reported < tail, (
        "shrinkage toward a lower full-sample figure must pull the reported "
        "correlation DOWN; if it did not, the shrink target is being ignored")
    assert reported > full, "shrinkage blends, it does not replace"


def test_a_pair_with_no_joint_tail_reports_full_sample_and_is_flagged():
    n = 300
    a = [-0.10 if i < 30 else 0.001 for i in range(n)]
    b = [0.001 if i < 30 else -0.10 for i in range(n)]   # tails never overlap
    series = {"A": _sym(a), "B": _sym(b)}

    pair = tail_correlations(series)[0]
    assert pair.shrunk_toward_full_sample is True
    assert pair.correlation == pytest.approx(pair.full_sample_correlation)


# ------------------------------------------------------------- the refusals

def test_a_bare_sequence_is_refused_because_it_can_only_be_aligned_by_position():
    """Inherited from `stats.alignment.aligned_observations`, and asserted
    here so a future private alignment in this module would be caught.

    It raises `SeriesMisaligned` rather than `ShortlistMisuse`, which is the
    point of the 2026-08-27 move: a research module refusing a bad series
    should not be reporting a COMPLIANCE error.
    """
    with pytest.raises(SeriesMisaligned, match="mapping of date"):
        tail_correlations({"A": [0.1, 0.2, 0.3], "B": [0.1, 0.2, 0.3]})


@pytest.mark.parametrize("bad", [0.0, 1.0, -0.1, 1.5])
def test_a_quantile_outside_the_distribution_is_refused(bad):
    with pytest.raises(TailCorrelationMisuse, match="not in"):
        tail_correlations({"A": _sym([0.1] * 100), "B": _sym([0.2] * 100)}, q=bad)


def test_an_empty_universe_has_no_clusters_and_says_so_rather_than_returning_zero():
    with pytest.raises(TailCorrelationMisuse, match="absence of a universe"):
        tail_clusters({}, linkage=0.7)


def test_no_measurable_pair_is_not_a_correlation_of_zero():
    with pytest.raises(TailCorrelationMisuse, match="not measured"):
        mean_lower_tail_correlation({"A": _sym([0.1] * 10), "B": _sym([0.2] * 10)})


def test_tail_clusters_refuses_to_default_its_linkage():
    """`shortlist.CLUSTER_LINKAGE` was calibrated against FULL-SAMPLE
    correlation, and the tail figure runs roughly double on the same universe.
    Defaulting would apply a threshold from one distribution to another."""
    with pytest.raises(TypeError):
        tail_clusters({"A": _sym([0.1] * 100)})      # no linkage= given


# ------------------------------------------------------------- housekeeping

def test_the_quantile_helper_interpolates_and_handles_the_ends():
    assert quantile([1.0, 2.0, 3.0, 4.0], 0.0) == 1.0
    assert quantile([1.0, 2.0, 3.0, 4.0], 1.0) == 4.0
    assert quantile([1.0, 2.0, 3.0, 4.0], 0.5) == pytest.approx(2.5)
    assert quantile([7.0], 0.3) == 7.0


def test_the_estimator_is_deterministic():
    n = 500
    series = {"A": _sym([math.cos(i) * 0.01 for i in range(n)]),
              "B": _sym([math.cos(i + 1) * 0.01 for i in range(n)])}
    first = tail_correlations(series)
    second = tail_correlations(series)
    assert first == second


def test_full_sample_and_tail_are_computed_on_the_same_aligned_dates():
    """If the two used different date sets, the `tail_premium` comparison
    would be between two different populations and would mean nothing."""
    n = 800
    a = {d: 0.001 * ((i % 23) - 11) for i, d in enumerate(_dates(n))}
    b = {d: 0.001 * ((i % 29) - 14) for i, d in enumerate(_dates(n))}
    del b[_dates(n)[5]]                       # one date only A has
    series = {"A": a, "B": b}

    pair = tail_correlations(series)[0]
    assert pair.aligned_observations == n - 1
    assert pair.full_sample_correlation == pytest.approx(
        mean_pairwise_correlation(series))
