"""`adaptive_apex/research/family_collinearity.py` — CL-18's figure, in the tree.

Fault cluster F24 (CL-60). The gate is `scripts/mc_family_collinearity.py`;
these are the unit pins, including the one cross-check the module deliberately
does NOT run at decision time (Jacobi against numpy).
"""

from __future__ import annotations

import random

import pytest

from adaptive_apex.research import family_collinearity as fc


# ---- the spectrum --------------------------------------------------------
def test_the_jacobi_spectrum_matches_numpy_so_one_implementation_can_ship():
    """ONE implementation in the decision path, pinned against a second here.

    The module computes its own eigenvalues so that a governance measurement
    carries no hard numpy dependency; that is only safe if the arithmetic is
    checked somewhere, and this is where.
    """
    numpy = pytest.importorskip("numpy")
    rng = random.Random(7)
    worst = 0.0
    for _ in range(20):
        n = rng.randint(2, 12)
        matrix = [[0.0] * n for _ in range(n)]
        for i in range(n):
            for j in range(i, n):
                v = rng.gauss(0.0, 1.0)
                matrix[i][j] = matrix[j][i] = v
        mine = fc.eigenvalues(matrix)
        theirs = sorted(numpy.linalg.eigvalsh(numpy.array(matrix)),
                        reverse=True)
        worst = max(worst, max(abs(a - b) for a, b in zip(mine, theirs)))
    assert worst < 1e-9, worst


def test_an_empty_or_ragged_matrix_is_refused_rather_than_scored():
    with pytest.raises(fc.CollinearityMisuse):
        fc.eigenvalues([])
    with pytest.raises(fc.CollinearityMisuse):
        fc.eigenvalues([[1.0, 0.0], [0.0]])
    with pytest.raises(fc.CollinearityMisuse):
        fc.participation_ratio([0.0, 0.0])


def test_pr_and_enb_hit_their_endpoints_exactly():
    """The identity matrix is N bets; a rank-one matrix is one."""
    assert fc.participation_ratio([1.0] * 16) == pytest.approx(16.0)
    assert fc.effective_number_of_bets([1.0] * 16) == pytest.approx(16.0)
    assert fc.participation_ratio([16.0] + [0.0] * 15) == pytest.approx(1.0)
    assert fc.effective_number_of_bets([16.0] + [0.0] * 15) == pytest.approx(1.0)


def test_enb_treats_a_zero_share_as_zero_entropy_not_an_error():
    """0 log 0 = 0. Raising here would abort a whole measurement because one
    principal portfolio happened to carry no variance."""
    assert fc.effective_number_of_bets([1.0, 1.0, 0.0]) == pytest.approx(2.0)
    with pytest.raises(fc.CollinearityMisuse):
        fc.effective_number_of_bets([0.0, 0.0])


# ---- the equicorrelated restatement --------------------------------------
def test_the_equicorrelated_rho_round_trips_through_its_own_spectrum():
    for rho in (0.05, 0.3, 0.42, 0.8):
        spectrum = [1.0 + 15.0 * rho] + [1.0 - rho] * 15
        pr = fc.participation_ratio(spectrum)
        assert fc.equicorrelation_for(pr, 16) == pytest.approx(rho, abs=1e-6)


def test_rho_point_three_does_not_reproduce_four_bets_of_sixteen():
    """The §5 contradiction, pinned so it cannot quietly come back.

    CL-18's dated note (addendum 530) and `scripts/mc_live_edge_monitor.py`
    both state that rho 0.3 at N 16 reproduces the row's four effective bets.
    It reproduces 6.81, and the rho that reproduces 4.4 is about 0.414.
    Logged as fault CL-139; this test is the arithmetic, not the fix.
    """
    spectrum = [1.0 + 15.0 * 0.30] + [1.0 - 0.30] * 15
    assert fc.participation_ratio(spectrum) == pytest.approx(6.81, abs=0.01)
    assert fc.effective_number_of_bets(spectrum) == pytest.approx(11.26, abs=0.01)
    assert fc.equicorrelation_for(4.48, 16) == pytest.approx(0.414, abs=0.002)


