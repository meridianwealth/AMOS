"""F206 / CL-803 and CL-901: the Kraken adapter can SEND a priced post-only limit, and refuses what it
does not understand.

Until this build `submit_order` built its payload from pair, type, ordertype and volume only, so a
LIMIT went out with no price, and `_to_kraken_order_type` turned any word it did not know into a MARKET
order (research/R-CL803-maker-live-probe.md, sections Route and Gap). Each plant below is the fault on
the path a caller would take; each twin is the same path, healthy. Nothing here reaches a venue: the
private and public requests are replaced, and no test sends a live order.

The venue wording each assertion rests on is Kraken's own REST AddOrder page, read 2026-11-20 (grade B,
the venue documenting its own API): `oflags` "post post-only order (available when ordertype = limit)";
`timeinforce` GTD "must coincide with a desired expiretm"; `expiretm` "+<n> = expire <n> seconds from
now, minimum 5 seconds".
"""
from __future__ import annotations

import pytest

from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter

#: The venue's own public answer for the pair, as served 2026-11-20 (AssetPairs).
PAIR_INFO = {"XXBTZUSD": {"pair_decimals": 1, "tick_size": "0.1", "ordermin": "0.00006"}}


class _Fake(LiveKrakenAdapter):
    def __init__(self, answers=None, pair_info=None):
        super().__init__({"api_key": "k", "api_secret": "a2V5"})
        self.answers = answers or {"AddOrder": {"txid": ["OTX1"]}}
        self.pair_info = PAIR_INFO if pair_info is None else pair_info
        self.calls, self.public = [], []

    def _private_request(self, path, data=None):
        self.calls.append((path, dict(data or {})))
        return self.answers.get(path, {})

    def _public_request(self, path):
        self.public.append(path)
        return self.pair_info


def _limit(**over):
    req = {"symbol": "BTC-USD", "side": "BUY", "order_type": "LIMIT", "quantity": 0.0001,
           "price": 83000.1, "tif": "GTC"}
    req.update(over)
    return req


# ------------------------------------------------------------------ CL-901
def test_plant_an_unknown_order_type_is_refused_and_nothing_is_sent():
    a = _Fake()
    # ~~"STOP"~~ (struck 2026-12-23, F28 / CL-1085, A9): STOP is now the ruled protective stop
    # (R-CL1085-1 G, ledger addendum 1911), refused on its own terms in
    # tests/test_cl1085_live_stops.py; every word below is still unknown and sends nothing.
    for word in ("LIMIT_POST", "MARKTE", ""):
        with pytest.raises(ValueError, match="order type"):
            a.submit_order({"symbol": "BTC-USD", "side": "BUY", "order_type": word,
                            "quantity": 0.0001})
    assert a.calls == []


def test_twin_a_market_order_goes_out_exactly_as_before():
    a = _Fake()
    r = a.submit_order({"symbol": "BTC-USD", "side": "BUY", "order_type": "MKT",
                        "quantity": 0.0001})
    assert a.calls == [("AddOrder", {"pair": "XBTUSD", "type": "buy", "ordertype": "market",
                                     "volume": "0.0001"})]
    assert r["order_id"] == "OTX1" and a.public == []


def test_twin_an_order_with_no_stated_type_is_still_a_market_order():
    a = _Fake()
    a.submit_order({"symbol": "BTC-USD", "side": "SELL", "quantity": 0.0001, "tif": "IOC"})
    assert a.calls[0][1]["ordertype"] == "market" and a.calls[0][1]["timeinforce"] == "IOC"


# ------------------------------------------------------------------ CL-803: the price
def test_plant_a_limit_order_carries_its_price_on_the_venues_tick():
    a = _Fake()
    a.submit_order(_limit())
    data = a.calls[0][1]
    assert data["ordertype"] == "limit" and data["price"] == "83000.1"
    assert data["timeinforce"] == "GTC"


def test_plant_a_limit_order_without_a_price_is_refused_and_nothing_is_sent():
    a = _Fake()
    for bad in (None, 0, -1.0):
        with pytest.raises(ValueError, match="price"):
            a.submit_order(_limit(price=bad))
    assert a.calls == []


def test_plant_a_price_off_the_tick_is_refused_never_rounded():
    # rounding a post-only price can move it across the touch; the caller owns the price
    a = _Fake()
    with pytest.raises(ValueError, match="tick"):
        a.submit_order(_limit(price=83000.15))
    assert a.calls == []


def test_plant_a_pair_the_venue_does_not_describe_is_refused():
    a = _Fake(pair_info={})
    with pytest.raises(ValueError, match="pair_decimals"):
        a.submit_order(_limit())
    assert a.calls == []


