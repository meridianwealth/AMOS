r"""`Y07 CP-POSTONLY` — the maker-fill counterfactual, pinned.

**WHY THIS EXISTS INSTEAD OF A LIVE ORDER.** The row's DoD names a method — post
at the touch and log the fills — but the question is the fill rate, and placing
real orders is not the only route to it. Hussain's objection was the sharp one:
Kraken's fees are tiered on 30-day volume, so a £7 order moves no tier, and the
test is about ACCESS to maker pricing rather than volume. This answers it for
nothing.

**THE DIRECTION OF THE BIAS IS THE WHOLE POINT.** The replay joins the BACK of
the queue, so it is a LOWER bound: a real order can only do better. A live small
order is an UPPER bound, because it cannot be partially filled the way a large
one can. If the free lower bound says maker fills are common, that is a
conservative yes and no order is needed.

**THE MECHANICAL FACT, and how three empirical attempts failed to settle it.**
Whether the tape's side flag is the taker's or the maker's inverts the whole
replay, and Kraken's REST docs do not say. It cannot be measured on BTC: the
spread is ONE TICK (0.0119 bps, ~1 cent on 83,871, measured 2026-10-01), so
"at the ask" versus "at the bid" is a one-tick call against many ticks of
observation error — three attempts disagreed and each printed NOT DECIDED.
Settled from Kraken's WebSocket v2 documentation verbatim: `side` is *"The side
of the taker order."* So a resting BUY is filled by `s` trades.
"""
from __future__ import annotations

import pytest

from adaptive_apex.execution.maker_fill_replay import (
    FillRate,
    MakerReplayMisuse,
    TAKER_FLAG_THAT_FILLS,
    Trade,
    replay_resting_order,
)


def _t(price, volume, ts, side):
    return Trade(price=price, volume=volume, ts=ts, side=side)


# ------------------------------------------------- the documented mechanics

def test_a_resting_BUY_is_filled_by_TAKER_SELLS_and_not_by_buys():
    """**The fact the whole replay inverts on.** Kraken's WS v2 docs: `side` is
    the TAKER's side. A taker SELL hits our resting bid."""
    assert TAKER_FLAG_THAT_FILLS["BUY"] == "s"
    assert TAKER_FLAG_THAT_FILLS["SELL"] == "b"

    buys_only = [_t(100.0, 5.0, 10.0, "b")] * 3
    r = replay_resting_order(side="BUY", price=100.0, queue_ahead=1.0,
                             trades=buys_only, placed_at=0.0, horizon_s=60)
    assert r.filled is False, "taker BUYS must not fill our resting BUY"
    assert r.trades_considered == 0

    sells = [_t(100.0, 5.0, 10.0, "s")]
    assert replay_resting_order(side="BUY", price=100.0, queue_ahead=1.0,
                                trades=sells, placed_at=0.0,
                                horizon_s=60).filled is True


def test_the_queue_ahead_must_be_CLEARED_not_merely_touched():
    """The lower-bound property. Volume equal to the queue is NOT enough: we are
    behind all of it, so it takes strictly more."""
    exact = [_t(100.0, 2.0, 5.0, "s")]
    assert replay_resting_order(side="BUY", price=100.0, queue_ahead=2.0,
                                trades=exact, placed_at=0.0,
                                horizon_s=60).filled is False
    more = [_t(100.0, 2.0, 5.0, "s"), _t(100.0, 0.1, 6.0, "s")]
    assert replay_resting_order(side="BUY", price=100.0, queue_ahead=2.0,
                                trades=more, placed_at=0.0,
                                horizon_s=60).filled is True


def test_a_trade_THROUGH_our_price_fills_us_regardless_of_the_queue():
    """If the book traded past our level, everything at our price went with it.
    Short-circuits the volume accounting, and says so."""
    through = [_t(99.5, 0.00001, 3.0, "s")]
    r = replay_resting_order(side="BUY", price=100.0, queue_ahead=10_000.0,
                             trades=through, placed_at=0.0, horizon_s=60)
    assert r.filled is True and r.traded_through is True
    assert "traded past our level" in r.reason
    assert r.time_to_fill_s == 3.0


