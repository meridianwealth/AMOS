"""Hansen's SPA — KC4's ruled method.

**THE CONTROLS THAT MATTER ARE THE CONSTRUCTED ONES.** A bootstrap test is
easy to write wrongly and hard to catch by inspection: it returns a plausible
number either way. So the checks below feed it series whose answer is known
by construction — pure noise must not be significant, a genuinely superior
model must be, and a large pool of noise must dilute a real edge.
"""
import random

import pytest

from adaptive_apex.research.hansen_spa import SPAMisuse, spa_test

SEED, B, BLOCK = 20260821, 500, 5.0


def _noise(n, rng, mu=0.0, sd=0.01):
    return [rng.gauss(mu, sd) for _ in range(n)]


# ─────────────────────────────────────────── it refuses what it cannot answer

def test_an_empty_pool_is_refused():
    """SPA corrects for comparisons that were made. With none there is
    nothing to deflate, and running anyway would dress an ordinary t-test as
    a multiple-testing correction."""
    with pytest.raises(SPAMisuse, match="not a search"):
        spa_test(candidate="x", candidate_returns=[0.01] * 100,
                 pool_returns={}, block_length=BLOCK, resamples=B, seed=SEED)


def test_a_ragged_pool_is_refused():
    """`pbo` refuses this too, for the same reason: differing spans compare
    windows rather than models."""
    with pytest.raises(SPAMisuse, match="same periods"):
        spa_test(candidate="x", candidate_returns=[0.01] * 100,
                 pool_returns={"a": [0.01] * 90},
                 block_length=BLOCK, resamples=B, seed=SEED)


def test_too_few_resamples_are_refused():
    """The smallest reportable p-value is 1/B; 10 resamples cannot express
    significance at any conventional level."""
    with pytest.raises(SPAMisuse, match="resolution"):
        spa_test(candidate="x", candidate_returns=[0.01] * 100,
                 pool_returns={"a": [0.0] * 100},
                 block_length=BLOCK, resamples=10, seed=SEED)


def test_every_parameter_is_required():
    """R-KILL-2 leaves block length, resample count and seed unruled. A
    default would be a ruling taken quietly in a function signature."""
    import inspect
    sig = inspect.signature(spa_test)
    for name in ("block_length", "resamples", "seed"):
        assert sig.parameters[name].default is inspect.Parameter.empty, (
            f"{name} has a default; R-KILL-2 lists it as unruled")


# ───────────────────────────────────────────────── the constructed behaviours

def test_pure_noise_is_not_significant():
    """**THE CONTROL THAT CATCHES A BROKEN BOOTSTRAP.** Zero-mean series
    against a zero benchmark: no model has an edge, so the p-value must be
    large. A test that reports significance here would pass everything."""
    rng = random.Random(1)
    n = 400
    result = spa_test(
        candidate="cand", candidate_returns=_noise(n, rng),
        pool_returns={f"m{i}": _noise(n, rng) for i in range(8)},
        block_length=BLOCK, resamples=B, seed=SEED)

    assert result.p_consistent > 0.10, (
        f"pure noise scored p={result.p_consistent} — the null distribution "
        "is not being built correctly")


def test_a_genuinely_superior_model_is_significant():
    """The firing control. Without it, a test that always returned p=1.0
    would pass the noise check above and be useless."""
    rng = random.Random(2)
    n = 400
    strong = [0.004 + r for r in _noise(n, rng, sd=0.004)]
    result = spa_test(
        candidate="strong", candidate_returns=strong,
        pool_returns={f"m{i}": _noise(n, rng, sd=0.004) for i in range(8)},
        block_length=BLOCK, resamples=B, seed=SEED)

    assert result.p_consistent < 0.05, (
        f"a model with a large, persistent edge scored p={result.p_consistent}"
        " — the test cannot detect what it exists to detect")


def test_a_bigger_pool_of_noise_weakens_the_verdict():
    """**THIS IS THE DEFLATION ITSELF.** The same candidate, judged against
    more comparisons, must not look better. If pool size did not move the
    p-value, the test would not be correcting for the search at all — which
    is the entire reason KC4 exists."""
    rng = random.Random(3)
    n = 300
    cand = [0.0018 + r for r in _noise(n, rng, sd=0.006)]
    small = {f"m{i}": _noise(n, rng, sd=0.006) for i in range(2)}
    large = dict(small)
    large.update({f"x{i}": _noise(n, rng, sd=0.006) for i in range(40)})

    p_small = spa_test(candidate="c", candidate_returns=cand,
                       pool_returns=small, block_length=BLOCK,
                       resamples=B, seed=SEED).p_consistent
    p_large = spa_test(candidate="c", candidate_returns=cand,
                       pool_returns=large, block_length=BLOCK,
                       resamples=B, seed=SEED).p_consistent

    assert p_large >= p_small, (
        f"a pool of {len(large)} gave p={p_large} against {len(small)}'s "
        f"p={p_small}. More comparisons must never make a result look "
        "stronger — that is the deflation running backwards.")


