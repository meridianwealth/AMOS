"""CL-226 (F28-LIVE-PATH-RESIDUE): the in-flight order poll and the venue call
counter it spends from.

Plants first: each test of a defect names what HEAD 4a86d82 did, and its twin
is the healthy path on the same fixture. The gate is
`scripts/mc_cl226_inflight_poll.py`; research `research/R-CL226-inflight-order-poll.md`.
"""
from __future__ import annotations

import ast
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))

from adaptive_apex.execution import venue_call_counter as vcc  # noqa: E402
from adaptive_apex.execution import venue_errors as ve  # noqa: E402
from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter  # noqa: E402
from adaptive_apex.runtime import inflight_poll as ip  # noqa: E402
from adaptive_apex.runtime import order_event_log as oel  # noqa: E402
from adaptive_apex.runtime import order_race_harness as h  # noqa: E402

ADAPTER_SRC = os.path.join(REPO, "adaptive_apex", "execution", "live_kraken_adapter.py")

_DETAIL = {"status": "closed", "vol": "0.0001", "vol_exec": "0.0001", "price": "100",
           "cl_ord_id": "CID", "descr": {"pair": "XBTUSD", "type": "buy"}}


class _Clock:
    def __init__(self, t=1_000_000.0):
        self.t = t

    def __call__(self):
        return self.t


# ------------------------------------------------------------ the counter
def test_the_counter_decays_on_the_threaded_clock():
    clk = _Clock()
    c = vcc.kraken_counter(clock=clk)
    for _ in range(10):
        c.charge("QueryOrders")
    assert c.level() == pytest.approx(10.0)
    clk.t += 10.0
    assert c.level() == pytest.approx(10.0 - 10 * vcc.KRAKEN_DECAY_PER_S)


def test_affordable_leaves_the_reserve_free_and_refuses_beyond_it():
    clk = _Clock()
    c = vcc.kraken_counter(clock=clk)
    for _ in range(6):
        c.charge("QueryOrders")
    assert c.affordable(1.0, reserve=8.0)            # 6 + 1 + 8 = 15
    c.charge("QueryOrders")
    assert not c.affordable(1.0, reserve=8.0)        # 7 + 1 + 8 = 16


def test_an_unknown_endpoint_is_charged_the_highest_documented_cost_never_zero():
    c = vcc.kraken_counter(clock=_Clock())
    assert c.cost_of("SomeNewEndpoint") == max(vcc.KRAKEN_COSTS.values()) > 0


def test_the_tightest_documented_tier_and_costs_are_the_model():
    # docs: Starter 15 / 0.33; support centre: ClosedOrders +4; trading 0
    assert vcc.KRAKEN_LIMIT == 15.0 and vcc.KRAKEN_DECAY_PER_S == 0.33
    assert vcc.KRAKEN_COSTS["ClosedOrders"] == 4.0
    assert vcc.KRAKEN_COSTS["AddOrder"] == 0.0 and vcc.KRAKEN_COSTS["QueryOrders"] == 1.0


def test_saturate_sets_the_ceiling():
    c = vcc.kraken_counter(clock=_Clock())
    c.saturate()
    assert c.level() == vcc.KRAKEN_LIMIT and not c.affordable(1.0)


def test_with_no_clock_nothing_decays_so_only_an_untouched_counter_affords():
    c = vcc.kraken_counter(clock=None)
    assert c.affordable(1.0, reserve=8.0)
    c.charge("QueryOrders")
    assert not c.affordable(1.0, reserve=0.0)


def test_only_this_counters_refusal_saturates_it():
    assert vcc.is_rate_limited(ve.kraken_error(["EAPI:Rate limit exceeded"], ve.READ))
    assert vcc.is_rate_limited(ve.kraken_error([ve.TRANSPORT_HTTP_429], ve.READ))
    # the TRADING limiter's refusal is another bucket
    assert not vcc.is_rate_limited(ve.kraken_error(["EOrder:Rate limit exceeded"], ve.SUBMIT))
    assert not vcc.is_rate_limited(ve.kraken_error(["EService:Unavailable"], ve.READ))


