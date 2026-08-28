"""The venue leg: pure conversion tested, attribution never guessed."""

from __future__ import annotations

import json

import pytest

from adaptive_apex.connectors.venue_telemetry import (
    VenueFill, VenueTelemetryMisuse, fill_to_telemetry_row,
    hold_unattributed, normalise_ibkr, normalise_kraken)


def _fill(**kw):
    base = dict(venue="kraken", fill_id="TX1", symbol="XBTUSD", side="buy",
                executed_at="1722400000.1", quantity=0.001, price=60000.0,
                notional=60.0, fee=0.48)
    base.update(kw)
    return VenueFill(**base)


# ------------------------------------------------------------- normalisation

def test_kraken_trades_normalise_with_fee_bps():
    fills = normalise_kraken({
        "TX1": {"pair": "XBTUSD", "type": "buy", "time": 1722400000.1,
                "vol": "0.001", "price": "60000.0", "cost": "60.0",
                "fee": "0.48"}})
    (f,) = fills
    assert f.venue == "kraken"
    assert f.fee_bps == pytest.approx(80.0), (
        "0.48 fee on 60.0 notional is 80bps — the registry's own v2 figure")


def test_ibkr_missing_commission_is_none_not_zero():
    """The ISUS schedule's own lesson: unmeasured components are exclusions,
    never a measurement of zero."""
    (f,) = normalise_ibkr([{
        "execution_id": "E1", "symbol": "ISUS", "side": "BOT",
        "trade_time": "20260828-10:00:00", "size": 10, "price": 7.7}])
    assert f.fee is None
    assert f.fee_bps is None
    assert f.notional == pytest.approx(77.0)


def test_malformed_numbers_become_none_not_crashes():
    (f,) = normalise_kraken({"TX1": {"pair": "X", "type": "buy",
                                     "vol": "not-a-number", "cost": ""}})
    assert f.quantity is None
    assert f.notional is None


# -------------------------------------------------------------- the seam rule

def test_an_unattributed_fill_cannot_become_telemetry():
    """A guessed attribution is manufactured evidence — the refusal that
    keeps the venue leg honest."""
    with pytest.raises(VenueTelemetryMisuse, match="manufactured evidence"):
        fill_to_telemetry_row(_fill(strategy_id=None), telemetry_id="X")


def test_an_attributed_fill_becomes_a_real_row_with_honest_nones():
    row = fill_to_telemetry_row(_fill(strategy_id="NEW1"),
                                telemetry_id="REAL-kraken-TX1")
    assert row["kind"] == "REAL"
    assert row["strategy_id"] == "NEW1"
    assert row["observed_cost_bps"] == pytest.approx(80.0)
    assert row["observed_delay_bars"] is None, (
        "delay needs the loop's signal timestamp, not the venue's clock")
    assert row["observed_drawdown"] is None, (
        "drawdown is the loop's accounting, not the venue's")


def test_the_real_row_matches_the_intake_schema():
    from adaptive_apex.research.decay_monitor import INTAKE_FIELDS
    row = fill_to_telemetry_row(_fill(strategy_id="NEW1"), telemetry_id="R1")
    assert set(row) == set(INTAKE_FIELDS), (
        "the venue leg and the intake seam must agree on the schema, or the "
        "monitor will refuse every real row on arrival")


# ------------------------------------------------------------ the holding file

def test_unattributed_fills_are_held_with_the_reason(tmp_path):
    p = tmp_path / "held.jsonl"
    n = hold_unattributed(p, [_fill()], captured_on="2026-08-28")
    assert n == 1
    row = json.loads(p.read_text(encoding="utf-8").strip())
    assert "no strategy attribution" in row["status"]
    assert row["fee_bps"] == pytest.approx(80.0)


def test_holding_is_idempotent_by_venue_and_fill_id(tmp_path):
    p = tmp_path / "held.jsonl"
    hold_unattributed(p, [_fill()], captured_on="2026-08-28")
    n = hold_unattributed(p, [_fill()], captured_on="2026-08-29")
    assert n == 0
    assert len(p.read_text(encoding="utf-8").splitlines()) == 1


def test_attributed_fills_never_land_in_the_holding_file(tmp_path):
    p = tmp_path / "held.jsonl"
    n = hold_unattributed(p, [_fill(strategy_id="NEW1")],
                          captured_on="2026-08-28")
    assert n == 0
    assert not p.exists() or not p.read_text(encoding="utf-8").strip()
