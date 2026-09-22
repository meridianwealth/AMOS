"""Measured venue costs and drift against the registry — 2026-09-22
(ledger addendum 327). Stubbed Kraken responses; the drift computed
against the real default registry; the nightly line wired.
"""

from __future__ import annotations

import json
import os
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution import venue_fee_measure as vf   # noqa: E402

ON = "2026-09-22"
SECRET = "c2VjcmV0"          # base64("secret") — a planted key, not a credential


def _tv(fee="0.8000", maker="0.6000", nextfee="0.7000"):
    return {"error": [], "result": {"currency": "ZUSD", "volume": "1234.5",
                                    "fees": {"XXBTZUSD": {"fee": fee, "minfee": "0.1000",
                                                          "maxfee": "0.8000", "nextfee": nextfee,
                                                          "nextvolume": "50000.0", "tiervolume": "0.0"}},
                                    "fees_maker": {"XXBTZUSD": {"fee": maker}}}}


def test_trade_volume_measures_the_accounts_fee_and_never_prints_credentials(capsys):
    seen = {}

    def post(url, data, headers):
        seen["url"], seen["data"], seen["headers"] = url, data, headers
        return _tv()

    rows = vf.kraken_trade_volume(api_key="KEY", api_secret=SECRET, instruments=["BTC-USD"],
                                  run_on=ON, nonce=1, post=post)
    assert seen["url"].endswith("/0/private/TradeVolume") and seen["data"]["pair"] == "XXBTZUSD"
    assert seen["headers"]["API-Key"] == "KEY" and seen["headers"]["API-Sign"]
    r = rows[0]
    assert r["measured"] and r["fee_bps"] == 80.0 and r["maker_fee_bps"] == 60.0
    assert r["next_fee_bps"] == 70.0 and r["next_volume"] == 50000.0 and r["volume_30d"] == 1234.5
    assert "secret" not in json.dumps(r).lower() and "KEY" not in json.dumps(r)
    with pytest.raises(vf.VenueFeeMisuse, match="never printed"):
        vf.kraken_trade_volume(api_key="", api_secret="", instruments=["BTC-USD"], run_on=ON)
    with pytest.raises(vf.VenueFeeMisuse, match="error"):
        vf.kraken_trade_volume(api_key="K", api_secret=SECRET, instruments=["BTC-USD"], run_on=ON,
                               nonce=1, post=lambda u, d, h: {"error": ["EAPI:Invalid key"]})


def test_public_ticker_samples_the_spread_and_never_counts_a_one_sided_quote():
    quotes = [({"b": ["100.0"], "a": ["100.2"]}), ({"b": ["100.0"], "a": ["100.3"]}),
              ({"b": ["100.0"]}), ({"b": ["100.1"], "a": ["100.2"]})]
    i = {"n": 0}

    def get(url, params):
        q = quotes[i["n"] % len(quotes)]
        i["n"] += 1
        return {"error": [], "result": {"XXBTZUSD": q}}

    slept = []
    rows = vf.kraken_public_spread(instruments=["BTC-USD"], run_on=ON, samples=4, interval_s=6.0,
                                   get=get, sleep=slept.append, clock=lambda: 1_790_000_000.0)
    r = rows[0]
    assert r["samples"] == 4 and r["two_sided"] == 3 and slept == [6.0, 6.0, 6.0]
    assert r["median_spread_bps"] == pytest.approx(19.98, abs=0.05)
    assert r["series"][2]["spread_bps"] is None


