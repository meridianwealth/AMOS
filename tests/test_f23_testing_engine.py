"""F23-TESTING-ENGINE-LOG (CL-64, CL-67, CL-68, CL-70, CL-71, CL-73).

Each test pins one claim a mechanism makes about itself; the gate is
`scripts/mc_f23_testing_engine.py`, the research
`research/R-F23-testing-engine-log.md`.
"""
from __future__ import annotations

import math
import os

import pytest

from adaptive_apex.execution import venue_errors as ve
from adaptive_apex.execution.live_adapter_base import LiveAdapterBase
from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter
from adaptive_apex.runtime import order_event_log as oel
from adaptive_apex.runtime import order_race_harness as h
from adaptive_apex.runtime import submit_resolution as sr
from adaptive_apex.runtime.account_sync import (
    ADOPT_POSITION, FOREIGN_ORDER, AccountSync, book_invariant)
from adaptive_apex.runtime.live_bot import (
    BREAKER_AFTER, REFUSAL_HALT_AFTER, LiveBot)
from adaptive_apex.runtime.live_lifecycle import LiveLifecycleManager
from adaptive_apex.runtime.live_position_state import LivePositionState
from adaptive_apex.runtime.live_risk import LiveRiskManager
from adaptive_apex.runtime.order_rejection import RejectionClass
from adaptive_apex.runtime.reconciler import PerIdentityReconciler
from adaptive_apex.runtime.venue_guard import (
    ORDERS, OURS, THEIRS, UNDETERMINED, ClockCheck, DeadMan, classify_outage,
    mode_permits)
from adaptive_apex.testing.promotion_judge import STOP_Z, shortfall_ci_gate


# ------------------------------------------------------------ CL-67 vocabulary
@pytest.mark.parametrize("code,op,klass", [
    ("EOrder:Insufficient funds", ve.SUBMIT, RejectionClass.PERMANENT),
    ("EGeneral:Invalid arguments:volume", ve.SUBMIT, RejectionClass.PERMANENT),
    ("EAPI:Rate limit exceeded", ve.SUBMIT, RejectionClass.TRANSIENT),
    ("EAPI:Invalid nonce", ve.SUBMIT, RejectionClass.TRANSIENT),
    ("EService:Market in cancel_only mode", ve.SUBMIT, RejectionClass.TRANSIENT),
    ("EService:Deadline elapsed", ve.SUBMIT, RejectionClass.AMBIGUOUS),
    ("EService:Unavailable", ve.SUBMIT, RejectionClass.AMBIGUOUS),
    ("EService:Unavailable", ve.READ, RejectionClass.TRANSIENT),
    ("TRANSPORT:Timeout", ve.SUBMIT, RejectionClass.AMBIGUOUS),
    ("EGeneral:Something new", ve.SUBMIT, RejectionClass.UNCLASSIFIED),
])
def test_kraken_vocabulary_is_classed_by_operation(code, op, klass):
    assert ve.classify_kraken([code], op) is klass


def test_a_permanent_code_wins_over_an_ambiguous_one():
    codes = ["EService:Unavailable", "EOrder:Insufficient funds"]
    assert ve.classify_kraken(codes, ve.SUBMIT) is RejectionClass.PERMANENT


def test_an_untyped_exception_stays_unclassified_and_may_exist():
    r = ve.refusal_of(RuntimeError("timeout"))
    assert r.rejection_class is RejectionClass.UNCLASSIFIED and r.order_may_exist


def test_nonce_never_repeats_when_the_clock_steps_back():
    t = iter([1000.0, 1000.0, 999.0, 1000.5])
    n = ve.NonceSource(clock=lambda: next(t))
    seq = [n.next() for _ in range(4)]
    assert seq == sorted(set(seq)) and len(seq) == 4


def test_the_venue_client_id_fits_kraken_and_is_deterministic():
    tag = "AMOS1-S123-20261007T101500-1"
    assert len(tag) > 18                    # too long for Kraken free text
    cid = ve.venue_client_order_id(tag)
    assert len(cid) == 32 and int(cid, 16) >= 0
    assert cid == ve.venue_client_order_id(tag)


