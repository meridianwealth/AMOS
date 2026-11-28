"""The attention index — stage 2 of the prospecting build.

Pins the P-R13 clarification (crowding exponent fixed at 1, multiplicative),
P-R15 (shrinkage toward the pool, bounded exploration), P-R14 (derived
discount, deferred without measured breakpoints), P-R3 (MVT leaving ignores
sunk cost), P-R24 (depletion and hysteresis), and R1 (every applied prior
named in the basis).
"""

from __future__ import annotations

import pytest

from adaptive_apex.prospecting.attention_index import (
    AttentionIndexMisuse,
    CROWDING_EXPONENT,
    HYSTERESIS,
    PatchEvidence,
    attention_index,
    derived_discount,
    level_move,
    mvt_should_leave,
)


def _ev(**over):
    kwargs = dict(patch_id="crypto/global/spot-route", looks=20, finds=4.0,
                  spend=10.0, trials_in_cluster=0)
    kwargs.update(over)
    return PatchEvidence(**kwargs)


def test_the_crowding_exponent_is_fixed_at_one_per_the_p_r13_clarification():
    assert CROWDING_EXPONENT == 1
    base = attention_index(_ev(crowding=0.0), pool_yield_per_cost=0.2,
                           window_looks=100)
    crowded = attention_index(_ev(crowding=0.5), pool_yield_per_cost=0.2,
                              window_looks=100)
    # Multiplicative (1 - c)^1: the evidence term halves, the bonus stays.
    assert crowded.value < base.value
    assert "P-R13 clarification" in crowded.basis


def test_shrinkage_pulls_a_thin_patch_toward_the_pool():
    thin = attention_index(_ev(looks=1, finds=100.0, spend=1.0),
                           pool_yield_per_cost=0.1, window_looks=100)
    thick = attention_index(_ev(looks=1000, finds=100000.0, spend=1000.0),
                            pool_yield_per_cost=0.1, window_looks=10000)
    # Same own yield (100/look-unit); the thin patch sits far closer to 0.1.
    assert thin.value < thick.value


def test_unmeasured_terms_apply_neutral_priors_and_declare_them():
    r = attention_index(_ev(), pool_yield_per_cost=0.2, window_looks=100)
    for name in ("long_leg_share", "life_remaining", "diversification",
                 "capacity"):
        assert f"{name}=1.0 neutral prior" in r.basis
    assert "crowding=0.0 (unmeasured" in r.basis


def test_a_measured_short_leg_patch_scores_near_zero_p_r22():
    r = attention_index(_ev(long_leg_share=0.05), pool_yield_per_cost=0.2,
                        window_looks=100)
    full = attention_index(_ev(long_leg_share=1.0), pool_yield_per_cost=0.2,
                           window_looks=100)
    assert r.value < full.value


def test_depletion_decays_with_trials_spent_in_the_cluster():
    fresh = attention_index(_ev(trials_in_cluster=0),
                            pool_yield_per_cost=0.2, window_looks=100)
    spent = attention_index(_ev(trials_in_cluster=240),
                            pool_yield_per_cost=0.2, window_looks=100)
    assert spent.value < fresh.value


def test_an_unlooked_patch_gets_the_full_bounded_bonus():
    r = attention_index(_ev(looks=0, finds=0.0, spend=0.0),
                        pool_yield_per_cost=0.0, window_looks=100)
    assert r.value == pytest.approx(1.0)  # EXPLORATION_CAP, nothing else
    assert "full exploration bonus" in r.basis


def test_derived_discount_defers_without_measured_breakpoints():
    d = derived_discount(breakpoints=None, horizon=1000)
    assert d["gamma"] == 1.0 and "deferred" in d["basis"]
    m = derived_discount(breakpoints=10, horizon=1000)
    assert m["gamma"] == pytest.approx(1 - (10 / 1000) ** 0.5 / 4)
    assert m["window"] < 1000 * 2  # tau is finite and formula-driven
    assert "Garivier-Moulines" in m["basis"]


def test_mvt_leaves_at_the_average_and_ignores_sunk_cost():
    assert mvt_should_leave(patch_marginal_yield_per_cost=0.1,
                            fabric_average_yield_per_cost=0.1)
    assert not mvt_should_leave(patch_marginal_yield_per_cost=0.2,
                                fabric_average_yield_per_cost=0.1)
    # Sunk cost is not even a parameter — the signature is the pin.
    import inspect
    assert "sunk" not in str(inspect.signature(mvt_should_leave))


def test_level_moves_carry_hysteresis_both_ways():
    step = 1.0
    inside_band = step * (1.0 + HYSTERESIS / 2)
    assert level_move(index_value=inside_band, cost_step=step,
                      current_level=2) == 2  # holds inside the band
    assert level_move(index_value=step * 1.2, cost_step=step,
                      current_level=2) == 3
    assert level_move(index_value=step * 0.8, cost_step=step,
                      current_level=2) == 1
    assert level_move(index_value=0.0, cost_step=step, current_level=0) == 0


def test_out_of_range_factors_are_refused():
    with pytest.raises(AttentionIndexMisuse):
        attention_index(_ev(crowding=1.5), pool_yield_per_cost=0.1,
                        window_looks=10)
    with pytest.raises(AttentionIndexMisuse):
        attention_index(_ev(capacity=-0.1), pool_yield_per_cost=0.1,
                        window_looks=10)
