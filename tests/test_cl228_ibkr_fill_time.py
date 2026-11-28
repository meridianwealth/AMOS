"""CL-228 — the IBKR leg's fill TIME reaches the order-event journal (F63's last row).

The row: an IBKR fill reaches the journal with no venue fill time, so the IBKR
leg of the bar-close-to-fill delay can never read FAST. Station 1 found it
sharper: the IBKR adapter had no `sync_order` / `poll_order` at all, so on
IBKR nothing ever synced an order into the lifecycle and NO fill row was
written — and `live_bot._journal_fill` stamped a fill with no venue fill time
at the order's SUBMISSION time (`open_time`), which is earlier than any fill
and so could only ever flatter FAST.

Plants (RED on HEAD 5bd426d, seen to fail before the fix) and twins, R-24 (a):
`test_plant_*` is the fault, `test_twin_*` the same path healthy.
Research note: `research/R-CL228-ibkr-fill-time.md`; gate:
`scripts/mc_cl228_ibkr_fill_time.py`.
"""
from __future__ import annotations

import json
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))

from adaptive_apex.connectors.ibkr_adapter import IBKRConfig  # noqa: E402
from adaptive_apex.connectors.ibkr_state_provider import IBKRStateConfig
from adaptive_apex.execution.live_ibkr_adapter import LiveIBKRAdapter
from adaptive_apex.runtime import execution_delay as ed
from adaptive_apex.runtime import order_event_log as oel
from adaptive_apex.runtime.inflight_poll import InFlightPoller, is_answer

BAR, DECIDE = 1_788_000_000.0, 1_788_000_042.0
#: the venue's own execution stamps, IBKR's `trade_time_r` (epoch MILLISECONDS)
EXEC_1_MS, EXEC_2_MS = 1_788_000_047_500, 1_788_000_311_250
ORDER_ID = "561153232"


# ----------------------------------------------------------------- helpers

class _Resp:
    def __init__(self, status_code=200, json_data=None):
        self.status_code = status_code
        self._json = json_data
        self.text = ""

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self._json


def _status_row(*, status="Filled", cum_fill="1.0", total_size="1.0", avg="7,681.00"):
    """`GET /iserver/account/order/status/{id}` as IBKR documents it (IB REST
    API 2.41.0): quantities and prices are STRINGS, `order_time` is the
    SUBMISSION in YYMMDDhhmmss, and there is no execution time at all."""
    return {"order_id": int(ORDER_ID), "conid": 59731455, "symbol": "ISUS", "side": "B",
            "size": "0.0" if status == "Filled" else total_size, "total_size": total_size,
            "cum_fill": cum_fill, "order_status": status, "average_price": avg,
            "order_time": "260805100203", "currency": "GBP", "account": "U123"}


def _execution(ms, size=1.0, price="7681.00", execution_id="0000e0d5.01"):
    """One row of `GET /iserver/account/trades`."""
    return {"execution_id": execution_id, "symbol": "ISUS", "side": "B",
            "trade_time": "20260805-10:02:08", "trade_time_r": ms, "size": size,
            "price": price, "order_ref": "", "exchange": "LSE", "commission": "3.00",
            "net_amount": 7681.0, "account": "U123", "conid": 59731455,
            "order_id": int(ORDER_ID)}


class _Gateway:
    """A scripted IBKR Client Portal gateway behind `requests.Session.get`:
    routes by URL, as the real gateway answers."""

    def __init__(self):
        self.status = _status_row(status="Submitted", cum_fill="0.0")
        self.trades = []
        self.trades_code = 200
        self.calls = []

    def fill(self, executions):
        self.status = _status_row(status="Filled", cum_fill=str(sum(e["size"] for e in executions)),
                                  total_size=str(sum(e["size"] for e in executions)))
        self.trades = list(executions)

    def get(self, url, *a, **k):
        self.calls.append(url)
        if "/order/status/" in url:
            return _Resp(200, dict(self.status))
        if url.endswith("/iserver/account/trades") or "/iserver/account/trades?" in url:
            return _Resp(self.trades_code, list(self.trades) if self.trades_code == 200 else {})
        if url.endswith("/iserver/account/orders"):
            return _Resp(200, {"orders": [], "snapshot": True})
        if "/portfolio/" in url and url.endswith("/summary"):
            return _Resp(200, {"netliquidation": {"amount": 100.0, "currency": "GBP"},
                               "totalcashvalue": {"amount": 100.0}})
        if "/positions/" in url:
            return _Resp(200, [])
        if url.endswith("/portfolio/accounts"):
            return _Resp(200, [{"id": "U123"}])
        if url.endswith("/auth/status"):
            return _Resp(200, {"authenticated": True})
        return _Resp(404, {})


