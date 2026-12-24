"""The five measurement methods built 2026-08-21.

**THE FAILURE MODE THIS FILE IS WRITTEN AGAINST.** A measurement module is
almost all arithmetic, and arithmetic tests pass against a function that
ignores its inputs. So every claim below is checked by VARYING the input and
asserting the output moves in the direction the method's own literature says
it should — a function returning a constant fails every test here.

**AND EVERY REFUSAL IS EXERCISED.** Each module refuses to answer where the
answer would be a guess. Those branches carry the honesty of the whole thing,
so each is fired rather than trusted.
"""

from __future__ import annotations

import math

import pytest

from adaptive_apex.research import (
    implementation_shortfall as isf,
    pbo as pbo_mod,
    regime_performance as rp,
    return_shape as rs,
    walk_forward as wf,
)


# ═══════════════════════════════════════════════════ return shape

def test_the_bias_correction_moves_skew_away_from_zero():
    """**THE RESEARCH FINDING, PINNED.** g1 is biased toward zero in small
    samples, which under-reports asymmetry — the flattering direction on the
    one measure whose job is to refuse flattery."""
    xs = [0.01] * 20 + [-0.30]
    shape = rs.measure(xs)
    assert shape.skew_g1_raw is not None
    assert abs(shape.skew_g1_corrected) > abs(shape.skew_g1_raw), (
        "the correction did not increase the magnitude — G1 is not being "
        "applied and small samples will under-report tail risk")
    # And the correction shrinks toward 1.0 as n grows.
    small = math.sqrt(10 * 9) / 8
    large = math.sqrt(500 * 499) / 498
    assert small > large > 1.0


def test_a_negatively_skewed_payoff_is_identified():
    """Wins often, loses enormously — dimension 7's exact subject."""
    shape = rs.measure([0.01] * 40 + [-0.50])
    assert shape.negatively_skewed is True
    assert shape.skew_g1_corrected < 0


def test_a_positively_skewed_payoff_is_not_flagged():
    """The negative control. A method flagging everything catches nothing."""
    shape = rs.measure([-0.01] * 40 + [0.50])
    assert shape.negatively_skewed is False
    assert shape.skew_g1_corrected > 0


def test_an_unmeasurable_shape_is_none_and_never_zero():
    """Zero is the skew of a SYMMETRIC distribution. Returning it for an
    unmeasurable sample reports a measured absence of tail risk."""
    tiny = rs.measure([0.01, 0.02, -0.01])
    assert tiny.skew_g1_corrected is None
    assert "below the floor" in tiny.unmeasurable_reason

    flat = rs.measure([0.01] * 50)
    assert flat.skew_g1_corrected is None
    assert "no dispersion" in flat.unmeasurable_reason


def test_low_confidence_is_reported_below_the_cited_threshold():
    assert rs.measure([0.01, -0.02] * 10).low_confidence is True
    assert rs.measure([0.01, -0.02] * 60).low_confidence is False


def test_the_worst_observation_share_is_reported_alongside_skew():
    """**The half no column asks for.** Skew is one number over the whole
    distribution and can be dragged by a single point; this answers the
    question a practitioner actually asks."""
    shape = rs.measure([0.01] * 30 + [-0.02, -0.90])
    assert shape.worst == pytest.approx(-0.90)
    assert shape.worst_share > 0.9


def test_an_empty_series_is_refused():
    with pytest.raises(rs.ReturnShapeMisuse, match="absence"):
        rs.measure([])


# ═══════════════════════════════════════════════════ walk-forward

def _dev(n=600):
    return list(range(n))


def test_the_plan_reports_all_five_reproducibility_facts():
    """The literature is specific about REPORTING: steps, window lengths,
    purge, embargo, anchored-or-rolling. A "5-fold walk-forward" is not
    reproducible."""
    plan = wf.plan(_dev(), steps=5, anchored=True, purge=5, embargo=3)
    text = plan.summary()
    assert "5 steps" in text and "ANCHORED" in text
    assert "purge=5" in text and "embargo=3" in text
    assert "train~" in text and "test~" in text


def test_anchored_grows_the_training_window_and_rolling_does_not():
    anchored = wf.plan(_dev(), steps=5, anchored=True)
    rolling = wf.plan(_dev(), steps=5, anchored=False)
    a_sizes = [len(f.train) for f in anchored.folds]
    r_sizes = [len(f.train) for f in rolling.folds]
    assert a_sizes == sorted(a_sizes) and a_sizes[-1] > a_sizes[0]
    assert max(r_sizes) - min(r_sizes) <= 1, "the rolling window grew"


def test_a_purge_removes_training_rows_adjacent_to_the_test_window():
    without = wf.plan(_dev(), steps=4, purge=0)
    with_purge = wf.plan(_dev(), steps=4, purge=20)
    assert len(with_purge.folds[0].train) < len(without.folds[0].train)
    # And train must never overlap test.
    for fold in with_purge.folds:
        assert not (set(fold.train) & set(fold.test))


