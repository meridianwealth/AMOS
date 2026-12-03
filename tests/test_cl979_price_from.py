"""F14 / CL-979, R-CL979-1 option (o1r), BUILT PROVISIONAL (session A9, 2026-12-02).

The vendor's FX daily clock is per symbol: an OFFSET period's row dated D is the
00:00 UTC price of D, an ALIGNED period's is the 17:00 New York close of D. T2
stamped every FX decision price at the 17:00 NY close, about 21-22 hours late on
the OFFSET pairs. (o1r) keeps the price and records the time it is FROM, read
from the symbol's own measured clock, and UNMEASURED where the clock is not
OFFSET/ALIGNED (research/R-CL979-fx-decision-stamp.md sections 5-7).

The live act is HELD: `t2_live_run.DECISION_PRICE_TIME` stays False until
Hussain's yes on R-CL979-1; on his yes, flip it and retire
`test_the_live_act_is_held_until_the_ruling`. Admission and the order identity
keep the ruled close (`bar_close`), unchanged.
"""

import datetime as dt
import json

import pytest

from adaptive_apex.runtime import execution_delay as ed
from adaptive_apex.series import series_clock as sc

UTC = dt.timezone.utc
D = dt.date(2026, 11, 20)


def _reading(verdict, lag):
    p = sc.PeriodClock(period="2026Q4", start="2026-10-01", end="2026-12-31",
                       verdict=verdict, lag=lag, r_by_lag={}, n=60, z=None,
                       anchor=sc.INTRADAY)
    return sc.ClockReading(symbol="CHFZAR.FOREX", periods=[p])


def test_plant_an_offset_pair_is_from_midnight_utc_of_its_date():
    when, how = sc.price_from_utc("CHFZAR.FOREX", D, reading=_reading(sc.OFFSET, -1))
    assert how == sc.OFFSET
    assert when == dt.datetime(2026, 11, 20, 0, 0, tzinfo=UTC)
    # the old stamp, 17:00 New York of D, is 22 hours later (EST, UTC-5)
    assert (sc.anchor_close_utc("CHFZAR.FOREX", D) - when) == dt.timedelta(hours=22)


def test_twin_an_aligned_pair_is_from_the_ruled_close():
    when, how = sc.price_from_utc("EURUSD.FOREX", D, reading=_reading(sc.ALIGNED, 0))
    assert how == sc.ALIGNED
    assert when == sc.anchor_close_utc("EURUSD.FOREX", D)


@pytest.mark.parametrize("verdict,lag", [(sc.MIXED, None), (sc.UNMEASURED, None),
                                         (sc.OFFSET, -2), (sc.ALIGNED, 1)])
def test_any_other_clock_is_unmeasured_never_a_guess(verdict, lag):
    when, how = sc.price_from_utc("CHFZAR.FOREX", D, reading=_reading(verdict, lag))
    assert when is None and how != sc.OFFSET and how != sc.ALIGNED


def test_a_date_outside_every_period_is_unmeasured():
    when, how = sc.price_from_utc("CHFZAR.FOREX", dt.date(2027, 2, 1),
                                  reading=_reading(sc.OFFSET, -1))
    assert when is None and how == sc.UNMEASURED


def test_a_non_fx_series_keeps_its_ruled_close():
    when, how = sc.price_from_utc("BTC-USD.CC", D)
    assert when == sc.anchor_close_utc("BTC-USD.CC", D) and how == "RULED_CLOSE"


def test_the_ruled_decision_price_time_is_on(monkeypatch):
    """RULED 2026-12-02, ledger addendum 1542 item 18: (o1r) turns on and the held
    test `test_the_live_act_is_held_until_the_ruling` retires (session A9). With
    the flag as committed, an OFFSET pair's intent carries the 00:00 UTC time."""
    import scripts.t2_live_run as t2
    assert t2.DECISION_PRICE_TIME is True
    monkeypatch.setattr(sc, "reading_for", lambda s, **k: _reading(sc.OFFSET, -1))
    got = t2._decision_price_time("CHFZAR.FOREX", "2026-11-20")
    assert got == {"price_from": dt.datetime(2026, 11, 20, tzinfo=UTC).timestamp(),
                   "price_clock": sc.OFFSET}


def test_twin_the_flag_off_adds_nothing(monkeypatch):
    import scripts.t2_live_run as t2
    monkeypatch.setattr(t2, "DECISION_PRICE_TIME", False)   # the off path, kept as the revert
    assert t2._decision_price_time("CHFZAR.FOREX", "2026-11-20") == {}


def test_when_declared_the_intent_carries_the_price_time(monkeypatch):
    import scripts.t2_live_run as t2
    monkeypatch.setattr(t2, "DECISION_PRICE_TIME", True)
    monkeypatch.setattr(sc, "reading_for", lambda s, **k: _reading(sc.OFFSET, -1))
    got = t2._decision_price_time("CHFZAR.FOREX", "2026-11-20")
    assert got == {"price_from": dt.datetime(2026, 11, 20, tzinfo=UTC).timestamp(),
                   "price_clock": sc.OFFSET}
    assert t2._decision_price_time("CHFZAR.FOREX", None) == {
        "price_from": None, "price_clock": "NO_DECISION_BAR"}


def test_when_the_reading_fails_the_intent_says_unmeasured(monkeypatch):
    import scripts.t2_live_run as t2
    monkeypatch.setattr(t2, "DECISION_PRICE_TIME", True)

    def boom(s, **k):
        raise OSError("no file")
    monkeypatch.setattr(sc, "reading_for", boom)
    got = t2._decision_price_time("CHFZAR.FOREX", "2026-11-20")
    assert got["price_from"] is None and got["price_clock"].startswith(sc.UNMEASURED)


def _rows(**intent):
    base = {"kind": "SUBMIT_INTENT", "client_order_id": "c1", "venue": "ibkr",
            "bar_close": 2000.0, "ts_origin": 2500.0}
    base.update(intent)
    return [base,
            {"kind": "SUBMIT_ACK", "client_order_id": "c1", "venue_order_id": "v1"},
            {"kind": "FILL", "client_order_id": "c1", "venue_order_id": "v1",
             "ts_origin": 3000.0, "price": 1.0, "quantity": 1.0}]


def test_plant_the_delay_is_measured_from_the_time_the_price_is_from():
    legs = {l.client_order_id: l for l in ed.legs_from_journal(_rows(price_from=1000.0, price_clock="OFFSET"))}
    assert legs["c1"].bar_close_s == 1000.0


def test_twin_an_unmeasured_price_time_counts_decision_to_fill_only():
    legs = {l.client_order_id: l for l in ed.legs_from_journal(_rows(price_from=None, price_clock="MIXED"))}
    assert legs["c1"].bar_close_s is None
    assert any("price_clock" in n for n in legs["c1"].notes)


def test_twin_a_row_without_the_field_reads_as_before():
    legs = {l.client_order_id: l for l in ed.legs_from_journal(_rows())}
    assert legs["c1"].bar_close_s == 2000.0
