"""Market impact measured without trading — 2026-09-22 (ledger addendum
331). Pins: the walk-the-book arithmetic against a hand-computed book,
the fits-at-touch rule that decides whether impact beyond the spread
exists at all, the square-root law's formula and its validity flag,
Amihud, and the rule that a method with no input says ABSENT rather than
zero.
"""

from __future__ import annotations

import math
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution.impact_estimate import (            # noqa: E402
    ImpactMisuse, SQRT_LAW_VALID_ABOVE, amihud_illiquidity, amihud_impact_bps,
    impact_profile, kraken_depth, piecewise_impact_bps, sqrt_law_impact_bps,
    walk_the_book)

#: A book a reader can verify by hand: 10 units at 100, 10 at 101, 10 at 103.
BOOK = [(100.0, 10.0), (101.0, 10.0), (103.0, 10.0)]
MID = 99.5


def test_an_order_inside_the_touch_pays_the_spread_and_nothing_more():
    w = walk_the_book(BOOK, notional=500.0, mid=MID)
    assert w["levels_consumed"] == 1 and w["order_fits_at_touch"] is True
    assert w["vwap"] == 100.0
    assert w["impact_vs_mid_bps"] == pytest.approx((100.0 / 99.5 - 1) * 1e4)
    assert w["impact_beyond_touch_bps"] == pytest.approx(0.0)
    assert w["fully_filled_by_visible_book"] is True


def test_walking_two_levels_is_the_volume_weighted_price_by_hand():
    # 1,000 at 100 buys 10 units; 505 at 101 buys 5 units; 15 units for 1,505
    w = walk_the_book(BOOK, notional=1505.0, mid=MID)
    assert w["levels_consumed"] == 2
    assert w["vwap"] == pytest.approx(1505.0 / 15.0)
    assert w["order_fits_at_touch"] is False
    assert w["impact_beyond_touch_bps"] > 0


def test_a_book_too_thin_reports_the_unfilled_fraction_never_a_silent_fill():
    total = sum(p * q for p, q in BOOK)
    w = walk_the_book(BOOK, notional=total * 2, mid=MID)
    assert w["fully_filled_by_visible_book"] is False
    assert w["filled_fraction"] == pytest.approx(0.5, rel=1e-6)
    with pytest.raises(ImpactMisuse, match="empty book"):
        walk_the_book([], notional=100.0, mid=MID)
    with pytest.raises(ImpactMisuse):
        walk_the_book(BOOK, notional=0.0, mid=MID)


def test_impact_rises_monotonically_with_size():
    got = [walk_the_book(BOOK, n, mid=MID)["impact_vs_mid_bps"]
           for n in (100, 900, 1500, 2500)]
    assert got == sorted(got)


def test_the_square_root_law_is_its_formula_and_declares_its_domain():
    out = sqrt_law_impact_bps(notional=1e6, daily_volume_notional=1e9, daily_vol=0.02)
    assert out["participation"] == pytest.approx(1e-3)
    assert out["impact_bps"] == pytest.approx(1.0 * 0.02 * math.sqrt(1e-3) * 1e4)
    assert out["within_validated_domain"] is True
    small = sqrt_law_impact_bps(notional=1e3, daily_volume_notional=1e9, daily_vol=0.02)
    assert small["within_validated_domain"] is False
    assert small["participation"] < SQRT_LAW_VALID_ABOVE
    # quadrupling the size doubles the impact: the law's whole shape
    a = sqrt_law_impact_bps(notional=1e6, daily_volume_notional=1e9, daily_vol=0.02)
    b = sqrt_law_impact_bps(notional=4e6, daily_volume_notional=1e9, daily_vol=0.02)
    assert b["impact_bps"] == pytest.approx(2 * a["impact_bps"])
    with pytest.raises(ImpactMisuse):
        sqrt_law_impact_bps(notional=1e6, daily_volume_notional=0.0, daily_vol=0.02)
    with pytest.raises(ImpactMisuse):
        sqrt_law_impact_bps(notional=1e6, daily_volume_notional=1e9, daily_vol=0.0)


