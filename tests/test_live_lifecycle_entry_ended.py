"""`L12 CR-FORWARD-EXPOSURE` — addendum 447's F1 (fault CL-63): an entry the
venue ends unfilled.

Pins: one observation is not a terminal fact (the venue is eventually
consistent); the filled quantity decides, never the status word (FIX
OrdStatus 4, "canceled with or without executions"); Pending Cancel and Done
for Day are not terminal; repeated unfilled entries HALT visibly until a
person re-enables; a fill resets the run; the run survives a restart.
"""

from __future__ import annotations

import pytest

from adaptive_apex.runtime import live_lifecycle as ll
from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager
from adaptive_apex.runtime.live_position_state import LivePositionState


def _life(order="E1"):
    lc = LiveLifecycleManager(LivePositionState(symbol="BTC-USD"))
    lc.on_entry_submitted(order)
    return lc


def test_first_observation_waits_second_identical_one_resets_to_flat():
    lc = _life()
    assert lc.on_entry_ended("E1", "CANCELLED", 0.0) == ll.ENDED_PENDING_CONFIRM
    assert lc.position.state == "ENTRY_SUBMITTED"
    assert lc.on_entry_ended("E1", "CANCELLED", 0.0) == ll.ENDED_FLAT
    assert lc.position.state == "FLAT" and lc.position.entry_order_id is None
    assert lc.position.metadata["last_entry_outcome"]["status"] == "CANCELLED"


def test_a_changed_observation_restarts_the_confirmation():
    lc = _life()
    lc.on_entry_ended("E1", "EXPIRED", 0.0)
    assert lc.on_entry_ended("E1", "CANCELLED", 0.0) == ll.ENDED_PENDING_CONFIRM
    assert lc.on_entry_ended("E1", "CANCELLED", 0.0) == ll.ENDED_FLAT


def test_a_terminal_status_with_a_fill_is_an_error_never_flat():
    lc = _life()
    assert lc.on_entry_ended("E1", "CANCELLED", 0.0004) == ll.ENDED_ERROR
    assert lc.position.state == "ERROR" and "partial" in lc.position.last_error
    assert not lc.position.is_flat


@pytest.mark.parametrize("status", ["PENDING_CANCEL", "DONE_FOR_DAY",
                                    "PENDING_LOOKUP", "FILLED", "UNKNOWN"])
def test_non_terminal_or_filled_words_are_refused(status):
    lc = _life()
    with pytest.raises(ValueError):
        lc.on_entry_ended("E1", status, 0.0)


def test_only_the_entry_in_flight_can_be_ended():
    lc = _life()
    with pytest.raises(RuntimeError):
        lc.on_entry_ended("OTHER", "CANCELLED", 0.0)


def test_repeated_unfilled_entries_halt_visibly_and_a_fill_resets_the_run():
    lc = LiveLifecycleManager(LivePositionState(symbol="BTC-USD"))
    for i in range(ll.HALT_AFTER_UNFILLED - 1):
        lc.on_entry_submitted(f"E{i}")
        lc.on_entry_ended(f"E{i}", "REJECTED", 0.0)
        assert lc.on_entry_ended(f"E{i}", "REJECTED", 0.0) == ll.ENDED_FLAT
    lc.on_entry_submitted("Ex")
    lc.on_entry_ended("Ex", "REJECTED", 0.0)
    assert lc.on_entry_ended("Ex", "REJECTED", 0.0) == ll.ENDED_HALTED
    assert lc.position.state == "ERROR"
    assert "authorized person" in lc.position.last_error

    lc2 = LiveLifecycleManager(LivePositionState(symbol="BTC-USD"))
    lc2.on_entry_submitted("A")
    lc2.on_entry_ended("A", "CANCELLED", 0.0)
    lc2.on_entry_ended("A", "CANCELLED", 0.0)
    lc2.on_entry_submitted("B")
    lc2.on_entry_filled(quantity=0.001, entry_price=100.0, entry_ts=1.0)
    assert lc2.position.metadata["consecutive_unfilled_entries"] == 0


def test_the_bot_routes_a_terminal_unfilled_entry_and_the_run_survives_restart():
    from adaptive_apex.runtime import order_race_harness as h
    r = h.run_schedule((h.TICK, h.VENUE_CANCEL, h.POLL, h.POLL))
    assert r.lifecycle_state == "FLAT"
    assert any(s == (h.POLL, "synced") for s in r.steps)
    # through the BOT's own snapshot and restore, not a hand copy
    venue = h.ScriptedVenue()
    bot = h._new_bot(venue, h.Plants())
    bot.process_symbol(h._INSTRUMENT)
    oid = bot.lifecycle.position.entry_order_id
    venue.cancel_newest()
    bot.sync_order_into_lifecycle(venue.sync_order(oid))
    bot.sync_order_into_lifecycle(venue.sync_order(oid))
    assert bot.lifecycle.position.state == "FLAT"
    snap = bot.snapshot_state()
    bot2 = h._new_bot(venue, h.Plants())
    bot2.restore_state(snap)
    assert bot2.lifecycle.position.metadata[
        "consecutive_unfilled_entries"] == 1
