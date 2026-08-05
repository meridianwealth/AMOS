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