def _adapter(gateway, monkeypatch, symbol="BTC-USD"):
    a = LiveIBKRAdapter(IBKRConfig(gateway_url="https://localhost:5000"),
                        IBKRStateConfig(gateway_url="https://localhost:5000", account_id="U123"),
                        {symbol: "59731455"})
    monkeypatch.setattr(a.state.s, "get", gateway.get)
    monkeypatch.setattr(a.market.s, "get", gateway.get)
    monkeypatch.setattr(a.market, "place_order",
                        lambda account_id, order: [{"order_id": ORDER_ID, "order_status": "Submitted"}])
    monkeypatch.setattr(a.market, "tickle", lambda: {})
    return a


def _bot(adapter, tmp_path, **kw):
    import mc_f23_testing_engine as f23
    path = str(tmp_path / "events.jsonl")
    clock = iter(float(x) for x in range(1_000_000, 2_000_000))
    log = oel.OrderEventLog(path, clock=lambda: next(clock))
    bot = f23._bot(adapter, event_log=log, clock=lambda: next(clock), **kw)
    return bot, path


# --------------------------------------------- the journal writer (live_bot)

def test_plant_a_fill_without_a_venue_fill_time_is_never_stamped_at_its_submission(tmp_path):
    """RED on HEAD: `_journal_fill` fell through `close_time` to `open_time`,
    so a fill whose venue time was absent was stamped at the order's
    SUBMISSION — earlier than any fill, the one direction that flatters FAST."""
    import mc_f23_testing_engine as f23
    bot, path = _bot(f23.KrakenVenue(), tmp_path)
    status = {"status": "FILLED", "close_time": None, "open_time": 1000.0, "symbol": "BTC-USD"}
    bot._journal_fill("V9", "ENTRY", status, 1.0, 100.0)
    row = next(r for r in oel.read(path).rows if r["kind"] == "FILL")
    assert row["ts_origin"] is None, row
    assert row.get("fill_time_basis") == "absent"
    leg = ed.legs_from_journal([
        {"kind": "SUBMIT_INTENT", "client_order_id": "c", "venue": "kraken", "path": "ENTRY",
         "bar_close": 900.0, "ts_origin": 1000.0, "ts_observed": 1000.0},
        {"kind": "SUBMIT_ACK", "client_order_id": "c", "venue_order_id": "V9", "ts_observed": 1000.5},
        row])[0]
    assert leg.filled and leg.fill_untimed and leg.bar_close_to_fill_s() is None


def test_twin_a_fill_with_a_venue_close_time_is_stamped_there(tmp_path):
    import mc_f23_testing_engine as f23
    bot, path = _bot(f23.KrakenVenue(), tmp_path)
    status = {"status": "FILLED", "close_time": 1234.5, "open_time": 1000.0, "symbol": "BTC-USD"}
    bot._journal_fill("V9", "ENTRY", status, 1.0, 100.0)
    row = next(r for r in oel.read(path).rows if r["kind"] == "FILL")
    assert row["ts_origin"] == 1234.5 and row["fill_clock"] == "venue"


# ------------------------------------------------ the real adapter, end to end

class _TimedIBKR(LiveIBKRAdapter):
    """The adapter with a bar on its market event, as a bar-strategy runner
    would put there (F63 §8: the tick path today names none)."""

    def get_latest_market_event(self, symbol):
        return {"symbol": symbol, "venue": "ibkr", "price": 100.0, "bid": 99.9, "ask": 100.1,
                "spread_bps": 20.0, "liquidity_role": "taker", "ts": str(DECIDE), "bar_close": BAR}

    def get_ohlc_bars(self, symbol, interval_minutes):
        return []


