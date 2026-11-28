"""The fitted estimator (R-EST-6) and R-EST-3's selection diagnostic.

Two kinds of test, and the split is deliberate:

* Tests on the RECORDED fit run always — `runtime/regime_parameters.py` is
  data, so the result is auditable without statsmodels installed.
* Tests that RE-RUN the fit skip when statsmodels is absent, which it is in
  the repo environment. A skip is not a pass, and
  `test_the_fit_refuses_rather_than_degrading` pins what happens instead.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from adaptive_apex.research.regime_fit import (
    DEFAULT_SEARCH_REPS,
    MIN_DIAGONAL,
    MIN_SD_RATIO,
    MIN_SMOOTHED_MASS,
    MIN_WINDOW_BARS,
    FitDependencyMissing,
    RegimeFitOutcome,
    evaluate_conjuncts,
    fit_specification,
    log_returns,
    select_state_count,
)
from adaptive_apex.runtime.parameter_store import (
    ParameterSetAbsent,
    ParameterStore,
)
from adaptive_apex.runtime.regime_parameters import (
    BTC_DAILY_DIAGNOSTIC,
    BTC_DAILY_REGIME_PARAMETERS,
    FIT_INPUT_SPAN_END,
    FIT_SEED,
    default_store,
)

REPO = Path(__file__).resolve().parents[1]
BTC_1D = REPO / "data" / "markets" / "real" / "BTCUSDT_BINANCE_1d.jsonl"

try:                                          # noqa: SIM105
    import statsmodels  # noqa: F401
    HAVE_STATSMODELS = True
except ImportError:
    HAVE_STATSMODELS = False

needs_statsmodels = pytest.mark.skipif(
    not HAVE_STATSMODELS,
    reason="statsmodels is not installed in this environment; the recorded "
           "fit is still audited by the tests above")


def _outcome(k, **kw) -> RegimeFitOutcome:
    base = dict(k_regimes=k, converged=True, llf=100.0, aic=-190.0,
                bic=-180.0, hqic=-185.0, nobs=1236,
                smoothed_mass=tuple([1.0 / k] * k),
                diagonal=tuple([0.9] * k),
                state_means=tuple([0.001 * i for i in range(k)]),
                state_sds=tuple([0.01 * (i + 1) for i in range(k)]),
                seed=FIT_SEED, search_reps=DEFAULT_SEARCH_REPS)
    base.update(kw)
    return RegimeFitOutcome(**base)


# ═══════════════ returns, not levels


def test_the_observable_is_returns_not_levels():
    """Ruled. Levels fail to converge where returns succeed, and the
    Markov-switching literature takes a return series as the observable."""
    closes = [100.0, 101.0, 99.0]
    rets = log_returns(closes)
    assert len(rets) == len(closes) - 1
    assert rets[0] == pytest.approx(math.log(101.0 / 100.0))
    assert BTC_DAILY_REGIME_PARAMETERS.parameters["observable"] == \
        "log returns of daily close"


def test_a_non_positive_close_is_refused_rather_than_substituted():
    with pytest.raises(ValueError, match="invent an observation"):
        log_returns([100.0, 0.0])


# ═══════════════ R-EST-3's conjuncts, on the recorded fit


def test_the_diagnostic_selected_two_states():
    assert BTC_DAILY_DIAGNOSTIC.selected == 2
    assert BTC_DAILY_REGIME_PARAMETERS.parameters["k_regimes"] == 2


def test_every_conjunct_records_its_value_and_its_verdict():
    """A conclusion without its inputs can only be re-run, not re-examined."""
    names = [c[0] for c in BTC_DAILY_DIAGNOSTIC.criteria]
    assert names == ["information_criteria", "state_occupancy",
                     "transition_persistence", "economic_separation"]
    for name, value, _passed in BTC_DAILY_DIAGNOSTIC.criteria:
        assert isinstance(value, dict) and value, name


def test_the_two_failing_conjuncts_are_the_ones_recorded_as_failing():
    """Conjunct 1 (BIC preferred two) and conjunct 3 (weakest diagonal
    0.4885, expected duration 2.0 bars)."""
    verdicts = {c[0]: c[2] for c in BTC_DAILY_DIAGNOSTIC.criteria}
    assert verdicts == {"information_criteria": False,
                        "state_occupancy": True,
                        "transition_persistence": False,
                        "economic_separation": True}

    ic = {c[0]: c[1] for c in BTC_DAILY_DIAGNOSTIC.criteria}["information_criteria"]
    assert ic["aic"]["three"] < ic["aic"]["two"]        # AIC favoured three
    assert ic["hqic"]["three"] < ic["hqic"]["two"]      # HQIC favoured three
    assert ic["bic"]["three"] > ic["bic"]["two"]        # BIC did not


def test_three_states_needs_all_four_and_two_is_the_fallback():
    two, three = _outcome(2), _outcome(3)
    # All four hold when the three-state fit dominates on every criterion.
    three_good = _outcome(3, aic=-200.0, bic=-195.0, hqic=-198.0)
    assert select_state_count(evaluate_conjuncts(two, three_good)) == 3

    # One failure is enough to fall back.
    three_bad_bic = _outcome(3, aic=-200.0, bic=-170.0, hqic=-198.0)
    assert select_state_count(evaluate_conjuncts(two, three_bad_bic)) == 2

    thin = _outcome(3, aic=-200.0, bic=-195.0, hqic=-198.0,
                    smoothed_mass=(0.004, 0.5, 0.496))
    assert select_state_count(evaluate_conjuncts(two, thin)) == 2

    fleeting = _outcome(3, aic=-200.0, bic=-195.0, hqic=-198.0,
                        diagonal=(0.9, 0.5, 0.9))
    assert select_state_count(evaluate_conjuncts(two, fleeting)) == 2

    flat = _outcome(3, aic=-200.0, bic=-195.0, hqic=-198.0,
                    state_sds=(0.01, 0.011, 0.012))
    assert select_state_count(evaluate_conjuncts(two, flat)) == 2


def test_non_convergence_is_a_diagnostic_outcome_not_an_exception():
    """**RULED.** ~70 of 850 financial series failed at default settings in
    one practitioner's report. A non-converged fit is recorded and fails its
    conjuncts; it is never crashed on and never silently retried."""
    two = _outcome(2)
    unconverged = _outcome(3, converged=False, aic=-999.0, bic=-999.0,
                           hqic=-999.0)

    conjuncts = evaluate_conjuncts(two, unconverged)
    ic = {c[0]: c for c in conjuncts}["information_criteria"]
    assert ic[1]["three_state_converged"] is False
    assert ic[2] is False, (
        "an unconverged optimum's likelihood is not a likelihood anyone can "
        "compare, so it must fail conjunct 1 regardless of its criteria")
    assert select_state_count(conjuncts) == 2


def test_conjunct_two_serves_both_over_specification_and_spurious_maxima():
    """**DOUBLE DUTY, RECORDED WITH ITS BASIS**, because it changes how a
    failure should be read: a near-empty state is over-specification OR a
    spurious maximum, and this conjunct does not distinguish them."""
    occupancy = {c[0]: c[1] for c in BTC_DAILY_DIAGNOSTIC.criteria}["state_occupancy"]
    assert "spurious convergence" in occupancy["also_detects"]

    conjuncts = evaluate_conjuncts(_outcome(2), _outcome(3))
    live = {c[0]: c[1] for c in conjuncts}["state_occupancy"]
    assert "mixing-proportion" in live["also_detects"]
    assert "Lagona" in live["also_detects"]


def test_conjunct_two_states_which_mass_it_measures():
    """The cited 1% is ambiguous between smoothed mass, filtered mass and
    Viterbi share. Smoothed mass is used and the choice is recorded."""
    occupancy = {c[0]: c[1] for c in BTC_DAILY_DIAGNOSTIC.criteria}["state_occupancy"]
    assert occupancy["measure"] == "mean smoothed marginal probability"
    assert occupancy["threshold"] == MIN_SMOOTHED_MASS == 0.01


# ═══════════════ the two proposed thresholds


def test_the_two_new_thresholds_are_the_proposed_values():
    """R-EST-3 names conjuncts 3 and 4 and gives no figures. Both are chosen
    a priori with bases stated in `regime_fit`, and are proposed rather than
    ratified."""
    assert MIN_DIAGONAL == 0.80        # expected duration 1/(1-0.8) = 5 bars
    assert MIN_SD_RATIO == 1.5         # ~33% position-size difference
    assert MIN_WINDOW_BARS == 250      # R-EST-5's floor, restated


def test_the_persistence_threshold_is_an_expected_duration_claim():
    persistence = {c[0]: c[1] for c in BTC_DAILY_DIAGNOSTIC.criteria}["transition_persistence"]
    for diagonal, duration in zip(persistence["diagonal"],
                                  persistence["expected_durations_bars"]):
        assert duration == pytest.approx(1.0 / (1.0 - diagonal), abs=0.05)


def test_separation_is_measured_on_volatility_and_means_are_reported_only():
    separation = {c[0]: c[1] for c in BTC_DAILY_DIAGNOSTIC.criteria}["economic_separation"]
    assert separation["sd_ratio"] == pytest.approx(6.029, abs=0.001)
    assert separation["state_means"]                     # recorded
    assert separation["threshold"] == MIN_SD_RATIO       # but gated on sd


# ═══════════════ the parameter-store envelope


def test_the_fit_emitted_the_full_envelope():
    p = BTC_DAILY_REGIME_PARAMETERS
    assert p.recorded_at and p.fit_input_span_end and p.effective_from
    assert p.effective_from_decided_by == "Hussain"
    assert p.effective_from_decision_basis
    assert p.state_count_diagnostic is BTC_DAILY_DIAGNOSTIC
    assert p.window_depth_bars == 1236 >= MIN_WINDOW_BARS
    assert p.rng_seed == FIT_SEED
    assert p.stated_gaps


def test_the_trusted_prefix_only_was_consumed():
    """R-TB-4 applied at the fit: 1237 of 1238 bars, the final one excluded
    because it had not closed when the file was written."""
    from adaptive_apex.series.provenance import load_provenance

    provenance = load_provenance(BTC_1D)
    p = BTC_DAILY_REGIME_PARAMETERS.parameters
    assert p["bars_consumed"] == provenance.trusted_bars == 1237
    assert p["bars_in_file"] == 1238
    assert p["bars_consumed"] < p["bars_in_file"]

    # And the fit's span end is the last CLOSED bar, not the file's last line.
    rows = [json.loads(line) for line in
            BTC_1D.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert FIT_INPUT_SPAN_END == rows[1236]["ts"]
    assert FIT_INPUT_SPAN_END < rows[1237]["ts"]


def test_the_stated_gaps_carry_the_effective_instruments_gap_and_the_fits_own():
    gaps = " ".join(BTC_DAILY_REGIME_PARAMETERS.stated_gaps)
    assert "Effective instruments ~1.1" in gaps
    assert "0.814" in gaps
    # And the fit's OWN limits, which are not R-EST-6's.
    assert "WOULD ITSELF FAIL CONJUNCT 3" in gaps
    assert "No out-of-sample period was held back" in gaps
    assert "fat-tailed" in gaps


def test_a_deliberately_constructed_lookahead_set_is_refused():
    """**THE VERIFICATION R-PS-1 EXISTS FOR**, against the real fit.

    A copy of the deployed set, back-stamped to be readable in June while
    still carrying data through May 21 — which is *after* a June 1 call would
    have seen... in fact BEFORE it, so the honest copy passes. The lookahead
    copy moves `fit_input_span_end` past the call and must be refused.
    """
    from dataclasses import replace

    honest = BTC_DAILY_REGIME_PARAMETERS
    call_at = "2026-09-01T00:00:00+00:00"
    # The MULTIVARIATE set resolves here now — the univariate one was
    # superseded the same day (2026-08-14T12:00Z) and its interval closed.
    from adaptive_apex.runtime.regime_parameters import BTC_DAILY_MV_PARAMETERS
    assert default_store().resolve(effective_at=call_at) is BTC_DAILY_MV_PARAMETERS
    # And the superseded one still resolves at ITS own moment.
    assert default_store().resolve(
        effective_at="2026-08-14T06:00:00+00:00") is honest

    # Built from the LIVE (multivariate) set, whose deploy interval is open —
    # copying the superseded one would trip the interval check first and the
    # test would pass for the wrong reason.
    # Built from the LIVE (multivariate) set, whose deploy interval is open —
    # copying the superseded one would trip the interval check first and the
    # test would pass for the wrong reason. `supersedes` is cleared because a
    # standalone store has no predecessor to point at.
    lookahead = replace(BTC_DAILY_MV_PARAMETERS,
                        instance_id="btc-usd-1d-lookahead",
                        supersedes=None,
                        fit_input_span_end="2026-12-31T00:00:00+00:00")
    assert lookahead.selection_lookahead_ok(call_at) is True    # knowledge OK
    assert lookahead.data_lookahead_ok(call_at) is False        # data is not

    with pytest.raises(ParameterSetAbsent, match="DATA LOOKAHEAD"):
        ParameterStore([lookahead]).resolve(effective_at=call_at)


def test_the_deployed_set_cannot_inform_a_call_before_it_existed():
    """Both conjuncts bite on a call predating the fit."""
    before = "2026-01-01T00:00:00+00:00"
    with pytest.raises(ParameterSetAbsent):
        default_store().resolve(effective_at=before)


# ═══════════════ re-running the fit (skipped without statsmodels)


def test_the_fit_refuses_rather_than_degrading():
    """A skip is not a pass. Without statsmodels the fit RAISES — it does not
    fall back to a hand-rolled EM, because an estimator whose provenance is
    'we wrote our own' is a different model from the one R-EST-6 ratified."""
    if HAVE_STATSMODELS:
        pytest.skip("statsmodels present; the refusal path is unreachable")
    with pytest.raises(FitDependencyMissing, match="different model"):
        fit_specification([0.001] * 300, 2, seed=FIT_SEED)


@needs_statsmodels
def test_the_recorded_fit_reproduces():
    """The recorded figures are what the fit produces, re-derived."""
    rows = [json.loads(line) for line in
            BTC_1D.read_text(encoding="utf-8").splitlines() if line.strip()]
    closes = [r["close"] for r in rows[:1237]]
    returns = log_returns(closes)

    outcome = fit_specification(returns, 2, seed=FIT_SEED)
    recorded = BTC_DAILY_REGIME_PARAMETERS.parameters

    assert outcome.converged
    assert outcome.llf == pytest.approx(recorded["llf"], abs=1e-3)
    assert sorted(outcome.state_sds) == pytest.approx(
        sorted(recorded["state_sds"]), abs=1e-5)


# ═══════════════ R-EST-8's multivariate fit — BLOCKED ON THE ENVIRONMENT

try:
    import hmmlearn  # noqa: F401
    HAVE_HMMLEARN = True
except ImportError:
    HAVE_HMMLEARN = False


def test_the_multivariate_fit_refuses_rather_than_substituting():
    """**ACT 3 IS ENVIRONMENTALLY BLOCKED, AND THE REFUSAL IS THE DELIVERABLE.**

    hmmlearn 0.3.3 ships wheels for cp38-cp313 and this interpreter is 3.14;
    its source build needs MSVC C++ build tools, which are absent. Verified,
    not assumed.

    The refusal matters more than the blockage: a different library
    (pomegranate ships a pure-Python wheel and WOULD install) or a hand-rolled
    EM would both run — and both would be a different model from the one
    R-EST-6 and R-EST-8 ratified. The code is written and ready; it declines
    to pretend.
    """
    from adaptive_apex.research.regime_fit import (
        MultivariateFitDependencyMissing, fit_multivariate)

    if HAVE_HMMLEARN:
        pytest.skip("hmmlearn present; the refusal path is unreachable")

    with pytest.raises(MultivariateFitDependencyMissing, match="different model"):
        fit_multivariate([[0.0, 0.0, 0.0]] * 300, 2, seed=FIT_SEED)


def test_hqic_is_computed_because_hmmlearn_ships_none():
    """hmmlearn provides `aic()` and `bic()` as METHODS and no HQIC (probed).
    R-EST-3's first conjunct names all three, so HQIC is computed here —
    2k*ln(ln n) - 2lnL — and the fact that it is derived rather than read is
    recorded, since an unstated derivation is a figure nobody can check."""
    from adaptive_apex.research.regime_fit import hannan_quinn

    # Hand-checked: k=6, n=1236, lnL=2931.77
    expected = 2 * 6 * math.log(math.log(1236)) - 2 * 2931.77
    assert hannan_quinn(2931.77, 6, 1236) == pytest.approx(expected, abs=1e-9)

    with pytest.raises(ValueError, match="requires n > e"):
        hannan_quinn(1.0, 2, 2)


def test_the_free_parameter_count_is_written_out():
    """Every information criterion depends on it, and a wrong count moves AIC,
    BIC and HQIC together — which reads as agreement between the criteria
    rather than as a shared error."""
    from adaptive_apex.research.regime_fit import gaussian_hmm_free_parameters

    # k=2, d=3: 1 initial + 2 transition + 6 means + 12 covariance = 21
    assert gaussian_hmm_free_parameters(2, 3) == 21
    # k=3, d=3: 2 + 6 + 9 + 18 = 35
    assert gaussian_hmm_free_parameters(3, 3) == 35
    # The univariate two-state case matches statsmodels' own count of 6.
    # Univariate two-state: 1 initial + 2 transition + 2 means + 2 variances.
    assert gaussian_hmm_free_parameters(2, 1) == 7


@pytest.mark.skipif(not HAVE_HMMLEARN, reason="hmmlearn requires Python <=3.13")
def test_the_multivariate_fit_reproduces_the_recorded_parameters():
    """**FIRST EXECUTION, 2026-08-14 — AND IT FOUND A BUG IN ITSELF.**

    Written last turn while hmmlearn could not be installed, this test
    unpacked two values from `fit_multivariate`, which now returns three
    (outcome, fitted, winning_seed). A skip is not a pass: the defect was
    invisible for exactly as long as the test could not run.

    It now re-derives the recorded three-state fit from the raw file.
    """
    from adaptive_apex.research.regime_features import build_features
    from adaptive_apex.research.regime_fit import (
        DEFAULT_RESTARTS, fit_multivariate)
    from adaptive_apex.runtime.regime_parameters import BTC_DAILY_MV_PARAMETERS

    rows = [json.loads(line) for line in
            BTC_1D.read_text(encoding="utf-8").splitlines() if line.strip()]
    features, _ = build_features([r["close"] for r in rows[:1237]])

    recorded = BTC_DAILY_MV_PARAMETERS.parameters
    outcome, fitted, winning = fit_multivariate(
        features, 3, seed=BTC_DAILY_MV_PARAMETERS.rng_seed,
        n_restarts=DEFAULT_RESTARTS)

    assert outcome.nobs == len(features) == 1177
    assert fitted.n_states == 3 and fitted.n_features == 3
    assert outcome.converged
    assert winning == recorded["winning_seed"]
    assert outcome.llf == pytest.approx(recorded["llf"], abs=1e-3)
    assert sorted(outcome.diagonal) == pytest.approx(
        sorted(x for x in BTC_DAILY_MV_PARAMETERS.state_count_diagnostic
               .criteria[2][1]["diagonal"]), abs=1e-4)


# ═══════════════ the multivariate re-fit (R-EST-7/8/9)

def test_the_multivariate_fit_selected_three_states_on_all_four_conjuncts():
    """**THE RE-SPECIFICATION'S RESULT.** On the univariate observable,
    conjuncts 1 and 3 failed and the diagnostic fell back to two. On the
    feature vector, all four pass."""
    from adaptive_apex.runtime.regime_parameters import BTC_DAILY_MV_DIAGNOSTIC

    assert BTC_DAILY_MV_DIAGNOSTIC.selected == 3
    assert BTC_DAILY_MV_DIAGNOSTIC.all_criteria_passed
    verdicts = {c[0]: c[2] for c in BTC_DAILY_MV_DIAGNOSTIC.criteria}
    assert all(verdicts.values()), verdicts


def test_the_states_persist_where_the_univariate_fit_did_not():
    """The largest single change: 17.8-29.9 bars against 2.0-4.1."""
    from adaptive_apex.runtime.regime_parameters import (
        BTC_DAILY_DIAGNOSTIC, BTC_DAILY_MV_DIAGNOSTIC)

    old = {c[0]: c[1] for c in BTC_DAILY_DIAGNOSTIC.criteria}
    new = {c[0]: c[1] for c in BTC_DAILY_MV_DIAGNOSTIC.criteria}

    assert min(old["transition_persistence"]["diagonal"]) < 0.50
    assert min(new["transition_persistence"]["diagonal"]) > 0.94
    assert min(new["transition_persistence"]["expected_durations_bars"]) > 17


def test_the_high_volatility_state_no_longer_carries_the_higher_mean():
    """**THE SHARPEST SIGNAL THAT THE FIRST FIT WAS DESCRIBING NOISE**, and it
    is inverted: the highest-volatility state (s1, 52.6% annualised) now has
    the WORST return and the DEEPEST drawdown.
    """
    from adaptive_apex.runtime.regime_parameters import BTC_DAILY_MV_PARAMETERS

    means = BTC_DAILY_MV_PARAMETERS.parameters["means"]
    # feature order: log_return, log_realized_vol, drawdown
    vols = [m[1] for m in means]
    highest_vol = vols.index(max(vols))

    assert means[highest_vol][0] == min(m[0] for m in means), (
        "the highest-volatility state does not carry the worst return")
    assert means[highest_vol][2] == min(m[2] for m in means), (
        "the highest-volatility state does not carry the deepest drawdown")


def test_the_multi_modal_surface_is_recorded_as_a_stated_gap():
    """4 of 30 restarts reached the best optimum; the llf ranged 4493.78 to
    4958.01. A single seed misses it ~87% of the time — recorded, because a
    later refit that changes the restart count will land elsewhere."""
    from adaptive_apex.runtime.regime_parameters import (
        BTC_DAILY_MV_DIAGNOSTIC, BTC_DAILY_MV_PARAMETERS)

    restarts = BTC_DAILY_MV_DIAGNOSTIC.detail["restarts"]
    assert restarts["n"] == 30
    assert restarts["restarts_reaching_best"] == "4 of 30"
    assert restarts["base_seed"] == BTC_DAILY_MV_PARAMETERS.rng_seed
    assert BTC_DAILY_MV_PARAMETERS.parameters["winning_seed"] != restarts["base_seed"]

    gaps = " ".join(BTC_DAILY_MV_PARAMETERS.stated_gaps)
    assert "MULTI-MODAL" in gaps
    assert "NOT robust to an arbitrary single seed" in gaps


def test_the_superseded_univariate_set_stays_resolvable_at_its_own_moment():
    """`CostRegistry` retaining Kraken v1 with `effective_to` closed."""
    from adaptive_apex.runtime.regime_parameters import (
        BTC_DAILY_MV_PARAMETERS, BTC_DAILY_REGIME_PARAMETERS, SUPERSEDED_AT)

    store = default_store()
    assert len(store) == 2
    assert BTC_DAILY_MV_PARAMETERS.supersedes == BTC_DAILY_REGIME_PARAMETERS.full_id
    assert BTC_DAILY_REGIME_PARAMETERS.effective_to == SUPERSEDED_AT

    before = store.resolve(effective_at="2026-08-14T06:00:00+00:00")
    after = store.resolve(effective_at="2026-08-14T18:00:00+00:00")
    assert before is BTC_DAILY_REGIME_PARAMETERS
    assert after is BTC_DAILY_MV_PARAMETERS


def test_the_fitted_parameters_drive_apex_own_filter():
    """R-EST-8's whole point: the stored parameters filter without hmmlearn."""
    from adaptive_apex.runtime.regime_filter import (
        FittedHMM, filtered_probabilities)
    from adaptive_apex.runtime.regime_parameters import BTC_DAILY_MV_PARAMETERS

    p = BTC_DAILY_MV_PARAMETERS.parameters
    model = FittedHMM(
        startprob=tuple(p["startprob"]),
        transmat=tuple(tuple(r) for r in p["transmat"]),
        means=tuple(tuple(m) for m in p["means"]),
        covars=tuple(tuple(tuple(v) for v in c) for c in p["covars"]))

    rows = filtered_probabilities(model, [(0.001, -3.9, -0.05)] * 10)
    assert len(rows) == 10
    assert all(abs(sum(r) - 1.0) < 1e-12 for r in rows)
    assert model.n_states == 3 and model.n_features == 3
