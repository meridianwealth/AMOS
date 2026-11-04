"""Which trading DAY an intraday bar belongs to, when it really closed, and
which bars a session-timed rule decides on (CL-517, F131).

THE GAP, NAMED BEFORE THE BUILD (R3)
====================================
The creation loop hunts five bar sizes (`remedy_routes.HUNTED_INTERVALS`), and
every family it runs is a daily rule applied to whatever bars it is handed.
No rule could ask "is this the session's first half-hour?" or "is this the
bar before the close?", because nothing said which trading day a bar belongs
to or when it closed:

* a cached bar is keyed by a STAMP, and what the stamp means depends on the
  vendor. Binance's is the kline's open (`market_data.get_bars`, index 0,
  "Open time"). EODHD's 15m bar is every third 5-minute bar BY POSITION
  (`market_data._eodhd_intraday`: ``series = series[k - 1::k]``), stamped
  with that 5-minute bar's start, so it closes 5 minutes after its stamp, not
  15. Its phase moves at every gap: measured 2026-11-03, SPY's 15m stamps sit
  on all twelve 5-minute offsets (about 3,300 to 4,050 each) and EURUSD's
  likewise. The 4h and 8h bars of both vendors are every fourth or eighth 1h
  bar by position, so they close one hour after their stamp.
* a session venue's 1h bar that starts at 15:30 New York closes at 16:00,
  the session's end, not at 16:30.
* the trading day itself is a venue fact: the exchange's session
  (`runtime/session_calendar.py`, which already carries the hours, the
  holidays and the half days), the ruled 17:00 New York day for spot FX
  (`series/fx_day.py`, addendum 768) and the UTC day for crypto
  (`series/series_clock.anchor_close_utc`).

WHAT THIS MODULE IS
===================
1. `close_instant` — when a cached bar CLOSED, from its stamp, by its
   vendor's convention, capped at the session's end on a session venue.
2. `SessionClock` — the trading day of an instant and that day's
   (open, close), read from the owners above and never restated.
3. `decision_roles` — for one series and one session-timed rule's windows,
   which bars are ENTRY decisions (the last bar closing at or before
   ``close - hold``, within one bar of it), which are inside the HOLD, and
   for each entry the bars its signal reads (the first window's end, the
   previous day's last bar, the start of the window before the hold). Every
   role is a function of the bar's own close instant and the calendar, and
   every bar a signal reads closes at or before the entry: CAUSAL by
   construction, and the gate checks it at every decision bar.

WHAT IT DOES THAT NO CHECK REQUIRES
===================================
It places EVERY bar of every hunted interval on its venue's day, including
the phase-drifting EODHD bars, rather than refusing the files a clock-aligned
rule would need; it names, per day, why a signal could not be read
(`HELD_*`); and its close instants are what the judge's fill plan needs for
any sub-day bar (`fill_convention.plan_fills` reads them).

R1 PROVENANCE
=============
* The vendor conventions are READ from `market_data` (the code quoted above)
  and measured on the cache (research/R-CL517-intraday-horizon.md section 1).
* `BAR_STEP` is each hunted interval's nominal length: definitional.
* A window point is matched within ONE nominal bar (``(T - step, T]``): chosen
  a priori. A positional 15m series has no bar on the clock, and a match
  tighter than one bar would hold most days; one bar is the coarsest match
  that still names a unique bar.

DETERMINISM: no clock is read; every instant is a parameter or a stamp.
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

UTC = _dt.timezone.utc

VERSION = "intraday-session-1"

SESSION = "session"
CONTINUOUS = "continuous"

#: The nominal length of each hunted intraday bar.
BAR_STEP = {"15m": _dt.timedelta(minutes=15), "1h": _dt.timedelta(hours=1),
            "4h": _dt.timedelta(hours=4), "8h": _dt.timedelta(hours=8)}

#: How long after its STAMP a cached bar closes, per vendor and interval —
#: read from `data_vendors/market_data.py`, never assumed.
#:   binance: the stamp is the kline's open; 15m and 1h are native, 4h and 8h
#:     are the last 1h bar of each clock slot (`series/clock_bars.py`, CL-518).
#:   eodhd: 15m is the last NATIVE 5m bar of each clock slot, stamped with that
#:     5m bar's start; 1h is native; 4h and 8h are clock cuts of 1h. A 15m file
#:     fetched before CL-518 is still every third 5m bar, and these offsets hold
#:     of it too: its sidecar has no `cut` key until it is next fetched.
CLOSE_AFTER_STAMP = {
    "binance": {"15m": _dt.timedelta(minutes=15), "1h": _dt.timedelta(hours=1),
                "4h": _dt.timedelta(hours=1), "8h": _dt.timedelta(hours=1)},
    "eodhd": {"15m": _dt.timedelta(minutes=5), "1h": _dt.timedelta(hours=1),
              "4h": _dt.timedelta(hours=1), "8h": _dt.timedelta(hours=1)},
}

#: Why a session-timed signal was not read on a day (a record's words).
HELD_NO_OPEN_BAR = "no bar closes within one bar before the first window's end"
HELD_NO_PREV_CLOSE = "no bar of the previous trading day closes at its close"
HELD_NO_ENTRY_BAR = "no bar closes within one bar before the hold starts"
HELD_NO_CONFIRM_BAR = "no bar closes within one bar before the confirming window starts"


class IntradaySessionMisuse(ValueError):
    """The question cannot be asked as posed."""


def vendor_of(symbol: str) -> str:
    """The intraday vendor `market_data.get_bars` uses: Binance for `.CC`,
    EODHD for everything else (the same branch `get_bars` takes)."""
    return "binance" if symbol.upper().endswith(".CC") else "eodhd"


def parse_stamp(stamp: str) -> _dt.datetime:
    """A cache stamp ('YYYY-MM-DD HH:MM', UTC) as an aware instant."""
    return _dt.datetime.strptime(stamp[:16], "%Y-%m-%d %H:%M").replace(tzinfo=UTC)


class SessionClock:
    """One symbol's trading days, from the estate's owners.

    * a suffix `bar_completeness.EQUITY_SUFFIX_VENUE` maps: that venue's
      `session_calendar` calendar — the day is the local date, open at
      `open_time`, closed at `close_time` (`half_day_close` on a half day);
      a weekend or holiday is no trading day;
    * `.FOREX`: `series/fx_day` — 17:00 New York to 17:00 New York, Monday
      to Friday (addendum 768);
    * `.CC`: the UTC day (`series_clock.anchor_close_utc`).
    Any other suffix has NO clock: `kind` is None and every question reads
    None, so a session-timed rule never guesses a venue's hours."""

    def __init__(self, symbol: str, calendar=None):
        from adaptive_apex.data_vendors.bar_completeness import EQUITY_SUFFIX_VENUE
        self.symbol = symbol
        self.venue = None
        self.kind: Optional[str] = None
        self._venue_cal = None
        up = symbol.upper()
        if up.endswith(".FOREX"):
            self.kind, self.venue = CONTINUOUS, "fx"
        elif up.endswith(".CC"):
            self.kind, self.venue = CONTINUOUS, "utc_day"
        else:
            for suf, venue in EQUITY_SUFFIX_VENUE.items():
                if symbol.endswith(suf):
                    if calendar is None:
                        calendar = _default_calendar()
                    self._venue_cal = calendar.for_venue(venue)
                    self.kind, self.venue = SESSION, venue
                    break
        self._bounds: Dict[_dt.date, Optional[Tuple[_dt.datetime, _dt.datetime]]] = {}

    def bounds(self, day: _dt.date) -> Optional[Tuple[_dt.datetime, _dt.datetime]]:
        """(open, close) of trading day `day` in UTC, or None (no trading)."""
        if day in self._bounds:
            return self._bounds[day]
        out = None
        if self.kind == SESSION:
            v = self._venue_cal
            if (day.weekday() in v.trading_weekdays
                    and day not in v.holidays(day.year)):
                from zoneinfo import ZoneInfo
                tz = ZoneInfo(v.timezone)
                end = (v.half_day_close if day in v.half_days(day.year)
                       else v.close_time)
                o = _dt.datetime.combine(day, v.open_time, tzinfo=tz).astimezone(UTC)
                c = _dt.datetime.combine(day, end, tzinfo=tz).astimezone(UTC)
                out = (o, c)
        elif self.venue == "fx":
            from adaptive_apex.series import fx_day
            if day.weekday() in fx_day.TRADING_WEEKDAYS:
                out = fx_day.bounds_utc(day)
        elif self.venue == "utc_day":
            o = _dt.datetime.combine(day, _dt.time(0), UTC)
            out = (o, o + _dt.timedelta(days=1))
        self._bounds[day] = out
        return out

    def day_of(self, t: _dt.datetime) -> Optional[_dt.date]:
        """The trading day whose (open, close] holds `t` (a bar CLOSE instant),
        or None: outside every session, or no clock."""
        if self.kind is None:
            return None
        base = t.astimezone(UTC).date()
        for day in (base, base + _dt.timedelta(days=1), base - _dt.timedelta(days=1)):
            b = self.bounds(day)
            if b is not None and b[0] < t <= b[1]:
                return day
        return None


