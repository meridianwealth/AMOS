"""The Deflated Sharpe Ratio, the cross-asset loop, and paper-fill shortfall.

The three that closed on 2026-08-21. Each was previously recorded as blocked;
one of those classifications was wrong and this file pins the correction.
"""

from __future__ import annotations

import math

import pytest

from adaptive_apex.research import deflated_sharpe as ds
from adaptive_apex.research import implementation_shortfall as isf
from adaptive_apex.research import measurement_runner as mr
from adaptive_apex.research.evidence_collector import (
    EvidenceCollector, EvidenceMisuse)


def _dated(seed, n=200, jitter=0.0):
    return {i: math.sin(i * seed) + jitter * i for i in range(n)}


# ═══════════════════════════════ the inverse Normal, against known values

def test_the_inverse_normal_matches_published_quantiles():
    """Closed-form rather than a library call, so the result cannot move with
    a SciPy version — which means it has to be checked against known values."""
    assert ds._norm_ppf(0.975) == pytest.approx(1.959964, abs=1e-5)
    assert ds._norm_ppf(0.95) == pytest.approx(1.644854, abs=1e-5)
    assert ds._norm_ppf(0.5) == pytest.approx(0.0, abs=1e-9)
    assert ds._norm_ppf(0.025) == pytest.approx(-1.959964, abs=1e-5)


def test_the_euler_mascheroni_constant_is_the_cited_value():
    assert ds.EULER_MASCHERONI == pytest.approx(0.5772156649, abs=1e-9)


# ═══════════════════════════════════ expected maximum Sharpe

def test_the_multiplicity_bar_rises_with_the_trial_count():
    """**Equation 1's whole purpose.** The more you try, the higher the best
    result must be before it means anything."""
    bars = [ds.expected_max_sharpe(trials=n, trial_sr_variance=0.25)
            for n in (2, 10, 45, 244)]
    assert bars == sorted(bars)
    assert bars[0] < bars[-1]


def test_the_bar_rises_with_the_dispersion_of_the_trials():
    """A set of wildly differing configurations produces a higher lucky
    maximum than a set that all behave alike."""
    tight = ds.expected_max_sharpe(trials=50, trial_sr_variance=0.01)
    wide = ds.expected_max_sharpe(trials=50, trial_sr_variance=1.0)
    assert wide > tight


def test_a_single_trial_deflates_against_nothing_and_is_refused():
    """With one trial there was no selection, so DSR reduces to PSR and
    reporting it as deflated would claim a correction never applied."""
    with pytest.raises(ds.DeflatedSharpeMisuse, match="deflates against nothing"):
        ds.expected_max_sharpe(trials=1, trial_sr_variance=0.25)


# ═══════════════════════════════════════ PSR and the moments

def test_negative_skew_and_fat_tails_lower_the_probability():
    """The correction the PSR exists for: the same Sharpe means less when the
    payoff is asymmetric and fat-tailed."""
    normal = ds.probabilistic_sharpe(sharpe=0.15, threshold=0.0,
                                     observations=250, skewness=0.0,
                                     kurtosis=3.0)
    ugly = ds.probabilistic_sharpe(sharpe=0.15, threshold=0.0,
                                   observations=250, skewness=-1.5,
                                   kurtosis=9.0)
    assert ugly < normal


def test_a_longer_sample_raises_the_probability_at_the_same_sharpe():
    short = ds.probabilistic_sharpe(sharpe=0.15, threshold=0.0,
                                    observations=60, skewness=0.0,
                                    kurtosis=3.0)
    long = ds.probabilistic_sharpe(sharpe=0.15, threshold=0.0,
                                   observations=2000, skewness=0.0,
                                   kurtosis=3.0)
    assert long > short


