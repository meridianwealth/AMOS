from adaptive_apex.runtime.live_position_state import LivePositionState
from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager


def test_entry_fill_opens_position():
    position = LivePositionState(symbol="BTC-USD")
    lifecycle = LiveLifecycleManager(position)

    lifecycle.on_entry_submitted("ENTRY1")
    lifecycle.on_entry_filled(
        quantity=0.001,
        entry_price=65000.0,
        entry_ts=1000.0,
        stop_bps=100.0,
        target_bps=200.0,
        max_hold_seconds=3600.0,
    )

    assert position.state == "OPEN"
    assert position.quantity == 0.001
    assert position.entry_price == 65000.0
    assert position.stop_price == 64350.0
    assert position.target_price == 66300.0


def test_stop_loss_creates_exit_intent():
    position = LivePositionState(symbol="BTC-USD")
    lifecycle = LiveLifecycleManager(position)

    lifecycle.on_entry_submitted("ENTRY1")
    lifecycle.on_entry_filled(
        quantity=0.001,
        entry_price=65000.0,
        entry_ts=1000.0,
        stop_bps=100.0,
        target_bps=200.0,
    )

    intent = lifecycle.evaluate_exit(current_price=64300.0, now_ts=1200.0)

    assert intent is not None
    assert intent["action"] == "EXIT"
    assert intent["reason"] == "STOP_LOSS"


def test_take_profit_creates_exit_intent():
    position = LivePositionState(symbol="BTC-USD")
    lifecycle = LiveLifecycleManager(position)

    lifecycle.on_entry_submitted("ENTRY1")
    lifecycle.on_entry_filled(
        quantity=0.001,
        entry_price=65000.0,
        entry_ts=1000.0,
        stop_bps=100.0,
        target_bps=200.0,
    )

    intent = lifecycle.evaluate_exit(current_price=66400.0, now_ts=1200.0)

    assert intent is not None
    assert intent["reason"] == "TAKE_PROFIT"


def test_time_exit_creates_exit_intent():
    position = LivePositionState(symbol="BTC-USD")
    lifecycle = LiveLifecycleManager(position)

    lifecycle.on_entry_submitted("ENTRY1")
    lifecycle.on_entry_filled(
        quantity=0.001,
        entry_price=65000.0,
        entry_ts=1000.0,
        max_hold_seconds=3600.0,
    )

    intent = lifecycle.evaluate_exit(current_price=65100.0, now_ts=4601.0)

    assert intent is not None
    assert intent["reason"] == "TIME_EXIT"


def test_no_duplicate_exit_order():
    position = LivePositionState(symbol="BTC-USD")
    lifecycle = LiveLifecycleManager(position)

    lifecycle.on_entry_submitted("ENTRY1")
    lifecycle.on_entry_filled(
        quantity=0.001,
        entry_price=65000.0,
        entry_ts=1000.0,
        stop_bps=100.0,
    )

    intent = lifecycle.evaluate_exit(current_price=64300.0, now_ts=1200.0)
    assert intent is not None

    lifecycle.on_exit_submitted("EXIT1")

    second_intent = lifecycle.evaluate_exit(current_price=64200.0, now_ts=1210.0)

    assert position.state == "EXIT_SUBMITTED"