# ------------------------------------------------------------ the adapter
def _sent(responses):
    """A real adapter whose transport answers from `responses` by path: the
    real `_private_request` runs, so the counter is charged where it is."""
    a = LiveKrakenAdapter({"api_key": "k", "api_secret": "a2V5"})
    a.paths = []

    def send(method, url, operation, **kw):
        path = url.rsplit("/", 1)[-1]
        a.paths.append(path)
        r = responses.get(path, {})
        if isinstance(r, list):
            r = r.pop(0) if r else {}
        if isinstance(r, Exception):
            raise r
        return {"error": r["error"]} if isinstance(r, dict) and "error" in r else \
            {"error": [], "result": r}
    a._send = send
    return a


def test_head_sync_order_asked_twice_and_raised_keyerror_in_the_window():
    """The plant, read from HEAD's source text: `status` and `fills` each
    called get_order_status, and get_order_fills indexed filled_quantity."""
    import subprocess
    head = subprocess.run(["git", "-C", REPO, "show",
                           "4a86d823febc19c1545e34d0f1790a52a20ba126:"
                           "adaptive_apex/execution/live_kraken_adapter.py"],
                          capture_output=True, text=True).stdout
    if not head:
        pytest.skip("HEAD 4a86d82 not reachable in this checkout")
    assert '"status": self.get_order_status(order_id),' in head
    assert '"fills": self.get_order_fills(order_id),' in head
    assert 'if status["filled_quantity"] <= 0:' in head


def test_sync_order_asks_the_venue_once():
    a = _sent({"QueryOrders": {"OTX": _DETAIL}})
    s = a.sync_order("OTX")
    assert a.paths == ["QueryOrders"]
    assert s["status"]["status"] == "FILLED" and s["fills"][0]["quantity"] == 0.0001


def test_sync_order_in_the_consistency_window_is_pending_never_keyerror():
    a = _sent({"QueryOrders": {}, "ClosedOrders": {"closed": {}}})
    s = a.sync_order("OTX")
    assert s["status"]["status"] == "PENDING_LOOKUP" and s["fills"] == []


def test_poll_order_takes_no_closed_orders_fallback():
    a = _sent({"QueryOrders": {}})
    s = a.poll_order("OTX")
    assert a.paths == ["QueryOrders"] and s["status"]["status"] == "PENDING_LOOKUP"


def test_get_order_fills_on_a_non_answer_is_empty():
    a = _sent({"QueryOrders": {}, "ClosedOrders": {"closed": {}}})
    assert a.get_order_fills("OTX") == []


def test_find_by_client_id_answers_from_the_listing_row_without_a_second_read():
    a = _sent({"OpenOrders": {"open": {}}, "ClosedOrders": {"closed": {"OTX": _DETAIL}},
               "QueryOrders": {}})
    st = a.find_order_by_client_id("CID")
    # HEAD re-read the order by QueryOrders; inside the window that answered
    # PENDING_LOOKUP for an order the listing had just shown.
    assert a.paths == ["OpenOrders", "ClosedOrders"]
    assert st["status"] == "FILLED" and st["order_id"] == "OTX"
    assert st["client_order_id"] == "CID"


def test_find_by_client_id_still_reads_none_only_when_both_lists_answered():
    a = _sent({"OpenOrders": {"open": {}}, "ClosedOrders": {"closed": {}}})
    assert a.find_order_by_client_id("CID") is None


def test_every_private_call_is_charged_before_it_is_sent():
    a = _sent({"QueryOrders": {"OTX": _DETAIL}, "OpenOrders": {"open": {}}})
    a.call_counter = vcc.kraken_counter(clock=_Clock())
    a.sync_order("OTX")
    a.list_open_orders()
    assert a.call_counter.charged == {"QueryOrders": 1, "OpenOrders": 1}
    assert a.call_counter.level() == pytest.approx(2.0)


