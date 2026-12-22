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
    "F14 / CL-1517: holiday rules are DATED only where the first year falls in "
    "the estate's history (MLK Day from 1998, Juneteenth from 2022; "
    "HOLIDAY_RULE_YEARS). Earlier forms are not modelled: Washington's "
    "Birthday and Memorial Day on fixed dates before 1971, and any year before "
    "1971 generally. Past one-off closures (11-14 September 2001, 29-30 "
    "October 2012, days of mourning) are not modelled either: no bar is dated "
    "on them, so no reader deletes a session for their absence.",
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


#: F14 / CL-1517 (session A5, 2026-12-22): EACH HOLIDAY RULE IS IN FORCE FROM
#: A YEAR. Before this table the calendar answered every past year with today's
#: rules, so `forward_series.off_session` read 17,806 real US sessions (every
#: pre-2022 Juneteenth, every pre-1998 MLK Day), 40 pre-2008 TSX Family Days
#: and five moved UK bank holidays as closed (research/R-CL1517-dated-holidays.md,
#: census research/data/R-CL1517/). key -> (first year, last year or None,
#: source). A year BEFORE a rule's first year does not get the rule: the
#: calendar then reads the day OPEN, which can never delete a traded session.
#: Only rules whose first year falls inside the estate's history (daily caches
#: from 1990) are dated; the rest are stated in KNOWN_GAPS as undated.
HOLIDAY_RULE_YEARS = {
    "us.mlk": (1998, None, "FINRA Notice 97-93: exchanges 'will be closed on Monday, January 19, 1998'; 96-90: open 20 January 1997 (https://www.finra.org/rules-guidance/notices/97-93)"),
    "us.juneteenth": (2022, None, "NYSE Rule 7.2 amended to add Juneteenth, SR-NYSE-2021-54, operative on filing 2021-09-30 (https://www.govinfo.gov/content/pkg/FR-2021-10-05/html/2021-21742.htm)"),
    "uk.early_may": (1978, None, "Hansard written answer 28 July 1977: 'will be taken on Monday 1st May in 1978' (https://api.parliament.uk/historic-hansard/written-answers/1977/jul/28/may-day)"),
    "tsx.family_day": (2008, None, "TSX Group release 30 October 2007: TSX 'will be closed for Family Day on Monday February 18, 2008' (reprint, https://mondovisione.com/news/tsx-group-closing-for-new-ontario-family-day-holiday-in-2008-2011124/)"),
}


def _in_force(key: str, year: int) -> bool:
    first, last, _source = HOLIDAY_RULE_YEARS[key]
    return year >= first and (last is None or year <= last)


#: The UK's proclaimed departures from the Banking and Financial Dealings Act
#: 1971 schedule, as dates the LSE was CLOSED: a moved bank holiday's new day,
#: and the one-off bank holidays. day -> (why, source).
UK_PROCLAIMED = {
    _dt.date(1995, 5, 8): ("Early May bank holiday moved from 1 May (VE Day 50th)", "https://api.parliament.uk/historic-hansard/written-answers/1994/jul/12/may-day-bank-holiday"),
    _dt.date(1999, 12, 31): ("Millennium bank holiday", "https://api.parliament.uk/historic-hansard/written_answers/1998/jun/03/millennium-bank-holiday"),
    _dt.date(2002, 6, 3): ("Golden Jubilee bank holiday", "https://www.thegazette.co.uk/notice/L-56043-1001"),
    _dt.date(2002, 6, 4): ("Spring bank holiday moved from 27 May", "https://www.thegazette.co.uk/notice/L-56043-1001"),
    _dt.date(2011, 4, 29): ("Royal Wedding bank holiday", "https://www.thegazette.co.uk/notice/L-59637-1268656"),
    _dt.date(2012, 6, 4): ("Spring bank holiday moved from 28 May", "https://www.thegazette.co.uk/notice/L-59806-1377705"),
    _dt.date(2012, 6, 5): ("Diamond Jubilee bank holiday", "https://www.thegazette.co.uk/notice/L-59806-1377705"),
    _dt.date(2020, 5, 8): ("Early May bank holiday moved from 4 May (VE Day 75th)", "https://www.gov.uk/government/news/2020-may-bank-holiday-will-be-moved-to-mark-75th-anniversary-of-ve-day"),
    _dt.date(2022, 6, 2): ("Spring bank holiday moved from 30 May", "https://www.gov.uk/bank-holidays.json"),
    _dt.date(2022, 6, 3): ("Platinum Jubilee bank holiday", "https://www.gov.uk/bank-holidays.json"),
    _dt.date(2022, 9, 19): ("State Funeral of Queen Elizabeth II", "https://www.gov.uk/bank-holidays.json"),
    _dt.date(2023, 5, 8): ("Coronation of King Charles III", "https://www.gov.uk/bank-holidays.json"),
}