# ------------------------------------------------------------ CL-70 journal
def test_journal_rows_carry_ids_times_sequence_and_a_checksum(tmp_path):
    clock = iter([10.0, 11.0, 12.0])
    log = oel.OrderEventLog(str(tmp_path / "e.jsonl"), clock=lambda: next(clock))
    log.append(oel.SUBMIT_INTENT, ts_origin="1000", decision_id="D", tag="T",
               client_order_id="C", symbol="BTC-USD")
    log.append(oel.SUBMIT_ACK, ts_origin="1000", decision_id="D", tag="T",
               client_order_id="C", venue_order_id="V1")
    rows = oel.read(str(tmp_path / "e.jsonl")).rows
    assert [r["seq"] for r in rows] == [1, 2]
    assert rows[0]["ts_observed"] == 10.0 and rows[0]["ts_origin"] == "1000"
    assert all(oel.answers_five(rows, "C").values())


def test_a_torn_tail_is_read_and_a_middle_corruption_is_named(tmp_path):
    p = tmp_path / "e.jsonl"
    log = oel.OrderEventLog(str(p))
    for i in range(3):
        log.append(oel.RECONCILE, detail=str(i))
    lines = p.read_bytes().split(b"\n")
    lines[1] = lines[1].replace(b'"1"', b'"X"')      # checksum now wrong
    p.write_bytes(b"\n".join(lines) + b'{"half')
    r = oel.read(str(p))
    assert r.torn_tail and r.corrupt_lines == [2] and len(r.rows) == 2


def test_an_unanswered_intent_is_found(tmp_path):
    log = oel.OrderEventLog(str(tmp_path / "e.jsonl"))
    log.append(oel.SUBMIT_INTENT, client_order_id="A")
    log.append(oel.SUBMIT_INTENT, client_order_id="B")
    log.append(oel.SUBMIT_REFUSED, client_order_id="A")
    rows = oel.read(str(tmp_path / "e.jsonl")).rows
    assert [r["client_order_id"] for r in oel.unanswered_intents(rows)] == ["B"]


def test_the_journal_refuses_an_unknown_kind(tmp_path):
    with pytest.raises(oel.OrderEventLogMisuse):
        oel.OrderEventLog(str(tmp_path / "e.jsonl")).append("NOPE")


# ------------------------------------------------------------ resolution
def test_found_adopts_and_a_failed_lookup_is_never_absent():
    assert sr.resolve(found={"order_id": "V"}, lookup_failed=False, empty_lookups=0,
                      now=None, deadline=None, clock_verified=False).verdict == sr.ADOPT
    assert sr.resolve(found=None, lookup_failed=True, empty_lookups=9, now=1e9,
                      deadline=0, clock_verified=True).verdict == sr.UNKNOWN


def test_the_deadline_proves_absence_only_on_a_verified_clock():
    past = dict(found=None, lookup_failed=False, empty_lookups=1, now=100.0, deadline=90.0)
    assert sr.resolve(clock_verified=True, **past).verdict == sr.ABSENT
    assert sr.resolve(clock_verified=False, **past).verdict == sr.UNKNOWN
    early = dict(past, now=91.0)
    assert sr.resolve(clock_verified=True, **early).verdict == sr.UNKNOWN


def test_without_a_deadline_absence_takes_the_stated_confirmations():
    kw = dict(found=None, lookup_failed=False, now=None, deadline=None, clock_verified=False)
    assert sr.resolve(empty_lookups=sr.ABSENT_CONFIRMATIONS - 1, **kw).verdict == sr.UNKNOWN
    assert sr.resolve(empty_lookups=sr.ABSENT_CONFIRMATIONS, **kw).verdict == sr.ABSENT


# ------------------------------------------------------------ CL-73 guard
def test_venue_modes_are_read_as_the_venue_states_them():
    assert mode_permits("online")[0]
    assert not mode_permits("maintenance")[0] and not mode_permits("cancel_only")[0]
    assert not mode_permits("post_only", "MKT")[0]
    assert mode_permits("limit_only", "LIMIT")[0] and not mode_permits("limit_only", "MKT")[0]
    assert not mode_permits(None)[0]


def test_clock_check_and_dead_man_plan():
    c = ClockCheck()
    assert c.observe(100.0, 100.4)["verified"] and not c.observe(100.0, 102.0)["verified"]
    assert not ClockCheck().verified
    d = DeadMan()
    assert d.plan(entry_resting=False) is None
    t = d.plan(entry_resting=True)
    d.sent(t)
    assert t == 60 and d.armed and d.plan(entry_resting=False) == 0
    d.sent(0)
    assert d.plan(entry_resting=False) is None