def test_a_rate_limit_answer_saturates_the_model_and_still_raises():
    a = _sent({"QueryOrders": {"error": ["EAPI:Rate limit exceeded"]}})
    a.call_counter = vcc.kraken_counter(clock=_Clock())
    with pytest.raises(ve.VenueError):
        a.poll_order("OTX")
    assert a.call_counter.saturated == 1 and a.call_counter.level() == vcc.KRAKEN_LIMIT


def test_with_no_counter_the_adapter_meters_nothing():
    a = _sent({"QueryOrders": {"OTX": _DETAIL}})
    assert a.call_counter is None
    a.sync_order("OTX")                  # no AttributeError, no charge


def _private_paths_by_method(src: str) -> dict:
    """Every literal path each adapter method passes to `_private_request`."""
    tree = ast.parse(src)
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            paths = set()
            for sub in ast.walk(node):
                if (isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute)
                        and sub.func.attr == "_private_request" and sub.args):
                    a0 = sub.args[0]
                    if isinstance(a0, ast.Constant):
                        paths.add(a0.value)
                    elif isinstance(a0, ast.Name):
                        # the client-id lookup loops over a literal tuple
                        for t in ast.walk(node):
                            if isinstance(t, ast.Tuple):
                                for e in t.elts:
                                    if isinstance(e, ast.Tuple) and e.elts and \
                                            isinstance(e.elts[0], ast.Constant):
                                        paths.add(e.elts[0].value)
            calls = {sub.func.attr for sub in ast.walk(node)
                     if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute)
                     and isinstance(sub.func.value, ast.Name) and sub.func.value.id == "self"}
            out[node.name] = (paths, calls)
    # follow `self.method()` calls, so a path reached through a helper counts
    resolved = {}

    def reach(name, seen):
        if name in seen or name not in out:
            return set()
        seen.add(name)
        paths, calls = out[name]
        acc = set(paths)
        for c in calls:
            acc |= reach(c, seen)
        return acc
    for name in out:
        r = reach(name, set())
        if r:
            resolved[name] = r
    return resolved


def test_every_endpoint_the_adapter_calls_has_a_documented_cost():
    paths = set().union(*_private_paths_by_method(open(ADAPTER_SRC, encoding="utf-8").read()).values())
    assert paths, "the scan found no private calls — the scan is broken"
    missing = sorted(p for p in paths if p not in vcc.KRAKEN_COSTS)
    assert not missing, f"endpoints with no researched cost: {missing}"


#: Endpoints a method reaches only on a fallback path the gate models
#: separately (the lagged read's ClosedOrders) or not at all (Balance, when
#: BalanceEx itself fails). Any OTHER extra endpoint is drift.
_FALLBACKS = {"sync_order": {"ClosedOrders"}, "poll_order": {"ClosedOrders"},
              "get_open_positions": {"Balance"}}


def test_the_gate_charges_each_method_with_the_endpoints_the_adapter_calls():
    import mc_cl226_inflight_poll as gate
    by_method = _private_paths_by_method(open(ADAPTER_SRC, encoding="utf-8").read())
    for method, endpoints in gate.ENDPOINTS.items():
        real = by_method.get(method, set())
        assert set(endpoints) <= real, (method, endpoints, real)
        assert real - set(endpoints) <= _FALLBACKS.get(method, set()), (method, endpoints, real)


# ------------------------------------------------------------ the bot
def _world(*, poll=True, lag=0.0, counter_reserve=None):
    import random
    import mc_cl226_inflight_poll as gate
    import mc_f23_testing_engine as f23
    v = gate.CountingVenue(random.Random("t"), lag, head_sync=False)
    p = None
    if poll:
        kw = {} if counter_reserve is None else {"reserve": counter_reserve}
        p = ip.InFlightPoller(counter=v.call_counter, **kw)
    return v, f23, p


