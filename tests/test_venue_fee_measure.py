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
    # This test isolates the comparison mechanism across historical rows;
    # CL-553's query-age behavior is pinned separately below.
    v = vf.drift_vs_registry(equal + drift + absent, on=ON, max_age_days=None)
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
        "run_on": ON, "symbol": "AMD.US", "median_spread_bps": 0.18,
        # F85 / CL-741 (2026-11-29): the undeclared one-tick point is read against
        # the median AND the p90; p90 = median, chosen a priori for a one-tick quote
        "p90_spread_bps": 0.18, "two_sided": 30, "samples": 30})
        + "\n", encoding="utf-8")
    v = {x.get("kind"): x for x in vf.drift_vs_registry(
        vf.latest_measurements(root), on=ON, max_age_days=None)}
    # the preview's 100 bps at USD 33 is the 1%-capped minimum the schedule prices too
    assert v["fee"]["status"] == "EQUAL" and abs(v["fee"]["registered_bps"] - 100.05) < 0.1
    # a 0.18-bps quoted spread against the registered one-tick 0.16: the same spread
    assert v["spread"]["status"] == "EQUAL"


def test_a_measurement_older_than_one_daily_cadence_is_SKIPPED_and_dated():
    """CL-553: an old value is not evidence of today's equality or drift."""
    old = {"run_on": "2026-10-20", "venue": "ibkr", "instrument": "AMD.US",
           "source": "quote sample", "measured": True,
           "median_spread_bps": 0.18}
    verdict = vf.drift_vs_registry([old], on="2026-11-06")[0]
    assert verdict["status"] == "SKIPPED"
    assert verdict["age_days"] == 17
    assert "2026-10-20" in verdict["detail"]
    line = vf._drift_text([verdict])
    assert "SKIPPED=1" in line and "measured 2026-10-20" in line


def test_today_and_one_day_old_are_inside_the_daily_measurement_cadence():
    rows = [
        {"run_on": day, "venue": "missing-venue", "instrument": "X",
         "source": "plant", "measured": True}
        for day in ("2026-11-06", "2026-11-05")]
    got = vf.drift_vs_registry(rows, on="2026-11-06")
    assert all(v["status"] != "SKIPPED" for v in got)
    future = vf.drift_vs_registry([dict(rows[0], run_on="2026-11-07")],
                                  on="2026-11-06")[0]
    assert future["status"] == "SKIPPED" and future["age_days"] == -1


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


# --------------------------------------------------------------------------
# `G11 CP-ENV-DOTENV`, 2026-09-26 (addendum 433). Found by RUNNING the fee arm
# for the first time, not by reading it: XRP-USD came back UNMEASURED with the
# note "pair not in the account's fee response" — a sentence about the ACCOUNT
# standing in for a missing row in the symbol map.
# --------------------------------------------------------------------------

def test_every_registered_crypto_instrument_has_an_explicit_pair_mapping():
    """**The fallback is `symbol.replace("-", "")`, and that is a GUESS.**

    Verified against Kraken's own public `AssetPairs` on 2026-09-26: XRP/USD is
    keyed `XXRPZUSD`, and `XRPUSD` is merely its *altname* and absent from the
    key set. So the fallback asked for a name the venue does not key, and the
    refusal read as a fact about the account. XRP-USD is the SECOND ratified
    member of `traded_universe` and its registered 80bps was recorded as *"NOT
    verified against a fill on this pair"* — this map entry is what made it
    measurable, and it measured EQUAL.

    A registered crypto instrument must be in the map EXPLICITLY, never left to
    the fallback.
    """
    from adaptive_apex.execution.cost_registry import build_default_registry
    from adaptive_apex.execution.venue_fee_measure import KRAKEN_PAIRS

    kraken = {s.instrument_id for s in build_default_registry().schedules
              if s.venue == "kraken"}
    assert kraken, "no kraken schedules — this test would pass vacuously"
    unmapped = sorted(i for i in kraken if i not in KRAKEN_PAIRS)
    assert not unmapped, (
        f"registered kraken instruments with no explicit pair mapping: "
        f"{unmapped}. The fallback would guess a name the venue may not key, "
        f"and the refusal reads as a fact about the account.")


def test_the_legacy_x_prefixed_assets_carry_their_canonical_keys():
    """Read off `AssetPairs`, not inferred. XBT, XETH and XRP are legacy X/Z
    assets; SOL is a newer listing and carries no prefix."""
    from adaptive_apex.execution.venue_fee_measure import KRAKEN_PAIRS
    assert KRAKEN_PAIRS["BTC-USD"] == "XXBTZUSD"
    assert KRAKEN_PAIRS["ETH-USD"] == "XETHZUSD"
    assert KRAKEN_PAIRS["XRP-USD"] == "XXRPZUSD"
    assert KRAKEN_PAIRS["SOL-USD"] == "SOLUSD"


def test_an_unmeasured_pair_names_the_key_it_asked_for():
    """So the next reader can tell a MAPPING defect from a venue fact. The old
    note said only "pair not in the account's fee response"."""
    import inspect
    from adaptive_apex.execution import venue_fee_measure as vf
    src = inspect.getsource(vf.kraken_trade_volume)
    assert "{pair!r}" in src, (
        "the unmeasured note no longer names the key it asked for, which is "
        "what let a mapping defect read as a fact about the account")