#: The schedule days those proclamations DISPLACED: (year, rule) -> the day
#: the rule would have given, which the LSE traded.
UK_DISPLACED = {
    (1995, "early_may"): _dt.date(1995, 5, 1),
    (2002, "spring"): _dt.date(2002, 5, 27),
    (2012, "spring"): _dt.date(2012, 5, 28),
    (2020, "early_may"): _dt.date(2020, 5, 4),
    (2022, "spring"): _dt.date(2022, 5, 30),
}


def us_market_holidays(year: int) -> set:
    """Published US equity-market holidays for one year, minus `KNOWN_GAPS`.

    F14 / CL-1517: each rule as IN FORCE THAT YEAR (`HOLIDAY_RULE_YEARS`).
    New Year's Day on a Saturday closes no Friday: NYSE Rule 7.2's exception
    for a Friday that ends a yearly accounting period."""
    days = {
        _nth_weekday(year, 2, 0, 3),                           # Presidents' Day
        _nth_weekday(year, 5, 0, -1),                          # Memorial Day
        _observed(_dt.date(year, 7, 4)),                       # Independence Day
        _nth_weekday(year, 9, 0, 1),                           # Labor Day
        _nth_weekday(year, 11, 3, 4),                          # Thanksgiving
        _observed(_dt.date(year, 12, 25)),                     # Christmas Day
    }
    if _dt.date(year, 1, 1).weekday() != 5:
        days.add(_observed(_dt.date(year, 1, 1)))              # New Year's Day
    if _in_force("us.mlk", year):
        days.add(_nth_weekday(year, 1, 0, 3))                  # MLK Day
    if _in_force("us.juneteenth", year):
        days.add(_observed(_dt.date(year, 6, 19)))             # Juneteenth
    return days


def uk_market_holidays(year: int) -> set:
    """Published London Stock Exchange closures for one year, minus the
    movable ones named in KNOWN_GAPS_UK (Good Friday, Easter Monday).

    F14 / CL-1517: a weekend New Year's Day, Christmas or Boxing Day is
    substituted FORWARD to the next weekday (the 1971 Act's rule), never back
    to Friday as the US convention `_observed` does; the Early May bank holiday
    exists from `HOLIDAY_RULE_YEARS`' first year; a proclaimed move or one-off
    day (`UK_PROCLAIMED`) is a closure and the day it displaced
    (`UK_DISPLACED`) is not."""
    days = {
        _sub_monday(_dt.date(year, 1, 1)),                     # New Year's Day
        _nth_weekday(year, 8, 0, -1),                          # Summer bank holiday
        _xmas_substitute(year),                                # Christmas Day
        _boxing_substitute(year),                              # Boxing Day
    }
    if _in_force("uk.early_may", year) and (year, "early_may") not in UK_DISPLACED:
        days.add(_nth_weekday(year, 5, 0, 1))                  # Early May bank holiday
    if (year, "spring") not in UK_DISPLACED:
        days.add(_nth_weekday(year, 5, 0, -1))                 # Spring bank holiday
    days |= {d for d in UK_PROCLAIMED if d.year == year}
    return days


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
    "F43 / CL-1115: on an Early Close Day the closing auction runs 12:30 to "
    "*12:35 (crossing to ~12:40), but the daily bar's close reads "
    "closing_print_end (16:50) on every day, so a half-day bar is withheld "
    "until 16:50: late, never early.",
    "F14 / CL-1517: the Early May bank holiday is dated from 1978 "
    "(HOLIDAY_RULE_YEARS); moved and one-off bank holidays are the proclaimed "
    "ones in UK_PROCLAIMED / UK_DISPLACED from 1995. Earlier proclamations "
    "(1977, 1981) and years before 1974 (no New Year's Day bank holiday) are "
    "not modelled.",
)


