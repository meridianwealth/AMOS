"""F302 / CL-1307, CL-1308, CL-1309 (session A9): plants and twins.

Each RED plant is the fault the register row names, on the same path as its
GREEN twin. Written before the wiring and run on HEAD (research/data/R-F302/
plants_on_head.txt).
"""
from __future__ import annotations

import ast
import math
import pathlib
import random

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]


def _pr():
    from adaptive_apex.research import performance_resampling as PR
    return PR


def _series(n=300, mu=0.001, sd=0.01, seed=5):
    rng = random.Random(seed)
    return [rng.gauss(mu, sd) for _ in range(n)]


# ---------------------------------------------------------------- CL-1307
def test_cl1307_twin_interval_brackets_the_point_and_is_seeded():
    PR = _pr()
    x = _series()
    a = PR.sharpe_interval(x, seed=11, bars_per_year=252)
    b = PR.sharpe_interval(x, seed=11, bars_per_year=252)
    assert a == b
    assert a.sharpe_lo < a.sharpe < a.sharpe_hi
    assert a.mean_lo < a.mean < a.mean_hi
    assert a.iid_sharpe_lo < a.sharpe < a.iid_sharpe_hi
    assert a.gates is False
    rec = a.as_record()
    assert rec["annualised"]["sharpe"] == pytest.approx(a.sharpe * math.sqrt(252))


def test_cl1307_plant_a_point_estimate_alone_is_refused_as_a_record():
    """The fault: a pass carries a point Sharpe only. The record shape every
    writer stores must carry both bounds, or say why it could not."""
    PR = _pr()
    got = PR.resampling_persisted_fields(held_returns=_series(), trade_returns=None,
                                         seed=3, bars_per_year=252)
    si = got["sharpe_interval"]
    assert {"sharpe", "sharpe_lo", "sharpe_hi", "mean_lo", "mean_hi"} <= set(si)
    short = PR.resampling_persisted_fields(held_returns=_series(n=10),
                                           trade_returns=None, seed=3)
    assert "too few" in short["sharpe_interval"]["unmeasured"]
    assert short["sharpe_interval"]["gates"] is False


def test_cl1307_interval_widens_under_autocorrelation():
    """Ledoit & Wolf 2008: the iid formula is liberal under dependence; the
    block bootstrap must be wider than it on a strongly autocorrelated path."""
    PR = _pr()
    rng = random.Random(9)
    x, prev = [], 0.0
    for _ in range(1000):
        prev = 0.6 * prev + rng.gauss(0, 0.01)
        x.append(0.0005 + prev)
    r = PR.sharpe_interval(x, seed=1)
    assert (r.sharpe_hi - r.sharpe_lo) > 1.2 * (r.iid_sharpe_hi - r.iid_sharpe_lo)


# ---------------------------------------------------------------- CL-1308
def test_cl1308_twin_permutation_keeps_terminal_and_enumerates_small_n():
    PR = _pr()
    tr = [0.05, -0.03, 0.04, -0.06, 0.02]
    r = PR.trade_sequence_risk(tr, seed=2)
    assert r.exact and r.paths == 120
    assert r.perm_maxdd_p50 <= r.perm_maxdd_p95 <= r.perm_maxdd_p99
    assert 0 < r.realised_maxdd_percentile <= 1
    assert r.realised_terminal == pytest.approx(math.prod(1 + v for v in tr) - 1)


def test_cl1308_plant_a_lucky_realised_order_is_shown_as_lucky():
    """The fault: risk read from one realised path. All winners first, then
    all losers, is not the worst order; all losers in one streak is. The
    record must place a lucky order low and an unlucky one high."""
    PR = _pr()
    wins, losses = [0.04] * 6, [-0.04] * 6
    lucky = [v for pair in zip(wins, losses) for v in pair]       # alternating
    unlucky = losses + wins                                       # one streak
    a = PR.trade_sequence_risk(lucky, seed=4, paths=4000)
    b = PR.trade_sequence_risk(unlucky, seed=4, paths=4000)
    assert a.realised_max_drawdown < a.perm_maxdd_p50
    assert a.realised_maxdd_percentile < 0.2
    assert b.realised_maxdd_percentile == 1.0
    assert b.runs_p_value is not None and b.runs_p_value < 0.05   # not exchangeable


def test_cl1308_refuses_a_single_trade_and_a_wipeout():
    PR = _pr()
    with pytest.raises(PR.ResamplingMisuse):
        PR.trade_sequence_risk([0.1], seed=1)
    with pytest.raises(PR.ResamplingMisuse):
        PR.trade_sequence_risk([0.1, -1.0], seed=1)


# ---------------------------------------------------------------- CL-1309
def test_cl1309_twin_band_matches_the_binomial_error():
    PR = _pr()
    b = PR.mc_p_band(0.05, 10_000, 0.05)
    assert b.se == pytest.approx(math.sqrt(0.05 * 0.95 / 10_000))
    assert b.straddles
    assert not PR.mc_p_band(0.004, 10_000, 0.05).straddles
    assert PR.mc_p_band(0.0, 999, 0.05).se == pytest.approx(1 / 999)


