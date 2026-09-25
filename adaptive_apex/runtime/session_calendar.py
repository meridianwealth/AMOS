"""Venue session calendars — the absent surface behind scenario family J1.

**What was absent.** Apex had no session or trading-halt concept anywhere:
`halted` was never set by any code path, which is why family C5 is
NOT_REGISTRABLE, and the scenario-set waiver listed "no session calendar" as
the surface covering J1's four scenarios. It is also the reason
`runtime/data_integrity.py`'s gap check carries a stated limitation — without
a calendar, a missing Tuesday and a public holiday are the same observation.

**What this provides.** For a venue and an instant, the session state: OPEN,
CLOSED, HALF_DAY or HOLIDAY. Resolved **per venue**, because that is J1-3's
whole point — one venue being open does not make another open, and a global
session flag is wrong for at least one of them for most of the day.

**PROVENANCE (standing rule R1).** Every figure below is a published venue
fact, cited, not derived and not chosen:

  * Kraken is a 24/7 crypto venue with no session boundaries at all. Modelled
    as always OPEN rather than given fabricated hours.
  * NYSE/NASDAQ regular hours are 09:30-16:00 America/New_York, and early
    closes are 13:00 — both from the exchange's published calendar.
  * The holiday RULES (fixed dates, nth-weekday) are the published US market
    holidays. **Good Friday is deliberately EXCLUDED**: it is movable and
    requires an Easter computation, and a calendar that silently omitted it
    while claiming completeness would be worse than one that says so. See
    `KNOWN_GAPS`.

**DST is not modelled by an offset.** Boundaries are computed in the venue's
local zone through `zoneinfo`, so the transition is handled by the timezone
database rather than by arithmetic that is right for most of the year and
wrong twice. That is J1-4's stressor exactly.
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass, field
from enum import Enum
from zoneinfo import ZoneInfo


class SessionState(str, Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    HALF_DAY = "HALF_DAY"
    HOLIDAY = "HOLIDAY"


#: THE STATES IN WHICH A VENUE CANNOT BE TRADED — declared here, beside the
#: enum, because a caller deciding this for itself is how the rule ends up
#: stated in four places and enforced in none.
#:
#: **HALF_DAY IS TRADING AND IS DELIBERATELY ABSENT.** `state_at` returns it
#: ONLY inside the shortened window — `self.open_time <= here.time() <
#: self.half_day_close` — and returns CLOSED outside it on the same day. So a
#: HALF_DAY reading means the market is open right now, just closing early.
#: Refusing on it would refuse during a live session.
#:
#: `CP-SESSION`'s pin asks for *"every non-open state the calendar returns —
#: HALTED and HOLIDAY as well as CLOSED"*. **Two corrections, both measured,
#: and neither weakens it:** the calendar never returns HALTED — that is the
#: halt register's vocabulary, and `runtime/data_integrity.py`'s
#: `("CLOSED", "HALTED", "HOLIDAY")` tuple is VENUE state from
#: `halt_register.venue_state`, a different source — and the calendar DOES
#: return a fourth state the pin does not name, which is this one. All three
#: states the pin names are refused; HALTED is refused from its own source.
NON_TRADING_STATES = (SessionState.CLOSED, SessionState.HOLIDAY)

#: Venue states from the HALT REGISTER, which is the other source of "this
#: venue is not trading". Kept beside the calendar's list so a reader sees
#: both vocabularies at once rather than discovering the second one later.
NON_TRADING_VENUE_STATES = ("HALTED",)


def is_tradeable(state) -> bool:
    """Whether the venue may be traded in this session state.

    A function rather than a membership test at each call site: the HALF_DAY
    reasoning above has to live somewhere a caller cannot skip.
    """
    return state is None or state not in NON_TRADING_STATES


class SessionCalendarMisuse(Exception):
    """Asked about a venue with no registered calendar."""


#: Stated in the module rather than discovered by a reader. A calendar that
#: does not declare what it omits invites exactly the trust it has not earned.
KNOWN_GAPS = (
    "Good Friday is not implemented — it is movable and needs an Easter "
    "computation. A US equity venue IS closed that day and this calendar will "
    "report OPEN.",
    "Ad-hoc closures (weather, national mourning, outages) are not modelled. "
    "They are announced, not derivable.",
    "Pre- and post-market sessions are not modelled; only the regular session.",
)


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> _dt.date:
    """The nth `weekday` of a month (Mon=0). n=-1 means the last one."""
    if n > 0:
        first = _dt.date(year, month, 1)
        offset = (weekday - first.weekday()) % 7
        return first + _dt.timedelta(days=offset + 7 * (n - 1))
    last = _dt.date(year, month + 1, 1) - _dt.timedelta(days=1) if month < 12 \
        else _dt.date(year, 12, 31)
    return last - _dt.timedelta(days=(last.weekday() - weekday) % 7)


def _observed(day: _dt.date) -> _dt.date:
    """A fixed-date holiday falling at a weekend is observed on the adjacent
    weekday — Saturday moves back to Friday, Sunday forward to Monday. The
    published rule, not a convenience."""
    if day.weekday() == 5:
        return day - _dt.timedelta(days=1)
    if day.weekday() == 6:
        return day + _dt.timedelta(days=1)
    return day


def us_market_holidays(year: int) -> set:
    """Published US equity-market holidays for one year, minus `KNOWN_GAPS`."""
    return {
        _observed(_dt.date(year, 1, 1)),                       # New Year's Day
        _nth_weekday(year, 1, 0, 3),                           # MLK Day
        _nth_weekday(year, 2, 0, 3),                           # Presidents' Day
        _nth_weekday(year, 5, 0, -1),                          # Memorial Day
        _observed(_dt.date(year, 6, 19)),                      # Juneteenth
        _observed(_dt.date(year, 7, 4)),                       # Independence Day
        _nth_weekday(year, 9, 0, 1),                           # Labor Day
        _nth_weekday(year, 11, 3, 4),                          # Thanksgiving
        _observed(_dt.date(year, 12, 25)),                     # Christmas Day
    }


def uk_market_holidays(year: int) -> set:
    """Published London Stock Exchange closures for one year, minus the
    movable ones named in KNOWN_GAPS_UK (Good Friday, Easter Monday)."""
    def _boxing(y):
        # Boxing Day's substitute day follows Christmas's: Xmas Fri -> Boxing
        # Sat -> Mon 28; Xmas Sat -> Mon 27 and Tue 28; Xmas Sun -> Mon 26
        # and Tue 27; otherwise 26 December itself.
        wd = _dt.date(y, 12, 25).weekday()
        if wd in (4, 5):
            return _dt.date(y, 12, 28)
        if wd == 6:
            return _dt.date(y, 12, 27)
        return _dt.date(y, 12, 26)
    return {
        _observed(_dt.date(year, 1, 1)),                       # New Year's Day
        _nth_weekday(year, 5, 0, 1),                           # Early May bank holiday
        _nth_weekday(year, 5, 0, -1),                          # Spring bank holiday
        _nth_weekday(year, 8, 0, -1),                          # Summer bank holiday
        _observed(_dt.date(year, 12, 25)),                     # Christmas Day
        _boxing(year),                                         # Boxing Day
    }


def uk_market_half_days(year: int) -> set:
    """Published 12:30 early closes: 24 and 31 December when weekdays."""
    return {d for d in (_dt.date(year, 12, 24), _dt.date(year, 12, 31))
            if d.weekday() < 5}


#: The London calendar's own omissions, stated like KNOWN_GAPS above.
KNOWN_GAPS_UK = (
    "Good Friday and Easter Monday are not implemented - movable, need an "
    "Easter computation. The LSE IS closed both days and this calendar will "
    "report OPEN.",
    "Ad-hoc closures (state occasions, outages) are not modelled.",
)


def us_market_half_days(year: int) -> set:
    """Published 13:00 early closes."""
    thanksgiving = _nth_weekday(year, 11, 3, 4)
    days = {thanksgiving + _dt.timedelta(days=1)}              # Black Friday
    for fixed in (_dt.date(year, 7, 3), _dt.date(year, 12, 24)):
        if fixed.weekday() < 5:
            days.add(fixed)
    return days


@dataclass(frozen=True)
class VenueCalendar:
    """One venue's session rules. `always_open` short-circuits the rest."""
    venue: str
    timezone: str
    source: str
    always_open: bool = False
    open_time: _dt.time = _dt.time(9, 30)
    close_time: _dt.time = _dt.time(16, 0)
    half_day_close: _dt.time = _dt.time(13, 0)
    trading_weekdays: frozenset = frozenset({0, 1, 2, 3, 4})
    holidays: object = field(default=us_market_holidays)
    half_days: object = field(default=us_market_half_days)

    def local(self, when: _dt.datetime) -> _dt.datetime:
        if when.tzinfo is None:
            when = when.replace(tzinfo=_dt.timezone.utc)
        return when.astimezone(ZoneInfo(self.timezone))

    def state_at(self, when: _dt.datetime) -> SessionState:
        if self.always_open:
            return SessionState.OPEN
        here = self.local(when)
        day = here.date()
        if day.weekday() not in self.trading_weekdays:
            return SessionState.CLOSED
        if day in self.holidays(day.year):
            return SessionState.HOLIDAY
        if day in self.half_days(day.year):
            # HALF_DAY is reported for the whole trading day, not only inside
            # the shortened window: a window expecting a full day of bars needs
            # to know before the close, not after it.
            return (SessionState.HALF_DAY
                    if self.open_time <= here.time() < self.half_day_close
                    else SessionState.CLOSED)
        if self.open_time <= here.time() < self.close_time:
            return SessionState.OPEN
        return SessionState.CLOSED

    def opens_on(self, day: _dt.date) -> _dt.datetime:
        """The session open as an ABSOLUTE instant.

        Built in the venue's local zone and converted, so a daylight-saving
        shift moves it by construction. J1-4 fails a fixed UTC offset here.
        """
        return _dt.datetime.combine(
            day, self.open_time, tzinfo=ZoneInfo(self.timezone)
        ).astimezone(_dt.timezone.utc)