def us_market_half_days(year: int) -> set:
    """Published 13:00 early closes."""
    thanksgiving = _nth_weekday(year, 11, 3, 4)
    days = {thanksgiving + _dt.timedelta(days=1)}              # Black Friday
    for fixed in (_dt.date(year, 7, 3), _dt.date(year, 12, 24)):
        if fixed.weekday() < 5:
            days.add(fixed)
    return days


def _no_days(year: int) -> set:
    return set()


def _sub_monday(day: _dt.date) -> _dt.date:
    """A holiday falling at a weekend moves to the following Monday."""
    if day.weekday() == 5:
        return day + _dt.timedelta(days=2)
    if day.weekday() == 6:
        return day + _dt.timedelta(days=1)
    return day


def _xmas_substitute(y: int) -> _dt.date:
    wd = _dt.date(y, 12, 25).weekday()
    if wd == 5:
        return _dt.date(y, 12, 27)
    if wd == 6:
        return _dt.date(y, 12, 26)
    return _dt.date(y, 12, 25)


def _boxing_substitute(y: int) -> _dt.date:
    """Boxing Day's substitute follows Christmas's, the rule
    `uk_market_holidays` already carries: both TSX and ASX close on Monday
    28 December 2026."""
    wd = _dt.date(y, 12, 25).weekday()
    if wd in (4, 5):
        return _dt.date(y, 12, 28)
    if wd == 6:
        return _dt.date(y, 12, 27)
    return _dt.date(y, 12, 26)


def tsx_holidays(year: int) -> set:
    """TSX's rule-based closures, minus Good Friday (KNOWN_GAPS_TSX). Checked
    against the exchange's own 2026 list: 1 Jan, 16 Feb, 18 May, 1 Jul,
    3 Aug, 7 Sep, 12 Oct, 25 Dec, 28 Dec (3 Apr, Good Friday, omitted)."""
    may25 = _dt.date(year, 5, 25)
    victoria = may25 - _dt.timedelta(days=(may25.weekday() % 7) or 7)
    days = {
        _sub_monday(_dt.date(year, 1, 1)),                     # New Year's Day
        victoria,                                              # Victoria Day
        _sub_monday(_dt.date(year, 7, 1)),                     # Canada Day
        _nth_weekday(year, 8, 0, 1),                           # Civic Holiday
        _nth_weekday(year, 9, 0, 1),                           # Labour Day
        _nth_weekday(year, 10, 0, 2),                          # Thanksgiving
        _xmas_substitute(year),                                # Christmas Day
        _boxing_substitute(year),                              # Boxing Day
    }
    if _in_force("tsx.family_day", year):                 # F14 / CL-1517
        days.add(_nth_weekday(year, 2, 0, 3))                  # Family Day
    return days


def tsx_half_days(year: int) -> set:
    """24 December, 13:00 close, when a weekday (TSX 2026 calendar:
    'Closing at 1:00 PM (TSX/TSXV)')."""
    d = _dt.date(year, 12, 24)
    return {d} if d.weekday() < 5 else set()


def asx_holidays(year: int) -> set:
    """ASX's rule-based closures, minus Good Friday and Easter Monday
    (KNOWN_GAPS_ASX). Checked against the exchange's own 2026 list: 1 Jan,
    26 Jan, 8 Jun, 25 Dec, 28 Dec (3 and 6 April omitted; 25 April 2026 is a
    Saturday and ASX lists no substitute)."""
    return {d for d in {
        _sub_monday(_dt.date(year, 1, 1)),                     # New Year's Day
        _sub_monday(_dt.date(year, 1, 26)),                    # Australia Day
        _dt.date(year, 4, 25),                                 # Anzac Day, no sub
        _nth_weekday(year, 6, 0, 2),                           # King's Birthday
        _xmas_substitute(year),                                # Christmas Day
        _boxing_substitute(year),                              # Boxing Day
    } if d.weekday() < 5}


