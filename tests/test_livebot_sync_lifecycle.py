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


def test_entry_submitted_plus_filled_sync_opens_position():
    bot = make_bot()
    bot.lifecycle.on_entry_submitted("ENTRY1")

    synced = {
        "order_id": "ENTRY1",
        "broker": "kraken",
        "status": {
            "status": "FILLED",
            "requested_quantity": 0.001,
            "filled_quantity": 0.001,
            "remaining_quantity": 0.0,
            "avg_fill_price": 65000.0,
            "close_time": 1000.0,
        },
        "fills": [{"order_id": "ENTRY1", "quantity": 0.001, "price": 65000.0}],
    }

    result = bot.sync_order_into_lifecycle(synced)

    assert result["status"] == "ENTRY_FILL_APPLIED"
    assert bot.lifecycle.position.state == "OPEN"
    assert bot.lifecycle.position.quantity == 0.001
    assert bot.lifecycle.position.entry_price == 65000.0


def test_exit_submitted_plus_filled_sync_closes_position():
    bot = make_bot()
    bot.lifecycle.on_entry_submitted("ENTRY1")
    bot.lifecycle.on_entry_filled(
        quantity=0.001,
        entry_price=65000.0,
        entry_ts=1000.0,
    )
    bot.lifecycle.on_exit_submitted("EXIT1")

    synced = {
        "order_id": "EXIT1",
        "broker": "kraken",
        "status": {
            "status": "FILLED",
            "requested_quantity": 0.001,
            "filled_quantity": 0.001,
            "remaining_quantity": 0.0,
            "avg_fill_price": 66000.0,
            "close_time": 1100.0,
        },
        "fills": [{"order_id": "EXIT1", "quantity": 0.001, "price": 66000.0}],
    }

    result = bot.sync_order_into_lifecycle(synced)

    assert result["status"] == "EXIT_FILL_APPLIED"
    assert bot.lifecycle.position.state == "CLOSED"
    assert bot.lifecycle.position.quantity == 0.0


def test_partial_fill_does_not_open_position():
    bot = make_bot()
    bot.lifecycle.on_entry_submitted("ENTRY1")

    synced = {
        "order_id": "ENTRY1",
        "broker": "kraken",
        "status": {
            "status": "FILLED",
            "requested_quantity": 0.001,
            "filled_quantity": 0.0005,
            "remaining_quantity": 0.0005,
            "avg_fill_price": 65000.0,
            "close_time": 1000.0,
        },
        "fills": [{"order_id": "ENTRY1", "quantity": 0.0005, "price": 65000.0}],
    }

    result = bot.sync_order_into_lifecycle(synced)

    # [Struck 2026-10-07, L23 CR-LIVE-PATH-RESIDUE (CL-121): this test pinned
    # the DEFECT, asserting
    #     result["status"] == "LIFECYCLE_ERROR"
    #     result["reason"] == "partial_fill_not_supported_yet"
    #     bot.lifecycle.position.state == "ERROR"
    # - a short fill latched the bot for good, holding the venue's quantity
    # as zero. Re-scored, not regressed: its name's claim, that ONE read of a
    # short fill does not open a position, still holds (the confirmation
    # gate); the latch it pinned is what the cluster removes. The adoption on
    # the SECOND read is pinned in tests/test_f28_live_path_residue.py.]
    assert result["status"] == "ENTRY_SHORT_PENDING_CONFIRM"
    assert bot.lifecycle.position.state == "ENTRY_SUBMITTED"
    assert not bot.lifecycle.position.state == "OPEN"


def test_duplicate_filled_entry_sync_does_not_reopen_position():
    bot = make_bot()
    bot.lifecycle.on_entry_submitted("ENTRY1")

    synced = {
        "order_id": "ENTRY1",
        "broker": "kraken",
        "status": {
            "status": "FILLED",
            "requested_quantity": 0.001,
            "filled_quantity": 0.001,
            "remaining_quantity": 0.0,
            "avg_fill_price": 65000.0,
            "close_time": 1000.0,
        },
        "fills": [{"order_id": "ENTRY1", "quantity": 0.001, "price": 65000.0}],
    }

    first = bot.sync_order_into_lifecycle(synced)
    second = bot.sync_order_into_lifecycle(synced)

    assert first["status"] == "ENTRY_FILL_APPLIED"
    assert second["status"] == "NO_LIFECYCLE_CHANGE"
    assert bot.lifecycle.position.state == "OPEN"