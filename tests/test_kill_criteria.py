"""Regression tests for the KC1-KC5 evaluator (STRATEGY_HISTORY.md §6's
ratified kill criteria), added 2026-08-05.

These lock the criteria's own stated semantics: a tie is a fail (KC1), the
cash leg earns 0%, cost is carried exactly once via fill prices, and an
unevaluated criterion is never silently treated as a pass."""

from adaptive_apex.strategy_testing.kill_criteria import (
    KC1_MULTIPLE,
    KC2_FLOOR,
    build_buy_and_hold_curve,
    build_strategy_curve,
    evaluate_kill_criteria,
)


def _trade(entry_bar, exit_bar, entry_fill, exit_fill):
    return {
        "entry_bar_index": entry_bar,
        "exit_bar_index": exit_bar,
        "entry_fill_price": entry_fill,
        "exit_fill_price": exit_fill,
    }


def test_flat_bars_earn_zero_not_the_assets_return():
    """§2's cash leg: quote currency, 0% return. A strategy that is never in
    the market must end exactly where it started, however the asset moved."""
    closes = [100.0, 110.0, 90.0, 130.0]
    curve, n_in_market = build_strategy_curve(trades=[], closes=closes)
    assert curve == [1.0, 1.0, 1.0, 1.0]
    assert n_in_market == 0


def test_buy_and_hold_curve_tracks_the_asset():
    closes = [100.0, 110.0, 99.0]
    curve = build_buy_and_hold_curve(closes)
    assert curve[0] == 1.0
    assert abs(curve[1] - 1.10) < 1e-9
    assert abs(curve[2] - 0.99) < 1e-9


def test_entry_cost_is_carried_via_fill_price_not_applied_twice():
    """entry_fill_price is already cost-inclusive (reference * (1+cost)).
    Marking from it must reproduce exactly that drag, once."""
    closes = [100.0, 100.0, 100.0]
    # Enter at bar 1 with a 1% cost-inclusive fill, exit at bar 2 flat.
    trades = [_trade(1, 2, entry_fill=101.0, exit_fill=100.0)]
    curve, _ = build_strategy_curve(trades, closes)
    # bar1: 100/101 (entry drag), bar2: exit fill 100 / prev close 100 = 1.0
    assert abs(curve[-1] - (100.0 / 101.0)) < 1e-9


def test_kc1_treats_a_tie_as_a_fail():
    """§6 KC1 is explicit: 'Within ±25% or below = FAIL (a tie is a fail)'."""
    # Strategy identical to B&H => ratio 1.0, below the 1.25x bar.
    closes = [100.0, 120.0, 90.0, 150.0]
    trades = [_trade(1, 3, entry_fill=100.0, exit_fill=150.0)]
    result = evaluate_kill_criteria(
        candidate="TIE", validator_asset="TEST", trades=trades, closes=closes,
    )
    assert result.kc1_ratio is not None
    assert result.kc1_ratio < KC1_MULTIPLE
    assert result.kc1_pass is False
    assert result.phase1_verdict == "FAIL"


def test_kc4_and_kc5_are_reported_unevaluated_not_passed():
    """An unevaluated criterion must never read as a pass — the phase-1
    verdict covers KC1-KC3 only and says so."""
    closes = [100.0, 110.0, 120.0]
    trades = [_trade(1, 2, entry_fill=100.0, exit_fill=110.0)]
    result = evaluate_kill_criteria(
        candidate="X", validator_asset="TEST", trades=trades, closes=closes,
    )
    assert result.kc4_evaluated is False
    assert result.kc4_pass is None
    assert result.kc5_evaluated is False
    assert result.kc5_pass is None


def test_kc2_floor_is_half_the_comparator_return():
    closes = [100.0, 200.0]          # B&H +100%
    # Strategy captures +40% — below the 50% floor of the comparator's +100%.
    trades = [_trade(1, 1, entry_fill=100.0, exit_fill=140.0)]
    result = evaluate_kill_criteria(
        candidate="X", validator_asset="TEST", trades=trades, closes=closes,
    )
    assert result.buy_and_hold.total_return == 1.0
    assert abs(result.strategy.total_return - 0.40) < 1e-9
    assert result.strategy.total_return < KC2_FLOOR * result.buy_and_hold.total_return
    assert result.kc2_pass is False


def test_same_bar_trade_carries_both_legs_cost():
    """Regression for a bug found by the test above: a trade opened and
    closed on the same bar hit the entry branch first, marked to the close,
    and silently dropped the exit fill (and so the exit cost) entirely."""
    closes = [100.0, 200.0]
    trades = [_trade(1, 1, entry_fill=101.0, exit_fill=198.0)]
    curve, _ = build_strategy_curve(trades, closes)
    # Must be fill-to-fill (198/101), never close-based (200/101).
    assert abs(curve[-1] - (198.0 / 101.0)) < 1e-9


