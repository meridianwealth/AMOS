"""F268 batch 1 — the bar loop's order lifecycle after the send routes through the
estate's owners of answer meaning and journals what it learns.

CL-1189 (an id-less ACK), CL-1190 (absence on a deadline the venue never got, an
unverified clock, or one run's polls), CL-1256 (NOT_FOUND discarded), CL-1257 (nothing
learned after the send is journaled), CL-1335 (a venue refusal journaled as a lost answer).
Note: research/R-F268-bar-order-lifecycle.md. No wall clock (S8): a stepped fake clock.
"""
from __future__ import annotations

import datetime as dt

import pytest

from adaptive_apex.execution import venue_errors as ve
from adaptive_apex.runtime import bar_orders as bo
from adaptive_apex.runtime import order_event_log as oel
from adaptive_apex.runtime import submit_resolution as sr

# Dated 2026-12-21 (A3, at amos-assistant's word): the plants landed before their fix;
# each is xfail(strict=True) until the bar_orders.py fix lands, which removes these marks.
_AWAITS = pytest.mark.xfail(strict=True, reason="fix awaits F268 claim (CL-1120/1196/1464 split pending)")

T0 = dt.datetime(2026, 12, 21, 12, 0, tzinfo=dt.timezone.utc)


class Journal:
    def __init__(self):
        self.rows = []

    def append(self, kind, **kw):
        self.rows.append(dict(kw, kind=kind))

    def kinds(self):
        return [r["kind"] for r in self.rows]


class Clock:
    def __init__(self):
        self.t = T0.timestamp()

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


class Adapter:
    def __init__(self, *, ack=None, exc=None, status=None, found=None):
        self.ack, self.exc, self.status, self.found = ack, exc, status, found
        self.lookups = 0

    def submit_order(self, req):
        if self.exc is not None:
            raise self.exc
        return self.ack

    def get_order_status(self, oid):
        if oid is None:
            raise ValueError("no order id")
        return self.status

    def find_order_by_client_id(self, cid):
        self.lookups += 1
        return self.found


def _run(adapter, venue="kraken", **kw):
    it = bo.Intent("S-1|x", "BTC-USD", venue, bo.ENTRY, T0, T0)
    clock, journal = Clock(), Journal()
    req = {"side": "buy", "deadline_epoch": T0.timestamp() + bo.DEADLINE_SECONDS}  # as order_request
    outs = bo.send_all_then_poll([(it, req)], adapter, journal, clock=clock,
                                 sleep=clock.sleep, client_id_of=lambda i: "cid-1", **kw)
    return outs[0], journal


# ---------------------------------------------------------------- CL-1189

@_AWAITS
def test_plant_cl1189_an_idless_ack_goes_to_the_client_id_lookup():
    a = Adapter(ack={"status": "SUBMITTED"},
                found={"order_id": "V9", "status": "FILLED", "filled_quantity": 1.0})
    o, j = _run(a)
    assert a.lookups >= 1, "an ACK with no venue order id was never looked up by client id"
    assert o.order_id == "V9"
    assert oel.SUBMIT_ACK not in j.kinds(), "an id-less ACK was journaled as an answer"
    assert oel.SUBMIT_UNKNOWN in j.kinds() and oel.RESOLVED_ADOPTED in j.kinds()


def test_twin_cl1189_an_ack_with_an_id_is_polled_to_its_fill():
    a = Adapter(ack={"order_id": "V1"}, status={"order_id": "V1", "status": "FILLED"})
    o, j = _run(a)
    assert o.state == "FILLED" and o.order_id == "V1" and a.lookups == 0
    assert oel.SUBMIT_ACK in j.kinds()


# ---------------------------------------------------------------- CL-1190

@_AWAITS
def test_plant_cl1190_an_ibkr_unknown_order_is_not_absent_inside_one_run():
    o, j = _run(Adapter(exc=RuntimeError("socket closed")), venue="ibkr", clock_verified=True)
    assert o.state == sr.UNKNOWN, "an IBKR order (no deadline sent) was written off in one run"
    assert oel.RESOLVED_ABSENT not in j.kinds()


@_AWAITS
def test_plant_cl1190_a_kraken_unknown_order_is_not_absent_on_an_unverified_clock():
    o, j = _run(Adapter(exc=RuntimeError("socket closed")), venue="kraken")
    assert o.state == sr.UNKNOWN
    assert oel.RESOLVED_ABSENT not in j.kinds()


