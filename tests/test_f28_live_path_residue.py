"""`L23 CR-LIVE-PATH-RESIDUE` — faults CL-121 (a short fill latched the bot)
and CL-122 (nothing stopped two live runners on one account).

Pins: a short entry is adopted at its FILLED quantity and average price on a
second identical read, never the first; below the venue's minimum it is DUST
and a person's; an unknown minimum is recorded as unknown, never as zero; a
partial is a fill for the unfilled run; `PARTIAL_ENTRY_POLICY = "ERROR"`
restores the ratified R-F16-2 fill clause exactly; a later read of the applied
entry only ever RAISES it (executed volume never shrinks) and never latches;
one live runner per venue account, held by the OS and released by its death;
every order-sending entry point takes the lock. Gate:
`scripts/mc_f28_live_path.py`. Research: `research/R-F28-live-path-residue.md`.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

from adaptive_apex.runtime import account_lock as al
from adaptive_apex.runtime import live_lifecycle as ll
from adaptive_apex.runtime.live_bot import LiveBot
from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager
from adaptive_apex.runtime.live_position_state import LivePositionState

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _life(order="E1"):
    lc = LiveLifecycleManager(LivePositionState(symbol="BTC-USD"))
    lc.on_entry_submitted(order)
    return lc


# ------------------------------------------------------------ the lifecycle
def test_a_short_cancel_with_a_price_is_adopted_on_the_second_identical_read():
    lc = _life()
    assert lc.on_entry_ended("E1", "CANCELLED", 0.0004, 100.0) == ll.ENDED_PENDING_CONFIRM
    assert lc.position.state == "ENTRY_SUBMITTED"
    assert lc.on_entry_ended("E1", "CANCELLED", 0.0004, 100.0) == ll.ENDED_PARTIAL_OPEN
    assert lc.position.state == "OPEN"
    assert lc.position.quantity == 0.0004 and lc.position.entry_price == 100.0
    out = lc.position.metadata["last_entry_outcome"]
    assert out["adopted"] is True and out["dust_floor"] == "UNKNOWN"


def test_a_changed_read_restarts_the_confirmation():
    lc = _life()
    lc.on_entry_short("E1", "CANCELLED", 0.0002, 100.0)          # stale, understated
    assert lc.on_entry_short("E1", "CANCELLED", 0.0004, 100.0) == ll.ENDED_PENDING_CONFIRM
    assert lc.on_entry_short("E1", "CANCELLED", 0.0004, 100.0) == ll.ENDED_PARTIAL_OPEN
    assert lc.position.quantity == 0.0004


def test_a_filled_report_below_the_request_is_short_and_a_full_one_is_refused():
    lc = _life()
    with pytest.raises(ValueError):
        lc.on_entry_short("E1", "FILLED", 0.001, 100.0, requested_quantity=0.001)
    with pytest.raises(ValueError):
        lc.on_entry_short("E1", "FILLED", 0.0005, 100.0)            # no request known
    lc.on_entry_short("E1", "FILLED", 0.0005, 100.0, requested_quantity=0.001)
    assert lc.on_entry_short("E1", "FILLED", 0.0005, 100.0,
                             requested_quantity=0.001) == ll.ENDED_PARTIAL_OPEN


def test_below_the_venues_minimum_it_is_dust_and_a_persons():
    lc = _life()
    lc.on_entry_short("E1", "CANCELLED", 0.00005, 100.0, dust_floor=0.0001)
    assert lc.on_entry_short("E1", "CANCELLED", 0.00005, 100.0,
                             dust_floor=0.0001) == ll.ENDED_DUST
    assert lc.position.state == "ERROR" and lc.position.last_error.startswith("DUST")
    assert lc.position.metadata["last_entry_outcome"]["dust"] is True


def test_at_or_above_the_minimum_it_opens():
    lc = _life()
    lc.on_entry_short("E1", "CANCELLED", 0.0001, 100.0, dust_floor=0.0001)
    assert lc.on_entry_short("E1", "CANCELLED", 0.0001, 100.0,
                             dust_floor=0.0001) == ll.ENDED_PARTIAL_OPEN


@pytest.mark.parametrize("policy", ["ADOPT", "ERROR"])
def test_without_an_average_price_there_is_nothing_to_open_at(policy, monkeypatch):
    monkeypatch.setattr(ll, "PARTIAL_ENTRY_POLICY", policy)
    lc = _life()
    assert lc.on_entry_short("E1", "CANCELLED", 0.0004, 0.0) == ll.ENDED_ERROR
    assert lc.position.state == "ERROR"


def test_policy_error_restores_the_ratified_fill_clause_exactly(monkeypatch):
    """R-F16-2 (addendum 625): "goes to ERROR on any fill" — on the first
    read, as before this cluster."""
    monkeypatch.setattr(ll, "PARTIAL_ENTRY_POLICY", "ERROR")
    lc = _life()
    assert lc.on_entry_ended("E1", "CANCELLED", 0.0004, 100.0) == ll.ENDED_ERROR
    assert "partial" in lc.position.last_error and not lc.position.is_flat


def test_a_partial_is_a_fill_for_the_unfilled_run():
    lc = LiveLifecycleManager(LivePositionState(symbol="BTC-USD"))
    lc.on_entry_submitted("A")
    lc.on_entry_ended("A", "REJECTED", 0.0)
    lc.on_entry_ended("A", "REJECTED", 0.0)
    assert lc.position.metadata["consecutive_unfilled_entries"] == 1
    lc.on_entry_submitted("B")
    lc.on_entry_ended("B", "CANCELLED", 0.0004, 100.0)
    lc.on_entry_ended("B", "CANCELLED", 0.0004, 100.0)
    assert lc.position.metadata["consecutive_unfilled_entries"] == 0


def test_a_reread_of_the_applied_entry_only_ever_raises_it():
    lc = _life()
    lc.on_entry_filled(quantity=0.0005, entry_price=100.0, entry_ts=1.0)
    assert lc.on_entry_reread("E1", 0.00025, 100.0) == ll.REREAD_STALE
    assert lc.position.quantity == 0.0005 and lc.position.state == "OPEN"
    assert lc.on_entry_reread("E1", 0.0008, 101.0) == ll.REREAD_RAISED
    assert lc.position.quantity == 0.0008 and lc.position.entry_price == 101.0
    with pytest.raises(RuntimeError):
        lc.on_entry_reread("OTHER", 0.001, 100.0)


# ------------------------------------------------------------ the bot
class _Venue:
    is_healthy = True
    last_error = None

    def __init__(self, floor=None, raises=False):
        self.floor, self.raises, self.asked = floor, raises, []

    def dust_floor(self, symbol):
        self.asked.append(symbol)
        if self.raises:
            raise RuntimeError("EService:Unavailable")
        return self.floor


def _bot(adapter):
    return LiveBot(adapter=adapter,
                   lifecycle=LiveLifecycleManager(LivePositionState(symbol="BTC-USD")),
                   quantity=0.001, validate_only=True)


def _sync(bot, status, filled, requested=0.001, price=100.0, oid="E1"):
    return bot.sync_order_into_lifecycle({
        "order_id": oid, "broker": "kraken",
        "status": {"status": status, "requested_quantity": requested,
                   "filled_quantity": filled,
                   "remaining_quantity": requested - filled,
                   "avg_fill_price": price, "close_time": 1000.0,
                   "symbol": "BTC-USD"},
        "fills": []})


@pytest.mark.parametrize("status", ["FILLED", "CANCELLED", "EXPIRED"])
def test_both_call_sites_adopt_a_confirmed_short_entry(status):
    bot = _bot(_Venue(floor=0.0001))
    bot.lifecycle.on_entry_submitted("E1")
    first = _sync(bot, status, 0.0005)
    assert first["status"].endswith("PENDING_CONFIRM")
    second = _sync(bot, status, 0.0005)
    assert second["status"].endswith("PARTIAL_OPEN"), second
    pos = bot.lifecycle.position
    assert pos.state == "OPEN" and pos.quantity == 0.0005 and pos.entry_ts == 1000.0


def test_an_unanswered_minimum_is_unknown_never_zero():
    bot = _bot(_Venue(raises=True))
    bot.lifecycle.on_entry_submitted("E1")
    _sync(bot, "FILLED", 0.0005)
    _sync(bot, "FILLED", 0.0005)
    assert bot.lifecycle.position.metadata["last_entry_outcome"]["dust_floor"] == "UNKNOWN"


def test_the_bot_reads_the_venues_minimum_and_refuses_dust():
    v = _Venue(floor=0.0006)
    bot = _bot(v)
    bot.lifecycle.on_entry_submitted("E1")
    _sync(bot, "CANCELLED", 0.0005)
    out = _sync(bot, "CANCELLED", 0.0005)
    assert out["status"] == "ENTRY_ENDED_DUST" and v.asked == ["BTC-USD", "BTC-USD"]


def test_a_reread_keeps_the_named_dust_reason():
    """Found by the gate's dust world: the residual branch overwrote DUST
    with the generic `partial_fill_not_supported_yet` on the next read."""
    bot = _bot(_Venue(floor=0.0006))
    bot.lifecycle.on_entry_submitted("E1")
    _sync(bot, "FILLED", 0.0005)
    _sync(bot, "FILLED", 0.0005)
    assert bot.lifecycle.position.last_error.startswith("DUST")
    _sync(bot, "FILLED", 0.0005)
    assert bot.lifecycle.position.last_error.startswith("DUST")


def test_a_stale_short_read_of_an_applied_full_fill_does_not_latch():
    """The THIRD latch, found by the gate's STALE_POLL worlds: a full fill
    applied, then a lagged read reporting it short, went to ERROR over a
    correct position."""
    bot = _bot(_Venue())
    bot.lifecycle.on_entry_submitted("E1")
    assert _sync(bot, "FILLED", 0.001)["status"] == "ENTRY_FILL_APPLIED"
    out = _sync(bot, "FILLED", 0.0005)
    assert out["status"] == "NO_LIFECYCLE_CHANGE", out
    assert bot.lifecycle.position.state == "OPEN"
    assert bot.lifecycle.position.quantity == 0.001


def test_an_equal_reread_of_an_adopted_short_entry_does_not_latch():
    bot = _bot(_Venue())
    bot.lifecycle.on_entry_submitted("E1")
    _sync(bot, "FILLED", 0.0005)
    _sync(bot, "FILLED", 0.0005)
    out = _sync(bot, "FILLED", 0.0005)
    assert out["status"] == "NO_LIFECYCLE_CHANGE"
    assert bot.lifecycle.position.state == "OPEN"


def test_a_higher_reread_raises_an_understated_adoption():
    bot = _bot(_Venue())
    bot.lifecycle.on_entry_submitted("E1")
    _sync(bot, "FILLED", 0.00025)
    _sync(bot, "FILLED", 0.00025)                 # two stale reads: K=2's limit
    out = _sync(bot, "FILLED", 0.0005)
    assert out["status"] == "ENTRY_REREAD_RAISED"
    assert bot.lifecycle.position.quantity == 0.0005


def test_the_adopted_position_survives_a_restart():
    bot = _bot(_Venue())
    bot.lifecycle.on_entry_submitted("E1")
    _sync(bot, "CANCELLED", 0.0005)
    _sync(bot, "CANCELLED", 0.0005)
    snap = bot.snapshot_state()
    again = _bot(_Venue())
    assert again.restore_state(snap)["status"] == "RESTORED"
    pos = again.lifecycle.position
    assert pos.state == "OPEN" and pos.quantity == 0.0005


# ------------------------------------------------------------ the lock
def test_the_key_is_the_venue_and_never_empty():
    assert al.account_key("Kraken") == "kraken"
    assert al.account_key("kraken", "second") == "kraken-second"
    with pytest.raises(ValueError):
        al.account_key("  ")


def test_acquire_release_and_the_holder_record(tmp_path):
    lk = al.AccountLock("kraken", lock_dir=str(tmp_path))
    rec = lk.acquire(started="T0", entry_point="test")
    assert lk.held and rec["pid"] == os.getpid() and lk.holder()["started"] == "T0"
    with pytest.raises(RuntimeError):
        lk.acquire(started="T1")                   # never silently nested
    lk.release()
    assert not lk.held and lk.holder() is None
    lk.release()                                   # idempotent


def test_a_stale_holder_record_alone_refuses_nothing(tmp_path):
    with open(tmp_path / "live-kraken.holder.json", "w") as fh:
        json.dump({"pid": 999999, "entry_point": "dead", "started": "x"}, fh)
    with al.AccountLock("kraken", lock_dir=str(tmp_path)) as lk:
        assert lk.acquire(started="T")["pid"] == os.getpid()


_HOLD = r'''
import sys, time
sys.path.insert(0, sys.argv[1])
from adaptive_apex.runtime import account_lock as al
lk = al.AccountLock("kraken", lock_dir=sys.argv[2])
lk.acquire(started="child", entry_point="holder")
print("HELD", flush=True)
time.sleep(120)
'''


def test_a_second_process_is_refused_naming_the_holder_and_death_releases_it(tmp_path):
    p = subprocess.Popen([sys.executable, "-c", _HOLD, REPO, str(tmp_path)],
                         stdout=subprocess.PIPE, text=True)
    try:
        assert p.stdout.readline().strip() == "HELD"
        lk = al.AccountLock("kraken", lock_dir=str(tmp_path), timeout=0.3)
        with pytest.raises(al.AccountLockHeld) as exc:
            lk.acquire(started="T")
        assert f"pid {p.pid}" in str(exc.value) and "holder" in str(exc.value)
    finally:
        p.kill()
        p.wait()
    again = al.AccountLock("kraken", lock_dir=str(tmp_path))
    assert again.acquire(started="T2")["pid"] == os.getpid()   # within ACQUIRE_TIMEOUT_S
    again.release()


def test_every_order_sending_entry_point_takes_the_lock():
    """A new runner that builds an order-sending LiveBot on a real broker
    and forgets the lock fails here — the lock's own stated limit is a
    process that never asks for it."""
    sys.path.insert(0, os.path.join(REPO, "scripts"))
    import mc_f28_live_path as g
    found = g.order_sending_entry_points()
    assert {"adaptive_apex/run_live_loop.py", "adaptive_apex/run_live_bot.py"} <= set(found)
    assert all(found.values()), {k: v for k, v in found.items() if not v}


def test_the_gate_conforms_to_r24():
    from tools import r24_conformance as r
    decl = r.read_r24(os.path.join(REPO, "scripts", "mc_f28_live_path.py"))
    assert r.conforms(decl) == []