def test_kc3_identifies_the_worst_flat_decline_episode():
    """The removed episode must be the contiguous FLAT stretch over which
    buy-and-hold fell most, not merely the longest one."""
    # bars:      0     1      2     3     4     5
    closes = [100.0, 99.0, 60.0, 61.0, 62.0, 63.0]
    # In-market only on the final bar, so bars 1-4 are flat; the deep decline
    # sits inside that flat stretch.
    trades = [_trade(5, 5, entry_fill=62.0, exit_fill=63.0)]
    result = evaluate_kill_criteria(
        candidate="X", validator_asset="TEST", trades=trades, closes=closes,
    )
    assert result.kc3_evaluated is True
    assert result.kc3_episode is not None
    assert result.kc3_episode["bh_return"] < 0.0
    assert result.kc3_episode["start_bar"] == 1
    assert result.kc3_episode["end_bar"] == 4


def test_no_drawdown_avoidance_episode_leaves_kc3_unevaluated():
    """If the candidate never sat out a decline, KC3 has nothing to remove —
    reported as not-evaluated rather than passed by default."""
    closes = [100.0, 110.0, 120.0, 130.0]   # monotonic rise, no decline
    trades = [_trade(1, 2, entry_fill=100.0, exit_fill=120.0)]
    result = evaluate_kill_criteria(
        candidate="X", validator_asset="TEST", trades=trades, closes=closes,
    )
    assert result.kc3_evaluated is False
    assert result.kc3_pass is None


# ---- the 2026-08-28 KC1 amendment (operator ruling, ledger addendum 130) ----
# The gate became "ANY better than buy-and-hold" (strict); the original
# 1.25x multiple survives as a RECORDED benchmark; and the negative-
# comparator branch repairs addendum 128's measured defect (+0.619/-0.716
# read as a fail because dividing by a negative inverts the comparison).

def _flat_then(closes):
    """A one-trade ledger holding the whole window, priced at the closes."""
    return [{"entry_bar_index": 0, "exit_bar_index": len(closes) - 1,
             "entry_fill_price": closes[0], "exit_fill_price": closes[-1]}]


def test_kc1_amendment_the_band_between_gate_and_benchmark():
    """A ratio in (1.0, 1.25) now PASSES the gate and FAILS the benchmark —
    the two verdicts must be separable or the amendment lost its point."""
    from adaptive_apex.strategy_testing.kill_criteria import (
        evaluate_kill_criteria)
    # comparator: up 10% with a 10% mid-way drawdown -> rmd = 1.0
    closes = [100.0, 110.0, 99.0, 110.0]
    # strategy: same window, up 12% with the same 10% drawdown -> rmd = 1.2
    trades = [{"entry_bar_index": 0, "exit_bar_index": 3,
               "entry_fill_price": 100.0, "exit_fill_price": 112.0}]
    r = evaluate_kill_criteria(candidate="band", validator_asset="X",
                               trades=trades, closes=closes)
    assert r.kc1_ratio is not None and 1.0 < r.kc1_ratio < 1.25
    assert r.kc1_pass is True
    assert r.kc1_benchmark_met is False


def test_kc1_amendment_a_tie_still_fails():
    from adaptive_apex.strategy_testing.kill_criteria import (
        evaluate_kill_criteria)
    closes = [100.0, 110.0, 99.0, 110.0]
    r = evaluate_kill_criteria(candidate="tie", validator_asset="X",
                               trades=_flat_then(closes), closes=closes)
    assert abs(r.kc1_ratio - 1.0) < 1e-9
    assert r.kc1_pass is False


def test_kc1_amendment_beating_a_losing_comparator_passes():
    """Addendum 128's defect, repaired: a positive strategy against a
    comparator that LOST money per unit of drawdown passes the gate, and
    the benchmark is None because a multiple across signs means nothing."""
    from adaptive_apex.strategy_testing.kill_criteria import (
        evaluate_kill_criteria)
    closes = [100.0, 60.0, 55.0, 70.0, 65.0]  # buy-and-hold loses 35%
    # the strategy's in-market path dips 60 -> 55 -> 70, so its own
    # drawdown is real and its return-per-maxDD is defined
    trades = [{"entry_bar_index": 1, "exit_bar_index": 3,
               "entry_fill_price": 60.0, "exit_fill_price": 70.0}]
    r = evaluate_kill_criteria(candidate="winner", validator_asset="X",
                               trades=trades, closes=closes)
    assert r.buy_and_hold.return_over_max_dd < 0
    assert r.strategy.return_over_max_dd > 0
    assert r.kc1_pass is True
    assert r.kc1_benchmark_met is None


def test_kc1_amendment_losing_more_than_a_losing_comparator_fails():
    from adaptive_apex.strategy_testing.kill_criteria import (
        evaluate_kill_criteria)
    closes = [100.0, 60.0, 70.0, 65.0]
    # strategy rides the crash AND misses the bounce: strictly worse
    trades = [{"entry_bar_index": 0, "exit_bar_index": 1,
               "entry_fill_price": 100.0, "exit_fill_price": 60.0}]
    r = evaluate_kill_criteria(candidate="worse", validator_asset="X",
                               trades=trades, closes=closes)
    assert r.kc1_pass is False
