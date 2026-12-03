"""F26 / CL-810 (d), (e), (f): the live-path residue of L23, built as
research/R-CL810-order-race-residue.md section 3 recommends (engineering, no
ruling; R-F28-1 itself was ruled CONFIRM HOLD, ledger addendum 1580).

(d) the order-race harness graded every WORKING partial DIVERGED. It now has
    IN_FLIGHT for an entry still working at the venue, seen by the reconciler,
    behind a held gate; and a LIVENESS leg: the harness ends the order and
    settles again, and the grade stands only on a correct end.
(e) F23's triangle read two literals, both wrongly on HEAD. It now reads the
    lifecycle's own policy and the F28 gate's widened sender net.
(f) an OVERFILLED report was booked and forgotten. It is now journalled, kept
    on the position, and holds the entry gate.

Each plant is named for the guard it removes; each twin runs the same path
healthy. No test reaches a venue.
"""
from __future__ import annotations

import os
import sys

import pytest

from adaptive_apex.runtime import live_lifecycle as ll
from adaptive_apex.runtime import order_race_harness as h
from adaptive_apex.runtime.live_bot import LiveBot
from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.join(REPO, "scripts") not in sys.path:
    sys.path.insert(0, os.path.join(REPO, "scripts"))

import f23_race_triangle as tri      # noqa: E402
import mc_f28_live_path as f28       # noqa: E402

HALF = h.QUANTITY / 2.0


# ------------------------------------------------------------------ (d)
def test_cl810_d_twin_working_partial_is_in_flight_and_converges():
    """CL-810 (d) twin: a working partial reads IN_FLIGHT and, once the venue
    ends it, the bot is CLEAN and OPEN at the executed quantity."""
    r, venue, bot = f28.run_short(("TICK", "PARTIAL"))
    assert r.outcome == h.IN_FLIGHT, (r.outcome, r.detail)
    assert "CLEAN" in r.continuation
    assert bot.lifecycle.position.state == "OPEN"
    assert bot.lifecycle.position.quantity == pytest.approx(HALF)
    assert not bot.reconciliation_required


def test_cl810_d_twin_working_partial_below_the_floor_ends_dust():
    """CL-810 (d) twin: below the venue's floor the continuation is a named DUST."""
    r, venue, bot = f28.run_short(("TICK", "PARTIAL"), floor=0.6 * h.QUANTITY)
    assert r.outcome == h.IN_FLIGHT, (r.outcome, r.detail)
    assert "DUST" in r.continuation and bot.reconciliation_required


def test_cl810_d_plant_released_gate_is_not_in_flight(monkeypatch):
    """CL-810 (d) plant: a working partial whose gate is RELEASED mid-flight
    must not hide under IN_FLIGHT."""
    real = LiveBot.reconcile

    def released(self):
        out = real(self)
        self.reconciliation_required = False      # planted: the gate let go
        return out
    monkeypatch.setattr(LiveBot, "reconcile", released)
    r, _venue, _bot = f28.run_short(("TICK", "PARTIAL"))
    assert r.outcome != h.IN_FLIGHT, (r.outcome, r.detail)
    assert r.outcome == h.DIVERGED


def test_cl810_d_plant_never_adopts_after_the_end_reads_diverged(monkeypatch):
    """CL-810 (d) plant: a lifecycle that never adopts once the venue ends the
    order fails the liveness leg: DIVERGED, with the continuation named."""
    monkeypatch.setattr(LiveLifecycleManager, "on_entry_ended",
                        lambda self, *a, **k: ll.ENDED_PENDING_CONFIRM)
    r, _venue, _bot = f28.run_short(("TICK", "PARTIAL"))
    assert r.outcome == h.DIVERGED, (r.outcome, r.detail)
    assert r.continuation and "did not converge" in r.detail


def test_cl810_d_twin_an_unfilled_working_order_is_unchanged():
    """CL-810 (d) twin: an order with no execution still reads CLEAN, and the
    liveness leg does not run."""
    r = h.run_schedule((h.TICK,), venue_cls=h.KrakenScriptedVenue)
    assert r.outcome == h.CLEAN and r.continuation == ""


# ------------------------------------------------------------------ (e)
def test_cl810_e_triangle_reads_the_lifecycle_policy(monkeypatch):
    """CL-810 (e): the partial probe reads PARTIAL_ENTRY_POLICY, not a literal."""
    assert tri.measure_code()["partial_fill_marks_lifecycle_error"] is False
    monkeypatch.setattr(ll, "PARTIAL_ENTRY_POLICY", "ERROR")
    assert tri.measure_code()["partial_fill_marks_lifecycle_error"] is True