def _bot(v, f23, p, tmp_path=None):
    log = oel.OrderEventLog(str(tmp_path / "e.jsonl"), clock=v.server_time) if tmp_path else None
    kw = {"event_log": log} if log else {}
    if p is not None:
        kw["order_poll"] = p
    return f23._bot(v, clock=v.server_time, **kw)


def _tick(v, bot):
    v.tick += 1
    return bot.process_symbol(h._INSTRUMENT)


def test_a_fill_reaches_the_lifecycle_on_the_next_cycle_with_no_quarantine(tmp_path):
    v, f23, p = _world()
    bot = _bot(v, f23, p, tmp_path)
    _tick(v, bot)                                   # submits
    assert bot.lifecycle.position.state == "ENTRY_SUBMITTED"
    v.fill_newest()
    _tick(v, bot)                                   # the poll reads the fill
    assert bot.lifecycle.position.state == "OPEN"
    assert not any(r["kind"] == oel.QUARANTINE for r in oel.read(str(tmp_path / "e.jsonl")).rows)


def test_without_the_poll_the_fill_waits_for_the_reconcile(tmp_path):
    """The plant: HEAD's bot, no poll — the lifecycle never leaves
    ENTRY_SUBMITTED on its own however many cycles pass."""
    v, f23, _ = _world(poll=False)
    bot = _bot(v, f23, None, tmp_path)
    _tick(v, bot)
    v.fill_newest()
    for _ in range(11):
        _tick(v, bot)
    assert bot.lifecycle.position.state == "ENTRY_SUBMITTED"


def test_a_short_end_is_confirmed_by_a_second_read_and_never_stalls():
    v, f23, p = _world()
    bot = _bot(v, f23, p)
    _tick(v, bot)
    v.short_end(v.newest_open())
    _tick(v, bot)
    _tick(v, bot)
    assert bot.lifecycle.position.state != "ENTRY_SUBMITTED"


def test_an_unfilled_venue_cancel_is_confirmed_and_never_stalls():
    v, f23, p = _world()
    bot = _bot(v, f23, p)
    _tick(v, bot)
    v.cancel_newest()
    for _ in range(3):
        _tick(v, bot)
    assert bot.lifecycle.position.state in ("FLAT", "ENTRY_SUBMITTED") and \
        bot.lifecycle.position.entry_order_id != "V1"


def test_in_flight_keeps_the_lifecycles_order_after_the_book_holds_it_terminal():
    v, f23, p = _world()
    bot = _bot(v, f23, p)
    _tick(v, bot)
    oid = bot.lifecycle.position.entry_order_id
    v.cancel_newest()
    bot.order_book.apply_order_status({"order_id": oid, "status": {"status": "CANCELLED",
                                       "filled_quantity": 0.0}, "fills": []})
    assert oid in ip.in_flight(bot)


def test_validate_only_polls_nothing():
    v, f23, p = _world()
    bot = _bot(v, f23, p)
    bot.validate_only = True
    assert p.poll(bot).asked == []


def test_a_non_answer_is_retried_never_applied():
    v, f23, p = _world(lag=1.0)                      # every read lags
    bot = _bot(v, f23, p)
    _tick(v, bot)
    v.fill_newest()
    _tick(v, bot)
    assert bot.last_poll.not_answers and not bot.last_poll.applied
    assert bot.lifecycle.position.state == "ENTRY_SUBMITTED"
    assert all(ip._field(o, "status") not in ip.NOT_AN_ANSWER
               for o in bot.order_book.all_orders())


def test_the_poll_defers_when_the_counter_has_no_headroom():
    v, f23, p = _world()
    bot = _bot(v, f23, p)
    _tick(v, bot)
    v.call_counter.saturate()
    r = p.poll(bot)
    assert r.asked == [] and r.deferred