@_AWAITS
def test_twin_cl1190_kraken_deadline_on_a_verified_clock_still_proves_absence():
    o, j = _run(Adapter(exc=RuntimeError("socket closed")), venue="kraken", clock_verified=True)
    assert o.state == sr.ABSENT
    assert oel.RESOLVED_ABSENT in j.kinds()


@_AWAITS
def test_plant_cl1190_each_run_counts_once_toward_absence():
    o, j = _run(Adapter(exc=RuntimeError("socket closed")), venue="ibkr")
    looks = [r for r in j.rows if r["kind"] == oel.LOOKUP]
    assert looks and all(r["empty_runs"] <= 1 for r in looks)


# ---------------------------------------------------------------- CL-1256

@_AWAITS
def test_plant_cl1256_a_never_existed_answer_is_recorded_and_resolved_by_client_id():
    a = Adapter(ack={"order_id": "7"},
                status={"order_id": "7", "status": "NOT_FOUND", "lifecycle": "never_existed"})
    o, j = _run(a, venue="ibkr")
    st = [r for r in j.rows if r["kind"] == oel.ORDER_STATUS]
    assert st and st[0]["status"] == "NOT_FOUND", "the venue's no-such-order answer was discarded"
    assert a.lookups >= 1, "a never_existed order was not taken to the client-id lookup"
    assert o.state == sr.UNKNOWN          # never straight to ABSENT


def test_twin_cl1256_a_failed_read_is_not_an_answer():
    a = Adapter(ack={"order_id": "7"},
                status={"order_id": "7", "status": "LOOKUP_FAILED", "lifecycle": "lookup_failed"})
    o, j = _run(a, venue="ibkr")
    assert oel.ORDER_STATUS not in j.kinds() and a.lookups == 0
    assert o.state == bo.SENT


# ---------------------------------------------------------------- CL-1257

@_AWAITS
def test_plant_cl1257_a_terminal_status_is_journaled_with_its_venue_id():
    a = Adapter(ack={"order_id": "V1"},
                status={"order_id": "V1", "status": "CLOSED", "filled_quantity": 0.5})
    o, j = _run(a)
    st = [r for r in j.rows if r["kind"] == oel.ORDER_STATUS]
    assert st and st[-1]["venue_order_id"] == "V1" and st[-1]["status"] == "CLOSED"
    assert st[-1]["client_order_id"] == "cid-1" and st[-1]["sender"] == "bar_loop"


@_AWAITS
def test_plant_cl1257_an_adoption_is_journaled():
    a = Adapter(exc=RuntimeError("timeout"),
                found={"order_id": "V2", "status": "OPEN", "filled_quantity": 0.0})
    o, j = _run(a)
    ad = [r for r in j.rows if r["kind"] == oel.RESOLVED_ADOPTED]
    assert ad and ad[0]["venue_order_id"] == "V2"


# ---------------------------------------------------------------- CL-1335

@_AWAITS
def test_plant_cl1335_a_permanent_venue_refusal_is_journaled_refused():
    a = Adapter(exc=ve.kraken_error(["EOrder:Insufficient funds"], ve.SUBMIT))
    o, j = _run(a)
    assert o.state == "REFUSED"
    assert oel.SUBMIT_REFUSED in j.kinds() and oel.SUBMIT_UNKNOWN not in j.kinds()
    assert a.lookups == 0, "a refused order was looked for as if it might exist"
    ref = [r for r in j.rows if r["kind"] == oel.SUBMIT_REFUSED][0]
    assert ref["rejection_class"] == "PERMANENT"


@_AWAITS
def test_twin_cl1335_an_unclassified_exception_still_may_exist():
    o, j = _run(Adapter(exc=RuntimeError("boom")))
    assert oel.SUBMIT_UNKNOWN in j.kinds() and oel.SUBMIT_REFUSED not in j.kinds()
    assert o.state == sr.UNKNOWN


def test_post_send_journal_failure_never_turns_a_sent_order_into_a_refusal():
    class Brittle(Journal):
        def append(self, kind, **kw):
            if kind not in (oel.SUBMIT_INTENT, oel.SUBMIT_ACK):
                raise OSError("disk")
            super().append(kind, **kw)
    a = Adapter(ack={"order_id": "V1"}, status={"order_id": "V1", "status": "FILLED"})
    it = bo.Intent("S-1", "BTC-USD", "kraken", bo.ENTRY, T0, T0)
    c = Clock()
    o = bo.send_all_then_poll([(it, {"side": "buy"})], a, Brittle(), clock=c, sleep=c.sleep,
                              client_id_of=lambda i: "cid-1")[0]
    assert o.state == "FILLED"