def test_an_inconsistent_moment_set_is_refused_not_reported():
    """A negative variance term would produce a probability with no meaning."""
    with pytest.raises(ds.DeflatedSharpeMisuse, match="not positive"):
        ds.probabilistic_sharpe(sharpe=5.0, threshold=0.0, observations=100,
                                skewness=3.0, kurtosis=1.0)


# ═══════════════════════════════════════════════════════ DSR

def test_dsr_is_never_above_psr_because_the_threshold_only_rises():
    """DSR is PSR measured against a HIGHER bar. If it ever exceeded PSR the
    deflation would be inflating."""
    r = ds.deflate(sharpe=0.20, observations=500, skewness=-0.2,
                   kurtosis=1.0, trials=50, trial_sr_variance=0.04,
                   kurtosis_is_excess=True)
    assert r.deflated_sharpe <= r.probabilistic_sharpe
    assert r.expected_max_sr > 0


def test_more_trials_make_the_same_sharpe_less_significant():
    """**The point of the statistic.** The same result, found after more
    searching, means less."""
    few = ds.deflate(sharpe=0.20, observations=500, skewness=0.0,
                     kurtosis=0.0, trials=5, trial_sr_variance=0.04,
                     kurtosis_is_excess=True)
    many = ds.deflate(sharpe=0.20, observations=500, skewness=0.0,
                      kurtosis=0.0, trials=500, trial_sr_variance=0.04,
                      kurtosis_is_excess=True)
    assert many.deflated_sharpe < few.deflated_sharpe
    assert many.multiplicity_cost > few.multiplicity_cost


def test_the_kurtosis_convention_must_be_stated():
    """**The formula takes NON-EXCESS kurtosis; `return_shape` reports
    EXCESS.** Getting it wrong shifts the denominator by 3.0 and changes the
    answer silently, so the caller states which it holds."""
    with pytest.raises(TypeError):
        ds.deflate(sharpe=0.2, observations=500, skewness=0.0, kurtosis=0.0,
                   trials=10, trial_sr_variance=0.04)   # no convention given

    as_excess = ds.deflate(sharpe=0.2, observations=500, skewness=0.0,
                           kurtosis=0.0, trials=10, trial_sr_variance=0.04,
                           kurtosis_is_excess=True)
    as_raw = ds.deflate(sharpe=0.2, observations=500, skewness=0.0,
                        kurtosis=0.0, trials=10, trial_sr_variance=0.04,
                        kurtosis_is_excess=False)
    assert as_excess.kurtosis == 3.0 and as_raw.kurtosis == 0.0
    assert as_excess.deflated_sharpe != as_raw.deflated_sharpe


def test_the_threshold_is_reported_not_just_the_verdict():
    """A probability alone hides whether k did any work — a DSR of 0.99 at
    N=2 and at N=500 are different findings."""
    r = ds.deflate(sharpe=0.3, observations=1000, skewness=0.0, kurtosis=0.0,
                   trials=100, trial_sr_variance=0.04, kurtosis_is_excess=True)
    assert "E[max SR]=" in r.summary() and "N=100" in r.summary()


def test_correlated_trials_are_worth_fewer_than_their_count():
    """The paper's Appendix 3 case. A sweep over 45 correlated settings is
    not 45 independent trials, and passing 45 would OVER-deflate."""
    clones = {f"c{i}": _dated(0.7, jitter=i * 1e-9) for i in range(6)}
    independent = {f"c{i}": _dated(0.7 * (i + 1)) for i in range(6)}
    assert ds.effective_trials(clones) < ds.effective_trials(independent)
    assert ds.effective_trials(clones) < 6.0


# ═════════════════════════════════ the cross-asset loop

def test_recording_assets_unblocks_kc5():
    """KC5 asks for a majority across a universe. A run that covered one
    asset cannot answer it — and the fix is to run per-asset, not to weaken
    the criterion."""
    c = EvidenceCollector(strategy_id="X", run_id="r")
    for asset, seed in (("A", 0.7), ("B", 0.31), ("C", 1.1)):
        c.record_asset(asset=asset, cleared_kc1=(asset != "C"),
                       returns=_dated(seed), history_length=2000)
    assert c.asset_count == 3
    result = mr.run(c.to_output())
    assert "kc5_cross_asset" in result.measured
    assert "KC5" in result.measured["kc5_cross_asset"]


