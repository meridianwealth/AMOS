"""F42 SIM-CALIBRATION-UNCHECKED (CL-139) — a simulation's correlation is DERIVED
from the measurement of the book it simulates, in the statistic it consumes,
and checked; never asserted.

`adaptive_apex/research/sim_calibration.py`, `scripts/mc_live_edge_monitor.py`,
`research/R-F42-sim-calibration.md`. None of these tests reads the cache: the
real calibration is the gate's job, and a test on a growing cache would fail
for the one reason that is not a defect (the CL-60 rule).
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from adaptive_apex.research import family_collinearity as fc  # noqa: E402
from adaptive_apex.research import sim_calibration as sc  # noqa: E402

GATE = REPO / "scripts" / "mc_live_edge_monitor.py"


def _book(n=8, t=1200, rho=0.2, seed=3, hetero=True):
    rng = np.random.default_rng(seed)
    f = rng.standard_normal(t)
    m = math.sqrt(rho) * f + math.sqrt(1 - rho) * rng.standard_normal((n, t))
    if hetero:
        m *= (10.0 ** np.linspace(-1, 1, n))[:, None]
    dates = [f"D{i:05d}" for i in range(t)]
    return {f"s{i}": dict(zip(dates, m[i])) for i in range(n)}, m, dates


# ---- the identity -------------------------------------------------------------------------------------------
def test_pool_variance_ratio_is_the_textbook_arithmetic():
    assert sc.pool_variance_ratio(0.0, 10) == pytest.approx(0.1)
    assert sc.pool_variance_ratio(1.0, 10) == pytest.approx(1.0)
    assert sc.effective_pool_size(0.05, 9) == pytest.approx(9 / 1.4)
    # bounded by 1/rho as N grows: correlation, not N, binds a large book
    assert sc.effective_pool_size(0.05, 10_000) < 1 / 0.05
    with pytest.raises(sc.CalibrationMisuse):
        sc.pool_variance_ratio(0.1, 0)


def test_the_pool_identity_holds_on_a_matrix_that_is_not_equicorrelated():
    """The reason mean pairwise rho, and not a PR-matched rho, is a pooled
    simulation's statistic: exact on ANY data, clustered and heteroscedastic."""
    world = fc.planted_streams("clustered", 16, 2000, seed=11)
    rows = [world[k] for k in sorted(world)]
    assert sc.pool_identity_residual(rows) < 1e-9


def test_a_pr_matched_rho_is_not_the_pool_statistic_on_a_clustered_book():
    """`mc_breadth_rulings.py`'s own book (4/3/3/2/2/2 at 0.85/0.35): its PR
    matches CL-18's 4.04, the PR-matched equicorrelation is ~0.445, and the
    mean pairwise rho that governs the pool's variance is 0.4125."""
    clusters, within, across = (4, 3, 3, 2, 2, 2), 0.85, 0.35
    pr = fc.analytic_clustered_pr(clusters, within, across)
    assert pr == pytest.approx(4.04, abs=0.01)
    n = sum(clusters)
    c = np.full((n, n), across)
    i = 0
    for k in clusters:
        c[i:i + k, i:i + k] = within
        i += k
    np.fill_diagonal(c, 1.0)
    assert sc.mean_pairwise_correlation(c.tolist()) == pytest.approx(0.4125)
    assert fc.equicorrelation_for(pr, n) == pytest.approx(0.445, abs=0.002)


def test_mean_pairwise_correlation_refuses_what_is_not_a_matrix():
    with pytest.raises(sc.CalibrationMisuse):
        sc.mean_pairwise_correlation([[1.0]])
    with pytest.raises(sc.CalibrationMisuse):
        sc.mean_pairwise_correlation([[1.0, 0.2], [0.2]])


# ---- alignment ---------------------------------------------------------------------------------------------
def test_streams_on_different_calendars_are_joined_by_date_never_by_position():
    a = {"2026-01-01": 1.0, "2026-01-02": 2.0, "2026-01-05": 3.0}
    b = {"2026-01-02": 20.0, "2026-01-05": 30.0, "2026-01-06": 40.0}
    names, dates, rows = sc.align_by_date({"a": a, "b": b})
    assert names == ["a", "b"] and dates == ["2026-01-02", "2026-01-05"]
    assert rows == [[2.0, 3.0], [20.0, 30.0]]


def test_alignment_refuses_inputs_that_cannot_carry_a_calibration():
    with pytest.raises(sc.CalibrationMisuse):
        sc.align_by_date({"only": {"d": 1.0}})
    with pytest.raises(sc.CalibrationMisuse):
        sc.align_by_date({"a": {"d1": 1.0}, "b": {"d2": 1.0}})


# ---- the measurement ---------------------------------------------------------------------------------------
def test_measure_book_recovers_the_planted_rho_inside_its_band():
    st, _m, _d = _book(rho=0.2)
    cal = sc.measure_book("B", st, seed=7)
    assert cal.band_low <= 0.2 <= cal.band_high
    assert cal.band_low <= cal.mean_rho <= cal.band_high
    assert cal.statistic == sc.STATISTIC
    # R-F24-1: PR and ENB reported BESIDE, and the PR-equivalent rho only as a labelled restatement
    d = cal.as_dict()
    assert "participation_ratio" in d and "effective_number_of_bets" in d
    assert "pr_equivalent_rho_RESTATEMENT_NOT_A_CALIBRATION" in d


def test_the_band_is_deterministic_per_seed_and_moves_with_it():
    st, _m, _d = _book()
    a = sc.measure_book("B", st, seed=7)
    b = sc.measure_book("B", st, seed=7)
    c = sc.measure_book("B", st, seed=8)
    assert (a.band_low, a.band_high) == (b.band_low, b.band_high)
    assert (a.band_low, a.band_high) != (c.band_low, c.band_high)


