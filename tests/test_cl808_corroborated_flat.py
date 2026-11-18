"""F16 / CL-808 (b), register L12 (b): a zero fill is confirmed FLAT only when
an INDEPENDENT execution record agrees.

Before this, `live_lifecycle.on_entry_ended` confirmed FLAT on two identical
reads of the order's OWN status (`vol_exec` 0, read twice) and asked nothing
else. A venue whose order record is wrong is wrong twice, so the lifecycle
went FLAT holding a position it did not know of, and the next tick entered
again on top of it. The drill's plant is that world; its twin is the honest
unsolicited cancel, which must still confirm FLAT on its second read.

The independent record is the venue's trade ledger, asked BY ORDER ID through
the adapter's `fill_executions(order_id)` -> (rows, outcome), the contract
`live_ibkr_adapter.fill_executions` already had and the Kraken adapter now
has. Research: research/R-CL808-corroborated-flat-and-halt-page.md.
"""
from __future__ import annotations

from adaptive_apex.runtime import live_lifecycle as ll
from adaptive_apex.runtime import order_race_harness as h


class _MisreportingVenue(h.ScriptedVenue):
    """The venue FILLED the order (its trade ledger and its balance say so),
    while its order record reports it CANCELLED with nothing executed."""

    def misreport_fill_newest(self):
        oid = self.fill_newest()
        self.misreported = oid
        return oid

    def get_order_status(self, order_id):
        st = super().get_order_status(order_id)
        if order_id == getattr(self, "misreported", None):
            st = dict(st, status="CANCELLED", raw_status="canceled",
                      filled_quantity=0.0, avg_fill_price=0.0, notional_cost=0.0,
                      remaining_quantity=st["requested_quantity"])
        return st


def _entered(venue):
    bot = h._new_bot(venue, h.Plants())
    bot.process_symbol(h._INSTRUMENT)
    oid = bot.lifecycle.position.entry_order_id
    assert bot.lifecycle.position.state == "ENTRY_SUBMITTED" and oid
    return bot, oid


def _two_reads(bot, venue, oid):
    a = bot.sync_order_into_lifecycle(venue.sync_order(oid))
    b = bot.sync_order_into_lifecycle(venue.sync_order(oid))
    return a, b


# ------------------------------------------------------------ the plant (RED on HEAD)
def test_a_zero_fill_the_trade_ledger_contradicts_is_never_flat():
    venue = _MisreportingVenue()
    bot, oid = _entered(venue)
    venue.misreport_fill_newest()
    _a, b = _two_reads(bot, venue, oid)
    pos = bot.lifecycle.position
    assert pos.state != "FLAT", (
        "a zero fill the venue's own trade ledger contradicts was confirmed FLAT "
        f"on two reads of the order record alone: {b}")
    assert pos.state == "ERROR"
    assert "trade ledger" in (pos.last_error or "")
    assert bot.reconciliation_required is True
    # and nothing is sent on top of the position the venue holds
    before = venue.accepted_count
    bot.process_symbol(h._INSTRUMENT)
    assert venue.accepted_count == before


# ------------------------------------------------------------ the twin (GREEN on both)
def test_an_honest_unfilled_end_still_confirms_flat_on_its_second_read():
    venue = h.ScriptedVenue()
    bot, oid = _entered(venue)
    venue.cancel_newest()
    a, b = _two_reads(bot, venue, oid)
    assert a["status"] == f"ENTRY_ENDED_{ll.ENDED_PENDING_CONFIRM}"
    assert b["status"] == f"ENTRY_ENDED_{ll.ENDED_FLAT}"
    assert bot.lifecycle.position.state == "FLAT"


# ------------------------------------------------------------ what the check does not require
def test_the_flat_outcome_records_what_corroborated_it():
    venue = h.ScriptedVenue()
    bot, oid = _entered(venue)
    venue.cancel_newest()
    _two_reads(bot, venue, oid)
    last = bot.lifecycle.position.metadata[ll._LAST_OUTCOME]
    assert last["corroborated_by"] == "trade_ledger: no execution for this order"


def test_an_unanswered_trade_ledger_read_holds_the_confirmation_and_retries():
    venue = h.ScriptedVenue()
    answers = [([], "lookup_failed: HTTP 503"), None]

    def flaky(order_id, **kw):
        a = answers.pop(0)
        return a if a is not None else h.ScriptedVenue.fill_executions(venue, order_id, **kw)

    bot, oid = _entered(venue)
    venue.fill_executions = flaky
    venue.cancel_newest()
    a, b = _two_reads(bot, venue, oid)
    assert b["status"] == f"ENTRY_ENDED_{ll.ENDED_PENDING_CONFIRM}"
    assert bot.lifecycle.position.state == "ENTRY_SUBMITTED"
    assert "lookup_failed" in bot.lifecycle.position.metadata[ll._UNCORROBORATED]
    c = bot.sync_order_into_lifecycle(venue.sync_order(oid))
    assert c["status"] == f"ENTRY_ENDED_{ll.ENDED_FLAT}"
    assert ll._UNCORROBORATED not in bot.lifecycle.position.metadata