_CAL: Dict[str, object] = {}


def _default_calendar():
    cal = _CAL.get("cal")
    if cal is None:
        from adaptive_apex.runtime.session_calendar import build_default_session_calendar
        cal = _CAL["cal"] = build_default_session_calendar()
    return cal


def close_instant(symbol: str, interval: str, stamp: str,
                  clock: Optional[SessionClock] = None) -> _dt.datetime:
    """When the cached bar stamped `stamp` CLOSED, in UTC.

    The stamp plus the vendor's close-after-stamp for this interval
    (`CLOSE_AFTER_STAMP`); on a SESSION venue, capped at the close of the
    session the bar's start lies in (a 1h bar starting 15:30 New York closes
    at 16:00)."""
    if interval not in BAR_STEP:
        raise IntradaySessionMisuse(f"not an intraday interval: {interval!r}")
    start = parse_stamp(stamp)
    t = start + CLOSE_AFTER_STAMP[vendor_of(symbol)][interval]
    if clock is not None and clock.kind == SESSION:
        b = clock.bounds(start.date()) or clock.bounds(
            start.astimezone(UTC).date())
        if b is not None and b[0] <= start < b[1] and t > b[1]:
            t = b[1]
    return t


ENTRY = "entry"
HOLD = "hold"


@dataclass(frozen=True)
class EntryRefs:
    """What an entry decision's signal reads: bar indices, each closing at or
    before the entry bar (never after it)."""
    day: _dt.date
    open_end: Optional[int]       # the last bar closing within one bar before open + window
    prev_close: Optional[int]     # the previous trading day's bar at its close
    confirm_start: Optional[int]  # the bar at the start of the window before the hold
    held: str = ""                # why the signal cannot be read ("" = readable)