def test_plant_the_real_ibkr_adapter_puts_the_venues_execution_time_on_the_journal(tmp_path, monkeypatch):
    """RED on HEAD: `LiveIBKRAdapter` had no `poll_order` / `sync_order`, so
    the in-flight poll read nothing and NO fill row was ever written for an
    IBKR order. After: the FILL row's origin is the venue's LAST execution
    stamp (`trade_time_r`, ms -> s), and the leg reads bar close to fill."""
    import mc_f23_testing_engine as f23
    gw = _Gateway()
    a = _TimedIBKR(IBKRConfig(gateway_url="https://localhost:5000"),
                   IBKRStateConfig(gateway_url="https://localhost:5000", account_id="U123"),
                   {"BTC-USD": "59731455"})
    monkeypatch.setattr(a.state.s, "get", gw.get)
    monkeypatch.setattr(a.market.s, "get", gw.get)
    monkeypatch.setattr(a.market, "place_order",
                        lambda account_id, order: [{"order_id": ORDER_ID, "order_status": "Submitted"}])
    bot, path = _bot(a, tmp_path, order_poll=InFlightPoller(counter=None))
    q = f23.QTY
    r = bot.process_symbol(f23.h._INSTRUMENT)
    assert r.get("status") not in ("ORDER_SUBMIT_FAILED", "FAIL_CLOSED"), r
    gw.fill([_execution(EXEC_1_MS, size=q / 2, execution_id="e1"),
             _execution(EXEC_2_MS, size=q / 2, execution_id="e2")])
    bot.process_symbol(f23.h._INSTRUMENT)          # the in-flight poll runs first
    rows = oel.read(path).rows
    fills = [r for r in rows if r["kind"] == "FILL"]
    assert len(fills) == 1, [r["kind"] for r in rows]
    assert fills[0]["ts_origin"] == pytest.approx(EXEC_2_MS / 1000.0)   # completion, seconds
    assert fills[0]["fill_clock"] == "venue" and fills[0]["fill_time_basis"] == "last_execution"
    assert fills[0]["venue"] == "ibkr"
    legs = ed.legs_from_journal(rows)
    assert len(legs) == 1 and legs[0].venue == "ibkr"
    assert legs[0].bar_close_to_fill_s() == pytest.approx(EXEC_2_MS / 1000.0 - BAR)
    assert not legs[0].fill_untimed
    # the venue was asked for the order AND its executions — two reads, no more
    assert sum("/order/status/" in u for u in gw.calls) >= 1
    assert sum("/iserver/account/trades" in u for u in gw.calls) >= 1


def test_twin_an_ibkr_order_whose_executions_cannot_be_read_is_journaled_untimed_never_at_submission(
        tmp_path, monkeypatch):
    """The same path with the trades endpoint failing: the fill is still a
    fill (never censored) and its time is ABSENT — not `order_time`."""
    import mc_f23_testing_engine as f23
    gw = _Gateway()
    a = _TimedIBKR(IBKRConfig(gateway_url="https://localhost:5000"),
                   IBKRStateConfig(gateway_url="https://localhost:5000", account_id="U123"),
                   {"BTC-USD": "59731455"})
    monkeypatch.setattr(a.state.s, "get", gw.get)
    monkeypatch.setattr(a.market.s, "get", gw.get)
    monkeypatch.setattr(a.market, "place_order",
                        lambda account_id, order: [{"order_id": ORDER_ID, "order_status": "Submitted"}])
    bot, path = _bot(a, tmp_path, order_poll=InFlightPoller(counter=None))
    bot.process_symbol(f23.h._INSTRUMENT)
    gw.fill([_execution(EXEC_1_MS, size=f23.QTY)])
    gw.trades_code = 503
    bot.process_symbol(f23.h._INSTRUMENT)
    fills = [r for r in oel.read(path).rows if r["kind"] == "FILL"]
    assert len(fills) == 1
    assert fills[0]["ts_origin"] is None and fills[0]["fill_time_basis"] == "absent"
    leg = ed.legs_from_journal(oel.read(path).rows)[0]
    assert leg.filled and leg.fill_untimed
    s = ed.summarise([leg], as_of_s=2e9)[("ibkr", ed.ENTRY)]
    assert s.n_filled == 1 and s.n_censored == 0 and s.state != ed.FAST


# --------------------------------------------------------- the normaliser

def test_the_normaliser_reads_ibkrs_documented_shapes():
    from adaptive_apex.execution.live_ibkr_adapter import normalize_ibkr_order
    st = normalize_ibkr_order(ORDER_ID, _status_row(),
                              [_execution(EXEC_1_MS, size=0.4, execution_id="a"),
                               _execution(EXEC_2_MS, size=0.6, execution_id="b")])
    assert st["broker"] == "ibkr" and st["status"] == "FILLED" and st["raw_status"] == "filled"
    assert st["filled_quantity"] == 1.0 and st["requested_quantity"] == 1.0
    assert st["avg_fill_price"] == 7681.0                      # "7,681.00" read
    assert st["side"] == "buy" and st["symbol"] == "ISUS"
    assert st["close_time"] == pytest.approx(EXEC_2_MS / 1000.0)
    assert st["fill_time_basis"] == "last_execution"
    assert st["fill_time_first"] == pytest.approx(EXEC_1_MS / 1000.0)
    assert st["fill_time_share_weighted"] == pytest.approx(
        (0.4 * EXEC_1_MS + 0.6 * EXEC_2_MS) / 1000.0)
    assert st["open_time"] is None and st["order_time_raw"] == "260805100203"
    # ~~assert st["fee"] is None and "CL-277" in st["fee_why"]~~ — that pinned
    # CL-277's gap; struck 2026-11-13 by its fix. These executions carry no
    # `sec_type`, so the fee is withheld and says why
    # (`tests/test_cl277_ibkr_fill_fee.py` pins the read itself).
    assert st["fee"] is None and "sec_type" in st["fee_why"]
    assert [e["execution_id"] for e in st["executions"]] == ["a", "b"]
    assert st["executions"][0]["commission_raw"] == "3.00"
    assert is_answer(st)


