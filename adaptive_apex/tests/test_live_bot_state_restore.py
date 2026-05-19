from adaptive_apex.runtime.live_bot import LiveBot
from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager
from adaptive_apex.runtime.live_position_state import LivePositionState


class DummyAdapter:
    is_healthy = True
    last_error = None


def make_bot():
    lifecycle = LiveLifecycleManager(LivePositionState(symbol="BTC-USD"))
    return LiveBot(
        adapter=DummyAdapter(),
        lifecycle=lifecycle,
        quantity=0.001,
        validate_only=True,
    )


def test_live_bot_snapshot_and_restore_open_position():
    bot = make_bot()

    bot.lifecycle.on_entry_submitted("ENTRY1")
    bot.lifecycle.on_entry_filled(
        quantity=0.001,
        entry_price=65000.0,
        entry_ts=1000.0,
        stop_bps=100.0,
        target_bps=200.0,
        max_hold_seconds=3600.0,
    )

    snapshot = bot.snapshot_state()

    restored_bot = make_bot()
    result = restored_bot.restore_state(snapshot)

    assert result["status"] == "RESTORED"
    assert restored_bot.lifecycle.position.state == "OPEN"
    assert restored_bot.lifecycle.position.quantity == 0.001
    assert restored_bot.lifecycle.position.entry_price == 65000.0
    assert restored_bot.lifecycle.position.stop_price == 64350.0
    assert restored_bot.lifecycle.position.target_price == 66300.0


def test_live_bot_restore_blocks_empty_state():
    bot = make_bot()

    result = bot.restore_state({})

    assert result["status"] == "RESTORE_BLOCKED"
    assert result["reason"] == "empty_state"


def test_live_bot_restore_blocks_missing_lifecycle():
    bot = make_bot()

    result = bot.restore_state({"orders": {}})

    assert result["status"] == "RESTORE_BLOCKED"
    assert result["reason"] == "missing_lifecycle_state"