@dataclass(frozen=True)
class Roles:
    """Per bar index: ENTRY, HOLD or absent (no position may be held)."""
    role: Dict[int, str]
    entries: Dict[int, EntryRefs]
    close_at: Tuple[Optional[_dt.datetime], ...]
    days: Tuple[Optional[_dt.date], ...]
    held_days: Dict[str, int] = field(default_factory=dict)


def decision_roles(symbol: str, interval: str, stamps: Sequence[str], *,
                   open_min: int, hold_min: int, confirm_min: int = 30,
                   clock: Optional[SessionClock] = None) -> Roles:
    """The decision structure of a session-timed rule on one series.

    For each trading day D with bounds (o, c), and `step` the interval's
    nominal length:
      * ENTRY: the last bar e of D with ``c - hold - step < t_e <= c - hold``;
      * HOLD, on a CONTINUOUS venue: every bar i of D with ``t_e < t_i`` and
        ``t_i + step <= c`` — the exit is decided on the day's final bar, so a
        delay L holds [c - hold + L, c + L], the published window shifted by
        the delay (amendment 1, A1: the first form held a quarter-hour);
      * HOLD, on a SESSION venue: every bar i of D with ``t_e < t_i`` and
        ``t_i + 2 step <= c`` — it must be flat before the close, and the
        published exit AT the close is a closing-auction order, CL-479's open
        question, which this module does not adopt. The bars whose SECOND
        successor still closes inside the session. So
        the first bar NOT in the hold is one whose successor is the session's
        last bar, and a position decided flat there is filled inside that last
        bar on any convention that fills a decision inside the next bar. The
        bound is two steps, not one, because a positional series' last bar
        can close up to one step before the session does (a 15m series whose
        bars close at 15:20, 15:35 and 15:50 New York: deciding flat at 15:50
        would fill on the next MORNING's first bar);
      * the entry's signal reads: the last bar j of D with
        ``o + open - step < t_j <= o + open`` (the first window's end); the
        last bar k of the most recent earlier day D' with bars, with
        ``c' - step < t_k <= c'`` (that day's close); and for the confirming
        window, the last bar m of D with ``c - hold - confirm - step < t_m <=
        c - hold - confirm``.
    A hold shorter than two bars is refused (the decision after the entry
    would already be the exit)."""
    if interval not in BAR_STEP:
        raise IntradaySessionMisuse(f"not an intraday interval: {interval!r}")
    step = BAR_STEP[interval]
    hold = _dt.timedelta(minutes=int(hold_min))
    opn = _dt.timedelta(minutes=int(open_min))
    conf = _dt.timedelta(minutes=int(confirm_min))
    if hold < 2 * step:
        raise IntradaySessionMisuse(
            f"a {hold_min}-minute hold is shorter than two {interval} bars")
    clock = clock or SessionClock(symbol)
    n = len(stamps)
    close_at: List[Optional[_dt.datetime]] = []
    days: List[Optional[_dt.date]] = []
    if clock.kind is None:
        return Roles({}, {}, tuple([None] * n), tuple([None] * n),
                     {"no session clock for this symbol": 1})
    for s in stamps:
        t = close_instant(symbol, interval, s, clock)
        close_at.append(t)
        days.append(clock.day_of(t))
    by_day: Dict[_dt.date, List[int]] = {}
    for i, d in enumerate(days):
        if d is not None:
            by_day.setdefault(d, []).append(i)
    role: Dict[int, str] = {}
    entries: Dict[int, EntryRefs] = {}
    held: Dict[str, int] = {}
    prev_day: Optional[_dt.date] = None

    def _last_within(idx, lo, hi):
        got = None
        for i in idx:
            t = close_at[i]
            if lo < t <= hi:
                got = i
            elif t > hi:
                break
        return got

    for d in sorted(by_day):
        idx = by_day[d]
        o, c = clock.bounds(d)
        e = _last_within(idx, c - hold - step, c - hold)
        if e is None:
            held[HELD_NO_ENTRY_BAR] = held.get(HELD_NO_ENTRY_BAR, 0) + 1
            prev_day = d
            continue
        j = _last_within([i for i in idx if i <= e], o + opn - step, o + opn)
        k = None
        if prev_day is not None:
            po, pc = clock.bounds(prev_day)
            k = _last_within(by_day[prev_day], pc - step, pc)
        m = _last_within([i for i in idx if i <= e],
                         c - hold - conf - step, c - hold - conf)
        why = ("" if j is not None and k is not None else
               HELD_NO_OPEN_BAR if j is None else HELD_NO_PREV_CLOSE)
        if why:
            held[why] = held.get(why, 0) + 1
        entries[e] = EntryRefs(day=d, open_end=j, prev_close=k,
                               confirm_start=m, held=why)
        role[e] = ENTRY
        reach = c - (2 * step if clock.kind == SESSION else step)
        for i in idx:
            if i > e and close_at[i] <= reach:
                role[i] = HOLD
        prev_day = d
    return Roles(role, entries, tuple(close_at), tuple(days), held)


# A small memo of the TIME structure only (roles depend on stamps and the
# calendar, never on prices). Keyed on the symbol, the interval, the windows,
# the length and three stamps, so a prefix of a series (a causality check, a
# warm-up cut) is a different key: never `id()` (fault CL-297).
_ROLES: Dict[tuple, Roles] = {}
_ROLES_MAX = 16


def roles_for(symbol: str, interval: str, series: Sequence[Tuple[str, float]], *,
              open_min: int, hold_min: int, confirm_min: int = 30) -> Roles:
    n = len(series)
    key = (symbol, interval, int(open_min), int(hold_min), int(confirm_min), n,
           series[0][0] if n else "", series[n // 2][0] if n else "",
           series[-1][0] if n else "")
    got = _ROLES.get(key)
    if got is None:
        got = decision_roles(symbol, interval, [s for s, _ in series],
                             open_min=open_min, hold_min=hold_min,
                             confirm_min=confirm_min)
        if len(_ROLES) >= _ROLES_MAX:
            _ROLES.pop(next(iter(_ROLES)))
        _ROLES[key] = got
    return got