def test_a_venue_with_no_trade_ledger_read_cannot_confirm_flat_and_errors():
    class _NoLedger(h.ScriptedVenue):
        fill_executions = None

    venue = _NoLedger()
    bot, oid = _entered(venue)
    venue.cancel_newest()
    _a, b = _two_reads(bot, venue, oid)
    assert b["status"] == f"ENTRY_ENDED_{ll.ENDED_ERROR}"
    assert bot.lifecycle.position.state == "ERROR"
    assert "no trade-ledger read" in bot.lifecycle.position.last_error


def test_the_ledger_is_asked_only_on_the_confirming_read():
    venue = h.ScriptedVenue()
    calls = []
    real = venue.fill_executions

    def counted(order_id, **kw):
        calls.append(order_id)
        return real(order_id, **kw)

    bot, oid = _entered(venue)
    venue.fill_executions = counted
    venue.cancel_newest()
    bot.sync_order_into_lifecycle(venue.sync_order(oid))
    assert calls == []                 # the first read costs the venue's counter nothing
    bot.sync_order_into_lifecycle(venue.sync_order(oid))
    assert calls == [oid]


def test_a_lifecycle_caller_that_supplies_nothing_keeps_the_two_read_rule():
    """The lifecycle stays pure: the corroboration is the BOT's read, passed
    in. A direct caller that passes nothing keeps the old rule, and the
    outcome says it was not corroborated, so a reader can tell."""
    life = ll.LiveLifecycleManager(ll.LivePositionState(symbol="BTC-USD"))
    life.position.entry_order_id = "E1"
    life.position.set_state("ENTRY_SUBMITTED")
    assert life.on_entry_ended("E1", "CANCELLED", 0.0) == ll.ENDED_PENDING_CONFIRM
    assert life.on_entry_ended("E1", "CANCELLED", 0.0) == ll.ENDED_FLAT
    assert life.position.metadata[ll._LAST_OUTCOME]["corroborated_by"] is None


def test_a_lost_submit_found_cancelled_is_not_proven_absent_against_the_ledger():
    """The same defect on the lost-submit path (found by the CL-808 gate,
    scripts/mc_cl808_corroborated_flat.py): a submit whose answer was lost is
    found by client id reading CANCELLED with 0 filled while the trade ledger
    holds its fill; on HEAD it was closed ABSENT and the next tick entered on
    top of the position."""
    class _MisreportingKraken(h.KrakenScriptedVenue):
        misreported = None

        def fill_newest(self):
            oid = super().fill_newest()
            if oid is not None and self.misreported is None:
                self.misreported = oid
            return oid

        def get_order_status(self, order_id):
            st = super().get_order_status(order_id)
            if order_id == self.misreported and st.get("status") == "FILLED":
                st = dict(st, status="CANCELLED", filled_quantity=0.0,
                          avg_fill_price=0.0, notional_cost=0.0, close_time=None)
            return st

    r = h.run_schedule((h.LOST_SUBMIT, h.TICK, h.FILL, h.POLL, h.TICK),
                       venue_cls=_MisreportingKraken)
    assert r.venue_overlapping == 0, r
    assert r.lifecycle_state == "ERROR"
    assert ("BLOCKED_BY_RECONCILIATION" in {s for _e, s in r.steps}), r.steps


def test_kraken_fill_executions_asks_the_trade_ledger_by_order_id():
    from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter
    a = LiveKrakenAdapter.__new__(LiveKrakenAdapter)
    asked = []

    def fake(path, data=None):
        asked.append((path, dict(data or {})))
        return {"trades": {
            "T1": {"ordertxid": "OA", "vol": "0.5", "price": "100", "time": 1001.0},
            "T2": {"ordertxid": "OB", "vol": "0.7", "price": "101", "time": 1002.0}},
            "count": 2}

    a._private_request = fake
    rows, outcome = a.fill_executions("OA", since=1000.0)
    assert outcome == "found"
    assert [r["trade_id"] for r in rows] == ["T1"]
    assert rows[0]["quantity"] == 0.5
    assert asked[0][0] == "TradesHistory"
    assert float(asked[0][1]["start"]) < 1000.0          # an overlap before the order opened


def test_kraken_fill_executions_reports_a_failed_read_never_an_empty_one():
    from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter
    a = LiveKrakenAdapter.__new__(LiveKrakenAdapter)

    def boom(path, data=None):
        raise RuntimeError("EAPI:Rate limit exceeded")

    a._private_request = boom
    rows, outcome = a.fill_executions("OA", since=1000.0)
    assert rows == [] and outcome.startswith("lookup_failed:")