def test_the_three_p_values_are_ordered():
    """Hansen's bounds: lower <= consistent <= upper, by construction of the
    recentring. An inversion means a recentring rule is wired wrongly."""
    rng = random.Random(4)
    n = 300
    result = spa_test(
        candidate="c", candidate_returns=_noise(n, rng, mu=0.001),
        pool_returns={f"m{i}": _noise(n, rng) for i in range(5)},
        block_length=BLOCK, resamples=B, seed=SEED)

    assert result.p_lower <= result.p_consistent <= result.p_upper
    assert result.spread == pytest.approx(result.p_upper - result.p_lower)


# ──────────────────────────────────────────────── determinism and abstinence

def test_one_seed_gives_one_answer():
    """Standing rule: no unseeded randomness. Two runs must agree exactly."""
    rng = random.Random(5)
    n = 200
    args = dict(candidate="c", candidate_returns=_noise(n, rng),
                pool_returns={f"m{i}": _noise(n, rng) for i in range(3)},
                block_length=BLOCK, resamples=B, seed=SEED)
    assert spa_test(**args).p_consistent == spa_test(**args).p_consistent


def test_different_seeds_are_permitted_to_differ():
    """The control on the control: if the seed did nothing, the determinism
    check above would pass against a constant.

    ~~`assert a.statistic == b.statistic`~~ — **CORRECTED 2026-08-21, and the
    correction records a real property of the design rather than papering
    over one.** The first draft asserted the statistic was seed-independent.
    It is not, and it should not be: ω̂ is estimated FROM the bootstrap, as
    Hansen prescribes, so that the resampling scheme and the variance
    estimate share one set of assumptions instead of two. The studentised
    statistic therefore inherits bootstrap variability by construction.

    **What this costs, stated:** the statistic is not a fixed property of the
    data, so a run is reproducible only WITH its seed — which is why the seed
    is a required parameter and is carried on the result. The variability
    should be small; a large gap here would mean `resamples` is too low for
    ω̂ to have settled, and that is what the tolerance below is watching.
    """
    rng = random.Random(6)
    n = 200
    args = dict(candidate="c", candidate_returns=_noise(n, rng),
                pool_returns={f"m{i}": _noise(n, rng) for i in range(3)},
                block_length=BLOCK, resamples=B)
    a = spa_test(seed=1, **args)
    b = spa_test(seed=2, **args)

    assert a.statistic != b.statistic, (
        "the statistic is identical across seeds — ω̂ is not being estimated "
        "from the bootstrap, so the variance estimate and the resampling "
        "scheme have stopped sharing assumptions")
    assert abs(a.statistic - b.statistic) < 0.25 * max(a.statistic, b.statistic), (
        f"statistic moved {a.statistic:.3f} -> {b.statistic:.3f} on a seed "
        "change alone; ω̂ has not settled and `resamples` is too low")


def test_the_result_renders_no_verdict():
    """**The refusal OUTLIVES the ruling, and that is the point.**

    ~~R-KILL-2 leaves the level unruled~~ — R-KILL-4 set it at 0.05 on
    2026-08-22. `SPAResult` still carries no `passed` field, because
    R-KILL-2's reasoning does not expire: an embedded default would let a
    later caller re-decide the level by omission, silently.
    """
    rng = random.Random(7)
    result = spa_test(candidate="c", candidate_returns=_noise(200, rng),
                      pool_returns={"m": _noise(200, rng)},
                      block_length=BLOCK, resamples=B, seed=SEED)

    assert not hasattr(result, "passed")
    assert "NO VERDICT FROM THIS OBJECT" in result.summary()
    assert "R-KILL-4" in result.summary()

    # And the level cannot be reached by omission.
    from adaptive_apex.research.hansen_spa import (
        KC4_SIGNIFICANCE_LEVEL, kc4_verdict)
    with pytest.raises(TypeError):
        kc4_verdict(result)
    assert kc4_verdict(result, alpha=KC4_SIGNIFICANCE_LEVEL) in (True, False)


def test_it_takes_series_and_never_a_count():
    """R-KILL-2: *'a method that cannot be fed is not yet a method.'* Taking
    `k` as an integer would let a pool that cannot be produced be asserted."""
    import inspect
    assert "k" not in inspect.signature(spa_test).parameters
    with pytest.raises(TypeError):
        spa_test(candidate="c", candidate_returns=[0.0] * 10, k=45,
                 block_length=BLOCK, resamples=B, seed=SEED)