def test_outage_side():
    assert classify_outage(public_ok=True, private_ok=True, status="maintenance", neutral_ok=None) == THEIRS
    assert classify_outage(public_ok=True, private_ok=False, status="online", neutral_ok=None) == ORDERS
    assert classify_outage(public_ok=False, private_ok=None, status=None, neutral_ok=False) == OURS
    assert classify_outage(public_ok=False, private_ok=None, status=None, neutral_ok=True) == THEIRS
    assert classify_outage(public_ok=False, private_ok=None, status=None, neutral_ok=None) == UNDETERMINED


# ------------------------------------------------------------ CL-71 sync
def _report(*kinds):
    return {"verdicts": [{"kind": k, "identity": i, "detail": ""} for k, i in kinds]}


def test_one_disagreement_holds_and_the_kth_repairs_the_picture():
    s = AccountSync()
    vp = [{"symbol": "BTC-USD", "quantity": 0.001}]
    r1 = s.assess(_report(("MISSING_LOCALLY", "BTC-USD")), venue_positions=vp,
                  local_positions=[], venue_orders=[], local_order_ids=set())
    assert not r1.agrees and r1.repairs == []
    r2 = s.assess(_report(("MISSING_LOCALLY", "BTC-USD")), venue_positions=vp,
                  local_positions=[], venue_orders=[], local_order_ids=set())
    assert [r.action for r in r2.repairs] == [ADOPT_POSITION]


def test_an_agreeing_pass_restarts_the_run_and_a_foreign_order_is_never_ours():
    s = AccountSync()
    kw = dict(venue_positions=[], local_positions=[], local_order_ids=set())
    s.assess(_report(("MISSING_LOCALLY", "X1")), venue_orders=[{"order_id": "X1"}], **kw)
    s.assess(_report(), venue_orders=[], **kw)
    r = s.assess(_report(("MISSING_LOCALLY", "X1")), venue_orders=[{"order_id": "X1"}], **kw)
    assert r.repairs == []
    r = s.assess(_report(("MISSING_LOCALLY", "X1")), venue_orders=[{"order_id": "X1"}], **kw)
    assert [x.action for x in r.repairs] == [FOREIGN_ORDER]


def test_cash_unobserved_is_named_not_agreement_or_disagreement():
    r = AccountSync().assess(_report(("MATCHED", "BTC-USD"), ("CASH_UNOBSERVED", "cash")),
                             venue_positions=[], local_positions=[], venue_orders=[],
                             local_order_ids=set())
    assert r.agrees and not r.cash_observed


def test_book_invariant_catches_a_fill_applied_twice():
    assert book_invariant(lifecycle_state="OPEN", lifecycle_qty=0.002,
                          entry_order={"filled_quantity": 0.001}) is not None
    assert book_invariant(lifecycle_state="OPEN", lifecycle_qty=0.001,
                          entry_order={"filled_quantity": 0.001}) is None


# ------------------------------------------------------------ the adapter
class _Fake(LiveKrakenAdapter):
    def __init__(self, answers):
        super().__init__({"api_key": "k", "api_secret": "a2V5"})
        self.answers, self.calls = answers, []

    def _private_request(self, path, data=None):
        self.calls.append((path, dict(data or {})))
        a = self.answers.get(path, {})
        if isinstance(a, Exception):
            raise a
        return a


def test_the_kraken_adapter_is_a_full_venue_contract():
    assert isinstance(_Fake({}), LiveAdapterBase)


def test_positions_and_cash_come_from_balance_ex():
    a = _Fake({"BalanceEx": {"XXBT": {"balance": "0.0015", "hold_trade": "0"},
                             "ZUSD": {"balance": "250.5", "hold_trade": "10"}}})
    assert a.get_open_positions() == [{"symbol": "BTC-USD", "quantity": 0.0015,
                                       "price": None, "asset": "XXBT"}]
    assert a.get_cash() == {"ZUSD": 250.5}