def test_the_reserve_is_derived_from_the_cycle_after_the_poll():
    # dead-man 1 + reconcile (BalanceEx 1 + OpenOrders 1) + one LOOK_UP repair (1 + 4)
    assert ip.RESERVE_AFTER_POLL == 8.0
    c = vcc.KRAKEN_COSTS
    assert ip.RESERVE_AFTER_POLL == (c["CancelAllOrdersAfter"] + c["BalanceEx"] + c["OpenOrders"]
                                     + c["QueryOrders"] + c["ClosedOrders"])


def test_a_failed_read_latches_nothing_and_is_journaled(tmp_path):
    v, f23, p = _world()
    bot = _bot(v, f23, p, tmp_path)
    _tick(v, bot)

    def broken(oid):
        raise ve.kraken_error(["EService:Unavailable"], ve.READ)
    v.poll_order = broken
    r = _tick(v, bot)
    assert bot.last_poll.failed and r.get("status") != "BLOCKED_BY_ADAPTER"
    rows = oel.read(str(tmp_path / "e.jsonl")).rows
    assert any(r.get("event") == "poll_failed" for r in rows)


def test_a_reconcile_repair_on_a_non_answer_is_not_recorded_applied(tmp_path):
    from adaptive_apex.runtime.account_sync import LOOK_UP_ORDER
    from types import SimpleNamespace
    v, f23, _ = _world(lag=1.0)
    bot = _bot(v, f23, None, tmp_path)
    _tick(v, bot)
    oid = bot.lifecycle.position.entry_order_id
    applied = bot._apply_repairs([SimpleNamespace(action=LOOK_UP_ORDER, identity=oid,
                                                  detail="test")])
    assert applied == []
    assert all(ip._field(o, "status") not in ip.NOT_AN_ANSWER
               for o in bot.order_book.all_orders())


def test_an_adopted_order_is_never_booked_with_a_non_answer():
    v, f23, p = _world(lag=1.0)
    bot = _bot(v, f23, p)
    v.fault = "timeout_after_accept"
    _tick(v, bot)                                    # the answer is lost
    assert bot.pending_unknown
    for _ in range(3):
        _tick(v, bot)
    assert all(ip._field(o, "status") not in ip.NOT_AN_ANSWER
               for o in bot.order_book.all_orders())


def test_the_adopt_applies_the_lookups_own_answer_without_reading_again():
    v, f23, p = _world()
    bot = _bot(v, f23, None)                         # no poll: count the adopt alone
    reads = []
    orig = v.sync_order
    v.sync_order = lambda oid: (reads.append(oid), orig(oid))[1]
    v.fault = "timeout_after_accept"
    _tick(v, bot)
    v.fill_newest()
    _tick(v, bot)
    assert not bot.pending_unknown and reads == []
    assert bot.lifecycle.position.state == "OPEN"


def test_is_answer():
    assert not ip.is_answer(None)
    assert not ip.is_answer({"status": "PENDING_LOOKUP"})
    assert not ip.is_answer({"status": "OPEN"})            # no quantity: not a read
    assert ip.is_answer({"status": "OPEN", "filled_quantity": 0.0})


# ------------------------------------------------------------ the runner and the gate
def test_the_runner_wires_the_counter_and_the_poll_for_kraken_only():
    src = open(os.path.join(REPO, "adaptive_apex", "run_live_loop.py"), encoding="utf-8").read()
    assert "venue_call_counter.kraken_counter(clock=time.time)" in src
    assert "inflight_poll.InFlightPoller(counter=counter)" in src
    assert 'cfg["broker"]["name"] == "kraken"' in src
    assert "validate_only=True" in src          # the hard safety is untouched


def test_the_gate_declares_its_plants_twins_and_seeds():
    import mc_cl226_inflight_poll as gate
    assert gate.PRODUCTION == "live"
    assert len(gate.R24["red"]) == len(gate.PLANTS) == 6
    assert gate.R24["seeds"]["fixed"] and gate.R24["seeds"]["fresh"]