def test_plant_a_market_order_handed_a_price_is_refused():
    a = _Fake()
    with pytest.raises(ValueError, match="price"):
        a.submit_order({"symbol": "BTC-USD", "side": "BUY", "order_type": "MKT",
                        "quantity": 0.0001, "price": 83000.1})
    assert a.calls == []


# ------------------------------------------------------------------ CL-803: resting, post-only, expiry
def test_plant_a_limit_order_must_state_how_long_it_rests():
    # Kraken's default with timeinforce omitted is GTC; the adapter never lets the venue choose
    a = _Fake()
    with pytest.raises(ValueError, match="timeinforce"):
        a.submit_order(_limit(tif=None))
    assert a.calls == []


def test_plant_post_only_sends_the_post_flag():
    a = _Fake()
    a.submit_order(_limit(post_only=True))
    assert a.calls[0][1]["oflags"] == "post"


def test_twin_a_plain_limit_sends_no_flag():
    a = _Fake()
    a.submit_order(_limit())
    assert "oflags" not in a.calls[0][1] and "expiretm" not in a.calls[0][1]


def test_plant_post_only_is_refused_where_it_cannot_hold():
    a = _Fake()
    with pytest.raises(ValueError, match="post_only"):
        a.submit_order({"symbol": "BTC-USD", "side": "BUY", "order_type": "MKT",
                        "quantity": 0.0001, "post_only": True})
    with pytest.raises(ValueError, match="post_only"):
        a.submit_order(_limit(post_only=True, tif="IOC"))
    assert a.calls == []


def test_plant_an_expiry_is_sent_as_gtd_with_the_venues_relative_form():
    a = _Fake()
    a.submit_order(_limit(post_only=True, tif="GTD", expire_after_s=300))
    data = a.calls[0][1]
    assert data["timeinforce"] == "GTD" and data["expiretm"] == "+300"
    assert data["oflags"] == "post"


def test_plant_gtd_and_its_expiry_come_together_or_not_at_all():
    a = _Fake()
    with pytest.raises(ValueError, match="expire_after_s"):
        a.submit_order(_limit(tif="GTD"))
    with pytest.raises(ValueError, match="GTD"):
        a.submit_order(_limit(tif="GTC", expire_after_s=300))
    with pytest.raises(ValueError, match="minimum"):
        a.submit_order(_limit(tif="GTD", expire_after_s=4))
    with pytest.raises(ValueError, match="expire_after_s"):
        a.submit_order(_limit(tif="GTD", expire_after_s=7.5))
    assert a.calls == []


def test_twin_validate_only_still_places_nothing_and_shows_the_payload():
    a = _Fake(answers={"AddOrder": {"descr": {"order": "buy 0.0001 XBTUSD @ limit 83000.1"}}})
    r = a.submit_order(_limit(post_only=True, tif="GTD", expire_after_s=300, validate=True))
    assert r["status"] == "VALIDATED_NOT_SUBMITTED"
    assert r["validated_payload"]["validate"] == "true"
    assert r["validated_payload"]["oflags"] == "post"


# ------------------------------------------------------------------ CL-803: what the venue answers
def test_plant_a_resting_orders_answer_keeps_its_reason_price_flags_and_expiry():
    st = LiveKrakenAdapter._normalize_order("OTX1", {
        "status": "expired", "reason": "some venue wording", "vol": "0.0001", "vol_exec": "0",
        "oflags": "fciq,post", "expiretm": 1795000300.0, "misc": "",
        "descr": {"pair": "XBTUSD", "type": "buy", "ordertype": "limit", "price": "83000.1"}})
    assert st["status"] == "EXPIRED" and st["reason"] == "some venue wording"
    assert st["limit_price"] == 83000.1 and st["post_only"] is True
    assert st["expire_time"] == 1795000300.0


def test_twin_a_market_fills_answer_reads_as_before_with_the_new_fields_empty():
    st = LiveKrakenAdapter._normalize_order("OTX2", {
        "status": "closed", "vol": "0.0001", "vol_exec": "0.0001", "price": "83000.0",
        "cost": "8.3", "fee": "0.0664", "oflags": "fciq",
        "descr": {"pair": "XBTUSD", "type": "buy", "ordertype": "market", "price": "0"}})
    assert st["status"] == "FILLED" and st["avg_fill_price"] == 83000.0
    assert st["reason"] is None and st["post_only"] is False
    assert st["limit_price"] is None and st["expire_time"] is None