def asx_half_days(year: int) -> set:
    """24 and 31 December when weekdays: 'Normal trading ceases at 14:10
    (Sydney time)' (ASX 2026 trading calendar)."""
    return {d for d in (_dt.date(year, 12, 24), _dt.date(year, 12, 31))
            if d.weekday() < 5}


def hkex_half_days(year: int) -> set:
    """Christmas Eve and New Year's Eve when weekdays (HKEX: 'There is no
    Extended Morning Session and Afternoon Session on the eves of Christmas,
    New Year and Lunar New Year'). Lunar New Year's Eve is a KNOWN GAP."""
    return {d for d in (_dt.date(year, 12, 24), _dt.date(year, 12, 31))
            if d.weekday() < 5}


KNOWN_GAPS_HKEX = (
    "Public holidays are NOT implemented: HKEX closes on Hong Kong's general "
    "holidays, several of them lunar and published year by year. This "
    "calendar reports OPEN on them.",
    "Lunar New Year's Eve half day is not implemented (lunar).",
    "Severe-weather closures (typhoon signal 8, black rainstorm) are announced, "
    "not derivable.",
)
KNOWN_GAPS_ASX = (
    "Good Friday and Easter Monday are not implemented (movable). ASX IS "
    "closed both days and this calendar will report OPEN.",
    "F14 / CL-1517: no rule is dated; the rules are applied to every year as "
    "stated for 2026 (the 1999-2015 census found no traded day they close).",
)
KNOWN_GAPS_TSX = (
    "Good Friday is not implemented (movable). TSX IS closed and this "
    "calendar will report OPEN.",
    "F14 / CL-1517: only Family Day is dated (from 2008, HOLIDAY_RULE_YEARS). "
    "The other rules are applied to every year as stated for 2026.",
)
KNOWN_GAPS_KRX = (
    "Public holidays are NOT implemented (several are lunar). This calendar "
    "reports OPEN on them; no daily bar is dated on a closed day, so a bar's "
    "completeness is unaffected.",
    "31 December (no trading) and the first trading day's 10:00 open are not "
    "implemented.",
    "The CSAT (college entrance exam) day, when the news reports the session "
    "shifted one hour later (C sources), is NOT implemented: RULED a known gap "
    "(CL-62, Hussain, ledger note fe8a297e). Our vendor's 1h bars show no "
    "trading after 16:00 KST on any CSAT day 2020-2026, and our fetches land "
    "after 16:30 KST (research/R-F43-trusted-prefix-residue.md Part 6, 3b).",
)
KNOWN_GAPS_FX = (
    "Spot FX has no venue: the session here is the New York 17:00 roll "
    "convention, not an exchange's rule. Holidays are not modelled; thin "
    "days (1 January, 25 December) read OPEN.",
    "The DAILY BAR's close is the vendor's convention, which EODHD does not "
    "document; it is registered at the LATEST candidate the estate's own "
    "measurement admits (00:00 UTC of the next day), provisional R-F14-1.",
)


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
    #: F14 / CL-72 (ruled, addendum 768). The fields below are what the
    #: exchanges' own pages say a single `close_time` cannot carry.
    #: `closing_print_end`: when the CLOSING PRICE is formed, if later than
    #: the end of continuous trading (HKEX's closing auction ends at random
    #: 16:08-16:10, ASX's CSPA 16:10-16:11, TSX's price-movement extension to
    #: 16:10). A daily bar is not complete before it; the state machine still
    #: reads `close_time`, because no order can be entered in that window.
    closing_print_end: object = None
    #: Intraday breaks as ((start, end), ...) local times: CLOSED inside.
    #: HKEX's 12:00-13:00 lunch break.
    breaks: tuple = ()
    #: The session for trading day D OPENS on D-1 at `open_time` (spot FX:
    #: the New York 17:00 roll opens the next value day).
    opens_previous_day: bool = False
    #: Where the DAILY BAR closes, if not at the session's own close: a
    #: (timezone, time, day_offset) triple. Used for spot FX, whose daily bar
    #: is a VENDOR convention rather than a venue fact (see the FX entry).
    daily_bar_close: object = None

    def local(self, when: _dt.datetime) -> _dt.datetime:
        if when.tzinfo is None:
            when = when.replace(tzinfo=_dt.timezone.utc)
        return when.astimezone(ZoneInfo(self.timezone))

    def state_at(self, when: _dt.datetime) -> SessionState:
        if self.always_open:
            return SessionState.OPEN
        here = self.local(when)
        day = here.date()
        if self.opens_previous_day:
            return self._overnight_state(here)
        for start, end in self.breaks:
            if (start <= here.time() < end
                    and day.weekday() in self.trading_weekdays
                    and day not in self.holidays(day.year)):
                return SessionState.CLOSED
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

    def _overnight_state(self, here: _dt.datetime) -> SessionState:
        """A session that opens on the previous day: trading day D runs from
        `open_time` on D-1 to `close_time` on D, local. D must be a trading
        weekday and not a holiday."""
        t = here.time()
        day = here.date() + (_dt.timedelta(days=1) if t >= self.open_time
                             else _dt.timedelta(0))
        if day.weekday() not in self.trading_weekdays:
            return SessionState.CLOSED
        if day in self.holidays(day.year):
            return SessionState.HOLIDAY
        if t >= self.open_time or t < self.close_time:
            return SessionState.OPEN
        return SessionState.CLOSED

    def bar_close_utc(self, day: _dt.date):
        """When the DAILY bar dated `day` is complete, as an absolute instant;
        None for an always-open venue (the UTC grid decides there).

        A declared vendor bar close wins; otherwise the closing print's end
        if the venue has one, else the session close. Built in the declared
        zone, so DST moves it by construction."""
        if self.always_open:
            return None
        if self.daily_bar_close is not None:
            tz, at, offset = self.daily_bar_close
            return _dt.datetime.combine(
                day + _dt.timedelta(days=int(offset)), at,
                tzinfo=ZoneInfo(tz)).astimezone(_dt.timezone.utc)
        at = self.closing_print_end or self.close_time
        return _dt.datetime.combine(
            day, at, tzinfo=ZoneInfo(self.timezone)).astimezone(
                _dt.timezone.utc)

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
    """The venues Apex trades, and (since F14, addendum 768) the venues whose
    daily bars the creation loop reads: a bar's completeness needs its
    venue's close whether or not the estate places orders there."""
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
            # F43 / CL-1115 (2026-12-11): the official close is the closing
            # auction's uncross, not the end of continuous trading. The bound
            # covers every published extension (research/R-CL1115-lse-
            # closing-auction.md).
            closing_print_end=_dt.time(16, 50),
            half_day_close=_dt.time(12, 30),
            holidays=uk_market_holidays, half_days=uk_market_half_days,
            source="LSE published trading hours: continuous trading "
                   "08:00-16:30 Europe/London, early closes 12:30 on 24 and "
                   "31 December; holidays are the published LSE closures; "
                   "see KNOWN_GAPS_UK for what is deliberately omitted. "
                   "Closing auction: LSEG 'Millennium Exchange & TRADEcho "
                   "Business Parameters' (as at 23 October 2026), Trading "
                   "Cycles: call 16:30 to '*16:35', Closing Price Crossing to "
                   "'~16:40', '* = subject to 30 second random periods and any "
                   "price or market order extensions', '~ = delayed by 5 "
                   "minutes if 1 extension or by 10 minutes if more than 1 "
                   "extension'; so the closing price is set before 16:50 "
                   "(Trading Service Breakdown, SETS and ETPs: PME 5 min, at "
                   "most 2; MOE 2 min, at most 1; random 30 s: latest uncross "
                   "16:49:00)."),
        VenueCalendar(
            venue="ibkr", timezone="America/New_York",
            source="NYSE/NASDAQ published calendar: regular session "
                   "09:30-16:00 America/New_York, early closes at 13:00. "
                   "Holiday rules are the published US market holidays; see "
                   "KNOWN_GAPS for what is deliberately omitted."),
        # F14 / CL-72, RULED by Hussain 2026-10-16 (ledger addendum 768):
        # register the venues whose daily bars read UNDETERMINED, each with
        # its primary source. The pages were read 2026-10-19.
        VenueCalendar(
            venue="hkex", timezone="Asia/Hong_Kong",
            open_time=_dt.time(9, 30), close_time=_dt.time(16, 0),
            closing_print_end=_dt.time(16, 10),
            breaks=((_dt.time(12, 0), _dt.time(13, 0)),),
            half_day_close=_dt.time(12, 0),
            holidays=_no_days, half_days=hkex_half_days,
            source="HKEX securities market trading hours (hkex.com.hk, "
                   "Trading Hours - Securities Market): morning 09:30-12:00, "
                   "lunch 12:00-13:00, afternoon 13:00-16:00, closing auction "
                   "from 16:00 to 'a random close between 4:08 p.m. and 4:10 "
                   "p.m.'; no afternoon on the eves of Christmas, New Year "
                   "and Lunar New Year. See KNOWN_GAPS_HKEX."),
        VenueCalendar(
            venue="asx", timezone="Australia/Sydney",
            open_time=_dt.time(10, 0), close_time=_dt.time(16, 0),
            closing_print_end=_dt.time(16, 11),
            half_day_close=_dt.time(14, 10),
            holidays=asx_holidays, half_days=asx_half_days,
            source="ASX cash market trading hours (asx.com.au): normal "
                   "trading from 09:59:45 (randomised) to 16:00:00 Sydney; "
                   "Closing Single Price Auction 16:10:00 (randomised 30 s) "
                   "to 16:11:00; 'Normal trading ceases at 14:10' on 24 and "
                   "31 December. See KNOWN_GAPS_ASX."),
        VenueCalendar(
            venue="tsx", timezone="America/Toronto",
            open_time=_dt.time(9, 30), close_time=_dt.time(16, 0),
            closing_print_end=_dt.time(16, 10),
            half_day_close=_dt.time(13, 0),
            holidays=tsx_holidays, half_days=tsx_half_days,
            source="TSX trading hours (tsx.com): continuous trading "
                   "09:30-16:00, Market on Close 15:50-16:00, Price Movement "
                   "Extension 16:00-16:10; 24 December 'Closing at 1:00 PM'. "
                   "See KNOWN_GAPS_TSX."),
        # F43 / CL-62, RULED (a) by Hussain 2026-11-19 (ledger note fe8a297e,
        # "recommendation takena and yes"): KRX at its published closing-
        # auction end plus its published random-end bound. The other suffixes
        # with no calendar (.SW .AS .PA .CO .XETRA) keep addendum 768's
        # UNDETERMINED withhold. Pages read 2026-11-19.
        VenueCalendar(
            venue="krx", timezone="Asia/Seoul",
            open_time=_dt.time(9, 0), close_time=_dt.time(15, 20),
            closing_print_end=_dt.time(15, 30, 30),
            holidays=_no_days, half_days=_no_days,
            source="KRX trading hours (global.krx.co.kr GLB0606010101T2): "
                   "'09:00~15:20 : Trading hours', '15:20~15:30 : Closing "
                   "auction'; GLB0602020202T6: 'Every periodic call auction "
                   "is closed at the random time that KRX decides within 30 "
                   "seconds from the closing point', so the closing price is "
                   "set by 15:30:30. See KNOWN_GAPS_KRX."),
        VenueCalendar(
            venue="fx", timezone="America/New_York",
            open_time=_dt.time(17, 0), close_time=_dt.time(17, 0),
            opens_previous_day=True,
            holidays=_no_days, half_days=_no_days,
            daily_bar_close=("UTC", _dt.time(0, 0), 1),
            source="Spot FX session: the New York 17:00 roll (FXCM: '5 PM "
                   "EST in New York is considered the beginning and end of "
                   "the Forex trading day'; CME, cited and not quoted). The "
                   "DAILY BAR closes at 00:00 UTC next day: EODHD documents "
                   "no cutoff, and on the estate's own 149 FX pairs the "
                   "nearest 1h close was 16:00 NY for 98, 17:00 NY for 23 and "
                   "UTC midnight for 21; the latest candidate is the one that "
                   "never trusts an open bar. Provisional R-F14-1. See "
                   "KNOWN_GAPS_FX."),
    ])