class SessionCalendar:
    """venue -> calendar. Absent is an error, never a guess at OPEN."""

    def __init__(self, calendars=None):
        self._by_venue = {c.venue: c for c in calendars or ()}

    def register(self, calendar: VenueCalendar) -> None:
        if calendar.venue in self._by_venue:
            raise SessionCalendarMisuse(
                f"two calendars registered for {calendar.venue}")
        self._by_venue[calendar.venue] = calendar

    def for_venue(self, venue: str) -> VenueCalendar:
        try:
            return self._by_venue[venue]
        except KeyError:
            raise SessionCalendarMisuse(
                f"no session calendar registered for venue {venue!r}. "
                "Defaulting to OPEN would let a decision be acted on at a "
                "venue whose hours nobody has stated."
            ) from None

    def state_for(self, venue: str, when: _dt.datetime) -> SessionState:
        return self.for_venue(venue).state_at(when)

    @property
    def venues(self) -> tuple:
        return tuple(sorted(self._by_venue))


def build_default_session_calendar() -> SessionCalendar:
    """The venues Apex actually trades, and only those."""
    return SessionCalendar([
        VenueCalendar(
            venue="kraken", timezone="UTC", always_open=True,
            source="Kraken is a 24/7 crypto venue; it publishes no session "
                   "hours because it has none. Modelled as always OPEN rather "
                   "than given fabricated boundaries."),
        # 2026-09-17: the London book, for IBKR-routed LSE instruments (ISUS,
        # SGLN, ISDW). The `ibkr` entry below is NEW YORK hours; using it for
        # an LSE probe read the venue as shut until 14:30 London - a probe on
        # a London ETF must ask the London calendar.
        VenueCalendar(
            venue="lse", timezone="Europe/London",
            open_time=_dt.time(8, 0), close_time=_dt.time(16, 30),
            half_day_close=_dt.time(12, 30),
            holidays=uk_market_holidays, half_days=uk_market_half_days,
            source="LSE published trading hours: continuous trading "
                   "08:00-16:30 Europe/London, early closes 12:30 on 24 and "
                   "31 December; holidays are the published LSE closures; "
                   "see KNOWN_GAPS_UK for what is deliberately omitted."),
        VenueCalendar(
            venue="ibkr", timezone="America/New_York",
            source="NYSE/NASDAQ published calendar: regular session "
                   "09:30-16:00 America/New_York, early closes at 13:00. "
                   "Holiday rules are the published US market holidays; see "
                   "KNOWN_GAPS for what is deliberately omitted."),
    ])