def test_submit_sends_the_client_id_and_the_engine_deadline():
    a = _Fake({"AddOrder": {"txid": ["OTX1"]}})
    r = a.submit_order({"symbol": "BTC-USD", "side": "BUY", "quantity": 0.0001,
                        "client_order_id": "c" * 32, "deadline_epoch": 1_800_000_000.0})
    path, data = a.calls[0]
    assert path == "AddOrder" and data["cl_ord_id"] == "c" * 32
    assert data["deadline"].startswith("2027-01-15T") and data["deadline"].endswith("Z")
    assert r["order_id"] == "OTX1"


def test_find_by_client_id_reads_closed_orders_and_none_means_both_answered():
    detail = {"status": "closed", "vol": "0.0001", "vol_exec": "0.0001", "price": "1",
              "cl_ord_id": "CID", "descr": {"pair": "XBTUSD", "type": "buy"}}
    a = _Fake({"OpenOrders": {"open": {}}, "ClosedOrders": {"closed": {"OTX": detail}},
               "QueryOrders": {"OTX": detail}})
    assert a.find_order_by_client_id("CID")["status"] == "FILLED"
    b = _Fake({"OpenOrders": {"open": {}}, "ClosedOrders": {"closed": {}}})
    assert b.find_order_by_client_id("CID") is None


def test_a_failed_lookup_raises_rather_than_reading_absent():
    a = _Fake({"OpenOrders": ve.kraken_error(["EService:Unavailable"], ve.READ)})
    with pytest.raises(ve.VenueError):
        a.find_order_by_client_id("CID")


def test_the_factory_refuses_an_adapter_without_the_contract(monkeypatch):
    from adaptive_apex.execution import live_factory
    monkeypatch.setattr(live_factory, "_build_live_adapter", lambda n, c: object())
    with pytest.raises(TypeError):
        live_factory.build_live_adapter("anything")


# ------------------------------------------------------------ the bot
class _Venue(h.ScriptedVenue):
    def __init__(self, raise_with=None):
        super().__init__()
        self.raise_with = raise_with
        self.mode = "online"
        self.heartbeats = []
        self.cl = {}

    def submit_order(self, req):
        if self.raise_with is not None:
            exc = self.raise_with
            if isinstance(exc, list):
                exc = exc.pop(0) if exc else None
            if exc is not None:
                raise exc
        r = super().submit_order(req)
        self.cl[r["order_id"]] = req.get("client_order_id")
        return r

    def system_status(self):
        return {"status": self.mode}

    def cancel_all_orders_after(self, t):
        self.heartbeats.append(t)
        return {}


def _bot(venue, **kw):
    # F28 / CL-1085 (2026-12-23, A9): a fake venue, testing another mechanism; the live
    # stop gate (R-CL1085-1 A1, OFF refuses every live entry) is visibly not exercised here.
    from adaptive_apex.runtime import live_stops
    kw.setdefault("stop_switch", live_stops.HARNESS_UNGATED)
    return LiveBot(adapter=venue, pipeline=h._AlwaysTradePipeline(),
                   live_risk=LiveRiskManager(live_enabled=True),
                   event_enricher=h._PassThroughEnricher(), recorder=h._NullRecorder(),
                   lifecycle=LiveLifecycleManager(LivePositionState(symbol=h.SYMBOL)),
                   reconciler=PerIdentityReconciler(), quantity=h.QUANTITY,
                   validate_only=False, **kw)


def _tick(v, bot):
    v.tick += 1
    return bot.process_symbol(h._INSTRUMENT)


def test_a_permanent_refusal_latches_nothing_and_three_halt():
    funds = ve.kraken_error(["EOrder:Insufficient funds"], ve.SUBMIT)
    v = _Venue(raise_with=funds)
    bot = _bot(v)
    for i in range(REFUSAL_HALT_AFTER):
        r = _tick(v, bot)
        assert r["status"] == "ORDER_REJECTED" and not bot.reconciliation_required
    assert _tick(v, bot)["status"] == "BLOCKED_BY_REPEATED_REFUSAL"
    bot.reset_refusal_halt(authorised_by="operator")
    v.raise_with = None
    assert _tick(v, bot)["status"] == "ORDER_SUBMITTED"


def test_transients_open_the_breaker_and_the_probe_closes_it():
    rl = ve.kraken_error(["EAPI:Rate limit exceeded"], ve.SUBMIT)
    v = _Venue(raise_with=[rl] * BREAKER_AFTER)
    bot = _bot(v)
    for _ in range(BREAKER_AFTER):
        assert _tick(v, bot)["status"] == "ORDER_REFUSED_TRANSIENT"
    assert v.is_healthy is False and not bot.reconciliation_required
    statuses = [_tick(v, bot)["status"] for _ in range(4)]
    assert statuses[0] == "BLOCKED_BY_ADAPTER" and "ORDER_SUBMITTED" in statuses


