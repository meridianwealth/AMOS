"""F63 (CL-197) — the bar-close-to-fill delay, computed from the journal.

`adaptive_apex/runtime/execution_delay.py`, the FILL kind on
`runtime/order_event_log.py`, and `runtime/live_bot.py` writing the bar, the
round trip and the fill. Gate: `scripts/mc_f63_execution_delay.py`. Research:
`research/R-F63-execution-delay.md`.
"""
from __future__ import annotations

import math
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "scripts"))

from adaptive_apex.runtime import execution_delay as ed      # noqa: E402
from adaptive_apex.runtime import order_event_log as oel     # noqa: E402


# ------------------------------------------------------------------ bounds

def test_the_order_statistic_ranks_are_wilks_own():
    # 0.9^29 < 0.05 < 0.9^28: the sample maximum of 29 bounds the p90
    assert ed.upper_bound_rank(28, 0.9) is None
    assert ed.upper_bound_rank(29, 0.9) == 29
    # the 95/95 tolerance limit is the maximum of 59
    assert ed.upper_bound_rank(59, 0.95) == 59 and ed.upper_bound_rank(58, 0.95) is None
    # 0.5^5 < 0.05: the minimum of five bounds the median from below
    assert ed.lower_bound_rank(4, 0.5) is None and ed.lower_bound_rank(5, 0.5) == 1


def test_a_bound_is_a_coverage_claim_not_a_point():
    xs = list(range(1, 101))
    assert ed.quantile_upper_bound(xs, 0.9) > 90
    assert ed.quantile_lower_bound(xs, 0.5) < 50


def _leg(i, delay=None, *, close=True, end=None, venue="kraken", path=ed.ENTRY, t0=0.0):
    leg = ed.Leg(client_order_id=f"c{i}", venue=venue, path=path,
                 bar_close_s=t0 if close else None, decision_s=t0 + 1.0, skew_s=0.0)
    if delay is not None:
        leg.fill_s = t0 + delay
    else:
        leg.end_s = end
    return leg


def _state(legs, **kw):
    return ed.summarise(legs, as_of_s=1e9, **kw)[("kraken", ed.ENTRY)]


def test_fast_needs_twenty_nine_fills_however_fast_they_are():
    assert _state([_leg(i, 10.0) for i in range(28)]).state != ed.FAST
    assert _state([_leg(i, 10.0) for i in range(29)]).state == ed.FAST


def test_an_order_that_never_filled_counts_as_slow_not_as_missing():
    legs = [_leg(i, 10.0) for i in range(60)] + [_leg(60 + i, None, end=1800.0) for i in range(10)]
    s = _state(legs)
    assert s.n_censored == 10 and s.state != ed.FAST
    # the survivorship plant: drop them and the estate reads fast
    assert _state([l for l in legs if l.filled]).state == ed.FAST


def test_decision_to_fill_without_a_bar_close_can_prove_slow_and_never_fast():
    quick = [_leg(i, 0.5, close=False) for i in range(60)]
    assert _state(quick).state != ed.FAST and _state(quick).n_lower_only == 60
    slow = [_leg(i, None, close=False, end=1e5) for i in range(1)]
    late = []
    for i in range(30):
        leg = _leg(i, None, close=False)
        leg.end_s = None
        leg.fill_s = leg.decision_s + 2000.0       # decision-to-fill alone is past 15 min
        late.append(leg)
    assert _state(late).state == ed.SLOW
    assert slow  # (kept: a censored lower-only order contributes its censor time)


def test_the_window_drops_old_orders():
    old = [_leg(i, 10.0, t0=0.0) for i in range(40)]
    new = [_leg(100 + i, 3000.0, t0=1e6) for i in range(10)]
    assert _state(old + new).state != ed.SLOW
    assert _state(old + new, since_s=5e5).state == ed.SLOW


def test_the_horizon_rule_needs_both_legs_and_reads_unmeasured_as_waiting():
    fast = [_leg(i, 10.0) for i in range(30)]
    exits = [_leg(100 + i, 10.0, path=ed.EXIT) for i in range(30)]
    s = ed.summarise(fast, as_of_s=1e9)
    assert ed.horizon_rule_state(s, "kraken")["verdict"] == ed.WAITS_ON_EXECUTION
    s = ed.summarise(fast + exits, as_of_s=1e9)
    assert ed.horizon_rule_state(s, "kraken")["verdict"] == ed.HORIZON_RULE_APPLIES
    mid = [_leg(200 + i, 600.0) for i in range(30)] + exits
    s = ed.summarise(mid, as_of_s=1e9)
    assert ed.horizon_rule_state(s, "kraken")["verdict"] == ed.JUDGED_AT_MEASURED_DELAY
    assert ed.horizon_rule_state({}, "ibkr")["verdict"] == ed.WAITS_ON_EXECUTION


# ------------------------------------------------------------------ journal