def test_cl810_e_triangle_lock_probe_reads_the_sender_net(monkeypatch):
    """CL-810 (e): the lock probe is the F28 L4 net; one unlocked sender reds it."""
    assert tri.measure_code()["live_runner_single_instance_guard"] is True
    monkeypatch.setattr(f28, "order_sending_entry_points",
                        lambda: {"scripts/planted_sender.py": False,
                                 "adaptive_apex/run_live_loop.py": True})
    assert tri.measure_code()["live_runner_single_instance_guard"] is False


def test_cl810_e_sender_net_sees_every_adapter_sender():
    """CL-810 (e): the widened net sees the four senders the old net missed."""
    found = f28.order_sending_entry_points()
    assert {"adaptive_apex/run_live_bot.py", "adaptive_apex/run_live_loop.py",
            "scripts/loop_bars.py", "scripts/t2_live_run.py",
            "scripts/crypto_probe_run.py", "scripts/postonly_probe_live.py"} <= set(found)
    assert all(found.values()), {k: v for k, v in found.items() if not v}


# ------------------------------------------------------------------ (f)
class _OverfillVenue(h.KrakenScriptedVenue):
    """The venue executes 1.5x the request on FILL (research 1.3's world)."""
    factor = 1.5

    def fill_newest(self):
        oid = self.newest_open()
        if oid is None:
            return None
        o = self.orders[oid]
        o["status"], o["vol_exec"], o["price"] = "FILLED", o["vol"] * self.factor, 100.0
        self.position_qty += o["vol_exec"]
        return oid


class _Log:
    def __init__(self):
        self.rows = []

    def append(self, kind, durable=False, **fields):
        self.rows.append((kind, fields))


def _overfill_run(factor):
    _OverfillVenue.factor = factor
    venue = _OverfillVenue()
    bot = h._new_bot(venue, h.Plants())
    bot.event_log = _Log()
    venue.tick += 1
    bot.process_symbol(h._INSTRUMENT)
    venue.fill_newest()
    oid = bot.lifecycle.position.entry_order_id
    out = bot.sync_order_into_lifecycle(venue.sync_order(oid))
    return out, bot


def test_cl810_f_plant_overfill_is_journalled_and_holds_the_gate():
    """CL-810 (f) plant: an OVERFILLED report is booked at the venue's
    quantity, journalled, kept on the position, and holds the gate."""
    out, bot = _overfill_run(1.5)
    pos = bot.lifecycle.position
    assert pos.state == "OPEN" and pos.quantity == pytest.approx(1.5 * h.QUANTITY)
    assert out["fill_anomaly"]["kind"] == "OVERFILLED"
    assert pos.metadata["fill_anomaly"]["executed"] == pytest.approx(1.5 * h.QUANTITY)
    assert bot.reconciliation_required is True
    assert any(k == "VENUE_GUARD" and f.get("event") == "fill_overfilled"
               for k, f in bot.event_log.rows)


def test_cl810_f_twin_exact_fill_raises_nothing():
    """CL-810 (f) twin: an exact fill books, journals no anomaly, holds no gate."""
    out, bot = _overfill_run(1.0)
    assert "fill_anomaly" not in out
    assert "fill_anomaly" not in bot.lifecycle.position.metadata
    assert bot.reconciliation_required is False
    assert not any(f.get("event") == "fill_overfilled" for _k, f in bot.event_log.rows)


def test_cl810_f_twin_one_lot_rounding_is_not_overfilled_but_one_lot_over_is():
    """CL-810 (f) pre-mortem: FILL_TOLERANCE against Kraken's 8 lot decimals.
    Equal quantities on the venue's own grid never read OVERFILLED; one lot
    (1e-8) above a 0.001 request does."""
    from adaptive_apex.runtime.partial_position import FillState, assess_fill
    assert assess_fill("x", 0.001, float("0.00100000")).state is FillState.COMPLETE
    assert assess_fill("x", 0.001, float("0.00100001")).state is FillState.OVERFILLED


def test_cl810_f_twin_after_an_agreeing_reconcile_the_gate_releases():
    """CL-810 (f): the gate is held until a reconcile finds book and venue agree."""
    out, bot = _overfill_run(1.5)
    assert bot.reconciliation_required is True
    bot.reconcile()
    bot.reconcile()
    assert bot.reconciliation_required is False
    assert bot.lifecycle.position.metadata["fill_anomaly"]["kind"] == "OVERFILLED"