def test_an_embargo_moves_the_test_window_forward():
    """Purge and embargo are DIFFERENT things and conflating them is the
    standard error: purge trims training, embargo shifts testing."""
    plain = wf.plan(_dev(), steps=4, embargo=0)
    embargoed = wf.plan(_dev(), steps=4, embargo=25)
    assert embargoed.folds[0].test[0] > plain.folds[0].test[0]


def test_zero_purge_and_embargo_are_reported_as_a_choice():
    plan = wf.plan(_dev(), steps=4)
    assert any("BOTH ZERO" in n for n in plan.notes)
    assert not any("BOTH ZERO" in n
                   for n in wf.plan(_dev(), steps=4, purge=5).notes)


def test_thin_folds_are_reported_and_never_resized():
    """holdout.py's rule: adjusting a split because a result is thin is the
    overfitting mechanism the split exists to prevent."""
    plan = wf.plan(list(range(40)), steps=4)
    assert plan.thin_folds
    assert any("never resized" in n for n in plan.notes)
    assert plan.steps == 4, "the step count was reduced to fit the data"


def test_a_single_split_is_refused_as_not_a_walk():
    with pytest.raises(wf.WalkForwardMisuse, match="not a walk"):
        wf.plan(_dev(), steps=1)


def test_too_few_rows_reports_the_shortfall_rather_than_shrinking():
    with pytest.raises(wf.WalkForwardMisuse, match="report the shortfall"):
        wf.plan([1, 2, 3], steps=5)


def test_comparing_windows_is_a_diagnostic_about_the_market():
    """**The finding worth having**: if rolling beats anchored, stale data is
    hurting the fit and the regime has shifted."""
    rolling_better = wf.compare_windows(
        _dev(), lambda p: 2.0 if not p.anchored else 1.0)
    assert rolling_better.rolling_advantage > 0
    assert "regime has shifted" in rolling_better.verdict

    anchored_better = wf.compare_windows(
        _dev(), lambda p: 2.0 if p.anchored else 1.0)
    assert "regime-stable" in anchored_better.verdict

    identical = wf.compare_windows(_dev(), lambda p: 1.0)
    assert "cannot distinguish" in identical.verdict


# ═══════════════════════════════════════════════════════════ PBO

def _overfit_trials(n_trials=8, n=64):
    """Pure noise: no configuration has real edge, so selecting the
    in-sample best must fail out of sample."""
    trials = []
    for k in range(n_trials):
        # Deterministic pseudo-noise — no RNG, on the standing rule.
        trials.append([math.sin(i * (k + 1) * 0.7) * 0.01 for i in range(n)])
    return trials


def test_the_paper_parameter_is_the_default():
    """S=16 forms 12,780 combinations. S=4 gives six splits — a coin toss
    reported as a probability."""
    assert pbo_mod.DEFAULT_GROUPS == 16


def test_pbo_reports_four_statistics_not_one():
    """CSCV yields probability of overfit, performance degradation,
    probability of loss and stochastic dominance. Reporting PBO alone
    discards three-quarters of the procedure's output."""
    r = pbo_mod.compute(_overfit_trials(), groups=8)
    assert 0.0 <= r.pbo <= 1.0
    assert isinstance(r.performance_degradation, float)
    assert 0.0 <= r.probability_of_loss <= 1.0
    # CL-775 (2026-11-18): the fourth statistic is the paper's own
    # dominance over the distributions; the median-comparison field this line
    # asserted before was the sign of the degradation and is retired.
    assert isinstance(r.first_order_dominance, bool)
    assert isinstance(r.second_order_dominance, bool)
    text = r.summary()
    for fragment in ("PBO=", "degradation=", "P(loss)=", "splits"):
        assert fragment in text


def test_the_splits_are_enumerated_so_the_result_needs_no_seed():
    """Every symmetric partition exactly once — which is what makes this
    reproducible in an estate that forbids unseeded randomness."""
    trials = _overfit_trials()
    a = pbo_mod.compute(trials, groups=8)
    b = pbo_mod.compute(trials, groups=8)
    assert a.pbo == b.pbo and a.logits == b.logits
    assert a.splits == math.comb(8, 4)


def test_sharpe_is_the_default_performance_measure():
    """The paper's own measure. A mean-return default would rank
    configurations by return while ignoring the risk taken to get it."""
    flat = pbo_mod.sharpe([0.01] * 10)
    assert flat == 0.0, "zero variance must not raise mid-run"
    assert pbo_mod.sharpe([0.02, 0.01, 0.03]) > 0
    assert pbo_mod.sharpe([-0.02, -0.01, -0.03]) < 0


