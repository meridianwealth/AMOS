"""F206 / CL-803: the post-only probe runner's own tests (adaptive_apex/execution/postonly_probe_runner.py).

The gate scripts/mc_cl803_probe_runner.py (pre-registered at f51b764c, section 104 of
research/R-CL803-1-probe-options.md) scores the invariants over thousands of planted worlds. These tests
pin one world per behaviour, with a small fake venue, so a change to the runner reddens here first.
"""

from __future__ import annotations

import pytest

from adaptive_apex.execution.postonly_probe_runner import (
    ProbeParams, ProbeRunner, VenueCancelOnly, VenueLostAnswer, VenueRateLimited, VenueRefused,
)

PARAMS = ProbeParams(symbol="BTC-GBP", notional_gbp=7.0, far_pct=5.0, expire_s=300, rest_s=300,
                     touch_timeout_s=300, unwind_post_s=300, deadman_s=60, renew_s=30, poll_s=15,
                     max_orders=6, max_at_risk_gbp=14.0, price_decimals=1, qty_decimals=8)


class Clock:
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += s


class Journal:
    def __init__(self):
        self._rows = []

    def append(self, row):
        self._rows.append(row)

    def rows(self):
        return list(self._rows)


class Kill(BaseException):
    pass


class FakeVenue:
    """Healthy by default: post-only GTD orders expire, a far order rests, a crossing post-only order is
    refused, the touch act fills, sells fill at once. Hooks change one behaviour per test."""

    def __init__(self, clock):
        self.clock = clock
        self.orders = {}
        self.submits = []
        self.deadman_until = None
        self.deadman_calls = 0
        self.touch_fills = True
        self.fill_far = False            # P1
        self.post_ignored = False        # P2
        self.cancel_race = False         # P3
        self.lose_answer_for = None      # P7: act name
        self.cancel_only_from = None     # P5
        self.rate_limit_at = None        # P6
        self.deadman_fail_after = None   # P8: number of good arms
        self.kill_at_submit = None       # P4
        self.cancel_lag_finds = 0        # a cancel answered before it lands

    def touch(self):
        return 50000.0, 50010.0

    def arm_deadman(self, timeout_s):
        self.deadman_calls += 1
        if self.deadman_fail_after is not None and self.deadman_calls > self.deadman_fail_after \
                and timeout_s:
            raise RuntimeError("renewal failed")
        self.deadman_until = self.clock.now() + timeout_s if timeout_s else None

    def _act(self, ref):
        return ref.split("-", 1)[1]

    def submit(self, req):
        ref = req["client_order_id"]
        act = self._act(ref)
        if self.kill_at_submit == act:
            self.kill_at_submit = None
            self._store(ref, req, act)
            raise Kill()
        if self.rate_limit_at == act:
            raise VenueRateLimited("EAPI:Rate limit exceeded")
        if self.cancel_only_from is not None and act in self.cancel_only_from:
            raise VenueCancelOnly("EOrder:Cancel only mode")
        if act == "match" and not self.post_ignored:
            raise VenueRefused("EOrder:Post only order")
        self.submits.append(ref)
        self._store(ref, req, act)
        if self.lose_answer_for == act:
            raise VenueLostAnswer("timeout")
        return {"order_id": "O" + ref}

    def _store(self, ref, req, act):
        o = {"ref": ref, "req": req, "t0": self.clock.now(), "state": "open", "filled_qty": 0.0,
             "avg_price": None, "maker": None, "act": act}
        if req["side"] == "SELL" or (act == "match" and self.post_ignored):
            o.update(state="filled", filled_qty=req["quantity"], avg_price=req.get("price") or 50000.0,
                     maker=req.get("order_type") == "LIMIT" and act != "match")
        self.orders[ref] = o

    def find(self, ref):
        o = self.orders.get(ref)
        if o is None:
            return None
        if o.get("pending_cancel"):
            o["pending_cancel"] -= 1
            if o["pending_cancel"] == 0 and o["state"] == "open":
                o["state"] = "canceled"
        if o["state"] == "open":
            age = self.clock.now() - o["t0"]
            req = o["req"]
            if o["act"] in ("expire", "cancel") and self.fill_far and age >= 30:
                o.update(state="filled", filled_qty=req["quantity"], avg_price=req["price"], maker=True)
            elif o["act"] == "touch" and self.touch_fills and age >= 60:
                o.update(state="filled", filled_qty=req["quantity"], avg_price=req["price"], maker=True)
            elif req.get("tif") == "GTD" and age >= req["expire_after_s"]:
                o["state"] = "expired"
        return {k: o[k] for k in ("ref", "state", "filled_qty", "avg_price", "maker")}

    def cancel(self, ref):
        o = self.orders.get(ref)
        if self.cancel_race and o is not None and o["act"] == "cancel":
            o.update(state="filled", filled_qty=o["req"]["quantity"], avg_price=o["req"]["price"],
                     maker=True)
            return {"result": "unknown_order"}
        if o is None or o["state"] != "open":
            return {"result": "unknown_order"}
        if self.cancel_lag_finds:
            o["pending_cancel"] = self.cancel_lag_finds
        else:
            o["state"] = "canceled"
        return {"result": "canceled"}


def _run(venue_setup=None, run_id="R1", journal=None, clock=None):
    clock = clock or Clock()
    venue = FakeVenue(clock)
    if venue_setup:
        venue_setup(venue)
    journal = journal or Journal()
    out = ProbeRunner(run_id=run_id, venue=venue, clock=clock, journal=journal, params=PARAMS).run()
    return out, venue, journal


