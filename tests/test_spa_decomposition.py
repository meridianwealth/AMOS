"""The KC4 decomposition must describe the test that actually ran.

**THE GAP IT CLOSES.** `spa_test` returns three p-values and nothing else.
Across 244 strategies, 47 cleared KC1 and 0 cleared KC4, and nothing in the
record could say WHICH configuration beat the candidate, by how much, or how
far short of significance the sweep fell. *"Everything failed"* and *"the bar
is unreachable"* are different findings, and a p-value cannot tell them apart.

**THE RISK IT CREATES.** `spa_decompose` recomputes the intermediates rather
than sharing state with `spa_test`, because `spa_test` exposes none. That is
two implementations of one ratified computation — R-002's shape, in the one
place a wrong answer is least visible. These tests are what make it safe: they
assert the recomputed statistic IS the statistic the ratified test used.

If they ever disagree, the decomposition is wrong and `spa_test` is right.
"""
import math

import pytest

from adaptive_apex.research.hansen_spa import (
    KC4_BLOCK_LENGTH, KC4_RESAMPLES, KC4_SEED, spa_decompose, spa_test,
)

B, R, SEED = KC4_BLOCK_LENGTH, 400, KC4_SEED


def series(seed_value, n=400, edge=0.0):
    """Deterministic, no randomness — the standing rule. A sawtooth with a
    controllable drift, so a pool member can be made to beat the candidate."""
    return [edge + 0.01 * ((i * seed_value) % 7 - 3) / 3.0 for i in range(n)]


def run(cand, pool, bench=None):
    kw = dict(candidate="C", candidate_returns=cand, pool_returns=pool,
              benchmark_returns=bench, block_length=B, resamples=R, seed=SEED)
    return spa_test(**kw), spa_decompose(**kw)


# ── the agreement that makes the second implementation safe ──────────────────

def test_the_decomposition_reports_the_statistic_the_test_used():
    """**THE R-002 GUARD.** Same inputs, same seed, same statistic — or the
    decomposition is describing a different test from the one that produced
    the verdict."""
    cand = series(1.0, edge=0.0004)
    pool = {f"g{i}": series(1.0 + i * 0.37) for i in range(5)}
    result, dec = run(cand, pool)
    assert dec.statistic == pytest.approx(result.statistic, rel=1e-9), (
        "the recomputed statistic differs from the one spa_test used; the "
        "decomposition is not describing the ratified computation")


def test_the_pool_size_matches():
    cand = series(1.0)
    pool = {f"g{i}": series(1.0 + i * 0.37) for i in range(6)}
    result, dec = run(cand, pool)
    assert len(dec.studentised) == result.pool_size + 1, (
        "the decomposition must cover the candidate AND every pool member — "
        "k under R-KILL-4 is every configuration compared")


# ── the finding the decomposition exists to surface ──────────────────────────

def test_the_maximum_can_be_a_pool_member_not_the_candidate():
    """**THE POINT OF THE WHOLE THING.** Hansen's statistic is a maximum over
    the model set, candidate and pool together, so the null is *"no model in
    this sweep beats the benchmark"* — NOT *"the candidate beats it"*.

    Where the argmax is a pool member, a rejection would not have validated
    the candidate at all. Sound as a KILL gate; not a test of the candidate in
    isolation. Nothing in the record said so before this.
    """
    cand = series(1.0, edge=0.0001)
    pool = {"weak": series(2.0, edge=0.0),
            "STRONG": series(3.0, edge=0.0030)}     # deliberately better
    _, dec = run(cand, pool)
    assert dec.argmax == "STRONG"
    assert not dec.candidate_is_argmax
    assert dec.candidate_rank > 1
    assert "POOL MEMBER" in dec.summary()


def test_the_candidate_can_be_the_maximum():
    cand = series(1.0, edge=0.0040)
    pool = {f"g{i}": series(2.0 + i) for i in range(3)}
    _, dec = run(cand, pool)
    assert dec.candidate_is_argmax
    assert dec.candidate_rank == 1
    assert "the CANDIDATE" in dec.summary()


def test_the_shortfall_says_how_far_short_the_sweep_fell():
    """A p-value of 0.33 and a p-value of 0.99 both read as 'failed'. The
    shortfall says whether the bar was nearly cleared or nowhere near."""
    cand = series(1.0)
    pool = {f"g{i}": series(1.0 + i * 0.37) for i in range(4)}
    _, dec = run(cand, pool)
    assert dec.shortfall == pytest.approx(
        dec.critical_value_95 - dec.statistic)
    assert math.isfinite(dec.shortfall)


def test_the_critical_value_is_a_real_bar():
    """It must be positive and finite; a zero bar would mean anything passes
    and would silently turn KC4 off."""
    cand = series(1.0)
    pool = {f"g{i}": series(1.0 + i * 0.37) for i in range(4)}
    _, dec = run(cand, pool)
    assert dec.critical_value_95 > 0
    assert math.isfinite(dec.critical_value_95)


def test_a_clearing_statistic_gives_a_negative_shortfall():
    """The sign convention must be unambiguous: negative means cleared."""
    cand = series(1.0, edge=0.02)
    pool = {f"g{i}": series(2.0 + i) for i in range(3)}
    result, dec = run(cand, pool)
    if dec.statistic > dec.critical_value_95:
        assert dec.shortfall < 0
        assert result.p_consistent < 0.05, (
            "the statistic cleared the 95% critical value but the p-value did "
            "not fall below 0.05 — the two are describing different nulls")


def test_it_reads_no_clock_and_is_reproducible():
    cand = series(1.0)
    pool = {f"g{i}": series(1.0 + i * 0.37) for i in range(4)}
    a = spa_decompose(candidate="C", candidate_returns=cand, pool_returns=pool,
                      block_length=B, resamples=R, seed=SEED)
    b = spa_decompose(candidate="C", candidate_returns=cand, pool_returns=pool,
                      block_length=B, resamples=R, seed=SEED)
    assert a.statistic == b.statistic
    assert a.critical_value_95 == b.critical_value_95