def test_amihud_is_the_mean_return_per_dollar_and_refuses_a_short_window():
    rows = [{"close": 100.0 * (1.01 ** i), "volume": 1000.0} for i in range(60)]
    out = amihud_illiquidity(rows)
    # every day is a 1% move on 100*1.01^i * 1000 dollars
    assert out["days"] == 59 and out["illiq"] > 0
    assert amihud_impact_bps(out["illiq"], 1e6) == pytest.approx(out["illiq"] * 1e6 * 1e4)
    with pytest.raises(ImpactMisuse, match="20 usable days"):
        amihud_illiquidity(rows[:10])


def test_a_method_without_inputs_says_absent_rather_than_zero():
    rows = impact_profile(notionals=[1000.0])
    assert "absent" in rows[0]["book"] and "absent" in rows[0]["sqrt_law"]
    assert rows[0]["amihud_bps"] is None
    with_book = impact_profile(notionals=[500.0],
                               book={"asks": BOOK, "mid": MID},
                               daily_volume_notional=1e9, daily_vol=0.02)
    assert with_book[0]["book"]["order_fits_at_touch"] is True
    assert with_book[0]["sqrt_law"]["impact_bps"] > 0


def test_the_depth_fetch_refuses_an_unregistered_symbol_rather_than_guessing():
    """2026-09-22: the fetch delegates to the estate's depth adapter, which
    owns the venue pair mapping. A raw venue code or an unknown symbol is
    REFUSED — the behaviour that caught the first cut of this module."""
    with pytest.raises(ImpactMisuse, match="InvalidSymbolError"):
        kraken_depth("XXBTZUSD", get=lambda url, params: {"error": [], "result": {}})
    with pytest.raises(ImpactMisuse, match="InvalidSymbolError"):
        kraken_depth("NOTACOIN-USD", get=lambda url, params: {"error": [], "result": {}})


def test_the_piecewise_rule_is_the_half_spread_inside_the_touch_and_the_walk_beyond():
    """The shape the live book showed (addendum 332, arm 2): mean absolute
    error 0.000 bps against the book, where the square-root law's was
    0.095."""
    inside = piecewise_impact_bps(notional=500.0, levels=BOOK, mid=MID, spread_bps=2.0)
    assert inside["impact_bps"] == 1.0 and inside["regime"] == "inside the touch"
    assert inside["top_of_book_notional"] == 1000.0
    beyond = piecewise_impact_bps(notional=1505.0, levels=BOOK, mid=MID, spread_bps=2.0)
    assert beyond["regime"] == "walks the book"
    assert beyond["impact_bps"] == pytest.approx(
        walk_the_book(BOOK, 1505.0, mid=MID)["impact_vs_mid_bps"])
    assert beyond["impact_bps"] > inside["impact_bps"]
    with pytest.raises(ImpactMisuse, match="empty book"):
        piecewise_impact_bps(notional=100.0, levels=[], mid=MID, spread_bps=2.0)


def test_the_live_kraken_book_is_reachable_and_its_walk_is_ordered():
    """A live read: skipped when the venue or the network is unavailable,
    because a public endpoint is not a test fixture."""
    try:
        book = kraken_depth("BTC-USD", count=50)
    except Exception as exc:                    # noqa: BLE001
        pytest.skip(f"Kraken public book unreachable: {type(exc).__name__}")
    assert book["asks"] and book["bids"] and book["mid"] > 0
    assert book["spread_bps"] >= 0
    small = walk_the_book(book["asks"], 1_000.0, mid=book["mid"])
    large = walk_the_book(book["asks"], 1_000_000.0, mid=book["mid"])
    assert large["impact_vs_mid_bps"] >= small["impact_vs_mid_bps"]
    assert small["order_fits_at_touch"] in (True, False)