@pytest.mark.parametrize("raw,word", [
    ("Filled", "FILLED"), ("Cancelled", "CANCELLED"), ("ApiCancelled", "CANCELLED"),
    ("Inactive", "INACTIVE"), ("Rejected", "REJECTED"), ("Submitted", "OPEN"),
    ("PreSubmitted", "OPEN"), ("PendingSubmit", "PENDING"), ("PendingCancel", "PENDING_CANCEL"),
    ("Something New", "UNKNOWN"),
])
def test_every_documented_ibkr_status_word_maps_and_an_unknown_one_says_so(raw, word):
    from adaptive_apex.execution.live_ibkr_adapter import normalize_ibkr_order
    st = normalize_ibkr_order(ORDER_ID, _status_row(status=raw, cum_fill="0.0"), [])
    assert st["status"] == word


def test_an_order_still_open_has_no_close_time_even_with_executions():
    """A partial fill that is still working: the executions are on record,
    `last_execution_time` is read, and `close_time` stays None — the order
    is not complete, so the fill stamp is not yet known."""
    from adaptive_apex.execution.live_ibkr_adapter import normalize_ibkr_order
    st = normalize_ibkr_order(ORDER_ID, _status_row(status="Submitted", cum_fill="0.4", total_size="1.0"),
                              [_execution(EXEC_1_MS, size=0.4)])
    assert st["status"] == "OPEN" and st["filled_quantity"] == 0.4
    assert st["close_time"] is None and st["fill_time_basis"] == "absent"
    assert st["last_execution_time"] == pytest.approx(EXEC_1_MS / 1000.0)


def test_executions_of_other_orders_are_not_this_orders_and_a_non_list_is_no_executions():
    from adaptive_apex.execution.live_ibkr_adapter import normalize_ibkr_order
    other = dict(_execution(EXEC_1_MS), order_id=999)
    st = normalize_ibkr_order(ORDER_ID, _status_row(), [other])
    assert st["executions"] == [] and st["close_time"] is None and st["fill_time_basis"] == "absent"
    st2 = normalize_ibkr_order(ORDER_ID, _status_row(), {"error": "not a list"})
    assert st2["executions"] == [] and st2["close_time"] is None


def test_the_orders_list_shape_is_read_too_and_its_last_execution_time_r_is_the_fallback():
    """`GET /iserver/account/orders` rows carry camelCase quantities and a
    `lastExecutionTime_r` (ms): used as the completion stamp when the trades
    endpoint gave nothing, with its basis named."""
    from adaptive_apex.execution.live_ibkr_adapter import normalize_ibkr_order
    row = {"orderId": int(ORDER_ID), "status": "Filled", "filledQuantity": "1.0", "totalSize": "1.0",
           "remainingQuantity": "0.0", "avgPrice": "7681.00", "side": "BUY", "ticker": "ISUS",
           "lastExecutionTime": "260805100208", "lastExecutionTime_r": EXEC_1_MS}
    st = normalize_ibkr_order(ORDER_ID, row, [])
    assert st["status"] == "FILLED" and st["filled_quantity"] == 1.0 and st["side"] == "buy"
    assert st["close_time"] == pytest.approx(EXEC_1_MS / 1000.0)
    assert st["fill_time_basis"] == "last_execution_time_r"


def test_sync_order_and_poll_order_answer_in_the_estates_shape(monkeypatch):
    gw = _Gateway()
    a = _adapter(gw, monkeypatch, symbol="ISUS")
    gw.fill([_execution(EXEC_1_MS)])
    synced = a.sync_order(ORDER_ID)
    assert synced["order_id"] == ORDER_ID and synced["broker"] == "ibkr"
    assert is_answer(synced["status"]) and synced["status"]["status"] == "FILLED"
    assert synced["fills"] and synced["fills"][0]["timestamp"] == pytest.approx(EXEC_1_MS / 1000.0)
    assert a.poll_order(ORDER_ID)["status"]["close_time"] == synced["status"]["close_time"]