def test_a_trade_that_does_not_REACH_our_price_is_ignored():
    """A taker sell above our bid hit someone better placed than us."""
    away = [_t(100.5, 50.0, 4.0, "s")]
    r = replay_resting_order(side="BUY", price=100.0, queue_ahead=0.0,
                             trades=away, placed_at=0.0, horizon_s=60)
    assert r.filled is False and r.trades_considered == 0


def test_the_SELL_side_is_the_mirror_image():
    """A resting SELL at 100 is filled by taker BUYS at or above 100."""
    r = replay_resting_order(side="SELL", price=100.0, queue_ahead=1.0,
                             trades=[_t(100.0, 2.0, 5.0, "b")],
                             placed_at=0.0, horizon_s=60)
    assert r.filled is True
    r2 = replay_resting_order(side="SELL", price=100.0, queue_ahead=1.0,
                              trades=[_t(99.0, 50.0, 5.0, "b")],
                              placed_at=0.0, horizon_s=60)
    assert r2.filled is False, "a taker buy below our offer did not reach us"


# ------------------------------------------------------------- the windowing

def test_trades_BEFORE_we_rested_do_not_count():
    """We were not in the queue yet."""
    r = replay_resting_order(side="BUY", price=100.0, queue_ahead=0.5,
                             trades=[_t(100.0, 99.0, -5.0, "s")],
                             placed_at=0.0, horizon_s=60)
    assert r.filled is False and r.trades_considered == 0


def test_trades_AFTER_the_horizon_do_not_count():
    """A fill at the 5th hour is not a fill within a 4-hour bar."""
    r = replay_resting_order(side="BUY", price=100.0, queue_ahead=0.5,
                             trades=[_t(100.0, 99.0, 500.0, "s")],
                             placed_at=0.0, horizon_s=60)
    assert r.filled is False
    assert "was not cleared" in r.reason


def test_an_unsorted_tape_gives_the_same_answer():
    """Determinism: the result cannot depend on the order rows arrive in."""
    rows = [_t(100.0, 1.0, 9.0, "s"), _t(100.0, 1.0, 2.0, "s"),
            _t(100.0, 1.0, 5.0, "s")]
    a = replay_resting_order(side="BUY", price=100.0, queue_ahead=1.5,
                             trades=rows, placed_at=0.0, horizon_s=60)
    b = replay_resting_order(side="BUY", price=100.0, queue_ahead=1.5,
                             trades=list(reversed(rows)), placed_at=0.0,
                             horizon_s=60)
    assert a.filled == b.filled is True
    assert a.time_to_fill_s == b.time_to_fill_s == 5.0


# ------------------------------------------------------------- the refusals

@pytest.mark.parametrize("kwargs,match", [
    ({"side": "HOLD", "price": 1.0, "queue_ahead": 0.0}, "BUY or SELL"),
    ({"side": "BUY", "price": 0.0, "queue_ahead": 0.0}, "price must be positive"),
    ({"side": "BUY", "price": 1.0, "queue_ahead": -1.0}, "cannot be negative"),
])
def test_misuse_is_refused_rather_than_answered(kwargs, match):
    with pytest.raises(MakerReplayMisuse, match=match):
        replay_resting_order(trades=[], placed_at=0.0, horizon_s=60, **kwargs)


def test_a_zero_queue_is_a_REAL_STATE_and_not_a_missing_one():
    """An empty level means we are first in line. Refusing it would discard the
    most favourable real case and bias the bound downward twice."""
    r = replay_resting_order(side="BUY", price=100.0, queue_ahead=0.0,
                             trades=[_t(100.0, 0.001, 1.0, "s")],
                             placed_at=0.0, horizon_s=60)
    assert r.filled is True and r.queue_ahead == 0.0


# ---------------------------------------------------------------- the fold

def test_no_RATE_is_claimed_below_the_attempts_floor():
    """**A rate over three attempts is a number pretending to be a
    measurement.** The fold reports counts always and a rate only above the
    floor, with the reason when it withholds."""
    fr = FillRate()
    for _ in range(5):
        fr.add(replay_resting_order(side="BUY", price=100.0, queue_ahead=0.0,
                                    trades=[_t(100.0, 1.0, 1.0, "s")],
                                    placed_at=0.0, horizon_s=60))
    rec = fr.as_record()
    assert rec["attempts"] == 5 and rec["fills"] == 5
    assert rec["rate"] is None
    assert "below the 30" in rec["rate_absent"]