def test_cl1309_plant_same_seed_rerun_cannot_see_a_flip():
    """The fault: only same-seed determinism is checked. A rerun on the base
    seed returns the base p and can never flip; the shipped seeds must differ
    from the base and from each other."""
    PR = _pr()
    seeds = PR.rerun_seeds(20260821)
    assert len(set(seeds)) == len(seeds) == PR.RERUN_SEEDS
    assert 20260821 not in seeds
    ps = {20260821: 0.049}
    ps.update({s: (0.051 if i % 2 else 0.048) for i, s in enumerate(seeds)})
    st = PR.seed_stability(0.049, draws=10_000, line=0.05, base_seed=20260821,
                           rerun=lambda s: ps[s])
    assert st.reran and st.flips is True
    assert st.as_record()["stands"].startswith("the fixed-seed verdict stands")


def test_cl1309_clear_p_is_not_rerun():
    PR = _pr()
    called = []
    st = PR.seed_stability(0.001, draws=10_000, line=0.05, base_seed=1,
                           rerun=lambda s: called.append(s) or 0.001)
    assert not st.reran and called == [] and st.flips is None


# ---------------------------------------------------------------- wiring
def _judge_survivor_src():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef)
              and n.name == "judge_survivor")
    return ast.get_source_segment(src, fn)


def test_wiring_plant_judged_row_carries_the_three_records():
    """RED on HEAD: the sweep's judged row carried none of the three."""
    body = _judge_survivor_src()
    assert "resampling_persisted_fields(" in body
    assert '"resampling"' in body
    assert '"kc4_seed_stability"' in body


def test_wiring_twin_verdict_formed_before_the_records():
    """The records gate nothing: `final` is formed before any is computed."""
    body = _judge_survivor_src()
    final_at = body.index("final = ")
    assert body.index("resampling_persisted_fields(") > final_at
    assert body.index("_kc4_seed = ") > body.index("kc4 = rs.kc4_verdict(")


def test_wiring_hold_route_row_carries_the_interval():
    from adaptive_apex.research import hold_route as hr
    rng = random.Random(3)
    vals = [rng.gauss(0.0006, 0.01) for _ in range(400)]
    row = hr.judge_hold(vals[:200], vals[200:], effective_trials=2,
                        trial_sr_variance=0.1, seed=1, round_trip_cost=0.001)
    si = row["resampling"]["sharpe_interval"]
    assert si["sharpe_lo"] < si["sharpe"] < si["sharpe_hi"]
    assert "unmeasured" in row["resampling"]["trade_sequence"]
    assert row["final_pass"] == (row["judgement"] == "PASSED")


def test_wiring_kc4_reruns_every_row_because_the_band_is_a_floor():
    """Gate G3(a) measured the SPA p's seed spread at 1.34x the binomial se
    (omega is estimated from the same draws), so the band cannot choose which
    KC4 rows to rerun: the record reruns every row, at KC4's own rule."""
    body = _judge_survivor_src()
    call = body[body.index("_kc4_seed = _prs.seed_stability("):]
    call = call[:call.index(".as_record()")]
    assert "always=True" in call and "inclusive=True" in call
    assert "seed=_s" in call and "rs.KC4_RESAMPLES" in call


def test_cl1309_always_reruns_a_clear_p():
    PR = _pr()
    st = PR.seed_stability(0.001, draws=10_000, line=0.05, base_seed=1,
                           rerun=lambda s: 0.001, always=True)
    assert st.reran and st.flips is False and len(st.p_values) == PR.RERUN_SEEDS


def test_cl1309_inclusive_reads_kc4s_own_rule_at_the_line():
    PR = _pr()
    st = PR.seed_stability(0.05, draws=10_000, line=0.05, base_seed=1,
                           rerun=lambda s: 0.0501, inclusive=True)
    assert st.verdicts == (False,) * PR.RERUN_SEEDS and st.flips is True


# ---------------------------------------------------------------- CL-1695
def _screen_result(p, draws=999):
    from adaptive_apex.research import screen_core as SC
    cal = SC.CalibratedResult(statistic=1.0, p_value=p, draws=draws,
                              floor=1 / (draws + 1), null_model="block", seed=7)
    return SC, cal, None


def test_cl1695_plant_a_marginal_screen_p_says_it_could_cross():
    """RED on HEAD: the screen's summary carried the p and no Monte Carlo band,
    so a look admitted at p 0.049 of 999 draws read like one at 0.001."""
    SC, cal, _ = _screen_result(0.049)
    band = cal.band(SC.FALSE_PASS_LEVEL)
    assert band.straddles
    assert band.se == pytest.approx(math.sqrt(0.049 * 0.951 / 999))


def test_cl1695_twin_a_clear_screen_p_does_not_straddle():
    SC, cal, _ = _screen_result(0.002)
    assert not cal.band(SC.FALSE_PASS_LEVEL).straddles


def test_cl1695_summary_clause_keeps_the_parsers_whole():
    """The band clause carries neither verdict phrase and leaves `p=` first."""
    from adaptive_apex.research import screen_core as SC
    from adaptive_apex.research.look_ledger import p_from_summary
    _, cal, _ = _screen_result(0.049)
    clause = cal.band_clause(SC.FALSE_PASS_LEVEL)
    assert "edge present" not in clause and "edge absent" not in clause
    assert "straddles" in clause and "0.013" in clause
    assert p_from_summary("p=0.0490 " + clause) == pytest.approx(0.049)