def test_a_regime_split_must_name_its_exogenous_source():
    st, _m, dates = _book()
    regime = {d: i % 2 == 0 for i, d in enumerate(dates)}
    with pytest.raises(sc.CalibrationMisuse):
        sc.measure_book("B", st, seed=1, regime=regime)
    cal = sc.measure_book("B", st, seed=1, regime=regime, regime_source="alternate bars")
    assert cal.regime.in_bars + cal.regime.out_bars == cal.n_bars
    assert cal.stress_rho >= cal.band_high


def test_a_strategy_flat_for_a_whole_window_reads_uncorrelated_not_nan():
    rows = [[0.0] * 50, list(np.random.default_rng(1).standard_normal(50)),
            list(np.random.default_rng(2).standard_normal(50))]
    v = sc.realised_mean_rho(rows)
    assert math.isfinite(v)


# ---- the claim check ---------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def cal():
    st, _m, _d = _book(rho=0.1, t=2000)
    return sc.measure_book("the book", st, seed=5)


def test_a_derived_claim_agrees(cal):
    assert sc.check_claim(sc.derived_claim(cal), cal).state == sc.AGREE


def test_a_value_outside_the_band_disagrees_on_either_side(cal):
    hi = sc.CalibrationClaim("rho", cal.band_high + 0.05, sc.STATISTIC, "the book", "x")
    lo = sc.CalibrationClaim("rho", max(cal.band_low - 0.05, -0.5), sc.STATISTIC, "the book", "x")
    assert sc.check_claim(hi, cal).state == sc.DISAGREE
    assert sc.check_claim(lo, cal).state == sc.DISAGREE


def test_a_claim_in_another_statistic_is_out_of_scope_even_at_the_right_value(cal):
    """The CL-139 error travelled through the statistic: a breadth-matched rho
    offered for a pool. The value being right by luck does not rescue it."""
    c = sc.CalibrationClaim("rho", cal.mean_rho, "participation_ratio_equicorrelation", "the book", "x")
    assert sc.check_claim(c, cal).state == sc.OUT_OF_SCOPE


def test_a_claim_measured_on_another_book_is_out_of_scope(cal):
    c = sc.CalibrationClaim("rho", cal.mean_rho, sc.STATISTIC, "CL-18: one instrument's families", "x")
    assert sc.check_claim(c, cal).state == sc.OUT_OF_SCOPE


# ---- the gate ----------------------------------------------------------------------------------------------
def _gate():
    import importlib
    return importlib.import_module("scripts.mc_live_edge_monitor")


def test_the_gate_declares_r24_and_conforms():
    import r24_conformance as r24
    decl = r24.read_r24(str(GATE))
    assert r24.conforms(decl) == []
    assert len(decl["red"]) == 4


def test_the_retracted_claim_survives_only_struck():
    """The old text stays visible (append-only spirit, the CLAUDE.md lesson)
    and only inside a strike, so it cannot read as the claim itself."""
    text = GATE.read_text(encoding="utf-8")
    claim = "which rho 0.3 at N 16 reproduces"
    assert claim in text
    for line in text.splitlines():
        if claim in line:
            assert "~~" in line, line


def test_the_split_generator_keeps_the_pre_f42_book_arithmetic():
    """`book` is unchanged by splitting out `streams`: the same seed gives the
    same pooled series as the pre-F42 formula, written out here."""
    g = _gate()
    n, rho, h = 7, 0.3, 120
    s = np.full(n, 0.3)
    new = g.book(np.random.default_rng(42), n, s, rho, h)
    rng = np.random.default_rng(42)
    z = rng.standard_t(5, (h, n)) / math.sqrt(5 / 3)
    f = rng.standard_t(5, h) / math.sqrt(5 / 3)
    e = math.sqrt(rho) * f[:, None] + math.sqrt(1 - rho) * z
    old = (e * 0.01 + s * 0.01 / math.sqrt(252.0)).mean(1)
    assert np.array_equal(new, old)


def test_a_plant_cannot_pass_on_the_label_alone(cal):
    """The asserted and scope plants are RED only if the wrong VALUE also
    fails when falsely relabelled as the book's — a value inside the band
    with only a wrong label must read AGREE (the harness would be blind)."""
    g = _gate()
    honest = sc.check_claim(sc.CalibrationClaim("rho", cal.mean_rho, "breadth", "elsewhere", "x"), cal)
    assert honest.state == sc.OUT_OF_SCOPE
    blind = g._both(honest, g._relabelled(cal.mean_rho, cal, "x"))
    assert blind["state"] == sc.AGREE
    caught = g._both(honest, g._relabelled(cal.band_high + 0.2, cal, "x"))
    assert caught["state"] != sc.AGREE


def test_the_gate_verdict_names_how_many_plants_ran():
    g = _gate()
    inv = {"I1": {"ok": True}}
    red = {"state": sc.DISAGREE, "reason": "r"}
    ok, msg = g.verdict({"invariants": inv, "plants": {"p1": red, "p2": red}}, all_mode=True)
    assert ok and "2 of 2 plants ran and read RED" in msg
    ok, msg = g.verdict({"invariants": inv, "plants": {}}, all_mode=False)
    assert ok and "0 plants ran" in msg
    # a single plant makes the run RED; a plant reading AGREE in --all-plants is RED too
    ok, _ = g.verdict({"invariants": inv, "plants": {"p1": red}}, all_mode=False)
    assert not ok
    ok, _ = g.verdict({"invariants": inv, "plants": {"p1": {"state": sc.AGREE, "reason": ""}}}, all_mode=True)
    assert not ok