def test_a_lookup_that_fails_is_not_an_answer(monkeypatch):
    gw = _Gateway()
    a = _adapter(gw, monkeypatch, symbol="ISUS")

    def boom(url, *x, **k):
        if "/order/status/" in url:
            raise TimeoutError("read timed out")
        return gw.get(url, *x, **k)
    monkeypatch.setattr(a.state.s, "get", boom)
    synced = a.sync_order(ORDER_ID)
    assert not is_answer(synced["status"]) and synced["status"]["lifecycle"] == "lookup_failed"
    assert synced["fills"] == []


def test_get_order_status_keeps_y01s_shape_and_gains_the_quantities(monkeypatch):
    """Y01 (addendum 473) pinned `status` as the venue's own word and
    `lifecycle`; both stay. The estate's quantity fields are ADDED so T2's
    `_await_fill` can see an IBKR fill — without a second read."""
    gw = _Gateway()
    a = _adapter(gw, monkeypatch, symbol="ISUS")
    gw.fill([_execution(EXEC_1_MS)])
    before = len(gw.calls)
    st = a.get_order_status(ORDER_ID)
    assert st["status"] == "Filled" and st["lifecycle"] == "terminal"
    assert st["filled_quantity"] == 1.0 and st["avg_fill_price"] == 7681.0
    assert st["cum_fill"] == "1.0"                              # raw keys kept
    # ~~assert len(gw.calls) - before == 1  # no trades read here~~
    # ~~assert "close_time" not in st or st["close_time"] is None~~
    # Struck 2026-11-13 (CL-277): a TERMINAL fill now also reads its
    # executions, once, for its commission — which also gives T2's FILL row
    # the venue's own completion time. A poll of an order not yet done is
    # still the one read (`tests/test_cl277_ibkr_fill_fee.py`).
    assert len(gw.calls) - before == 2
    assert gw.calls[-1].endswith("/iserver/account/trades?days=7")
    assert st["close_time"] == pytest.approx(EXEC_1_MS / 1000.0)


def test_the_fill_row_says_which_convention_stamped_it_and_the_ms_unit_never_leaks(tmp_path, monkeypatch):
    """A `_r` stamp is milliseconds; the journal and the Leg are seconds.
    Read as seconds it would put the fill 56,000 years out."""
    from adaptive_apex.execution.live_ibkr_adapter import normalize_ibkr_order
    st = normalize_ibkr_order(ORDER_ID, _status_row(), [_execution(EXEC_1_MS)])
    assert 1e9 < st["close_time"] < 1e10
    assert json.dumps(st, default=str)                           # journal-able


# ------------------------------------------- a leftover fixed inside this diff

def test_plant_t2s_fill_wait_sees_an_ibkr_fill_from_the_same_status_read(monkeypatch):
    """RED on HEAD (run in a throwaway worktree, see the research note §7):
    `t2_live_run._await_fill` reads `filled` or `filled_quantity` off
    `get_order_status`, and IBKR's raw row carried neither (`cum_fill`), so a
    filled IBKR pilot read "no fill within 30 s" for ever. The quantities the
    normaliser ADDS to the same read fix it; no second read is made."""
    import t2_live_run as t2
    gw = _Gateway()
    a = _adapter(gw, monkeypatch, symbol="ISUS")
    gw.fill([_execution(EXEC_1_MS)])
    blk, why = t2._await_fill(a, {"order_id": ORDER_ID, "filled": False, "avg_fill_price": None},
                              wait_s=5.0, poll_s=1.0, sleep=lambda s: None,
                              clock=iter(float(x) for x in range(0, 100)).__next__)
    assert blk is not None and blk["filled"] is True, why
    assert blk["avg_fill_price"] == 7681.0 and blk["filled_quantity"] == 1.0
    assert why == "from the venue's order status"


def test_twin_t2s_fill_wait_still_says_no_fill_when_the_venue_holds_none(monkeypatch):
    gw = _Gateway()
    a = _adapter(gw, monkeypatch, symbol="ISUS")       # Submitted, cum_fill 0.0
    import t2_live_run as t2
    blk, why = t2._await_fill(
        a, {"order_id": ORDER_ID, "filled": False}, wait_s=3.0, poll_s=1.0,
        sleep=lambda s: None, clock=iter(float(x) for x in range(0, 100)).__next__)
    assert blk is None and why.startswith("no fill within")