def test_a_pr_no_equicorrelated_rho_can_produce_reads_none():
    assert fc.equicorrelation_for(99.0, 16) is None
    assert fc.equicorrelation_for(4.0, 1) is None


# ---- correlation over streams --------------------------------------------
def test_streams_are_truncated_to_the_overlap_never_padded():
    streams = {"a": [1.0, 2.0, 3.0, 4.0], "b": [1.0, 2.0, 3.0]}
    names, matrix, length = fc.correlation_matrix(streams)
    assert names == ["a", "b"] and length == 3
    assert matrix[0][1] == pytest.approx(1.0)


def test_collinearity_refuses_inputs_that_cannot_carry_it():
    with pytest.raises(fc.CollinearityMisuse):
        fc.correlation_matrix({"only": [1.0, 2.0]})
    with pytest.raises(fc.CollinearityMisuse):
        fc.correlation_matrix({"a": [1.0], "b": [1.0]})


def test_a_constant_stream_correlates_at_zero_rather_than_raising():
    names, matrix, _length = fc.correlation_matrix(
        {"flat": [1.0, 1.0, 1.0], "moves": [1.0, 2.0, 3.0]})
    assert names == ["flat", "moves"]
    assert matrix[0][1] == 0.0


# ---- the planted worlds --------------------------------------------------
def test_sixteen_independent_streams_read_as_about_sixteen():
    streams = fc.planted_streams("independent", 16, 3000, seed=11)
    breadth = fc.measure("independent", streams)
    assert breadth.participation_ratio > 15.0
    assert fc.bounds_hold(breadth) == []


def test_one_common_driver_reads_as_one_bet():
    streams = fc.planted_streams("one_factor", 16, 3000, seed=12)
    assert fc.measure("one_factor", streams).participation_ratio < 1.1


def test_the_clustered_sample_lands_on_its_own_closed_form():
    clusters = (4, 3, 3, 2, 2, 2)
    streams = fc.planted_streams("clustered", 16, 3000, seed=13,
                                 clusters=clusters)
    sample = fc.measure("clustered", streams).participation_ratio
    assert sample == pytest.approx(
        fc.analytic_clustered_pr(clusters, 0.85, 0.35), abs=0.35)


def test_the_closed_form_hits_the_two_degenerate_cluster_shapes():
    """One cluster of N at within=1 is one bet; N clusters of 1 at across=0
    is N bets. If the arithmetic is wrong anywhere it is wrong here."""
    assert fc.analytic_clustered_pr((16,), 1.0, 0.0) == pytest.approx(1.0)
    assert fc.analytic_clustered_pr((1,) * 16, 0.0, 0.0) == pytest.approx(16.0)


def test_a_clustered_world_whose_blocks_do_not_sum_is_refused():
    with pytest.raises(fc.CollinearityMisuse):
        fc.planted_streams("clustered", 16, 100, seed=1, clusters=(4, 4))
    with pytest.raises(fc.CollinearityMisuse):
        fc.planted_streams("no-such-world", 4, 100, seed=1)


def test_a_ragged_world_ends_streams_early_and_the_figure_says_the_overlap():
    streams = fc.planted_streams("clustered", 16, 3000, seed=14, ragged=True)
    shortest = min(len(v) for v in streams.values())
    longest = max(len(v) for v in streams.values())
    assert shortest < longest
    assert fc.measure("ragged", streams).n_bars == shortest


# ---- the property that separates correlation from covariance -------------
def test_rescaling_a_stream_cannot_move_the_figure():
    """EXACT, not approximate: this is what a correlation measurement IS.

    `scripts/mc_family_collinearity.py --plant-covariance` is the twin, and
    it reads 3.38 of 16 on the independent world against the honest 15.94.
    """
    for kind in ("independent", "one_factor", "clustered"):
        streams = fc.planted_streams(kind, 16, 1200, seed=15)
        assert fc.scale_invariance_breach(streams) < 1e-9, kind