def test_an_ambiguous_submit_is_found_by_client_id_and_adopted():
    class _Lost(_Venue):
        def submit_order(self, req):
            self._lose_next_submit = True
            try:
                return super().submit_order(req)
            except RuntimeError:
                self.cl[f"V{self._seq}"] = req.get("client_order_id")
                raise ve.kraken_error(["TRANSPORT:Timeout"], ve.SUBMIT)

        def find_order_by_client_id(self, cid):
            for oid, c in self.cl.items():
                if c == cid:
                    return self.get_order_status(oid)
            return None

    v = _Lost()
    bot = _bot(v)
    r = _tick(v, bot)
    assert r["status"] == "ORDER_SUBMIT_FAILED" and r["rejection_class"] == "AMBIGUOUS"
    v.fill_newest()
    _tick(v, bot)
    assert not bot.pending_unknown and v.accepted_count == 1
    assert bot.lifecycle.position.state == "OPEN"


def test_the_intent_is_journaled_before_the_send_or_nothing_is_sent(tmp_path):
    p = tmp_path / "e.jsonl"
    v = _Venue()
    bot = _bot(v, event_log=oel.OrderEventLog(str(p)))
    _tick(v, bot)
    kinds = [r["kind"] for r in oel.read(str(p)).rows]
    assert kinds.index(oel.SUBMIT_INTENT) < kinds.index(oel.SUBMIT_ACK)

    class _Broken:
        path = str(tmp_path / "x")

        def append(self, *a, **k):
            raise OSError("disk full")
    v2 = _Venue()
    bot2 = _bot(v2, event_log=_Broken())
    assert _tick(v2, bot2)["status"] == "FAIL_CLOSED" and v2.accepted_count == 0


def test_a_closed_venue_refuses_with_no_latch():
    v = _Venue()
    v.mode = "maintenance"
    bot = _bot(v)
    r = _tick(v, bot)
    assert r["status"] == "BLOCKED_BY_VENUE_MODE" and v.accepted_count == 0
    assert not bot.reconciliation_required


def test_the_dead_man_is_armed_while_an_entry_rests_and_disarmed_after():
    v = _Venue()
    bot = _bot(v)
    _tick(v, bot)
    assert v.heartbeats and v.heartbeats[-1] == 60
    v.fill_newest()
    for o in list(bot.order_book.all_orders()):
        bot.sync_order_into_lifecycle(v.sync_order(o.order_id))
    _tick(v, bot)
    assert v.heartbeats[-1] == 0


def test_a_restart_finds_the_intent_the_process_died_before_answering(tmp_path):
    p = str(tmp_path / "e.jsonl")
    v = _Venue()

    class _Dies(_Venue):
        pass
    bot = _bot(v, event_log=oel.OrderEventLog(p))
    orig = v.submit_order

    def die(req):
        orig(req)
        raise SystemExit("killed")
    v.submit_order = die
    with pytest.raises(SystemExit):
        _tick(v, bot)
    v.submit_order = orig
    fresh = _bot(v, event_log=oel.OrderEventLog(p))
    fresh.restore_state({"lifecycle": {"symbol": h.SYMBOL, "state": "FLAT"}, "orders": {}})
    assert fresh.pending_unknown and fresh.reconciliation_required
    assert _tick(v, fresh)["status"] == "BLOCKED_BY_RECONCILIATION"
    assert v.accepted_count == 1                       # no second order


# ------------------------------------------------------------ CL-68
def test_the_gate_stops_on_the_wider_coefficient_and_reports_at_95():
    # sd chosen so the 95% half-width is UNDER the limit and the stopping
    # half-width is OVER it: the estate passed this, the gate now holds.
    n, limit = 100, 2.0
    sd = (limit * math.sqrt(n) / ((1.96 + STOP_Z) / 2))
    xs = [sd if i % 2 else -sd for i in range(n)]
    r = shortfall_ci_gate(xs, cost_dial_bps=4 * limit)
    assert r.half_width < limit < STOP_Z * r.half_width / 1.96
    assert not r.met and "stopping half-width" in r.reason
