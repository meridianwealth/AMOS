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
    assert "verified 2026-09-09" in out["equities_singles"][0]["note"]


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
