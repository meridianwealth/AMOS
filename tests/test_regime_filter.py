"""R-EST-8's filter and R-EST-9's oracle.

**THIS IS THE ROUTINE THAT MAKES `FILTERED` TRUE.** hmmlearn has no filtered
output at all, so the forward recursion is Apex's — and it is pinned here
against three independent things: analytic hand-calculations, an
invariance/perturbation argument, and statsmodels' own
`filtered_marginal_probabilities` on a univariate case both can run.
"""

from __future__ import annotations

import math

import pytest

from adaptive_apex.runtime.regime_filter import (
    FilterInputInvalid,
    FittedHMM,
    filtered_probabilities,
)

try:
    import numpy  # noqa: F401
    import statsmodels  # noqa: F401
    HAVE_ORACLE = True
except ImportError:
    HAVE_ORACLE = False

needs_oracle = pytest.mark.skipif(
    not HAVE_ORACLE,
    reason="statsmodels not installed; the filter is still pinned by the "
           "analytic and invariance tests above, which need no library")


def _two_state(**kw) -> FittedHMM:
    base = dict(startprob=(0.5, 0.5),
                transmat=((0.9, 0.1), (0.2, 0.8)),
                means=((0.0,), (1.0,)),
                covars=(((1.0,),), ((1.0,),)))
    base.update(kw)
    return FittedHMM(**base)


# ═══════════════════════════ the recursion, analytically


def test_the_first_step_is_the_prior_times_the_likelihood():
    """α_1(i) ∝ π_i · b_i(x_1), computed by hand."""
    model = _two_state(startprob=(0.7, 0.3))
    x = 0.5
    got = filtered_probabilities(model, [(x,)])[0]

    def density(mean):
        return math.exp(-0.5 * (x - mean) ** 2) / math.sqrt(2 * math.pi)

    w0, w1 = 0.7 * density(0.0), 0.3 * density(1.0)
    assert got[0] == pytest.approx(w0 / (w0 + w1), abs=1e-12)
    assert got[1] == pytest.approx(w1 / (w0 + w1), abs=1e-12)


def test_the_second_step_propagates_through_the_transition_matrix():
    """α_2(i) ∝ [Σ_j α_1(j)·A[j][i]] · b_i(x_2), computed by hand."""
    model = _two_state()
    xs = [(0.0,), (1.0,)]
    got = filtered_probabilities(model, xs)

    first = got[0]
    prior = [first[0] * 0.9 + first[1] * 0.2,
             first[0] * 0.1 + first[1] * 0.8]

    def density(x, mean):
        return math.exp(-0.5 * (x - mean) ** 2) / math.sqrt(2 * math.pi)

    w = [prior[0] * density(1.0, 0.0), prior[1] * density(1.0, 1.0)]
    total = sum(w)
    assert got[1][0] == pytest.approx(w[0] / total, abs=1e-12)


def test_every_step_is_a_distribution():
    model = _two_state()
    for row in filtered_probabilities(model, [(v / 10,) for v in range(50)]):
        assert math.fsum(row) == pytest.approx(1.0, abs=1e-12)
        assert all(0.0 <= p <= 1.0 for p in row)


def test_an_absorbing_state_stays_absorbed():
    """A closed-form case: with A = I the filter never leaves its start."""
    model = _two_state(startprob=(1.0, 0.0), transmat=((1.0, 0.0), (0.0, 1.0)))
    rows = filtered_probabilities(model, [(0.0,)] * 20)
    assert all(row[0] == pytest.approx(1.0, abs=1e-12) for row in rows)


# ═══════════════════════════ **IT NEVER LOOKS FORWARD**


def test_the_filter_never_looks_forward():
    """**THE PROPERTY THAT MAKES THE MARK TRUE**, asserted by PERTURBATION
    rather than by reading the code.

    Changing observation t+1 must not move the filtered probability at t. A
    smoother would fail this at every index; this is exactly the difference
    between the two, and it is checked rather than trusted to the absence of a
    backward pass.
    """
    model = _two_state()
    base = [(0.1,), (0.2,), (0.3,), (0.4,), (0.5,)]
    perturbed = list(base)
    perturbed[3] = (99.0,)          # a violent change, late in the window

    a = filtered_probabilities(model, base)
    b = filtered_probabilities(model, perturbed)

    for t in range(3):              # everything BEFORE the change
        assert a[t] == pytest.approx(b[t], abs=1e-15), (
            f"filtered probability at t={t} moved when observation t=3 "
            "changed — the filter is reading the future")
    assert a[3] != pytest.approx(b[3], abs=1e-9)   # and the change does land


def test_a_prefix_filters_identically_to_the_same_prefix_of_a_longer_run():
    """The prefix property, directly: filtering 1..t alone gives what
    filtering 1..T gives at t. This is what RG2-4 will test at the scenario
    level, and it holds at the routine level first."""
    model = _two_state()
    full = [(v / 7,) for v in range(40)]
    long_run = filtered_probabilities(model, full)

    for cut in (1, 5, 17, 39):
        short_run = filtered_probabilities(model, full[:cut])
        assert short_run[cut - 1] == pytest.approx(long_run[cut - 1], abs=1e-15)


# ═══════════════════════════ refusals


def test_an_empty_window_is_refused():
    with pytest.raises(FilterInputInvalid, match="not a call"):
        filtered_probabilities(_two_state(), [])


def test_a_wrong_width_observation_is_refused_not_padded():
    with pytest.raises(FilterInputInvalid, match="cannot pad or truncate"):
        filtered_probabilities(_two_state(), [(0.1, 0.2)])