def test_scale_invariance_cannot_be_asked_of_one_stream():
    assert fc.scale_invariance_breach({"only": [1.0, 2.0]}) is None


# ---- the noise ceiling and the verdict -----------------------------------
def test_the_noise_ceiling_is_near_n_at_a_long_window_and_far_below_at_a_short_one():
    """The whole reason the ceiling is measured instead of assumed to be N."""
    long_window = fc.noise_ceiling(16, 3000, seed=16, draws=8)
    short_window = fc.noise_ceiling(16, 24, seed=16, draws=8)
    assert long_window.mean_pr > 15.5
    assert short_window.mean_pr < 11.0
    assert short_window.sd_pr > long_window.sd_pr


def test_a_ceiling_needs_more_than_one_draw():
    with pytest.raises(fc.CollinearityMisuse):
        fc.noise_ceiling(16, 100, seed=1, draws=1)


def test_the_verdict_calls_an_independent_short_window_indistinguishable():
    streams = fc.planted_streams("independent", 16, 24, seed=17)
    breadth = fc.measure("short", streams)
    ceiling = fc.noise_ceiling(16, breadth.n_bars, seed=18, draws=24)
    assert fc.verdict(breadth, ceiling).state == "INDISTINGUISHABLE"


def test_the_same_ceiling_still_calls_a_clustered_short_window_collinear():
    """Without this the previous test is satisfied by a ceiling that calls
    everything quiet — size without power, which is the L09 I4 lesson."""
    streams = fc.planted_streams("clustered", 16, 24, seed=17)
    breadth = fc.measure("short", streams)
    ceiling = fc.noise_ceiling(16, breadth.n_bars, seed=18, draws=24)
    assert fc.verdict(breadth, ceiling).state == "COLLINEAR"


def test_a_ceiling_measured_at_another_shape_is_refused_not_compared():
    streams = fc.planted_streams("independent", 16, 500, seed=19)
    breadth = fc.measure("x", streams)
    with pytest.raises(fc.CollinearityMisuse):
        fc.verdict(breadth, fc.noise_ceiling(16, 1000, seed=1, draws=4))
    with pytest.raises(fc.CollinearityMisuse):
        fc.verdict(breadth, fc.noise_ceiling(8, 500, seed=1, draws=4))


def test_the_sd_below_ceiling_is_reported_and_never_divides_by_zero():
    ceiling = fc.NoiseCeiling(n_streams=16, n_bars=100, draws=4, mean_pr=16.0,
                              sd_pr=0.0, min_pr=16.0, seed=1)
    streams = fc.planted_streams("one_factor", 16, 100, seed=20)
    v = fc.verdict(fc.measure("x", streams), ceiling)
    assert v.state == "COLLINEAR" and v.sd_below_ceiling == 0.0


# ---- the record ----------------------------------------------------------
def test_the_breadth_record_carries_everything_needed_to_re_run_it():
    streams = fc.planted_streams("clustered", 16, 800, seed=21)
    row = fc.measure("clustered", streams, cost=0.004).as_dict()
    for key in ("label", "n_streams", "n_bars", "cost",
                "participation_ratio", "effective_number_of_bets",
                "top_eigenvalue_share", "equicorrelated_rho", "spectrum",
                "names", "strongest_pairs"):
        assert key in row, key
    assert row["cost"] == 0.004
    assert len(row["spectrum"]) == 16 and len(row["names"]) == 16
    assert len(row["strongest_pairs"][0]) == 3


def test_bounds_hold_names_a_breach_rather_than_raising():
    good = fc.measure("x", fc.planted_streams("independent", 8, 400, seed=22))
    assert fc.bounds_hold(good) == []
    broken = fc.Breadth(
        label="planted", names=("a", "b"), n_streams=2, n_bars=10, cost=0.0,
        participation_ratio=99.0, effective_number_of_bets=0.0,
        top_eigenvalue_share=1.5, spectrum=(1.0, 1.0),
        strongest_pairs=(), equicorrelated_rho=None)
    why = fc.bounds_hold(broken)
    assert len(why) == 3 and any("PR=" in w for w in why)
