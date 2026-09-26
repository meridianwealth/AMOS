r"""HC-DQ-2: one request per vendor per sweep, one order on the SET.

Register row D03. The pin: **"ONE report line and ONE work order on the
SET, never 287 findings; Kraken AssetPairs the same way."**

Verified in addendum 404: `exchangeInfo?permissions=SPOT` costs weight 20
and returns 3,673 symbols (1,368 TRADING / 2,305 BREAK), and **all 287 of
our unlisted symbols are absent from it** — so one request replaces 574
weight units of klines calls that were always going to fail.

**The saving was never the point.** Each of those 287 refusals became its
own row. A pre-flight check turns 287 discoveries into one fact about a
SET, which is the only form in which it is actionable: the answer to "287
symbols are not on Binance" is one decision about the universe.
"""

from __future__ import annotations

import pytest

from adaptive_apex.data_vendors.listing_reconciliation import (
    SAMPLE_CAP, VendorListing, binance_listing, kraken_listing,
    reconcile, reconciliation_line, work_order_body,
)


def _binance(symbols) -> dict:
    return {"symbols": [{"symbol": s, "status": st} for s, st in symbols]}


# --------------------------------------------------------------------------
# THE THREE-WAY SPLIT — not two
# --------------------------------------------------------------------------

def test_listed_absent_and_halted_are_three_different_facts():
    """**Binance's 2,305 BREAK symbols exist and are halted**, which is not
    the same as absent. Merging them would delete a distinction the venue
    is drawing."""
    listing = binance_listing(_binance([("BTCUSDT", "TRADING"),
                                        ("FHEUSDT", "BREAK")]))
    rec = reconcile(["BTCUSDT", "FHEUSDT", "NOPEUSDT"], listing)
    assert rec.listed == ["BTCUSDT"]
    assert rec.listed_not_trading == ["FHEUSDT"]
    assert rec.not_listed == ["NOPEUSDT"]


def test_a_halted_symbol_does_not_become_a_work_order():
    """It is listed. The order is about symbols the vendor does not have."""
    listing = binance_listing(_binance([("FHEUSDT", "BREAK")]))
    rec = reconcile(["FHEUSDT"], listing)
    assert rec.actionable is False
    assert work_order_body(rec) is None


# --------------------------------------------------------------------------
# ONE ORDER ON THE SET
# --------------------------------------------------------------------------

def test_one_order_carries_the_whole_set_not_one_per_symbol():
    listing = binance_listing(_binance([("BTCUSDT", "TRADING")]))
    missing = [f"DEAD{i}USDT" for i in range(287)]
    rec = reconcile(["BTCUSDT"] + missing, listing)
    body = work_order_body(rec)
    assert body is not None
    assert "287 symbol(s)" in body
    assert "one investigation per symbol" in body


def test_the_sample_is_capped_because_287_names_is_not_readable():
    listing = binance_listing(_binance([("BTCUSDT", "TRADING")]))
    rec = reconcile([f"DEAD{i}USDT" for i in range(287)], listing)
    body = work_order_body(rec)
    assert body.count(",") <= SAMPLE_CAP
    assert f"and {287 - SAMPLE_CAP} more" in body


def test_nothing_absent_means_no_order():
    """The positive control: a clean universe files nothing."""
    listing = binance_listing(_binance([("BTCUSDT", "TRADING")]))
    rec = reconcile(["BTCUSDT"], listing)
    assert rec.actionable is False and work_order_body(rec) is None


# --------------------------------------------------------------------------
# AN UNREAD LISTING IS NOT AN EMPTY ONE
# --------------------------------------------------------------------------

def test_an_unavailable_listing_condemns_nothing():
    """**An empty set would classify every symbol as NOT_LISTED and
    condemn the whole universe on one failed request.**"""
    rec = reconcile(["BTCUSDT", "ETHUSDT"],
                    VendorListing.unavailable("binance", "timed out"))
    assert rec.available is False
    assert rec.not_listed == [] and rec.actionable is False
    assert rec.unknown == ["BTCUSDT", "ETHUSDT"]
    assert "UNKNOWN" in reconciliation_line(rec)
    assert "not an empty one" in reconciliation_line(rec)


def test_a_malformed_payload_is_unavailable_not_empty():
    assert binance_listing({}).available is False
    assert binance_listing({"symbols": "nope"}).available is False


# --------------------------------------------------------------------------
# KRAKEN THE SAME WAY — one function, not a second design
# --------------------------------------------------------------------------

def test_kraken_assetpairs_produces_the_same_shape():
    listing = kraken_listing({"error": [], "result": {
        "XXBTZUSD": {"altname": "XBTUSD", "status": "online"},
        "XETHZUSD": {"altname": "ETHUSD", "status": "cancel_only"}}})
    rec = reconcile(["XBTUSD", "ETHUSD", "NOPE"], listing)
    assert rec.listed == ["XBTUSD"]
    assert rec.listed_not_trading == ["ETHUSD"]
    assert rec.not_listed == ["NOPE"]


def test_krakens_body_error_means_the_listing_was_not_read():
    """Kraken signals in the body, so an error array means UNKNOWN however
    the HTTP status read — the same fact HC-DQ-1 is keyed on."""
    listing = kraken_listing({"error": ["EGeneral:Temporary lockout"]})
    assert listing.available is False
    assert "Temporary lockout" in listing.note


# --------------------------------------------------------------------------
# ONE LINE, AND IT COUNTS
# --------------------------------------------------------------------------

def test_the_report_line_gives_all_three_counts():
    listing = binance_listing(_binance([("A", "TRADING"), ("B", "BREAK")]))
    line = reconciliation_line(reconcile(["A", "B", "C"], listing))
    assert "1 listed and trading" in line
    assert "1 listed but halted" in line
    assert "1 absent" in line
    assert "One request per vendor per sweep" in line


def test_symbols_are_compared_case_insensitively():
    """Our universe writes `btcusdt` and the vendor writes `BTCUSDT`. A
    case mismatch would report a listed symbol as absent."""
    listing = binance_listing(_binance([("BTCUSDT", "TRADING")]))
    assert reconcile([" btcusdt "], listing).listed == ["BTCUSDT"]


def test_this_module_makes_no_network_call():
    """The fetch is a seam. Keeping it out is what makes the whole
    mechanism testable against planted listings.

    **Checked by IMPORTS, not by grepping the source.** The first draft
    searched the text for `"requests."` and matched its own docstring —
    *"one pass, no requests."* A prose match is the language judgement
    `REG-35e`'s break-test refuted, and it produced a false positive here
    within a minute of being written.
    """
    import ast
    import inspect
    from adaptive_apex.data_vendors import listing_reconciliation as mod

    tree = ast.parse(inspect.getsource(mod))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert not (imported & {"urllib", "requests", "http", "socket",
                            "httpx"}), imported