def test_above_the_floor_the_rate_and_median_appear():
    fr = FillRate()
    for i in range(30):
        fills = i % 2 == 0
        fr.add(replay_resting_order(
            side="BUY", price=100.0, queue_ahead=0.0 if fills else 99.0,
            trades=[_t(100.0, 1.0, 2.0, "s")], placed_at=0.0, horizon_s=60))
    rec = fr.as_record()
    assert rec["attempts"] == 30 and rec["fills"] == 15
    assert rec["rate"] == pytest.approx(0.5)
    assert rec["rate_absent"] is None
    assert rec["median_time_to_fill_s"] == 2.0


def test_the_record_DECLARES_that_it_is_a_lower_bound_and_grade_D():
    """A consumer must not be able to read this as a measured fill rate."""
    r = replay_resting_order(side="BUY", price=100.0, queue_ahead=0.0,
                             trades=[], placed_at=0.0, horizon_s=60)
    basis = r.as_record()["basis"]
    assert "LOWER bound" in basis
    assert "grade D" in basis
    assert "not a measured" in basis


# ------------------------------------------------- markout and the confound

from adaptive_apex.execution.maker_fill_replay import (  # noqa: E402
    drift_neutral_adverse_selection_bps, markout_bps,
)


def test_a_buyer_gains_when_the_mid_RISES_and_a_seller_when_it_FALLS():
    """The sign flip is the whole reason the two sides can be compared, and
    comparing them is the only way to separate drift from adverse selection."""
    assert markout_bps(side="BUY", fill_price=100.0, later_mid=100.1) == pytest.approx(10.0)
    assert markout_bps(side="BUY", fill_price=100.0, later_mid=99.9) == pytest.approx(-10.0)
    assert markout_bps(side="SELL", fill_price=100.0, later_mid=99.9) == pytest.approx(10.0)
    assert markout_bps(side="SELL", fill_price=100.0, later_mid=100.1) == pytest.approx(-10.0)


@pytest.mark.parametrize("kw", [
    {"side": "BUY", "fill_price": 0.0, "later_mid": 1.0},
    {"side": "BUY", "fill_price": 1.0, "later_mid": 0.0},
    {"side": "HOLD", "fill_price": 1.0, "later_mid": 1.0},
])
def test_markout_misuse_is_refused(kw):
    with pytest.raises(MakerReplayMisuse):
        markout_bps(**kw)


def test_MIRRORED_sides_are_reported_as_DRIFT_and_not_as_adverse_selection():
    """**The measurement that corrected my own first reading.** Over a window
    that drifted -16.919 bps, resting BUYs marked out -1.905 and resting SELLs
    +1.236 — near mirror images. Genuine adverse selection moves BOTH sides
    down, because you fill when you are wrong whichever way you lean. Reporting
    the one-sided -1.905 as adverse selection would have been reporting the
    market's direction as a cost of our own strategy."""
    out = drift_neutral_adverse_selection_bps(
        buy_markouts=[-1.905] * 40, sell_markouts=[1.236] * 40)
    assert out["mirrored"] is True
    assert "DRIFT" in out["verdict"]
    assert out["drift_neutral_bps"] == pytest.approx(-0.3345, abs=1e-3)
    assert abs(out["drift_neutral_bps"]) < abs(out["buy_median_bps"])


def test_BOTH_sides_negative_IS_adverse_selection():
    """The case that would have killed maker pricing, and the one the real
    window did not show."""
    out = drift_neutral_adverse_selection_bps(
        buy_markouts=[-8.0] * 40, sell_markouts=[-6.0] * 40)
    assert out["mirrored"] is False
    assert out["verdict"] == "adverse selection on both sides"
    assert out["drift_neutral_bps"] == pytest.approx(-7.0)


def test_no_verdict_below_the_PER_SIDE_floor():
    """Averaging two noisy medians is worse than saying nothing."""
    out = drift_neutral_adverse_selection_bps(
        buy_markouts=[-2.0] * 5, sell_markouts=[1.0] * 40)
    assert out["verdict"] == "NOT DECIDED"
    assert out["drift_neutral_bps"] is None
    assert "need >=30" in out["reason"]
