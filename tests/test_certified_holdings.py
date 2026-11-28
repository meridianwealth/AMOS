"""Certified-fund holdings as records (item 8 leg 1, addendum 306).

Pins: the SP Funds CSV parses to one dated snapshot; a wrong-fund or
mixed-date file is refused; cash lines are dropped; Bloomberg codes route
onto the reader's prefixes for ruled exchanges only; the catalogue dict
carries the keys the discovery reader needs; the drift measurement tells
CONFIRMED from CONTRADICTED from UNVERIFIABLE; the fetcher's fund table
names a board for every entry and records its declared gaps.
"""

from __future__ import annotations

import pytest

from adaptive_apex.prospecting.catalogue_discovery import (
    EXCHANGE_ROUTES, route_listing)
from adaptive_apex.prospecting.certified_holdings import (
    BLOOMBERG_TO_PREFIX,
    HoldingsMisuse,
    membership_drift,
    parse_sp_funds_csv,
    to_catalogue_snapshot,
    to_route_prefix,
)

HEAD = ("Date,Account,StockTicker,CUSIP,SecurityName,Shares,Price,"
        "MarketValue,Weightings,NetAssets,SharesOutstanding,CreationUnits\n")


def _csv(rows, fund="SPUS", date="09/18/2026"):
    body = "".join(f"{date},{fund},{t},{c},{n},1,1,1,{w}%,1,1,1\n"
                   for t, c, n, w in rows)
    return HEAD + body


def test_parses_one_dated_snapshot_and_drops_cash():
    text = _csv([("NVDA", "67066G104", "NVIDIA Corp", "13.76"),
                 ("005930 KS", "6771720", "Samsung", "4.27"),
                 ("Cash&Other", "", "Cash", "0.5")])
    s = parse_sp_funds_csv(text, fund="SPUS", board="S&P 500 Shariah via SPUS")
    assert s.as_of == "2026-09-18" and len(s.holdings) == 2
    assert s.tickers == ("NVDA", "KRX:005930")
    assert s.holdings[0].weight_pct == pytest.approx(13.76)


def test_wrong_fund_and_mixed_dates_are_refused():
    with pytest.raises(HoldingsMisuse, match="wrong fund"):
        parse_sp_funds_csv(_csv([("NVDA", "", "x", "1")], fund="SPWO"),
                           fund="SPUS", board="b")
    mixed = _csv([("NVDA", "", "x", "1")]) + \
        "09/17/2026,SPUS,AAPL,,y,1,1,1,1%,1,1,1\n"
    with pytest.raises(HoldingsMisuse, match="distinct dates"):
        parse_sp_funds_csv(mixed, fund="SPUS", board="b")
    with pytest.raises(HoldingsMisuse, match="not an SP Funds"):
        parse_sp_funds_csv("a,b\n1,2\n", fund="SPUS", board="b")


def test_bloomberg_codes_route_onto_the_readers_prefixes_for_ruled_exchanges_only():
    for code, prefix in BLOOMBERG_TO_PREFIX.items():
        assert prefix in EXCHANGE_ROUTES, (code, prefix)
    assert to_route_prefix("ABBN SW") == "SWX:ABBN"
    assert route_listing("SWX:ABBN") == ("ABBN.SW", "CH")
    assert to_route_prefix("2454 TT") == "2454 TT"          # Taiwan: waits named
    assert route_listing("2454 TT") is None
    assert to_route_prefix("NVDA") == "NVDA"


def test_catalogue_dict_carries_what_the_reader_needs_and_the_rows_beside():
    s = parse_sp_funds_csv(_csv([("NVDA", "67066G104", "NVIDIA Corp", "13.76")]),
                           fund="SPUS", board="S&P 500 Shariah via SPUS")
    d = to_catalogue_snapshot(s, fetched_on="2026-09-18", source_url="https://x/y.csv")
    for k in ("board", "source", "verified_on", "tickers"):
        assert k in d
    assert d["verified_on"] == "2026-09-18" and d["tickers"] == ["NVDA"]
    assert d["holdings"][0]["cusip"] == "67066G104"
    assert "grade B" in d["source"]


def test_drift_tells_confirmed_from_held_elsewhere_from_contradicted_from_unverifiable():
    snaps = [{"board": "S&P 500 Shariah via SPUS", "tickers": ["NVDA", "AAPL"]},
             {"board": "FTSE Shariah via HLAL", "tickers": ["META"]}]
    asserted = [("NVDA.US", "S&P 500 Shariah member"),
                ("META.US", "S&P 500 Shariah member"),      # not in SPUS; HLAL holds it
                ("COST.US", "S&P 500 Shariah member"),      # SPUS fetched, nobody holds it
                ("CAT.US", "DJIM member")]                  # board not fetched
    r = membership_drift(asserted, snaps,
                         board_claims={"S&P 500 Shariah": ["S&P 500 Shariah via SPUS"]})
    assert [s for s, _ in r["confirmed"]] == ["NVDA.US"]
    assert [s for s, _, _ in r["held_by_other_board"]] == ["META.US"]
    assert [s for s, _ in r["contradicted"]] == ["COST.US"]
    assert [s for s, _ in r["unverifiable"]] == ["CAT.US"]
    assert "Nothing here changes a verdict" in membership_drift.__doc__


def test_the_fetcher_names_a_board_for_every_fund_and_records_its_gaps():
    import importlib.util, pathlib
    p = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "fetch_certified_holdings.py"
    spec = importlib.util.spec_from_file_location("fch", p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert all(board and url.startswith("https://") for _, board, url, _ in m.FUNDS)
    assert {f for f, *_ in m.FUNDS} == {"SPUS", "SPWO"}
    assert {f for f, *_ in m.DECLARED_GAPS} == {"ISUS", "HLAL"}
    assert all("HTTP" in why for *_, why in m.DECLARED_GAPS)