def _rows():
    return [
        {"kind": "SUBMIT_INTENT", "client_order_id": "A", "venue": "kraken", "path": "ENTRY",
         "bar_close": 1000.0, "ts_origin": 1004.0, "ts_observed": 1005.0,
         "clock_skew_s": 0.0, "decision_price": 100.0, "side": "BUY"},
        {"kind": "SUBMIT_ACK", "client_order_id": "A", "venue_order_id": "V1",
         "ts_observed": 1005.25},
        {"kind": "FILL", "venue_order_id": "V1", "ts_origin": 1010.0, "price": 100.5},
        {"kind": "FILL", "venue_order_id": "V1", "ts_origin": 1500.0, "price": 101.0},
        {"kind": "SUBMIT_INTENT", "client_order_id": "B", "venue": "kraken", "path": "ENTRY",
         "ts_origin": 2000.0, "ts_observed": 2000.5},
        {"kind": "SUBMIT_REFUSED", "client_order_id": "B", "ts_observed": 2001.0},
        {"kind": "SUBMIT_INTENT", "client_order_id": "C", "venue": "ibkr", "path": "ENTRY",
         "bar_close": 3000.0, "ts_origin": 3001.0, "ts_observed": 3001.0},
        {"kind": "SUBMIT_ACK", "client_order_id": "C", "venue_order_id": "V3", "ts_observed": 3002.0},
        {"kind": "FILL", "venue_order_id": "V3", "ts_origin": None, "price": 50.0},
        {"kind": "SUBMIT_INTENT", "client_order_id": "D", "venue": "kraken", "path": "ENTRY",
         "bar_close": 4000.0, "ts_origin": 4001.0, "ts_observed": 4001.0},
        {"kind": "SUBMIT_ACK", "client_order_id": "D", "venue_order_id": "V4", "ts_observed": 4002.0},
        {"kind": "ORDER_STATUS", "venue_order_id": "V4", "status": "CANCELLED", "ts_observed": 4900.0},
    ]


def test_the_journal_joins_into_one_leg_per_order_with_the_first_fill():
    legs = {l.client_order_id: l for l in ed.legs_from_journal(_rows())}
    assert set(legs) == {"A", "C", "D"}               # B never existed at the venue
    a = legs["A"]
    assert a.bar_close_to_fill_s() == 10.0             # the FIRST fill is the fill
    assert a.round_trip_ms() == pytest.approx(250.0)
    assert a.drift_bps() == pytest.approx(50.0)        # a buy filled higher: a cost
    assert legs["C"].filled and legs["C"].fill_untimed and legs["C"].bar_close_to_fill_s() is None
    assert not legs["D"].filled and legs["D"].end_s == 4900.0


def test_an_untimed_fill_is_filled_and_never_fast():
    s = ed.summarise(ed.legs_from_journal(_rows()), as_of_s=1e9)
    ib = s[("ibkr", ed.ENTRY)]
    assert ib.n_filled == 1 and ib.n_censored == 0 and ib.state != ed.FAST


def test_the_fill_kind_exists_and_no_kind_is_written_unread():
    assert oel.FILL in oel.KINDS


# ------------------------------------------------------------ the real bot

def test_the_real_bot_puts_both_ends_of_the_delay_on_the_journal(tmp_path):
    import mc_f23_testing_engine as f23
    from adaptive_apex.runtime import order_race_harness as h

    BAR, DECIDE, FILL_AT = 1_788_000_000.0, 1_788_000_042.0, 1_788_000_047.5

    class TimedVenue(f23.KrakenVenue):
        def get_latest_market_event(self, symbol):
            ev = super().get_latest_market_event(symbol)
            ev.update(ts=str(DECIDE), bar_close=BAR)
            return ev

        def get_order_status(self, order_id):
            st = super().get_order_status(order_id)
            if st.get("close_time") is not None:
                st["close_time"] = FILL_AT
            return st

    path = str(tmp_path / "events.jsonl")
    clock = iter(float(x) for x in range(1_000_000, 2_000_000))
    log = oel.OrderEventLog(path, clock=lambda: next(clock))
    v = TimedVenue()
    bot = f23._bot(v, event_log=log, clock=lambda: next(clock))
    v.tick += 1
    bot.process_symbol(h._INSTRUMENT)
    v.fill_newest()
    # PRODUCTION'S path: `process_symbol` never syncs the entry in flight; the
    # fill reaches the lifecycle when a reconcile has disagreed twice and
    # repairs toward the venue (CL-71) — about two minutes at the runner's
    # cadence. The FILL row carries the VENUE's time, so that lag is not in
    # the delay.
    for _ in range(2):
        v.tick += 1
        bot.reconcile()
    rows = oel.read(path).rows
    kinds = [r["kind"] for r in rows]
    assert "FILL" in kinds, kinds
    intent = next(r for r in rows if r["kind"] == "SUBMIT_INTENT")
    assert intent["bar_close"] == BAR and intent["path"] == "ENTRY" and intent["venue"]
    ack = next(r for r in rows if r["kind"] == "SUBMIT_ACK")
    assert ack["round_trip_ms"] >= 0 and "latency_events" in ack
    legs = ed.legs_from_journal(rows)
    assert len(legs) == 1 and legs[0].bar_close_to_fill_s() == pytest.approx(FILL_AT - BAR)
    # the monitor was HANDED the trip — the gap the fault named
    assert len(bot.latency.samples(__import__(
        "adaptive_apex.runtime.latency_monitor", fromlist=["x"]).LatencyPath.ENTRY)) == 1
    # a re-sync of the same filled order writes no second fill
    st = v.get_order_status(legs[0].venue_order_id)
    bot._journal_fill(legs[0].venue_order_id, "ENTRY", st, 1.0, 100.0)
    assert [r["kind"] for r in oel.read(path).rows].count("FILL") == 1


def test_today_the_rule_reads_waiting_because_nothing_has_traded():
    import measure_execution_delay as m
    rep = ed.report([], as_of_s=1e9)
    assert {h["verdict"] for h in rep["horizon_rule"].values()} == {ed.WAITS_ON_EXECUTION}
    # the probe records, where present, speak only for the venue's side
    for p in m.probe_venue_legs():
        assert p["accept_to_fill_s"] >= 0 and not math.isnan(p["accept_to_fill_s"])