def test_a_genuinely_dominant_configuration_is_not_reported_as_overfit():
    """The negative control. A procedure reporting everything as overfit
    catches nothing — one trial has real, persistent edge here."""
    trials = _overfit_trials(n_trials=6)
    # **NOT a constant series.** A first draft used `[0.02] * 64` and the
    # control FAILED at PBO 1.0 — correctly. A constant return has zero
    # variance and therefore zero Sharpe, so it never wins in sample. That is
    # the paper's measure doing its job: a flat line is not a good strategy
    # under risk adjustment, however positive its mean. The dominant trial
    # needs real dispersion around a positive drift.
    trials.append([0.02 + math.sin(i * 0.9) * 0.002 for i in range(64)])
    r = pbo_mod.compute(trials, groups=8)
    assert r.pbo < 0.5 and r.overfit is False
    # CL-775: this line asserted the retired `stochastic_dominance is True`,
    # which was exactly `performance_degradation > 0`; the same fact, read
    # from the field that carries it.
    assert r.performance_degradation > 0


def test_a_single_trial_is_refused_rather_than_answered_with_zero():
    """With one configuration there was no SELECTION to overfit."""
    with pytest.raises(pbo_mod.PBOMisuse, match="no SELECTION"):
        pbo_mod.compute([[0.01] * 32])


def test_trials_of_differing_lengths_are_refused():
    with pytest.raises(pbo_mod.PBOMisuse, match="differing lengths"):
        pbo_mod.compute([[0.01] * 32, [0.01] * 16])


def test_an_odd_group_count_is_refused():
    with pytest.raises(pbo_mod.PBOMisuse, match="even"):
        pbo_mod.compute(_overfit_trials(), groups=7)


def test_too_few_splits_carries_a_warning():
    r = pbo_mod.compute(_overfit_trials(), groups=4)
    assert any("coin toss" in n for n in r.notes)
    assert not any("coin toss" in n
                   for n in pbo_mod.compute(_overfit_trials(), groups=8).notes)


# ═══════════════════════════════════ implementation shortfall

def _order(**kw):
    base = dict(decision_price=100.0, arrival_price=100.0,
                average_fill_price=100.0, intended_quantity=1000.0,
                filled_quantity=1000.0, final_price=100.0,
                explicit_cost_bps=5.0, modelled_cost_bps=5.0,
                side="buy")   # F289 / CL-1234: a shortfall carries its order's side
    base.update(kw)
    return isf.measure(**base)


def test_the_four_components_are_separated():
    """Perold: IS = delay + explicit + implicit + opportunity. A
    gross-minus-net subtraction gives one number and hides which."""
    s = _order(arrival_price=100.5, average_fill_price=101.0,
               filled_quantity=800.0, final_price=102.0)
    assert s.delay_bps > 0        # price moved before arrival
    assert s.implicit_bps > 0     # and again between arrival and fill
    assert s.explicit_bps > 0
    assert s.opportunity_bps > 0  # and the miss cost something
    assert s.total_bps == pytest.approx(
        s.delay_bps + s.implicit_bps + s.explicit_bps + s.opportunity_bps)


def test_the_opportunity_cost_of_an_unfilled_order_is_visible():
    """**THE COMPONENT A SUBTRACTION CANNOT SEE.** Half-filled while the
    price ran away reports as CHEAP on a gross-minus-net gap, because that
    gap is computed over filled quantity."""
    half = _order(filled_quantity=500.0, final_price=110.0)
    assert half.opportunity_bps > 400, "the miss was not priced"
    assert half.fill_rate == pytest.approx(0.5)
    # Nothing filled at all: the shortfall is ENTIRELY opportunity.
    none = isf.measure(
        decision_price=100.0, arrival_price=100.0, average_fill_price=None,
        intended_quantity=1000.0, filled_quantity=0.0, final_price=110.0,
        explicit_cost_bps=5.0, modelled_cost_bps=5.0, side="buy")
    assert none.implicit_bps == 0.0 and none.explicit_bps == 0.0
    assert none.opportunity_bps == pytest.approx(1000.0)


def test_a_perfect_execution_costs_only_its_commission():
    """The negative control: everything filled instantly at the decision
    price leaves explicit cost alone."""
    s = _order()
    assert s.delay_bps == 0.0 and s.implicit_bps == 0.0
    assert s.opportunity_bps == 0.0
    assert s.total_bps == pytest.approx(5.0)


def test_the_model_error_says_which_direction_the_model_was_wrong():
    optimistic = _order(average_fill_price=101.0, modelled_cost_bps=5.0)
    assert optimistic.model_error_bps > 0
    pessimistic = _order(modelled_cost_bps=200.0)
    assert pessimistic.model_error_bps < 0


