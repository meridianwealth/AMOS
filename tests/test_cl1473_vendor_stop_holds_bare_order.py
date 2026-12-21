"""F204 / CL-1473 (R-CL796-4 as O4d, PROVISIONAL): an INSTRUMENT stop written in the vendor spelling holds an order
carried bare, and a full spelling never holds another full spelling.
research/R-CL796-scoped-stop-rulings-four-steps.md section 4; gate scripts/mc_rcl796_scoped_readings.py."""
import json

from adaptive_apex.runtime import kill_switch as K


def _root(tmp_path, *stops):
    g = tmp_path / "kill_switch.json"
    g.write_text(json.dumps({"enabled": True}), encoding="utf-8")
    for key in stops:
        K.scoped_path(g, "INSTRUMENT", key).write_text(json.dumps({"enabled": False}), encoding="utf-8")
    return g


def _held(g, symbol, **kw):
    return not K.order_reading(g, instrument=symbol, sleep=lambda s: None, **kw)["enabled"]


def test_plant_p1_a_vendor_spelled_stop_holds_the_bare_order(tmp_path):
    g = _root(tmp_path, "BTC-USD.CC")
    assert _held(g, "BTC-USD.CC")
    assert _held(g, "BTC-USD")


def test_twin_p1_a_vendor_spelled_stop_never_holds_another_instrument(tmp_path):
    g = _root(tmp_path, "BTC-USD.CC")
    assert not _held(g, "ETH-USD")
    assert not _held(g, "ETH-USD.CC")


def test_plant_p2_a_full_listing_stop_holds_a_bare_order(tmp_path):
    g = _root(tmp_path, "SU.PA")
    assert _held(g, "SU")


def test_twin_p2_a_full_listing_stop_never_holds_another_listing(tmp_path):
    g = _root(tmp_path, "SU.PA")
    assert not _held(g, "SU.TO")
    assert _held(g, "SU.PA")


def test_plant_p3_the_live_loops_scoped_read_sees_a_vendor_spelled_stop(tmp_path):
    g = _root(tmp_path, "BTC-USD.CC")
    r = K.order_reading(g, instrument="BTC-USD", include_global=False, sleep=lambda s: None)
    assert r["enabled"] is False
    assert "BTC-USD.CC" in r["reason"]


def test_twin_p3_no_scoped_file_the_live_loops_scoped_read_is_ok(tmp_path):
    g = _root(tmp_path)
    r = K.order_reading(g, instrument="BTC-USD", include_global=False, sleep=lambda s: None)
    assert r["enabled"] is True and r["status"] == "OK"


def test_a_corrupted_vendor_spelled_stop_stops_the_bare_order(tmp_path):
    g = _root(tmp_path)
    K.scoped_path(g, "INSTRUMENT", "BTC-USD.CC").write_bytes(b"{not json")
    r = K.order_reading(g, instrument="BTC-USD", sleep=lambda s: None)
    assert r["enabled"] is False and "CORRUPT" in str(r["status"])


def test_instrument_stop_keys_adds_only_files_that_exist(tmp_path):
    g = _root(tmp_path, "BTC-USD.CC")
    assert K.instrument_stop_keys(g, "BTC-USD") == ["BTC-USD", "BTC-USD.CC"]
    assert K.instrument_stop_keys(g, "ETH-USD") == ["ETH-USD"]
    assert K.instrument_stop_keys(g, "BTC-USD.CC") == ["BTC-USD.CC", "BTC-USD"]
