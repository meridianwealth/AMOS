"""F268 / CL-1497 — a bar-loop order whose answer is not in at the end of its pass
is reconciled at the start of every later live pass, never left to hold its
strategy for good.

The pending mark of CL-1249 (written before the send) used to be dropped only when
the journal showed the order never sent, REFUSED or RESOLVED_ABSENT: nothing asked
the venue again across runs, and nothing booked an order the journal already showed
ended. `bar_orders.reconcile_pending` reads each mark against the ONE order journal
and, where the journal cannot answer, asks the venue: by venue order id when one is
on record, else by client id through `t2_unknown_orders.resolve_one` (CL-536's
resolver, its verdict never restated), with the bar loop's own sender on every row.
`loop_bars._apply_reconciled` books what ended into the live position.

Note: research/R-CL1497-bar-pending-reconcile.md. Real journal (`OrderEventLog`
on a tmp path), fake adapters, no wall clock (S8)."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from adaptive_apex.runtime import bar_orders as bo
from adaptive_apex.runtime import order_event_log as oel
from adaptive_apex.runtime import submit_resolution as sr
from adaptive_apex.runtime import t2_unknown_orders as tuo

REPO = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("loop_bars_cl1497", REPO / "scripts" / "loop_bars.py")
lb = importlib.util.module_from_spec(_spec)
sys.modules["loop_bars_cl1497"] = lb
_spec.loader.exec_module(lb)

KEY = "S-X|BTC-USD.CC"
CID = "c" * 32
NOW = 1_800_000_000.0


def _journal(tmp_path, run_id):
    return oel.OrderEventLog(str(tmp_path / "order_events.jsonl"), clock=lambda: NOW,
                             run_id=run_id)


def _rows(tmp_path):
    return oel.read(str(tmp_path / "order_events.jsonl")).rows


def _intent(j, side="BUY", cid=CID):
    j.append(oel.SUBMIT_INTENT, client_order_id=cid, symbol="BTC-USD.CC", strategy_id="S-X",
             venue="kraken", sender="bar_loop", tif="IOC", side=side,
             bar_close="2026-12-21T12:00:00+00:00")


class _Venue:
    """A fake venue: what it holds by client id and by venue order id."""

    def __init__(self, by_cid=None, by_oid=None, fail=False):
        self.by_cid, self.by_oid, self.fail = by_cid, dict(by_oid or {}), fail
        self.cid_asks, self.oid_asks = [], []

    def find_order_by_client_id(self, client_order_id):
        self.cid_asks.append(client_order_id)
        if self.fail:
            raise TimeoutError("venue did not answer")
        return self.by_cid

    def get_order_status(self, order_id):
        self.oid_asks.append(order_id)
        if self.fail:
            raise TimeoutError("venue did not answer")
        return self.by_oid.get(order_id) or {"status": "OPEN"}


def _reconcile(tmp_path, adapter, run_id, marks=None):
    j = _journal(tmp_path, run_id)
    return bo.reconcile_pending(marks or {KEY: CID}, _rows(tmp_path), adapter, j,
                                run_id=run_id, now=NOW, clock_verified=False)


# ------------------------------------------------------------------ plants

def test_plant_cl1497_an_unanswered_mark_is_asked_by_client_id_in_a_later_pass(tmp_path):
    _intent(_journal(tmp_path, "send-1"))
    v = _Venue(by_cid=None)
    out = _reconcile(tmp_path, v, "pass-2")
    assert v.cid_asks == [CID], "the venue was never asked again across runs"
    assert out[KEY]["state"] == sr.UNKNOWN, "one empty lookup is not absence"
    looks = [r for r in _rows(tmp_path) if r.get("kind") == oel.LOOKUP]
    assert looks and looks[-1].get("sender") == "bar_loop" and looks[-1].get("run_id") == "pass-2"


def test_plant_cl1497_empty_lookups_in_separate_passes_prove_absence_and_drop_the_mark(tmp_path):
    _intent(_journal(tmp_path, "send-1"))
    states = [_reconcile(tmp_path, _Venue(by_cid=None), f"pass-{k}")[KEY]["state"]
              for k in range(sr.ABSENT_CONFIRMATIONS)]
    assert states[:-1] == [sr.UNKNOWN] * (sr.ABSENT_CONFIRMATIONS - 1)
    assert states[-1] == sr.ABSENT
    st = {"pending": {KEY: CID}, "position": {}, "live_qty": {}}
    lb._apply_reconciled(st, {KEY: {"state": sr.ABSENT}})
    assert KEY not in st["pending"], "an order proven absent still holds its strategy"


def test_plant_cl1497_an_adopted_filled_order_is_booked_and_recorded_ended(tmp_path):
    _intent(_journal(tmp_path, "send-1"))
    v = _Venue(by_cid={"order_id": "O-9", "status": "closed", "filled_quantity": 0.0003})
    out = _reconcile(tmp_path, v, "pass-2")
    assert out[KEY]["state"] == "CLOSED" and out[KEY]["filled_quantity"] == 0.0003
    kinds = [r.get("kind") for r in _rows(tmp_path)]
    assert oel.RESOLVED_ADOPTED in kinds and oel.ORDER_STATUS in kinds
    st = {"pending": {KEY: CID}, "position": {}, "live_qty": {}}
    lb._apply_reconciled(st, out)
    assert st["position"].get(KEY) == 1 and st["live_qty"].get(KEY) == 0.0003
    assert KEY not in st["pending"]


def test_plant_cl1497_a_fill_on_record_before_a_crash_is_booked_without_asking(tmp_path):
    j = _journal(tmp_path, "send-1")
    _intent(j)
    j.append(oel.SUBMIT_ACK, client_order_id=CID, order_id="O-1", sender="bar_loop")
    j.append(oel.ORDER_STATUS, client_order_id=CID, venue_order_id="O-1", status="FILLED",
             filled_quantity=0.0003, sender="bar_loop", strategy_id="S-X", venue="kraken")
    out = _reconcile(tmp_path, None, "pass-2")          # no adapter at all
    assert out[KEY]["state"] == "FILLED" and out[KEY]["filled_quantity"] == 0.0003
    st = {"pending": {KEY: CID}, "position": {}, "live_qty": {}}
    lb._apply_reconciled(st, out)
    assert st["position"].get(KEY) == 1 and st["live_qty"].get(KEY) == 0.0003


def test_plant_cl1497_an_acked_order_is_polled_by_its_venue_id_and_an_unfilled_end_frees_it(tmp_path):
    j = _journal(tmp_path, "send-1")
    _intent(j)
    j.append(oel.SUBMIT_ACK, client_order_id=CID, order_id="O-1", sender="bar_loop")
    v = _Venue(by_oid={"O-1": {"status": "CANCELED", "filled_quantity": 0.0}})
    out = _reconcile(tmp_path, v, "pass-2")
    assert v.oid_asks == ["O-1"] and v.cid_asks == []
    assert out[KEY]["state"] == "CANCELED"
    st = {"pending": {KEY: CID}, "position": {}, "live_qty": {}}
    lb._apply_reconciled(st, out)
    assert KEY not in st["pending"] and st["position"].get(KEY, 0) == 0
    assert any(r.get("kind") == oel.ORDER_STATUS and r.get("status") == "CANCELED"
               for r in _rows(tmp_path))


def test_plant_cl1497_a_filled_exit_on_record_sells_down_the_held_quantity(tmp_path):
    j = _journal(tmp_path, "send-1")
    _intent(j, side="SELL")
    j.append(oel.SUBMIT_ACK, client_order_id=CID, order_id="O-2", sender="bar_loop")
    j.append(oel.ORDER_STATUS, client_order_id=CID, venue_order_id="O-2", status="FILLED",
             filled_quantity=0.0001, sender="bar_loop", strategy_id="S-X", venue="kraken")
    out = _reconcile(tmp_path, None, "pass-2")
    st = {"pending": {KEY: CID}, "position": {KEY: 1}, "live_qty": {KEY: 0.0003}}
    lb._apply_reconciled(st, out)
    assert st["position"].get(KEY) == 1 and abs(st["live_qty"][KEY] - 0.0002) < 1e-12


def test_plant_cl1497_the_resolver_writes_the_callers_sender(tmp_path):
    _intent(_journal(tmp_path, "send-1"))
    j = _journal(tmp_path, "pass-2")
    outs = tuo.resolve_all(_rows(tmp_path), finder=lambda c: None, journal=j, run_id="pass-2",
                           now=NOW, clock_verified=False, sender="bar_loop")
    assert len(outs) == 1
    look = [r for r in _rows(tmp_path) if r.get("kind") == oel.LOOKUP][-1]
    assert look.get("sender") == "bar_loop"


# ------------------------------------------------------------------ twins

def test_twin_cl1497_a_failed_lookup_keeps_the_mark(tmp_path):
    _intent(_journal(tmp_path, "send-1"))
    outs = [_reconcile(tmp_path, _Venue(fail=True), f"pass-{k}")[KEY]["state"]
            for k in range(sr.ABSENT_CONFIRMATIONS + 1)]
    assert set(outs) == {sr.UNKNOWN}, "could not ask was read as absent"
    st = {"pending": {KEY: CID}, "position": {}, "live_qty": {}}
    lb._apply_reconciled(st, {KEY: {"state": sr.UNKNOWN}})
    assert st["pending"] == {KEY: CID}


def test_twin_cl1497_an_open_acked_order_keeps_the_mark(tmp_path):
    j = _journal(tmp_path, "send-1")
    _intent(j)
    j.append(oel.SUBMIT_ACK, client_order_id=CID, order_id="O-1", sender="bar_loop")
    out = _reconcile(tmp_path, _Venue(), "pass-2")
    assert out[KEY]["state"] == bo.SENT
    st = {"pending": {KEY: CID}, "position": {}, "live_qty": {}}
    lb._apply_reconciled(st, out)
    assert st["pending"] == {KEY: CID}


def test_twin_cl1497_t2s_resolver_is_unchanged_and_never_reads_bar_loop_intents(tmp_path):
    _intent(_journal(tmp_path, "send-1"))
    assert tuo.pending(_rows(tmp_path)) == [], "T2 picked up a bar-loop intent"
    j = _journal(tmp_path, "t2-run")
    j.append(oel.SUBMIT_INTENT, client_order_id="d" * 32, symbol="BTC-USD.CC",
             strategy_id="S-Y", venue="kraken", sender="t2_live_run")
    outs = tuo.resolve_all(_rows(tmp_path), finder=lambda c: None, journal=j, run_id="t2-run",
                           now=NOW, clock_verified=False)
    assert [o.client_order_id for o in outs] == ["d" * 32]
    look = [r for r in _rows(tmp_path) if r.get("kind") == oel.LOOKUP][-1]
    assert look.get("sender") == "t2_live_run"


def test_twin_cl1497_never_sent_refused_and_absent_marks_drop_without_asking(tmp_path):
    j = _journal(tmp_path, "send-1")
    _intent(j, cid="e" * 32)
    j.append(oel.SUBMIT_REFUSED, client_order_id="e" * 32, sender="bar_loop")
    v = _Venue()
    out = _reconcile(tmp_path, v, "pass-2", marks={KEY: "e" * 32, "S-Z|X": "f" * 32})
    assert out[KEY]["state"] == "REFUSED" and out["S-Z|X"]["state"] == "NEVER_SENT"
    assert v.cid_asks == [] and v.oid_asks == []


def test_plant_cl1497_a_live_pass_reconciles_and_saves_before_anything_is_sent(tmp_path):
    import datetime as dt
    import json
    state_p = tmp_path.joinpath(*lb.STATE)
    state_p.parent.mkdir(parents=True, exist_ok=True)
    state_p.write_text(json.dumps({"pending": {KEY: CID}}), encoding="utf-8")
    asked = []

    def reconcile(marks):
        asked.append(dict(marks))
        return {KEY: {"state": "FILLED", "side": "BUY", "filled_quantity": 0.0003,
                      "client_order_id": CID}}
    now = dt.datetime(2026, 12, 21, 12, 0, tzinfo=dt.timezone.utc)
    lb.one_pass(tmp_path, now, None, lambda: now, lambda s: None, live_act=True,
                send=lambda p: [], reconcile=reconcile)
    saved = json.loads(state_p.read_text(encoding="utf-8"))
    assert asked == [{KEY: CID}]
    assert saved.get("pending") == {} and saved["position"].get(KEY) == 1
    assert saved["live_qty"].get(KEY) == 0.0003
