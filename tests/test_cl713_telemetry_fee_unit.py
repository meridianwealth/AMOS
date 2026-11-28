"""CL-713 (F79-VENUE-FILL-FIELDS) — venue telemetry's fee in bps is in ONE unit.

`connectors/venue_telemetry.normalise_ibkr` took `fee` from the execution's
`commission` (stated in the LISTING currency: pounds for an LSE line) and
`notional` from size x price (in the venue's PRICE unit: pence), and
`VenueFill.fee_bps` divided one by the other, so an LSE fill read 100x too
cheap as `observed_cost_bps`. Basis: `research/R-CL277-ibkr-fill-commission.md`
§3 (derived from the account's own what-ifs); the table is
`execution/cost_registry.PRICE_UNITS_PER_LISTING_UNIT`.

Plant (`test_plant_*`, RED on HEAD 4a39fea2) and twin (`test_twin_*`).
"""
from __future__ import annotations

import pytest

from adaptive_apex.connectors import venue_telemetry as vt


def _trade(*, symbol="ISUS", size=1.0, price="7681.00", commission="3.00", sec_type="STK"):
    return {"execution_id": "0000e0d5.01", "symbol": symbol, "side": "B",
            "trade_time": "20260805-10:02:08", "size": size, "price": price,
            "commission": commission, "sec_type": sec_type, "order_ref": ""}


def test_plant_an_lse_fills_fee_bps_is_its_commission_against_its_value_in_one_unit():
    """RED on HEAD: 3.00 (pounds) / 7681.00 (pence) read 3.9 bps. The fill
    paid GBP 3.00 on GBP 76.81: 390.6 bps, STRATEGY_HISTORY §32's own 391."""
    (fill,) = vt.normalise_ibkr([_trade()])
    assert fill.fee == pytest.approx(3.0)                 # the venue's money, unchanged
    assert fill.fee_bps == pytest.approx(3.0 / 76.81 * 1e4)
    assert 390.0 < fill.fee_bps < 391.0


def test_twin_a_kraken_fills_fee_bps_is_unchanged():
    (fill,) = vt.normalise_kraken({"T1": {"pair": "XBTUSD", "type": "buy", "time": 1.0,
                                          "vol": "0.01", "price": "60000", "cost": "600",
                                          "fee": "2.4"}})
    assert fill.fee_bps == pytest.approx(40.0)


def test_twin_a_us_stock_reads_at_one_to_one():
    (fill,) = vt.normalise_ibkr([_trade(symbol="AMD.US", price="615.40", commission="1.00")])
    assert fill.fee_bps == pytest.approx(1.0 / 615.40 * 1e4)


@pytest.mark.parametrize("label,kw", [
    ("an undeclared listing", dict(symbol="DPLM")),
    ("not a stock (IBKR charges fx in USD)", dict(sec_type="CASH")),
    ("no sec_type on the row", dict(sec_type=None)),
])
def test_a_fill_whose_unit_is_not_established_has_no_fee_bps_never_a_guess(label, kw):
    (fill,) = vt.normalise_ibkr([_trade(**kw)])
    assert fill.fee == pytest.approx(3.0), label          # the venue's number is kept
    assert fill.fee_bps is None, label
