"""Venue session calendars — family J1's absent surface, built 2026-08-06.

Apex had no session or trading-halt concept anywhere. The waiver listed "no
session calendar" as the surface covering J1's four scenarios, and it is also
why `data_integrity`'s gap check carries a stated limitation: without a
calendar, a missing Tuesday and a public holiday are the same observation.

Every figure under test is a published venue fact, not a chosen one, so these
tests read as assertions about NYSE and Kraken rather than about this module's
preferences. The two that matter most are the per-venue resolution (J1-3) and
the DST boundary (J1-4) — a global session flag and a fixed UTC offset are
each correct most of the time, which is what makes them dangerous.
"""

from __future__ import annotations

import datetime as dt

import pytest

from adaptive_apex.runtime.session_calendar import (
    KNOWN_GAPS,
    SessionCalendarMisuse,
    SessionState,
    build_default_session_calendar,
    us_market_half_days,
    us_market_holidays,
)

UTC = dt.timezone.utc


def _cal():
    return build_default_session_calendar()


# ------------------------------------------------------------------- states

@pytest.mark.parametrize("when,expected", [
    (dt.datetime(2026, 6, 15, 14, 0, tzinfo=UTC), SessionState.OPEN),      # 10:00 ET
    (dt.datetime(2026, 6, 15, 13, 0, tzinfo=UTC), SessionState.CLOSED),    # 09:00 ET
    (dt.datetime(2026, 6, 15, 21, 0, tzinfo=UTC), SessionState.CLOSED),    # 17:00 ET
    (dt.datetime(2026, 8, 2, 15, 0, tzinfo=UTC), SessionState.CLOSED),     # Sunday
    (dt.datetime(2026, 12, 25, 15, 0, tzinfo=UTC), SessionState.HOLIDAY),
    (dt.datetime(2026, 11, 27, 15, 0, tzinfo=UTC), SessionState.HALF_DAY),
])
def test_ibkr_session_states(when, expected):
    assert _cal().state_for("ibkr", when) is expected


def test_kraken_is_always_open_because_it_has_no_session():
    """Modelled as 24/7 rather than given fabricated hours. A crypto venue
    with invented boundaries would refuse real trades at 3am."""
    for when in (dt.datetime(2026, 8, 2, 3, 0, tzinfo=UTC),
                 dt.datetime(2026, 12, 25, 3, 0, tzinfo=UTC)):
        assert _cal().state_for("kraken", when) is SessionState.OPEN


def test_an_unregistered_venue_raises_rather_than_defaulting_to_open():
    """The whole hazard is acting at a venue whose hours nobody has stated.
    Defaulting to OPEN would make the absence of a calendar entry invisible."""
    with pytest.raises(SessionCalendarMisuse, match="no session calendar"):
        _cal().state_for("coinbase", dt.datetime(2026, 6, 15, 14, 0, tzinfo=UTC))


def test_half_day_ends_at_the_published_early_close():
    """13:00 ET, per the exchange calendar — not 16:00."""
    cal = _cal()
    assert cal.state_for("ibkr", dt.datetime(2026, 11, 27, 17, 59, tzinfo=UTC)) \
        is SessionState.HALF_DAY                                  # 12:59 ET
    assert cal.state_for("ibkr", dt.datetime(2026, 11, 27, 18, 1, tzinfo=UTC)) \
        is SessionState.CLOSED                                    # 13:01 ET


# --------------------------------------------------------------------- rules

def test_a_fixed_date_holiday_at_a_weekend_is_observed_on_a_weekday():
    """Published rule, not a convenience: Saturday moves back to Friday.
    2026-07-04 is a Saturday, so the market is shut on Friday the 3rd."""
    assert dt.date(2026, 7, 3) in us_market_holidays(2026)
    assert _cal().state_for("ibkr", dt.datetime(2026, 7, 3, 15, 0, tzinfo=UTC)) \
        is SessionState.HOLIDAY


def test_nth_weekday_holidays_land_on_the_published_days():
    h = us_market_holidays(2026)
    assert dt.date(2026, 1, 19) in h        # MLK, 3rd Monday
    assert dt.date(2026, 5, 25) in h        # Memorial, last Monday
    assert dt.date(2026, 11, 26) in h       # Thanksgiving, 4th Thursday


def test_the_day_after_thanksgiving_is_a_half_day_not_a_holiday():
    assert dt.date(2026, 11, 27) in us_market_half_days(2026)
    assert dt.date(2026, 11, 27) not in us_market_holidays(2026)


def test_the_calendar_declares_what_it_does_not_model():
    """**A calendar that does not state its omissions invites exactly the
    trust it has not earned.** Good Friday is the live one: the market IS shut
    and this calendar reports OPEN."""
    assert KNOWN_GAPS
    assert any("Good Friday" in g for g in KNOWN_GAPS)
    assert _cal().for_venue("ibkr").source.startswith("NYSE/NASDAQ published")


# ----------------------------------------------------------------- J1-4, DST

def test_the_session_boundary_moves_with_daylight_saving():
    """**The test this module exists for.**

    A fixed UTC offset is correct for most of the year and wrong twice. The
    open is built in America/New_York and converted, so the transition is
    handled by the timezone database rather than by arithmetic: 14:30 UTC in
    January (EST), 13:30 UTC in June (EDT).
    """
    cal = _cal().for_venue("ibkr")
    january = cal.opens_on(dt.date(2026, 1, 15))
    june = cal.opens_on(dt.date(2026, 6, 15))

    assert january.hour == 14 and january.minute == 30
    assert june.hour == 13 and june.minute == 30
    assert (january - june).total_seconds() % 86400 == 3600, (
        "the two opens differ by exactly one hour — if they do not, a fixed "
        "offset has crept in"
    )


def test_the_pipeline_resolves_the_session_per_venue_not_globally():
    """J1-3's hazard. One venue being open does not make another open, and a
    single flag is wrong for at least one of them for most of the day."""
    from adaptive_apex.compliance.universe import InstrumentSpec
    from adaptive_apex.runtime.pipeline import RuntimePipeline
    from adaptive_apex.scenarios.apex_harness import _instrument, _market_event

    sunday = "2026-08-02T03:00:00Z"
    p = RuntimePipeline(screening_as_of=dt.date(2026, 8, 6))

    crypto = p.process_market_event(
        instrument=_instrument(),
        market_event=_market_event(ts=sunday))
    equity = p.process_market_event(
        instrument=InstrumentSpec(symbol="ISUS", asset_class="equity",
                                  instrument_type="etf", venue="ibkr",
                                  sharia_approved=True),
        market_event=_market_event(ts=sunday, symbol="ISUS", venue="ibkr"))

    assert crypto.session_state == "OPEN"
    assert equity.session_state == "CLOSED"


def test_every_result_carries_the_session_state():
    """Present on ordinary results too, so a reader can tell which session a
    decision was made in without reconstructing it from the timestamp."""
    from adaptive_apex.runtime.pipeline import RuntimePipeline
    from adaptive_apex.scenarios.apex_harness import _instrument, _market_event

    r = RuntimePipeline().process_market_event(
        instrument=_instrument(), market_event=_market_event())
    assert r.session_state == "OPEN"
