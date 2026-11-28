"""Catalogue discovery (addendum 231) — the universe layer's designed
discovery node, built for the three classes crypto's listing feed never
covered. Screens decide; hand file wins; snapshots absent = named gaps.
"""

from __future__ import annotations

import json
import os

from adaptive_apex.prospecting.catalogue_discovery import (
    COMMODITY_WATCHLIST, FOREX_CATALOGUE, SPUS_CATALOGUE, discover,
    write_discovered)


HAND = {
    "forex": [
        {"symbol": "EURUSD.FOREX", "screening": "PASS-ratified-spot-conditions"},
        {"symbol": "USDJPY.FOREX", "screening": "PASS-ratified-spot-conditions"},
    ],
    "commodities": [{"symbol": "GLD.US", "screening": "PASS-physical"}],
    "equities_singles": [{"symbol": "AAPL.US",
                          "screening": "PASS-business+index"}],
}


def _snap(tmp_path, rel, payload):
    p = tmp_path / rel
    os.makedirs(p.parent, exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(payload, fh)


def test_forex_discovery_bounded_to_the_ruled_currency_set(tmp_path):
    _snap(tmp_path, FOREX_CATALOGUE, {
        "fetched_on": "2026-09-09",
        "pairs": ["EURJPY",      # both currencies ruled -> admitted
                  "EURUSD",      # already in hand -> skipped
                  "USDTRY",      # TRY not a ruled currency -> refused
                  "GBPJPY"]})    # GBP not in this planted hand -> refused
    out, report = discover(HAND, root=str(tmp_path))
    syms = [e["symbol"] for e in out["forex"]]
    assert syms == ["EURJPY.FOREX"]
    assert "USDTRY" not in str(syms)
    assert out["forex"][0]["screening"] == "PASS-ratified-spot-conditions"
    assert "carry monetisation fails" in out["forex"][0]["note"]
    assert report["forex_added"] == ["EURJPY.FOREX"]


def test_mirrored_pair_orientations_admit_only_once(tmp_path):
    """The vendor lists both AUDEUR and EURAUD — the same question
    mirrored; one orientation admits, and a pair whose reverse is
    already ruled in the hand file never re-enters (found live on the
    first discovery run, 2026-09-09)."""
    _snap(tmp_path, FOREX_CATALOGUE, {
        "fetched_on": "2026-09-09",
        "pairs": ["EURJPY", "JPYEUR",     # mirror pair: one admits
                  "JPYUSD"]})             # reverse of hand USDJPY: never
    out, _ = discover(HAND, root=str(tmp_path))
    syms = [e["symbol"] for e in out["forex"]]
    assert syms == ["EURJPY.FOREX"]


def test_equity_discovery_uses_the_verification_dated_snapshot(tmp_path):
    _snap(tmp_path, SPUS_CATALOGUE, {
        "verified_on": "2026-09-09",
        "tickers": ["AAPL",      # in hand -> skipped
                    "NVDA",      # in the certified table -> skipped
                    "APP"]})     # new -> admitted via certified route
    out, _ = discover(HAND, root=str(tmp_path),
                      equity_table_symbols={"NVDA.US"})
    syms = [e["symbol"] for e in out["equities_singles"]]
    assert syms == ["APP.US"]
    assert "verified ['2026-09-09']" in out["equities_singles"][0]["note"]


def test_multi_board_snapshots_aggregate_and_mark_dual_certified(tmp_path):
    """A ticker named by two boards carries the dual-certified basis;
    mapped non-US listings route to their native EODHD symbols (addendum
    236); an UNMAPPED exchange prefix still waits, named — a data route
    is added deliberately, never guessed."""
    _snap(tmp_path, SPUS_CATALOGUE, {
        "verified_on": "2026-09-09", "tickers": ["INTC", "KO"]})
    _snap(tmp_path, "data/cache/catalogue_certified_hlal.json", {
        "board": "FTSE Shariah via HLAL", "verified_on": "2026-09-09",
        "tickers": ["INTC", "SNDK", "KRX:005930", "CPH:NOVO.B",
                    "BSE:UNROUTED"]})
    out, report = discover(HAND, root=str(tmp_path))
    by_sym = {e["symbol"]: e for e in out["equities_singles"]}
    assert set(by_sym) == {"INTC.US", "KO.US", "SNDK.US", "005930.KO",
                           "NOVO-B.CO"}
    assert "DUAL-CERTIFIED" in by_sym["INTC.US"]["note"]
    assert "DUAL-CERTIFIED" not in by_sym["SNDK.US"]["note"]
    assert by_sym["005930.KO"]["region"] == "KR"
    assert by_sym["NOVO-B.CO"]["region"] == "DK"
    assert report["equities_unrouted_waiting"] == ["BSE:UNROUTED"]


def test_missing_snapshots_are_named_gaps_not_guesses(tmp_path):
    out, report = discover(HAND, root=str(tmp_path))
    assert out["forex"] == [] and out["equities_singles"] == []
    assert len(report["gaps"]) == 2
    assert all("waiting" in g for g in report["gaps"])
    # The watchlist is snapshot-independent: structural facts are
    # curated, so commodities still discover.
    assert [e["symbol"] for e in out["commodities"]] == [
        s for s, _ in COMMODITY_WATCHLIST]


def test_watchlist_entries_carry_their_structural_basis(tmp_path):
    out, _ = discover(HAND, root=str(tmp_path))
    for e in out["commodities"]:
        assert e["screening"] == "PASS-physical"
        assert "grade B" in e["note"]
        assert "delegated admission 229" in e["note"]


def test_hand_file_wins_and_writer_is_idempotent(tmp_path):
    _snap(tmp_path, FOREX_CATALOGUE, {"fetched_on": "2026-09-09",
                                      "pairs": ["EURJPY"]})
    out, _ = discover(HAND, root=str(tmp_path))
    path = str(tmp_path / "discovered.yaml")
    assert write_discovered(out, path, on="2026-09-09") is True
    assert write_discovered(out, path, on="2026-09-10") is False  # no churn
    text = open(path, encoding="utf-8").read()
    assert "MACHINE-WRITTEN" in text and "hand" in text.lower()


# --- F133 / CL-527, CL-528: admission reads the ROW, not the spelling ------

SPWO_REL = "data/cache/catalogue_certified_spwo.json"
LISTING_REL = "data/cache/catalogue_us_listing.json"


def _holdings_snapshot(rows, verified_on="2026-09-18"):
    return {"board": "S&P Developed ex-US Shariah via SPWO", "fund": "SPWO",
            "verified_on": verified_on, "fetched_on": verified_on,
            "tickers": [r["routed"] for r in rows], "holdings": rows}


def _row(ticker, name, cusip, weight, routed=None):
    return {"ticker": ticker, "routed": routed or ticker, "name": name,
            "cusip": cusip, "weight_pct": weight}


def test_cl527_plant_cash_rows_of_a_holdings_file_never_become_equities(tmp_path):
    """PLANT (RED on 91c0a6a0): the fund's own row says SWISS FRANC,
    identifier CASHCHF, weight 0.0. Admission spelled it CHF.US."""
    _snap(tmp_path, SPWO_REL, _holdings_snapshot([
        _row("TSM", "Taiwan Semiconductor Manufacturing Co Ltd",
             "874039100", 20.81),
        _row("CHF", "SWISS FRANC", "CASHCHF", 0.0),
        _row("CAD", "CANADIAN DOLLAR", "CASHCAD", -0.02),
        _row("HKD", "HONG KONG DOLLAR", "CASHHKD", 0.0)]))
    out, report = discover(HAND, root=str(tmp_path))
    syms = {e["symbol"] for e in out["equities_singles"]}
    assert syms == {"TSM.US"}
    refused = {r["symbol"]: r for r in report["equities_refused"]}
    assert set(refused) == {"CHF.US", "CAD.US", "HKD.US"}
    assert "CASHCHF" in refused["CHF.US"]["reason"]
    assert refused["CHF.US"]["row_name"] == "SWISS FRANC"


def test_cl527_twin_securities_with_valid_identifiers_still_admit(tmp_path):
    """TWIN (GREEN on 91c0a6a0 and after): a CUSIP, a SEDOL, an ISIN and a
    FIGI, each with a correct check digit, are securities and admit."""
    _snap(tmp_path, SPWO_REL, _holdings_snapshot([
        _row("MSFT", "Microsoft Corp", "594918104", 9.58),
        _row("ASML NA", "ASML Holding NV", "B929F46", 3.14,
             routed="AMS:ASML"),
        _row("NVDA", "NVIDIA Corp", "US67066G1040", 13.7),
        _row("IBM", "International Business Machines", "BBG000BLNNH6", 1.0)]))
    out, report = discover(HAND, root=str(tmp_path))
    syms = {e["symbol"] for e in out["equities_singles"]}
    assert syms == {"MSFT.US", "ASML.AS", "NVDA.US", "IBM.US"}
    assert not report.get("equities_refused")


def test_cl528_plant_a_pair_of_one_currency_is_not_a_pair(tmp_path):
    """PLANT (RED on 91c0a6a0): USDUSD is a constant 1.0 the vendor lists."""
    hand = dict(HAND, forex=HAND["forex"] + [
        {"symbol": "GBPUSD.FOREX", "screening": "PASS-ratified-spot-conditions"}])
    _snap(tmp_path, FOREX_CATALOGUE, {
        "fetched_on": "2026-09-09",
        "pairs": ["USDUSD", "EUREUR", "GBPGBP", "EURGBP"]})
    out, report = discover(hand, root=str(tmp_path))
    assert [e["symbol"] for e in out["forex"]] == ["EURGBP.FOREX"]
    assert sorted(r["symbol"] for r in report["forex_refused"]) == [
        "EUREUR.FOREX", "GBPGBP.FOREX", "USDUSD.FOREX"]


def test_cl527_venue_listing_witnesses_the_us_spelling(tmp_path):
    """The vendor's US listing (fetched after the snapshot) must name the
    spelling as a common stock: an ETF under the ticker, or no listing at
    all, refuses with the reading named."""
    _snap(tmp_path, SPWO_REL, _holdings_snapshot([
        _row("MSFT", "Microsoft Corp", "594918104", 9.58),
        _row("JPYX", "Some Real Co", "037833100", 1.0),
        _row("GONE", "Delisted Co", "68389X105", 0.5)]))
    _snap(tmp_path, LISTING_REL, {"fetched_on": "2026-11-06", "venues": {
        "MSFT": {"exchange": "NASDAQ", "type": "Common Stock"},
        "JPYX": {"exchange": "NASDAQ", "type": "ETF"}}})
    out, report = discover(HAND, root=str(tmp_path))
    assert {e["symbol"] for e in out["equities_singles"]} == {"MSFT.US"}
    refused = {r["symbol"]: r["reason"] for r in report["equities_refused"]}
    assert "ETF" in refused["JPYX.US"]
    assert "not in the venue listing" in refused["GONE.US"]


def test_cl527_a_listing_older_than_the_snapshot_witnesses_nothing(tmp_path):
    """A listing fetched BEFORE the holdings date cannot speak for a name
    listed since: absence there is unwitnessed (named), never a refusal."""
    _snap(tmp_path, SPWO_REL, _holdings_snapshot([
        _row("NEWCO", "New Listing Inc", "037833100", 1.0)]))
    _snap(tmp_path, LISTING_REL, {"fetched_on": "2026-08-01", "venues": {}})
    out, report = discover(HAND, root=str(tmp_path))
    assert {e["symbol"] for e in out["equities_singles"]} == {"NEWCO.US"}
    assert "NEWCO.US" in report["equities_listing_unwitnessed"]


def test_cl527_withdraw_moves_only_discovery_approvals_of_refused_symbols():
    from adaptive_apex.prospecting.catalogue_discovery import withdraw_refused
    from adaptive_apex.prospecting.screening_gate import (
        APPROVED, PENDING, ScreeningBuckets, ScreenVerdict)
    b = ScreeningBuckets()
    for inst, basis in (
            ("CHF.US", "catalogue discovery (addendum 231): PASS-business+index"),
            ("USDUSD.FOREX", "hand-ruled screening (addenda 136-137, "
                             "ratified): PASS-ratified-spot-conditions"),
            ("NVDA.US", "equity_screen v1: DJIM/S&P Shariah member")):
        b.put(ScreenVerdict(instrument=inst, venue="ibkr", bucket=APPROVED,
                            basis=basis, screened_on="2026-10-01",
                            valid_until="2026-12-31"))
    report = {"equities_refused": [
                  {"symbol": "CHF.US", "reason": "cash row"},
                  {"symbol": "NVDA.US", "reason": "planted"}],
              "forex_refused": [{"symbol": "USDUSD.FOREX",
                                 "reason": "base equals quote"}]}
    moved = withdraw_refused(b, report, on="2026-11-11",
                             protected={"NVDA.US"},
                             valid_until="2026-12-31")
    assert sorted(moved) == ["CHF.US", "USDUSD.FOREX"]
    assert b.get("CHF.US", "ibkr").bucket == PENDING
    assert "cash row" in b.get("CHF.US", "ibkr").basis
    assert b.get("NVDA.US", "ibkr").bucket == APPROVED
    assert withdraw_refused(b, report, on="2026-11-12",
                            protected={"NVDA.US"},
                            valid_until="2026-12-31") == []
