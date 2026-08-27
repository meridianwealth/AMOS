"""Effective trials by clustering: determinism first, then what it refuses.

Determinism leads because the method runs K-means. A clusterer that returned a
different partition per run would make the deflation hurdle — and therefore
every creation score that clears it — a function of when it was computed.
"""

from __future__ import annotations

import math

import pytest

from adaptive_apex.research.trial_clustering import (
    MIN_TRIALS_TO_CLUSTER, ClusteredTrials, TrialClusteringMisuse,
    cluster_trials)


def _dates(n):
    return [f"2020-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(n)]


def _blocked(n=900):
    """Two genuine blocs: A/B/C move together, X/Y move together, and the
    blocs are unrelated to each other."""
    d = _dates(n)
    driver_1 = [math.sin(i / 7.0) * 0.02 for i in range(n)]
    driver_2 = [math.cos(i / 11.0) * 0.02 for i in range(n)]
    jitter = lambda k: [0.0005 * math.sin(i * k) for i in range(n)]  # noqa: E731
    out = {}
    for name, k in (("A", 1.3), ("B", 2.1), ("C", 3.7)):
        out[name] = {d[i]: driver_1[i] + jitter(k)[i] for i in range(n)}
    for name, k in (("X", 5.1), ("Y", 6.3)):
        out[name] = {d[i]: driver_2[i] + jitter(k)[i] for i in range(n)}
    return out


# ----------------------------------------------------------- determinism

def test_the_partition_is_identical_across_runs():
    """**THE ONE THAT MATTERS MOST.** K-means initialises randomly; every seed
    here is threaded from a module constant, and the estate forbids unseeded
    randomness on any checked path."""
    series = _blocked()
    first = cluster_trials(series)
    second = cluster_trials(series)
    assert first.clusters == second.clusters
    assert first.effective_trials == second.effective_trials


def test_the_result_does_not_depend_on_the_order_ids_are_offered_in():
    series = _blocked()
    reversed_order = {k: series[k] for k in reversed(list(series))}
    assert cluster_trials(series).clusters == cluster_trials(reversed_order).clusters


# ------------------------------------------------------- does it find blocs

def test_it_recovers_a_planted_two_bloc_structure():
    result = cluster_trials(_blocked())
    assert result.nominal_trials == 5
    assert result.effective_trials < result.nominal_trials, (
        "five streams driven by two factors are not five independent trials; "
        "reporting 5 would understate the deflation hurdle")
    grouped = {frozenset(c) for c in result.clusters}
    assert frozenset({"X", "Y"}) in grouped or frozenset({"A", "B", "C"}) in grouped, (
        f"neither planted bloc was recovered: {result.clusters}")


def test_the_method_used_is_recorded_on_the_result():
    """R-CL-18 requires the choice LOGGED, not merely made — a method picked
    per run and not written down is a researcher degree of freedom."""
    assert cluster_trials(_blocked()).method == "ONC"
    assert cluster_trials(_blocked(), method="hierarchical",
                          hierarchical_linkage=0.7).method == "hierarchical"


# --------------------------------------------------------------- refusals

def test_a_third_method_is_refused():
    with pytest.raises(TrialClusteringMisuse, match="neither ONC nor hierarchical"):
        cluster_trials(_blocked(), method="kmeans-but-different")


def test_hierarchical_refuses_to_default_its_linkage():
    """0.70 was calibrated against FULL-SAMPLE correlation and the tail figure
    runs roughly double on the same universe."""
    with pytest.raises(TrialClusteringMisuse, match="explicit linkage"):
        cluster_trials(_blocked(), method="hierarchical")


def test_too_few_trials_reports_the_nominal_count_with_a_reason():
    """**Never an invented partition.** Claiming a bloc structure from three
    streams would assert independence that nothing measured."""
    series = {k: v for k, v in _blocked().items() if k in ("A", "B")}
    result = cluster_trials(series)
    assert result.effective_trials == result.nominal_trials == 2
    assert result.reason, "a fallback to nominal must say why"
    assert str(MIN_TRIALS_TO_CLUSTER) in result.reason


def test_series_with_no_measurable_pair_fall_back_rather_than_cluster():
    short = {name: {d: 0.01 for d in _dates(5)} for name in "ABCDE"}
    result = cluster_trials(short)
    assert result.effective_trials == 5
    assert result.reason


# ------------------------------------------- the disagreement it must surface

def test_the_design_effect_answer_is_reported_alongside():
    """Five modules compute the design effect and the estate has reasoned in
    its terms for months. A new number that silently replaced it would leave
    two answers in circulation with nothing saying they differ."""
    result = cluster_trials(_blocked())
    assert result.design_effect_trials is not None
    assert result.disagreement is not None
    assert result.disagreement == pytest.approx(
        result.effective_trials - result.design_effect_trials)


def test_a_positive_disagreement_means_clustering_found_more_independence():
    """More effective trials is a HIGHER deflation hurdle. The sign convention
    is pinned because it decides which way a reader reads the number."""
    result = cluster_trials(_blocked())
    if result.disagreement is not None and result.disagreement > 0:
        assert result.effective_trials > result.design_effect_trials


def test_the_mean_correlation_reported_is_the_tail_one():
    """Not full-sample. R-CL-17 and R-CL-18 both rule downside correlation for
    clustering, and every existing effective-N implementation uses the other."""
    import math as _m
    from adaptive_apex.research.tail_correlation import (
        mean_lower_tail_correlation)
    from adaptive_apex.compliance.shortlist import mean_pairwise_correlation

    series = _blocked()
    result = cluster_trials(series)
    assert result.mean_tail_correlation == pytest.approx(
        mean_lower_tail_correlation(series), abs=1e-9)
    full = mean_pairwise_correlation(series)
    assert not _m.isclose(result.mean_tail_correlation, full, abs_tol=1e-9), (
        "the tail and full-sample figures came out identical, which means the "
        "tail estimator is not being applied")


def test_an_unmeasured_pair_is_placed_at_uncorrelated_not_at_zero_distance():
    """Absent evidence must not read as evidence of similarity. A pair with no
    measurable correlation sits at the uncorrelated distance, so it can never
    be merged for lack of data."""
    from adaptive_apex.research.trial_clustering import _distance_matrix

    matrix = _distance_matrix(["A", "B", "C"], {("A", "B"): 1.0})
    assert matrix[0][1] == pytest.approx(0.0)          # perfectly correlated
    assert matrix[0][2] == pytest.approx(math.sqrt(0.5))  # unmeasured
    assert matrix[2][2] == pytest.approx(0.0)          # self


def test_the_result_is_a_frozen_record():
    result = cluster_trials(_blocked())
    assert isinstance(result, ClusteredTrials)
    with pytest.raises(Exception):
        result.effective_trials = 99
