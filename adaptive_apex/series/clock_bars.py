"""A coarser bar cut from finer ones BY THE CLOCK, never by position (F14 / CL-518).

THE GAP. `market_data` took every k-th finer bar (`series[k - 1::k]`), so the phase moved at every
gap: measured on the cache, 42% of SPY's 4h bars are four hours apart and no 8h bar is eight hours
apart, and a bar's stamp said nothing about which part of the day it covered. Every reader of a
sub-day bar treats position as time. Crypto hid this: BTC-USD reads 99.9%, because it has few gaps.

THE CUT. Each trading day (`research/intraday_session.SessionClock`: the venue's session, the FX day,
or the UTC day) is divided from its open into slots of the coarser span. A venue with no clock takes
the UTC day. A slot's bar is its LAST finer bar, carrying that bar's own stamp and close, so
`intraday_session.CLOSE_AFTER_STAMP` stays true of every bar, a short slot included, and
`g4_clock.disaggregate_blocks` still finds each block's hours.

Three rules, each pinned by `scripts/mc_cl518_clock_bars.py`:
  * A SLOT STILL OPEN IS NO BAR. It becomes one when a finer bar reaches its end or a later finer bar
    exists, so a longer history never changes a bar already cut.
  * A SESSION VENUE'S BARS ARE SESSION BARS. A finer bar outside the session belongs to no slot and is
    counted (R-CL518-2, provisional). Its move still reaches the next bar's return, since a return
    runs from close to close.
  * NO CLOCK READ. The cut is a function of the series and the calendar alone.
"""
from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

#: The cut's name, written on a cache sidecar so a file cut before this reads as positional.
CUT_VERSION = "clock-v1"
UTC = _dt.timezone.utc


class ClockBarsMisuse(ValueError):
    """The cut cannot be asked as posed."""


@dataclass(frozen=True)
class CutReport:
    bars: Tuple[Tuple[str, float], ...]
    outside_session: int        # finer bars no slot takes
    open_tail: int              # finer bars in the last slot, still open


def _stamp(s: str) -> _dt.datetime:
    return _dt.datetime.strptime(s[:16], "%Y-%m-%d %H:%M").replace(tzinfo=UTC)


def _slot(t: _dt.datetime, clock, span: _dt.timedelta):
    """(slot key, slot end) of the finer bar starting at `t`, or None if it lies outside the session."""
    if clock is not None and clock.kind is not None:
        # a bar starting exactly at the open belongs to that day: `day_of` reads (open, close]
        day = clock.day_of(t + _dt.timedelta(seconds=1))
        if day is None:
            return None
        o, c = clock.bounds(day)
    else:
        day = t.date()
        o = _dt.datetime.combine(day, _dt.time(0), UTC)
        c = o + _dt.timedelta(days=1)
    n = int((t - o) // span)
    return (day, n), min(o + (n + 1) * span, c)


def cut(series: Sequence[Tuple[str, float]], *, span_minutes: int, step_minutes: int,
        clock=None) -> CutReport:
    """`series` is (stamp, close) in time order, each stamp the finer bar's start."""
    if span_minutes <= step_minutes or span_minutes % step_minutes:
        raise ClockBarsMisuse(f"a {span_minutes}m bar cannot be cut from {step_minutes}m bars")
    span = _dt.timedelta(minutes=span_minutes)
    step = _dt.timedelta(minutes=step_minutes)
    out: List[Tuple[str, float]] = []
    outside = in_slot = 0
    key = None
    last: Optional[Tuple[str, float]] = None
    done = False
    for stamp, close in series:
        t = _stamp(stamp)
        got = _slot(t, clock, span)
        if got is None:
            outside += 1
            continue
        k, end = got
        if key is not None and k != key and last is not None:
            out.append(last)            # a later bar exists: the slot is closed
            in_slot = 0
        key, last = k, (stamp, close)
        in_slot += 1
        done = t + step >= end
        if done:
            out.append(last)
            key, last, in_slot, done = None, None, 0, False
    return CutReport(tuple(out), outside, in_slot)


def cut_for(symbol: str, series: Sequence[Tuple[str, float]], *, span_minutes: int,
            step_minutes: int) -> List[Tuple[str, float]]:
    """The cut on `symbol`'s own clock; a symbol with no clock takes the UTC day."""
    from adaptive_apex.research.intraday_session import SessionClock
    return list(cut(series, span_minutes=span_minutes, step_minutes=step_minutes,
                    clock=SessionClock(symbol)).bars)