def test_drift_reads_equal_drift_and_absent_against_the_real_registry(tmp_path):
    root = str(tmp_path)
    equal = vf.kraken_trade_volume(api_key="K", api_secret=SECRET, instruments=["BTC-USD"], run_on=ON,
                                   nonce=1, post=lambda u, d, h: _tv("0.8000"))
    drift = vf.kraken_trade_volume(api_key="K", api_secret=SECRET, instruments=["BTC-USD"],
                                   run_on="2026-09-23", nonce=1, post=lambda u, d, h: _tv("0.2600"))
    absent = vf.kraken_trade_volume(api_key="K", api_secret=SECRET, instruments=["ETH-USD"], run_on=ON,
                                    nonce=1, post=lambda u, d, h: {"error": [], "result": {
                                        "currency": "ZUSD", "volume": "1",
                                        "fees": {"XETHZUSD": {"fee": "0.2600"}}, "fees_maker": {}}})
    v = vf.drift_vs_registry(equal + drift + absent, on=ON)
    by = {(x["instrument"], x["run_on"]): x for x in v}
    assert by[("BTC-USD", ON)]["status"] == "EQUAL" and by[("BTC-USD", ON)]["registered_bps"] == 80.0
    d = by[("BTC-USD", "2026-09-23")]
    assert d["status"] == "DRIFT" and d["measured_bps"] == 26.0 and "new dated version" in d["detail"]
    assert "next tier" in d["tier_headroom"]
    assert by[("ETH-USD", ON)]["status"] == "ABSENT" and "registration" in by[("ETH-USD", ON)]["detail"]
    # the ledger keeps every row; latest_measurements keeps the newest per key
    vf.append_rows(equal + drift, root=root)
    latest = vf.latest_measurements(root)
    assert len(latest) == 1 and latest[0]["run_on"] == "2026-09-23"
    line = vf.one_line(v)
    assert "kraken: ABSENT=1, DRIFT=1, EQUAL=1" in line and "never here" in line
    assert vf.one_line([]).startswith("nothing measured yet")


def test_drift_reads_the_ibkr_preview_and_quote_ledgers(tmp_path):
    root = str(tmp_path)
    (tmp_path / vf.IBKR_PREVIEWS_BASENAME).write_text(json.dumps({
        "run_on": ON, "symbol": "AMD.US", "side": "BUY", "notional_usd": 33.0, "last_price": 615.52,
        "commission_usd": 0.33, "commission_bps": 100.0, "raw_response": {}}) + "\n", encoding="utf-8")
    (tmp_path / vf.IBKR_SPREADS_BASENAME).write_text(json.dumps({
        "run_on": ON, "symbol": "AMD.US", "median_spread_bps": 0.18, "two_sided": 30, "samples": 30})
        + "\n", encoding="utf-8")
    v = {x.get("kind"): x for x in vf.drift_vs_registry(vf.latest_measurements(root), on=ON)}
    # the preview's 100 bps at USD 33 is the 1%-capped minimum the schedule prices too
    assert v["fee"]["status"] == "EQUAL" and abs(v["fee"]["registered_bps"] - 100.05) < 0.1
    # a 0.18-bps quoted spread against the registered one-tick 0.16: the same spread
    assert v["spread"]["status"] == "EQUAL"


def test_the_nightly_line_and_the_script_are_wired():
    night = (REPO / "adaptive_apex" / "health" / "full_assurance.py").read_text(encoding="utf-8")
    assert "COST DRIFT (measured vs registry)" in night
    block = night.split("_cost_drift")[1]
    assert 'question_id="cost.drift"' in block and 'outcome="SKIPPED"' in block
    src = (REPO / "scripts" / "venue_fee_measure.py").read_text(encoding="utf-8")
    assert "--kraken-fees" in src and "--drift" in src and "never printed" in src
    import importlib.util
    spec = importlib.util.spec_from_file_location("daemon_manager", REPO / "scripts" / "daemon_manager.py")
    dm = importlib.util.module_from_spec(spec); spec.loader.exec_module(dm)
    argv, log = dm.LOOPS["venue_fees"]
    assert argv[0] == "scripts/venue_fee_measure.py" and dm.LAUNCH_DATE in argv
    assert "86400" in argv and log.endswith("venue_fee_run.log")
