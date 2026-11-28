"""What IS an FX day? — the ONE cutoff the estate's own FX candles are built at.

F14, the FX aligned daily-candle build (CL-327; approved by Hussain, ledger
addendum 797: *"this has to be kept modular and we've got to reseach and
break test while building"*). This module owns the cutoff and nothing else;
the builder (`series/fx_candle.py`), the vendor comparison
(`series/fx_vendor_compare.py`), the drift alert (`series/fx_drift.py`) and
the call budget (`data_vendors/fx_minute_budget.py`) each read it.

THE GAP (R3)
============
The vendor's FX daily candles do not end at one hour: measured on 149 pairs
(research/R-F14-vendor-fetch-and-time.md §3), the nearest 1h close to the
daily close is 16:00 New York for 98, 17:00 NY for 23 and 00:00 UTC for 21.
Two pairs dated the same day can therefore cover windows up to eight hours
apart, and every cross-pair reading (a cross's legs, a correlation, the
cross-asset panel, breadth) mixes them invisibly. R-F14-1 fixed WHEN a vendor
candle may be trusted; nothing fixed WHAT it contains.

THE CONVENTION (R1)
===================
Trading day D runs from 17:00 America/New_York on the previous calendar day
to 17:00 America/New_York on D. **RULED**: the 17:00 New York close is the FX
session Hussain ruled in ledger addendum 768. **SOURCED**: FXCM (B, a
broker): *"5 PM EST in New York is considered the beginning and end of the
Forex trading day"*; CME's FX futures roll their trade date in the 17:00-18:00
NY break (cited and not quoted). Built in the America/New_York zone through
`zoneinfo`, so the boundary is 21:00 UTC in US summer time and 22:00 UTC in
winter by construction; a fixed UTC offset is wrong for half the year (the
DST plant of `scripts/mc_f14_fx_candle.py`).

Days D are Monday to Friday. Sunday 17:00 NY opens Monday's day; a minute
stamped between Friday 17:00 NY and Sunday 17:00 NY belongs to NO trading day.
**Measured 2026-10-19, not assumed:** the vendor's 1-minute feed DOES quote
that gap (EURUSD 2026-03-07, a Saturday: 1,366 bars at about 2% of a weekday
minute's volume, 12 to 22 distinct closes per six hours), and the vendor's
DAILY series carries Saturday and Sunday rows built from it. Those quotes are
a thin weekend market, not the interbank session the ruling names, so they
make no candle here; the research note counts them.

OTHER CLOCKS, FOR COMPARISON ONLY
=================================
`Cutoff` is the clock as a value so the vendor comparison can build the SAME
minutes at the vendor's candidate clocks (16:00 NY, 00:00 UTC next day) and
find which one reproduces the vendor's own close. `CANONICAL` is the only one
a published candle is built at; `CANDIDATES` are pre-registered in
research/R-F14-fx-aligned-candle.md §1 and are never a store's convention.

DETERMINISM: no clock is read; every function takes its instant.
"""

from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass
from typing import Optional, Tuple
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
UTC = _dt.timezone.utc
CUTOFF_LOCAL = _dt.time(17, 0)
CONVENTION = "FX-NY1700"          #: the label every built candle carries
TRADING_WEEKDAYS = frozenset({0, 1, 2, 3, 4})

#: THE DST PLANT (scripts/mc_f14_fx_candle.py P1). When set to a number of
#: hours, every clock is read at that FIXED offset from UTC instead of in its
#: zone — the defect a hand-written "22:00 UTC" cutoff carries for the half of
#: the year New York is on daylight time. Never set outside the gate.
FIXED_OFFSET_PLANT: Optional[float] = None


@dataclass(frozen=True)
class Cutoff:
    """A daily close: local time `local` in zone `zone`, on calendar day D
    plus `day_shift` days. 17:00 NY is (NY, 17:00, 0); 00:00 UTC at the end
    of D is (UTC, 00:00, 1)."""
    label: str
    zone: _dt.tzinfo
    local: _dt.time
    day_shift: int = 0

    def _tz(self) -> _dt.tzinfo:
        if FIXED_OFFSET_PLANT is not None and self.zone is not UTC:
            return _dt.timezone(_dt.timedelta(hours=FIXED_OFFSET_PLANT))
        return self.zone

    def end_utc(self, day: _dt.date) -> _dt.datetime:
        """The instant trading day `day` closes on this clock."""
        d = day + _dt.timedelta(days=self.day_shift)
        return _dt.datetime.combine(d, self.local, tzinfo=self._tz()).astimezone(UTC)

    def start_utc(self, day: _dt.date) -> _dt.datetime:
        """The instant trading day `day` opens: this clock's close on the
        previous calendar day (a Monday opens on Sunday). Built in the zone,
        so a DST change between the two days moves only the side it falls on."""
        return self.end_utc(day - _dt.timedelta(days=1))


