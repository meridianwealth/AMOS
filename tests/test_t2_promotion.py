"""The T1 -> T2 promotion gate and the T-R8 exchange-rate replacement
(operator's resolved tasks, 2026-09-03, addendum 183).

Pins: all four ruled conditions and their order of failure, the n >= 30
floor binding exactly as the ruled arithmetic says, no returns-based
input anywhere in the gate's signature (T-R11), the provisional 0.5
standing until BOTH sides clear T-R3 precision, and the sign-off door
refusing classes the record does not cover.
"""

from __future__ import annotations

import inspect

import pytest

from adaptive_apex.testing.promotion_judge import (
    JudgeMisuse,
    exchange_rate_from_measurement,
    t2_promotion_gate,
)
from adaptive_apex.testing.t2_live_gate import (
    LiveGateClosed,
    require_authority,
)


def _gate(**over):
    kwargs = dict(parity_streak_unbroken=True, paper_trade_count=35,
                  expected_trade_range=(1, 100),
                  paper_shortfall_mean_bps=6.0, cost_dial_bps=40.0,
                  pooled_shortfalls_bps=[5.0 + 0.1 * i for i in range(35)])
    kwargs.update(over)
    return t2_promotion_gate(**kwargs)


def test_the_gate_passes_on_all_four_ruled_conditions():
    r = _gate()
    assert r.passed and all(r.conditions.values())
    assert "T-R11" in r.reason  # measured costs and parity alone


def test_each_condition_fails_the_gate_alone():
    assert not _gate(parity_streak_unbroken=False).passed
    # F03 / CL-1171 (O4r, RULED addendum 1863): (b) gates nothing, so a zero-fill
    # strategy is refused by (c), which has no shortfall mean to read
    assert not _gate(paper_trade_count=0, paper_shortfall_mean_bps=None).passed
    assert not _gate(paper_shortfall_mean_bps=50.0).passed          # > dial
    assert not _gate(pooled_shortfalls_bps=[6.0] * 10).passed       # n < 30
    r = _gate(pooled_shortfalls_bps=[6.0] * 10)
    assert "n=10 below the 30 floor" in r.reason


def test_no_returns_based_input_exists_t_r11():
    params = inspect.signature(t2_promotion_gate).parameters
    for banned in ("return", "sharpe", "score", "pnl", "equity"):
        assert not any(banned in p for p in params), (
            f"T-R11: a returns-flavoured parameter {banned!r} has no "
            "place in a measured-costs promotion gate")


def test_exchange_rate_stands_at_half_until_both_sides_are_precise():
    r = exchange_rate_from_measurement(
        paper_shortfalls_bps=[6.0] * 35,
        live_shortfalls_bps=[12.0] * 10,  # live side below the floor
        cost_dial_bps=40.0, family="ma_cross", venue="ibkr",
        measured_on="2026-09-03")
    assert not r["replaced"] and r["rate"] == 0.5

    r2 = exchange_rate_from_measurement(
        paper_shortfalls_bps=[6.0 + 0.1 * i for i in range(35)],
        live_shortfalls_bps=[12.0 + 0.1 * i for i in range(35)],
        cost_dial_bps=40.0, family="ma_cross", venue="ibkr",
        measured_on="2026-09-03")
    assert r2["replaced"]
    assert r2["rate"] == pytest.approx(7.7 / 13.7, rel=1e-3)
    assert "T-R8" in r2["basis"] and "provenance" in r2["basis"]


def test_a_nonpositive_live_mean_cannot_denominate():
    with pytest.raises(JudgeMisuse, match="denominate"):
        exchange_rate_from_measurement(
            paper_shortfalls_bps=[6.0] * 35,
            live_shortfalls_bps=[0.0] * 35,
            cost_dial_bps=40.0, family="f", venue="v",
            measured_on="2026-09-03")


def test_the_signoff_door_refuses_uncovered_classes():
    # The live record covers spot_equity/spot_crypto/physical_metal;
    # currency-pair forex is an explicitly recorded gap.
    rec = require_authority("spot_equity")
    assert "Hussain" in rec["authority"]  # interim, until external appointed
    with pytest.raises(LiveGateClosed, match="per\nclass|per class|never assumed"):
        require_authority("currency_forex")