def test_an_asset_cannot_vote_twice():
    c = EvidenceCollector(strategy_id="X", run_id="r")
    c.record_asset(asset="A", cleared_kc1=True, returns=_dated(0.7))
    with pytest.raises(EvidenceMisuse, match="vote twice"):
        c.record_asset(asset="A", cleared_kc1=False, returns=_dated(0.31))


def test_a_bare_sequence_of_returns_is_refused():
    """A positional alignment pairs different calendar days across venues and
    flatters the correlation — measured at 0.449 where the truth was 0.619."""
    c = EvidenceCollector(strategy_id="X", run_id="r")
    with pytest.raises(EvidenceMisuse, match="date-keyed"):
        c.record_asset(asset="A", cleared_kc1=True, returns=[0.01, 0.02])


def test_history_lengths_reach_the_comparability_warning():
    c = EvidenceCollector(strategy_id="X", run_id="r")
    for asset, seed, span in (("A", 0.7, 4000), ("B", 0.31, 800),
                              ("C", 1.1, 900)):
        c.record_asset(asset=asset, cleared_kc1=(asset != "C"),
                       returns=_dated(seed), history_length=span)
    out = c.to_output()
    assert out.asset_history_lengths == {"A": 4000, "B": 800, "C": 900}


# ═══════════════════════════ paper-fill implementation shortfall

class _Fill:
    def __init__(self, reference_price, price, quantity):
        self.reference_price = reference_price
        self.price = price
        self.quantity = quantity
        self.side = "buy"   # F289 / CL-1234: `SimulatedFill.side`, read by the measure


def test_a_simulated_fill_is_measurable_and_carries_its_caveats():
    """**Two of four components are honest on paper and two are not**, and
    reporting this without saying which would be the same class of error as
    'fully backtested'."""
    shortfall, caveats = isf.from_simulated_fill(
        _Fill(reference_price=100.0, price=100.5, quantity=800.0),
        intended_quantity=1000.0, final_price=110.0, modelled_cost_bps=5.0,
        explicit_cost_bps=5.0)
    assert shortfall.opportunity_bps > 0     # honest
    assert shortfall.explicit_bps > 0        # honest
    assert shortfall.delay_bps == 0.0        # artefact, by construction
    assert caveats and "SIMULATED FILL" in caveats[0]
    assert "structurally zero" in caveats[0]


def test_the_artefact_components_are_named_so_a_reader_can_discount_them():
    assert isf.SIMULATION_ARTEFACTS == ("delay_bps", "implicit_bps")


def test_an_entirely_unfilled_paper_order_is_all_opportunity_cost():
    shortfall, _ = isf.from_simulated_fill(
        _Fill(reference_price=100.0, price=100.0, quantity=0.0),
        intended_quantity=1000.0, final_price=110.0, modelled_cost_bps=5.0)
    assert shortfall.implicit_bps == 0.0 and shortfall.explicit_bps == 0.0
    assert shortfall.opportunity_bps == pytest.approx(1000.0)


# ═══════════════════════════════════════════════════ determinism

def test_the_new_modules_read_no_clock():
    import inspect

    src = inspect.getsource(ds)
    for forbidden in ("time.time", "datetime.now", "utcnow", "random."):
        assert forbidden not in src


def test_two_deflations_over_the_same_inputs_agree():
    kw = dict(sharpe=0.2, observations=500, skewness=-0.1, kurtosis=1.0,
              trials=45, trial_sr_variance=0.04, kurtosis_is_excess=True)
    assert ds.deflate(**kw) == ds.deflate(**kw)