def test_market_adjustment_is_unavailable_rather_than_silently_unadjusted():
    """Returning the unadjusted number under an adjusted name is the error."""
    plain = _order(final_price=110.0, filled_quantity=500.0)
    assert plain.market_adjusted_total_bps is None
    assert "UNAVAILABLE" in plain.summary()

    adjusted = _order(final_price=110.0, filled_quantity=500.0,
                      benchmark_return=0.05)
    assert adjusted.market_adjusted_total_bps < adjusted.total_bps


def test_the_unanswerable_is_refused():
    with pytest.raises(isf.ShortfallMisuse, match="positive"):
        _order(decision_price=0.0)
    with pytest.raises(isf.ShortfallMisuse, match="no intended quantity"):
        _order(intended_quantity=0.0)
    with pytest.raises(isf.ShortfallMisuse, match="data fault"):
        _order(filled_quantity=2000.0)
    with pytest.raises(isf.ShortfallMisuse, match="free execution"):
        isf.measure(
            decision_price=100.0, arrival_price=100.0, average_fill_price=None,
            intended_quantity=100.0, filled_quantity=50.0, final_price=100.0,
            explicit_cost_bps=1.0, modelled_cost_bps=1.0, side="buy")


# ═══════════════════════════════════════════ regime-conditional

def _regimes():
    return {"HIGH_VOL": [0.03, -0.01] * 20,
            "LOW_VOL": [0.001] * 40,
            "TREND": [0.02] * 40}


def test_splitting_by_regime_reports_the_multiplicity_it_creates():
    """**THE RESEARCH FINDING.** Every regime split is another test. A
    conditional table without its trial count is a menu of opportunities to
    find something."""
    b = rp.breakdown(_regimes(), declared_in_real_time=True)
    assert b.implied_trials == 3
    assert any("MULTIPLICITY" in n for n in b.notes)
    assert any("same k KC4" in n for n in b.notes)
    assert "consumed 3 comparisons" in b.summary()


def test_detectability_must_be_stated_and_is_not_defaulted():
    """Dimension 6 asks TWO things. Hindsight labels answer conditionality
    and silently fail detectability, and the two support opposite
    conclusions."""
    with pytest.raises(TypeError):
        rp.breakdown(_regimes())          # no default — the call fails

    hindsight = rp.breakdown(_regimes(), declared_in_real_time=False)
    assert any("HINDSIGHT" in n for n in hindsight.notes)
    assert "detectability NOT" in hindsight.summary()

    live = rp.breakdown(_regimes(), declared_in_real_time=True)
    assert "IN REAL TIME" in live.summary()


def test_thin_regimes_are_labelled_and_never_merged():
    """Merging a small regime into a neighbour is how regime dependence
    disappears from a report."""
    b = rp.breakdown({**_regimes(), "CRISIS": [0.10, -0.20]},
                     declared_in_real_time=True)
    assert "CRISIS" in b.thin_regimes
    assert b.implied_trials == 4, "the thin regime was merged away"
    assert any("never merged" in n for n in b.notes)


def test_the_spread_says_whether_regime_mattered_at_all():
    """Near-zero spread is a RESULT — the split found nothing — and must not
    read as a failure to measure."""
    flat = rp.breakdown({"A": [0.01] * 40, "B": [0.01] * 40},
                        declared_in_real_time=True)
    assert flat.spread == pytest.approx(0.0)
    varied = rp.breakdown(_regimes(), declared_in_real_time=True)
    assert varied.spread > 0


def test_each_slice_carries_its_own_shape():
    """A regime can have the same mean and a completely different payoff."""
    b = rp.breakdown({"A": [0.01] * 40 + [-0.50],
                      "B": [-0.01] * 40 + [0.50]},
                     declared_in_real_time=True)
    by_regime = {s.regime: s for s in b.slices}
    assert by_regime["A"].shape.negatively_skewed is True
    assert by_regime["B"].shape.negatively_skewed is False


def test_an_empty_split_is_refused():
    """'Nobody looked' must not report the same as 'works everywhere'."""
    with pytest.raises(rp.RegimePerformanceMisuse, match="nobody looked"):
        rp.breakdown({}, declared_in_real_time=True)


# ═══════════════════════════════════════════════════ determinism

def test_none_of_the_five_reads_a_clock_or_randomises():
    import inspect

    for mod in (rs, wf, pbo_mod, isf, rp):
        src = inspect.getsource(mod)
        for forbidden in ("time.time", "datetime.now", "utcnow",
                          "random.", "np.random"):
            assert forbidden not in src, f"{forbidden} in {mod.__name__}"


def test_the_thin_threshold_agrees_across_the_modules():
    """Three modules report thinness. Two different floors would let a fold
    be thin and its regime slice not be, on the same data."""
    assert wf.MIN_FOLD_ROWS == rp.MIN_SLICE_ROWS == 30
