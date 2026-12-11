"""F79 / CL-1145, CL-1350, CL-1351 — what a held venue fill keeps.

Each defect is a field the capture had in hand and did not keep, or kept
without the unit it is stated in:

* CL-1145 — the client order ref the venue echoed was dropped from the held
  row, so a fill the journal could not attribute at its cycle could never be
  attributed later; and every held row named a superseded reason.
* CL-1350 — an IBKR Flex fill on a pence-quoted LSE line was held with no
  price unit, and the venue book priced pence as pounds (100x).
* CL-1351 — no store recorded a fill's liquidity role; Kraken's TradesHistory
  states it per trade (`maker`, boolean, added 2024-02-01 by Kraken's own
  changelog).

Plants are RED on the code before the fix; twins are the same path, healthy.
"""

from __future__ import annotations

import json

import pytest

from adaptive_apex.connectors import fill_backfill as fb
from adaptive_apex.connectors import fill_capture as fc
from adaptive_apex.connectors import venue_telemetry as vt
from adaptive_apex.testing import venue_book as vb

ACCOUNT = "U0000001"
REF = "0123456789abcdef0123456789abcdef"


def _rows(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def _kraken(maker=None, cl_ord_id=None, fid="TABC-1"):
    t = {"pair": "XXLMZGBP", "type": "sell", "time": 1780000000.5, "vol": "10",
         "price": "0.25", "cost": "2.5", "fee": "0.01"}
    if maker is not None:
        t["maker"] = maker
    if cl_ord_id:
        t["cl_ord_id"] = cl_ord_id
    return {fid: t}


# ------------------------------------------------------------------ CL-1145

def test_cl1145_plant_held_row_keeps_the_ref_the_venue_echoed(tmp_path):
    held = tmp_path / "held.jsonl"
    (fill,) = vt.normalise_kraken(_kraken(cl_ord_id=REF))
    assert vt.hold_unattributed(held, [fill], captured_on="2026-12-11") == 1
    row = _rows(held)[0]
    assert row["client_order_ref"] == REF


def test_cl1145_twin_no_ref_is_kept_as_none_not_dropped(tmp_path):
    held = tmp_path / "held.jsonl"
    (fill,) = vt.normalise_kraken(_kraken())
    vt.hold_unattributed(held, [fill], captured_on="2026-12-11")
    row = _rows(held)[0]
    assert "client_order_ref" in row and row["client_order_ref"] is None


def test_cl1145_plant_status_names_the_real_reason(tmp_path):
    held = tmp_path / "held.jsonl"
    (with_ref,) = vt.normalise_kraken(_kraken(cl_ord_id=REF, fid="T-1"))
    (no_ref,) = vt.normalise_kraken(_kraken(fid="T-2"))
    vt.hold_unattributed(held, [with_ref, no_ref], captured_on="2026-12-11")
    by = {r["fill_id"]: r["status"] for r in _rows(held)}
    for status in by.values():
        assert "deployment spec" not in status          # the superseded reason
    assert "journal" in by["T-1"] and REF in by["T-1"]
    assert "no client order id" in by["T-2"]


def _cycle(tmp_path, fills, journal):
    return fc.capture_once(
        captured_on="2026-12-11", captured_at="2026-12-11T12:00:00Z",
        fetchers={"kraken": lambda _start: list(fills)},
        credentials_present={"kraken": True},
        holding_path=tmp_path / "held.jsonl",
        telemetry_path=tmp_path / "telemetry.jsonl",
        runs_path=tmp_path / "runs.jsonl",
        attribute=lambda f: vt.attribute_fill(f, journal=journal),
        to_telemetry_row=vt.fill_to_telemetry_row,
        hold=vt.hold_unattributed)


def test_cl1145_plant_a_held_fill_is_attributed_when_the_journal_later_can(tmp_path):
    fills = vt.normalise_kraken(_kraken(cl_ord_id=REF))
    _cycle(tmp_path, fills, journal={})                   # journal not yet written
    assert not (tmp_path / "telemetry.jsonl").exists()
    # the venue no longer returns it (Kraken's window moved past it)
    _cycle(tmp_path, [], journal={REF: ("S-1", "20261211T110000")})
    tel = _rows(tmp_path / "telemetry.jsonl")
    assert [r["telemetry_id"] for r in tel] == ["REAL-kraken-TABC-1"]
    assert tel[0]["strategy_id"] == "S-1"
    _cycle(tmp_path, [], journal={REF: ("S-1", "20261211T110000")})
    assert len(_rows(tmp_path / "telemetry.jsonl")) == 1  # once, never twice


def test_cl1145_twin_an_unresolved_or_conflicting_ref_stays_held(tmp_path):
    fills = vt.normalise_kraken(_kraken(cl_ord_id=REF))
    _cycle(tmp_path, fills, journal={})
    _cycle(tmp_path, [], journal={REF: vt.CONFLICT})
    _cycle(tmp_path, [], journal={"another": ("S-1", None)})
    assert not (tmp_path / "telemetry.jsonl").exists()
    assert len(_rows(tmp_path / "held.jsonl")) == 1


def test_cl1145_an_attributed_fill_seen_by_two_cycles_is_one_telemetry_row(tmp_path):
    fills = vt.normalise_kraken(_kraken(cl_ord_id=REF))
    j = {REF: ("S-1", None)}
    _cycle(tmp_path, fills, journal=j)
    _cycle(tmp_path, fills, journal=j)                    # Kraken re-returns it
    assert len(_rows(tmp_path / "telemetry.jsonl")) == 1


# ------------------------------------------------------------------ CL-1350

def _flex(trades, *, from_d="20261101", to_d="20261110"):
    rows = "".join(
        "<Trade " + " ".join(f'{k}="{v}"' for k, v in t.items()) + " />" for t in trades)
    return (f'<FlexQueryResponse queryName="amos" type="AF"><FlexStatements count="1">'
            f'<FlexStatement accountId="{ACCOUNT}" fromDate="{from_d}" toDate="{to_d}" '
            f'period="Custom" whenGenerated="20261111;101010"><Trades>{rows}</Trades>'
            f"</FlexStatement></FlexStatements></FlexQueryResponse>").encode()


def _exec(fid, bs, px, proceeds, *, day="20261105", hhmm="100000", symbol="ISUS"):
    t = {"accountId": ACCOUNT, "currency": "GBP", "assetCategory": "STK",
         "symbol": symbol, "conid": "1", "dateTime": f"{day};{hhmm}",
         "tradeDate": day, "quantity": "1" if bs == "BUY" else "-1",
         "tradePrice": str(px), "ibCommission": "-3", "buySell": bs,
         "ibExecID": fid, "levelOfDetail": "EXECUTION"}
    if proceeds is not None:
        t["proceeds"] = str(proceeds)
        t["netCash"] = str(round(proceeds - 3, 2))     # IBKR: proceeds + commission + tax
    return t


def _runs():
    from datetime import date, timedelta
    d, out = date(2026, 10, 9), []
    while d <= date(2026, 11, 10):
        out.append({"venue": "ibkr", "status": fc.OK, "captured_at": f"{d}T00:00:00Z",
                    "captured_on": d.isoformat()})
        d += timedelta(days=1)
    return out


def _book_from(tmp_path, trades):
    read = fb.parse_flex(_flex(trades), account_id=ACCOUNT)
    held = tmp_path / "held.jsonl"
    fb.hold(held, read, captured_on="2026-11-10")
    rows = _rows(held)
    return rows, vb.read_book("ibkr", "2026-11-10", fills=rows, runs=_runs())


#: The oracle, in pounds: 1 x (76.68 - 76.81) - 2 x 3.00 = -6.13 (R-CL1350
#: measured -6.13 from STRATEGY_HISTORY section 32's pence prices).
TRUE_PNL = (76.68 - 76.81) - 6.0


def test_cl1350_plant_pence_priced_flex_fill_books_in_pounds(tmp_path):
    rows, r = _book_from(tmp_path, [
        _exec("E1", "BUY", 7681, -76.81), _exec("E2", "SELL", 7668, 76.68, hhmm="110000")])
    assert rows[0]["price_units_per_money_unit"] == 100.0
    assert rows[0]["fee_bps"] == pytest.approx(10_000 * 3 / 76.81, rel=1e-6)
    assert r.state == vb.MEASURED
    flat = vb.read_book("ibkr", "2026-11-10", fills=[], runs=_runs()).equity_gbp
    assert r.equity_gbp - flat == pytest.approx(TRUE_PNL, abs=1e-9)


def test_cl1350_twin_pound_priced_flex_fill_books_the_same(tmp_path):
    rows, r = _book_from(tmp_path, [
        _exec("E1", "BUY", 76.81, -76.81), _exec("E2", "SELL", 76.68, 76.68, hhmm="110000")])
    assert rows[0]["price_units_per_money_unit"] == 1.0
    flat = vb.read_book("ibkr", "2026-11-10", fills=[], runs=_runs()).equity_gbp
    assert r.state == vb.MEASURED
    assert r.equity_gbp - flat == pytest.approx(TRUE_PNL, abs=1e-9)


def test_cl1350_plant_a_flex_fill_whose_unit_the_statement_cannot_state_is_refused(tmp_path):
    rows, r = _book_from(tmp_path, [
        _exec("E1", "BUY", 7681, None), _exec("E2", "SELL", 7668, None, hhmm="110000")])
    assert rows[0]["price_units_per_money_unit"] is None and rows[0]["fee_bps"] is None
    assert r.state == vb.UNMEASURED and "unit" in r.why


def test_cl1350_a_proceeds_ratio_matching_no_known_unit_is_refused(tmp_path):
    rows, _ = _book_from(tmp_path, [_exec("E1", "BUY", 7681, -7.681)])
    assert rows[0]["price_units_per_money_unit"] is None


@pytest.mark.parametrize("change", [
    {"netCash": "-7684"},                 # proceeds not in the commission's money
    {"ibCommissionCurrency": "USD"},      # the fee is in another money
    {"multiplier": "10"},                 # notional is not quantity x price
])
def test_cl1350_a_row_whose_cash_fields_do_not_reconcile_states_no_unit(tmp_path, change):
    rows, r = _book_from(tmp_path, [{**_exec("E1", "BUY", 7681, -76.81), **change}])
    assert rows[0]["price_units_per_money_unit"] is None
    assert r.state == vb.UNMEASURED


def test_cl1350_live_path_held_row_keeps_the_registry_unit(tmp_path):
    held = tmp_path / "held.jsonl"
    fills = vt.normalise_ibkr([{"execution_id": "X1", "symbol": "ISUS", "sec_type": "STK",
                                "side": "B", "trade_time": "20261105-10:00:00",
                                "size": "1", "price": "7681", "commission": "3"}])
    vt.hold_unattributed(held, fills, captured_on="2026-11-10",
                         extra={"X1": {"quote_ccy": "GBP"}})
    row = _rows(held)[0]
    assert row["price_units_per_money_unit"] == 100.0
    assert row["fee_bps"] == pytest.approx(10_000 * 3 / 76.81, rel=1e-6)


def test_cl1350_book_marks_are_read_in_the_fills_price_unit(tmp_path):
    rows, _ = _book_from(tmp_path, [_exec("E1", "BUY", 7681, -76.81)])
    r = vb.read_book("ibkr", "2026-11-10", fills=rows, runs=_runs(), marks={"ISUS": 7668})
    flat = vb.read_book("ibkr", "2026-11-10", fills=[], runs=_runs()).equity_gbp
    assert r.equity_gbp - flat == pytest.approx((76.68 - 76.81) - 3.0, abs=1e-9)


def test_cl1350_a_row_stating_a_null_unit_refuses_and_a_legacy_row_reads_as_before():
    base = {"venue": "ibkr", "fill_id": "L1", "symbol": "ISUS", "side": "B",
            "executed_at": "20261105-10:00:00", "quantity": 1, "price": 50.0,
            "fee": 3.0, "quote_ccy": "GBP", "captured_on": "2026-11-05"}
    sell = {**base, "fill_id": "L2", "side": "S", "executed_at": "20261105-11:00:00"}
    legacy = vb.read_book("ibkr", "2026-11-10", fills=[base, sell], runs=_runs())
    assert legacy.state == vb.MEASURED                   # rows written before the key
    nulls = [{**r, "price_units_per_money_unit": None} for r in (base, sell)]
    r = vb.read_book("ibkr", "2026-11-10", fills=nulls, runs=_runs())
    assert r.state == vb.UNMEASURED and "L1" in r.why


# ------------------------------------------------------------------ CL-1351

@pytest.mark.parametrize("flag,role", [(True, True), (False, False), (None, None)])
def test_cl1351_kraken_fill_keeps_its_role(tmp_path, flag, role):
    (fill,) = vt.normalise_kraken(_kraken(maker=flag))
    assert fill.maker is role
    held = tmp_path / "held.jsonl"
    vt.hold_unattributed(held, [fill], captured_on="2026-12-11")
    row = _rows(held)[0]
    assert "maker" in row and row["maker"] is role


def test_cl1351_a_role_kraken_did_not_state_as_a_boolean_is_none_not_guessed():
    (fill,) = vt.normalise_kraken(_kraken(maker="yes"))
    assert fill.maker is None


def test_cl1351_ibkr_fill_states_no_role():
    (fill,) = vt.normalise_ibkr([{"execution_id": "X1", "symbol": "ISUS", "side": "B",
                                  "size": "1", "price": "7681"}])
    assert fill.maker is None