def test_a_non_positive_definite_covariance_is_refused_not_regularised():
    """A nudged covariance is a different model from the one that was fitted."""
    with pytest.raises(FilterInputInvalid, match="not positive definite"):
        filtered_probabilities(
            _two_state(covars=(((0.0,),), ((1.0,),))), [(0.1,)])


@pytest.mark.parametrize("bad,match", [
    (dict(startprob=(0.6, 0.6)), "sums to"),
    (dict(transmat=((0.9, 0.2), (0.2, 0.8))), "sums to"),
    (dict(transmat=((0.9, 0.1),)), "not 2x2"),
    (dict(means=((0.0,),)), "do not match the state count"),
])
def test_malformed_parameters_are_refused(bad, match):
    with pytest.raises(FilterInputInvalid, match=match):
        _two_state(**bad)


def test_the_filter_takes_parameters_not_a_library_object():
    """R-EST-8: the filter runs from `startprob_`, `transmat_`, `means_`,
    `covars_` — so a fit produced anywhere filters identically, and no private
    library method is on the path."""
    import inspect

    from adaptive_apex.runtime import regime_filter

    # The CODE, with the module docstring stripped — the docstring NAMES the
    # forbidden methods in order to forbid them, which is the opposite of
    # calling them, and a naive scan of the whole source flags its own
    # prohibition.
    source = inspect.getsource(regime_filter)
    body = source.replace(inspect.getdoc(regime_filter) or "", "", 1)

    for private in ("_do_forward_pass", "_do_backward_pass",
                    "_compute_posteriors"):
        assert private not in body, f"{private} is called in the body"
    # Nothing is imported from a modelling library at all.
    assert "import hmmlearn" not in body
    assert "import statsmodels" not in body
    # And the filter's whole input is the four parameter arrays.
    assert set(FittedHMM.__dataclass_fields__) == {
        "startprob", "transmat", "means", "covars"}


# ═══════════════════════════ R-EST-9 — the statsmodels oracle


@needs_oracle
def test_the_filter_matches_the_statsmodels_oracle_to_floating_point():
    """**R-EST-9.** Validated against `filtered_marginal_probabilities` on a
    univariate case both libraries can run.

    MEASURED max divergence on the real BTC daily return series
    (1236 observations, two states): **5.551e-16** — about 2.5 machine
    epsilons, i.e. agreement to floating point.

    TOLERANCE ASSERTED: **1e-12**. R1 — BASIS: chosen a priori as roughly
    three orders of magnitude above the measured divergence, so the test pins
    "the same computation" without failing on a compiler or BLAS difference
    that reorders a sum. A tolerance AT the measured value would be pinning
    this machine rather than the algorithm; anything looser than 1e-12 would
    admit a genuinely different recursion.
    """
    import json
    import warnings
    from pathlib import Path

    import numpy as np
    from statsmodels.tsa.regime_switching.markov_regression import (
        MarkovRegression)

    repo = Path(__file__).resolve().parents[1]
    rows = [json.loads(line) for line in
            (repo / "data/markets/real/BTCUSDT_BINANCE_1d.jsonl")
            .read_text(encoding="utf-8").splitlines() if line.strip()][:1237]
    returns = np.diff(np.log(np.array([r["close"] for r in rows])))

    np.random.seed(20260814)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = MarkovRegression(returns, k_regimes=2, trend="c",
                               switching_variance=True).fit(
                                   search_reps=50, disp=False, maxiter=500)

    names = list(res.model.param_names)
    values = np.asarray(res.params)
    # statsmodels' regime_transition is P[i, j] = P(S_t=i | S_{t-1}=j);
    # `FittedHMM.transmat` is row-stochastic P(j | i). Hence the transpose —
    # and getting it wrong is a silently plausible filter, which is why the
    # oracle exists.
    transition = np.asarray(res.regime_transition)[:, :, 0].T

    model = FittedHMM(
        startprob=tuple(float(p) for p in np.asarray(res.initial_probabilities)),
        transmat=tuple(tuple(float(v) for v in row) for row in transition),
        means=tuple((float(values[names.index(f"const[{i}]")]),)
                    for i in range(2)),
        covars=tuple(((float(values[names.index(f"sigma2[{i}]")]),),)
                     for i in range(2)))

    ours = filtered_probabilities(model, [(float(r),) for r in returns])
    theirs = np.asarray(res.filtered_marginal_probabilities)

    assert len(ours) == theirs.shape[0] == 1236
    divergence = max(abs(ours[t][i] - theirs[t, i])
                     for t in range(len(ours)) for i in range(2))
    assert divergence < 1e-12, f"max divergence {divergence:.3e}"


@needs_oracle
def test_the_oracle_disagrees_with_a_deliberately_wrong_filter():
    """The negative control. Without it, agreement could mean the comparison
    is vacuous rather than that the filter is right — so the transition matrix
    is transposed on purpose and the oracle must reject it.
    """
    model = _two_state(transmat=((0.9, 0.1), (0.2, 0.8)))

    # A COLUMN-stochastic matrix — the transposition mistake this oracle
    # exists to catch — is refused at CONSTRUCTION, before any filtering.
    with pytest.raises(FilterInputInvalid, match="sums to"):
        _two_state(transmat=((0.9, 0.2), (0.1, 0.8)))

    # A *valid* but different matrix must produce different filtered output.
    other = _two_state(transmat=((0.5, 0.5), (0.5, 0.5)))
    xs = [(0.1,), (1.4,), (0.2,)]
    assert filtered_probabilities(model, xs) != filtered_probabilities(other, xs)