CANONICAL = Cutoff(CONVENTION, NY, CUTOFF_LOCAL, 0)
NY1600 = Cutoff("NY1600", NY, _dt.time(16, 0), 0)
UTC0000 = Cutoff("UTC0000", UTC, _dt.time(0, 0), 1)
#: The pre-registered candidates for the vendor's own clock (§1 of the note).
CANDIDATES: Tuple[Cutoff, ...] = (NY1600, CANONICAL, UTC0000)


def day_end_utc(day: _dt.date, cutoff: Cutoff = CANONICAL) -> _dt.datetime:
    """The instant trading day `day` closes: 17:00 New York on `day`."""
    return cutoff.end_utc(day)


def day_start_utc(day: _dt.date, cutoff: Cutoff = CANONICAL) -> _dt.datetime:
    """The instant trading day `day` opens: 17:00 New York on the day before."""
    return cutoff.start_utc(day)


def bounds_utc(day: _dt.date, cutoff: Cutoff = CANONICAL
               ) -> Tuple[_dt.datetime, _dt.datetime]:
    return cutoff.start_utc(day), cutoff.end_utc(day)


def _aware(instant) -> _dt.datetime:
    if isinstance(instant, (int, float)):
        return _dt.datetime.fromtimestamp(float(instant), UTC)
    if isinstance(instant, str):
        instant = _dt.datetime.fromisoformat(instant)
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=UTC)
    return instant


def trading_day_of(instant, cutoff: Cutoff = CANONICAL) -> Optional[_dt.date]:
    """The trading day a minute STARTING at `instant` belongs to, or None
    when it falls in the weekend gap. `instant` is an aware datetime, an ISO
    string or an epoch-seconds number (a vendor's bar-start stamp)."""
    instant = _aware(instant)
    tz = cutoff._tz()
    local = instant.astimezone(tz)
    d = local.date() - _dt.timedelta(days=cutoff.day_shift)
    # the day whose close is the first close strictly after `instant`
    if instant >= cutoff.end_utc(d):
        d += _dt.timedelta(days=1)
    elif instant < cutoff.start_utc(d):
        d -= _dt.timedelta(days=1)
    return d if d.weekday() in TRADING_WEEKDAYS else None


def expected_minutes(day: _dt.date, cutoff: Cutoff = CANONICAL) -> int:
    """Minutes in trading day `day`, read from the bounds, never assumed.

    For the canonical clock this is ALWAYS 1,440: New York changes its clocks
    at 02:00 on a Sunday, inside the weekend gap, so the change never falls
    within a trading day — it moves the UTC hour of the boundary between
    Friday's day and Monday's. (The handover expected 1,380 / 1,500-minute
    days; computing the bounds refuted it, 2026-10-19.) A clock in another
    zone, or the DST plant, can produce a day of another length, which is
    why it is read and not assumed."""
    a, b = bounds_utc(day, cutoff)
    return int((b - a).total_seconds() // 60)


def is_complete(day: _dt.date, observed_at, cutoff: Cutoff = CANONICAL) -> bool:
    """Had trading day `day` closed when the data was observed?"""
    return _aware(observed_at) >= cutoff.end_utc(day)


def last_closed_day(observed_at, cutoff: Cutoff = CANONICAL) -> _dt.date:
    """The newest trading day that had closed at `observed_at`."""
    t = _aware(observed_at)
    d = t.astimezone(cutoff._tz()).date() + _dt.timedelta(days=1)
    while not (d.weekday() in TRADING_WEEKDAYS and cutoff.end_utc(d) <= t):
        d -= _dt.timedelta(days=1)
    return d


def trading_days(first: _dt.date, last: _dt.date):
    """Every trading day from `first` to `last` inclusive."""
    d = first
    while d <= last:
        if d.weekday() in TRADING_WEEKDAYS:
            yield d
        d += _dt.timedelta(days=1)
