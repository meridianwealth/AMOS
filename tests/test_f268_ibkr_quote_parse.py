"""F268 / CL-1332, CL-1333 — the IBKR connector MADE UP a missing bid or ask from
the last trade (a last-only snapshot became bid = ask = last, spread 0.0 bps, read
downstream as a two-sided quote's mid), and it THREW AWAY a valid two-sided quote
when the last-price field carried IBKR's prefix ('C38.27') or 'N/A'. It also never
asked for field 6509, so the grade the live adapter passes on was always None.
Note: research/R-F268-ibkr-quote-parse.md. No network: snapshot() is stubbed."""
from __future__ import annotations

import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.connectors.ibkr_adapter import IBKRAdapter  # noqa: E402
from adaptive_apex.execution.live_ibkr_adapter import LiveIBKRAdapter  # noqa: E402


def _connector(row, asked=None):
    c = object.__new__(IBKRAdapter)

    def snapshot(conids, fields="31,84,86"):
        if asked is not None:
            asked.append(fields)
        return [dict(row)]
    c.snapshot = snapshot
    return c


def _live(row):
    a = object.__new__(LiveIBKRAdapter)
    a.market = _connector(row)
    a.symbol_to_conid = {"AIQUY": "1"}
    return a.get_latest_market_event("AIQUY")


# ---- CL-1333: a prefixed or placeholder last never discards a quote --------

def test_plant_cl1333_a_prior_close_prefix_keeps_the_two_sided_quote():
    """The audit's real row: AIQUY.US 2026-09-30, last 'C38.27', bid 38.66, ask 38.68."""
    ev = _connector({"31": "C38.27", "84": "38.66", "86": "38.68"}).get_market_event("AIQUY", "1")
    q = ev["quote"]
    assert (q["bid"], q["ask"]) == (38.66, 38.68)
    assert q["last"] is None and q["last_kind"] == "previous_close"
    assert ev["spread_bps"] == pytest.approx((38.68 - 38.66) / 38.67 * 1e4)


def test_plant_cl1333_na_last_is_absent_not_an_exception():
    ev = _connector({"31": "N/A", "84": "1.5", "86": "1.6"}).get_market_event("X", "1")
    assert ev["quote"]["last"] is None and ev["quote"]["bid"] == 1.5


# ---- CL-1332: a missing side stays missing ---------------------------------

def test_plant_cl1332_a_last_only_snapshot_is_not_a_zero_width_quote():
    ev = _connector({"31": "100"}).get_market_event("X", "1")
    q = ev["quote"]
    assert q["bid"] is None and q["ask"] is None and q["last"] == 100.0
    assert ev["spread_bps"] is None


def test_plant_cl1332_a_one_sided_snapshot_keeps_its_missing_side():
    ev = _connector({"31": "100", "86": "101"}).get_market_event("X", "1")
    assert ev["quote"]["bid"] is None and ev["quote"]["ask"] == 101.0
    assert ev["spread_bps"] is None


def test_plant_cl1332_the_live_adapter_does_not_turn_a_missing_spread_into_zero():
    ev = _live({"31": "100"})
    assert ev["spread_bps"] is None and ev["bid"] is None and ev["ask"] is None


def test_plant_cl1332_t2_reads_no_mid_from_a_last_only_snapshot():
    import t2_live_run as t2
    ev = _live({"31": "100"})
    assert t2._reference_quote(ev) == (100.0, "last")


def test_plant_cl1202_the_connector_asks_for_the_quote_grade():
    asked = []
    ev = _connector({"31": "100", "84": "99", "86": "101", "6509": "DPB"}, asked).get_market_event("X", "1")
    assert "6509" in asked[0].split(",")


def test_twin_a_plain_two_sided_quote_reads_as_before():
    ev = _connector({"31": "100", "84": "99", "86": "101"}).get_market_event("X", "1")
    q = ev["quote"]
    assert (q["bid"], q["ask"], q["last"]) == (99.0, 101.0, 100.0)
    assert ev["spread_bps"] == pytest.approx(200.0)


def test_twin_the_live_adapter_passes_a_full_quote_through():
    ev = _live({"31": "100", "84": "99", "86": "101"})
    assert (ev["bid"], ev["ask"], ev["close"]) == (99.0, 101.0, 100.0)
    assert ev["spread_bps"] == pytest.approx(200.0)


def test_twin_the_preview_script_still_parses_prices():
    import ibkr_cost_preview as P
    assert P.parse_price("C8308.00") == (8308.0, "previous_close")