def test_healthy_run_walks_four_acts_in_order_and_unwinds_the_touch_fill():
    out, venue, journal = _run()
    assert [a for a, _ in out["acts"]] == ["expire", "cancel", "match", "touch"]
    assert dict(out["acts"]) == {"expire": "expired", "cancel": "canceled", "match": "refused",
                                 "touch": "filled"}
    assert out["held"] == 0 and not out["stranded"]
    assert out["orders_sent"] <= 6
    assert out["stop_reason"] == "all four acts done"
    assert journal.rows()[-1]["kind"] == "end"


def test_far_fill_stops_after_that_act_and_unwinds():
    out, venue, _ = _run(lambda v: setattr(v, "fill_far", True))
    assert out["acts"] == [("expire", "filled")]
    assert out["held"] == 0 and not out["stranded"]
    assert "should not fill" in out["stop_reason"]


def test_post_ignored_records_a_taker_finding_and_stops():
    out, _, _ = _run(lambda v: setattr(v, "post_ignored", True))
    assert out["acts"][-1] == ("match", "filled")
    assert out["findings"] and out["findings"][0]["finding"] == "post-only order filled as a taker"
    assert out["held"] == 0


def test_cancel_race_finds_the_fill_by_query_and_unwinds():
    out, _, _ = _run(lambda v: setattr(v, "cancel_race", True))
    assert out["acts"][-1] == ("cancel", "filled")
    assert out["held"] == 0 and not out["stranded"]


def test_lost_answer_finds_the_order_by_reference_and_never_resends():
    out, venue, _ = _run(lambda v: setattr(v, "lose_answer_for", "cancel"))
    assert venue.submits.count("R1-cancel") == 1
    assert ("cancel", "canceled") in out["acts"]


def test_rate_limit_stops_without_a_retry():
    out, venue, _ = _run(lambda v: setattr(v, "rate_limit_at", "cancel"))
    assert out["acts"] == [("expire", "expired")]
    assert "RateLimited" in out["stop_reason"]
    assert "R1-cancel" not in venue.submits


def test_cancel_only_sends_no_new_order():
    out, venue, _ = _run(lambda v: setattr(v, "cancel_only_from", ("match", "touch")))
    assert [a for a, _ in out["acts"]] == ["expire", "cancel"]
    assert venue.submits == ["R1-expire", "R1-cancel"]


def test_deadman_renewal_failure_cancels_the_resting_order_and_stops():
    out, venue, _ = _run(lambda v: setattr(v, "deadman_fail_after", 2))
    assert "dead-man renewal failed" in out["stop_reason"]
    assert all(o["state"] != "open" for o in venue.orders.values())


def test_every_submit_is_preceded_by_an_armed_timer_and_resting_polls_renew_it():
    _, _, journal = _run()
    rows = journal.rows()
    for i, r in enumerate(rows):
        if r["kind"] == "intent":
            assert rows[i - 1]["kind"] == "deadman_armed"
    armed = [r["t"] for r in rows if r["kind"] == "deadman_armed"]
    gaps = [b - a for a, b in zip(armed, armed[1:])]
    assert gaps and max(gaps) <= PARAMS.renew_s


def test_kill_then_restart_reconciles_before_any_new_order_and_stops():
    clock = Clock()
    journal = Journal()
    venue = FakeVenue(clock)
    venue.kill_at_submit = "cancel"
    with pytest.raises(Kill):
        ProbeRunner(run_id="R1", venue=venue, clock=clock, journal=journal, params=PARAMS).run()
    n_before = len(venue.submits)
    clock.sleep(20)
    out = ProbeRunner(run_id="R1", venue=venue, clock=clock, journal=journal, params=PARAMS).run()
    assert len(venue.submits) == n_before          # no new order on a restart with nothing held
    assert venue.orders["R1-cancel"]["state"] == "canceled"
    assert out["stop_reason"] == "restart: reconciled and stopped"
    kinds = [r["kind"] for r in journal.rows()]
    restart = kinds.index("restart")
    assert "intent" not in kinds[restart:]


def test_order_cap_is_enforced_by_the_runner():
    import dataclasses
    p = dataclasses.replace(PARAMS, max_orders=3)
    clock = Clock()
    venue = FakeVenue(clock)
    out = ProbeRunner(run_id="R1", venue=venue, clock=clock, journal=Journal(), params=p).run()
    assert out["orders_sent"] <= 3


def test_params_refuse_a_renewal_slower_than_the_timer():
    import dataclasses
    with pytest.raises(ValueError):
        dataclasses.replace(PARAMS, renew_s=60)


def test_a_lagged_cancel_is_confirmed_before_the_timer_is_disarmed():
    """Found by the gate on its development seed at 690b0b60: a venue that answers a cancel before it
    lands left the order resting after the runner disarmed the dead-man (I3). RED at 690b0b60."""
    def setup(v):
        v.deadman_fail_after = 2
        v.cancel_lag_finds = 2
    out, venue, journal = _run(setup)
    assert all(o["state"] != "open" for o in venue.orders.values())
    kinds = [r["kind"] for r in journal.rows()]
    if "deadman_disarmed" in kinds:
        last_open = max(i for i, r in enumerate(journal.rows()) if r["kind"] == "found"
                        and (r.get("view") or {}).get("state") == "open")
        assert kinds.index("deadman_disarmed") > last_open
