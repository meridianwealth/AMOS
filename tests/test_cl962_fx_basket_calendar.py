"""F03 / CL-962, K3R, PROVISIONAL on R-CL962-1: the FX basket's common calendar is the own candle's.

THE GAP (research/R-CL962-basket-calendar.md). `basket_lane.align` intersected whatever date stamps its
callers handed it. For the FX basket those are the vendor's daily files, and step 1 measured them as on two
clocks (CHFZAR offset by a day in all 23 of its measured quarters) and with weekend bars since 2025. A
plain date join then pairs returns a day apart and keeps weekend days as trading days; step 4's gate
(48a53573) measured the joined correlation at about half the truth. K3R: an FX basket's members are read
from the estate's own FX candle (`series/fx_candle`, one 17:00 New York cutoff, weekdays) and joined on
the days EVERY member has a complete candle, never splicing a vendor bar in, and the basket names each
store's newest complete day (CL-967: the store has no schedule).

Plants are RED on the lane as it stood (38fac5ac); twins are GREEN on it.
"""
from __future__ import annotations

import datetime as dt
import math
import random

import pytest

from adaptive_apex.research import basket_lane as bl
from adaptive_apex.series import fx_candle as FC

EUR, CHF = bl.FX_BASKET


def _weekdays(start: dt.date, n: int):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def _candle(day: str, close: float, complete: bool = True) -> FC.Candle:
    return FC.Candle(day, close, close, close, close, 1440 if complete else 100, 1440,
                     1.0 if complete else 0.07, 1, f"{day}T00:00", f"{day}T23:59",
                     FC.COMPLETE if complete else FC.HOLE, () if complete else (FC.R_COVERAGE,))


def _plant_store(cache, symbol, days, closes, holes=()):
    FC.publish(symbol, [_candle(d.isoformat(), c, d.isoformat() not in holes) for d, c in zip(days, closes)],
               observed_at="2026-12-01T00:00:00+00:00", fetched_on="2026-12-01", cache=cache)


def _walk(n, seed):
    rng, v, out = random.Random(seed), 1.0, []
    for _ in range(n):
        v *= math.exp(rng.gauss(0.0, 0.006))
        out.append(round(v, 8))
    return out


# ------------------------------------------------------------------ plant 1: the vendor-stamped FX join
def test_plant_an_FX_basket_handed_vendor_stamps_is_refused():
    """RED on 38fac5ac: basket_returns joins an FX basket's vendor series by their stamps, weekend
    bars and a one-day offset included, and returns a series. Now: refused, naming the reader."""
    days = _weekdays(dt.date(2025, 1, 6), 120)
    eur = [(d.isoformat(), p) for d, p in zip(days, _walk(120, 1))]
    chf = [((d + dt.timedelta(days=1)).isoformat(), p) for d, p in zip(days, _walk(120, 2))]   # offset
    chf.append(("2025-03-08", 1.0))                                                          # a Saturday bar
    with pytest.raises(bl.BasketLaneMisuse, match="fx_member_series"):
        bl.basket_returns({EUR: eur, CHF: chf}, "x", None, {EUR: 0.001, CHF: 0.001})


# ------------------------------------------------------------------ plant 2: the own-candle reader
def test_plant_the_FX_basket_is_read_from_the_own_candle_on_true_common_days(tmp_path):
    """RED on 38fac5ac (no reader). The members are read through fx_candle.read: the calendar is the days
    BOTH have a COMPLETE candle (a HOLE on one member drops that day for the basket, never filled from the
    vendor), weekdays only, and each store's newest complete day is named."""
    days = _weekdays(dt.date(2026, 9, 1), 30)
    _plant_store(tmp_path, EUR, days, _walk(30, 3), holes={days[4].isoformat()})
    _plant_store(tmp_path, CHF, days[:-2], _walk(28, 4))           # CHF's store stops two days short
    fx = bl.fx_member_series(bl.fx_basket(dt.date(2026, 12, 1)), cache=tmp_path)
    want = [d.isoformat() for d in days[:-2] if d != days[4]]
    assert [d for d, _ in fx.series[EUR]] == want
    assert [d for d, _ in fx.series[CHF]] == want
    assert all(dt.date.fromisoformat(d).weekday() < 5 for d in want)
    assert fx.newest == {EUR: days[-1].isoformat(), CHF: days[-3].isoformat()}
    assert fx.last_common == days[-3].isoformat()
    assert fx.calendar == bl.FX_CALENDAR


def test_plant_an_FX_member_with_no_own_candle_store_is_refused_not_an_empty_basket(tmp_path):
    """RED on 38fac5ac (no reader). A member whose store is absent or has no complete candle cannot be
    joined: refused with the store's path, never an empty calendar read as a basket."""
    days = _weekdays(dt.date(2026, 9, 1), 10)
    _plant_store(tmp_path, EUR, days, _walk(10, 5))
    with pytest.raises(bl.BasketLaneMisuse, match="no complete own candle"):
        bl.fx_member_series(bl.fx_basket(dt.date(2026, 12, 1)), cache=tmp_path)


def test_plant_the_own_candle_series_runs_through_basket_returns(tmp_path, monkeypatch):
    """RED on 38fac5ac. The FxSeries the reader returns is what basket_returns takes for an FX basket,
    and its dates are the own-candle calendar."""
    days = _weekdays(dt.date(2026, 6, 1), 80)
    _plant_store(tmp_path, EUR, days, _walk(80, 6))
    _plant_store(tmp_path, CHF, days, _walk(80, 7))
    fx = bl.fx_member_series(bl.fx_basket(dt.date(2026, 12, 1)), cache=tmp_path)
    import scripts.run_specifications as rs
    monkeypatch.setattr(rs, "single_returns",
                        lambda s, fam, params, cost, fills=None: [0.0] * (len(next(iter(s.values()))) - rs.WARMUP))
    out = bl.basket_returns(fx, "x", None, {EUR: 0.001, CHF: 0.001})
    assert [d for d, _ in out] == [d.isoformat() for d in days][rs.WARMUP:]


# ------------------------------------------------------------------ twins: what must not move
def test_twin_a_non_FX_basket_is_joined_by_its_stamps_as_before():
    """GREEN on 38fac5ac and after: an equity basket is unchanged; align keeps the common dates."""
    a = [("2026-01-05", 1.0), ("2026-01-06", 1.1), ("2026-01-07", 1.2)]
    b = [("2026-01-06", 2.0), ("2026-01-07", 2.1), ("2026-01-08", 2.2)]
    al = bl.align({"AMD.US": a, "LIN.US": b})
    assert [d for d, _ in al["AMD.US"]] == ["2026-01-06", "2026-01-07"]
    assert [d for d, _ in al["LIN.US"]] == ["2026-01-06", "2026-01-07"]


def test_twin_the_ruled_fx_basket_members_are_unchanged():
    """GREEN on 38fac5ac and after: the ruled members (c4fe9d04) are not moved by the calendar."""
    b = bl.fx_basket(dt.date(2026, 12, 1))
    assert b.members == ("EURUSD.FOREX", "CHFZAR.FOREX") and b.lane == "fx" and b.rule == "fixed"
