"""Which 1-minute windows to ask the vendor for, and how many — the FX
aligned-candle build's CALL BUDGET.

F14, CL-327 (addendum 797, *"kept modular"*). The fetch is
`market_data.eodhd_minutes` (one request, no loop); the candle is
`series/fx_candle.py`'s; this module decides the requests and nothing else.

THE NUMBERS (measured 2026-10-19, research/HANDOVER-F14-fx-aligned-candle.md §3)
=================================================================================
One request spans at most 120 days (`market_data.MINUTE_WINDOW_MAX_DAYS`);
it took ~3.7 s for 126,450 bars. From 2010 that is ~43 requests a pair and
~150 pairs is several thousand, so the build must be INCREMENTAL and CAPPED:

* **Windows are cut on trading-day boundaries** (`fx_day.day_start_utc` /
  `day_end_utc`), so every candle's minutes arrive in ONE request and no
  candle is built from half a day because a request ended mid-day. A window
  holds as many whole trading days as fit in 120 days of seconds.
* **Incremental from the store**: a pair resumes the day after its newest
  COMPLETE candle — or, when the newest `REFETCH_TAIL_DAYS` (5) trading days
  hold a hole, from that hole, because a vendor routinely fills a minute
  late. Older holes are never re-asked: they are the vendor's record of that
  day (chosen a priori; a re-fetch of 2012 is a different act, `--since`).
* **Capped per run** (`DEFAULT_MAX_CALLS`, 300 — chosen a priori: about 20
  minutes of requests, a small share of the plan's daily allowance, shared
  with the standing loops). A run that reaches the cap stops between pairs'
  windows and the next run resumes from the store.
* **Remembered across runs** by `data_vendors/fetch_memory.FetchMemory` on
  its OWN store under the candle folder — never the creation loop's
  (`data/loop_state/fetch_memory.jsonl`), whose vendor breaker a fault storm
  here must not open.

EARLIEST is 2010-01-04 (the first trading Monday of 2010; the handover
probed 1m bars in 2010 on four pairs). A window before a pair's history
returns nothing, which the runner records; it costs one request each.

DETERMINISM: no clock is read; `observed_at` and `now` are parameters.
"""

from __future__ import annotations

import datetime as _dt
import os
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

from adaptive_apex.series import fx_day as FD

EARLIEST = _dt.date(2010, 1, 4)
DEFAULT_MAX_CALLS = 300
REFETCH_TAIL_DAYS = 5
VENDOR = "eodhd-1m"
MEMORY_FILE = "fetch_memory.jsonl"


def _window_seconds() -> int:
    from adaptive_apex.data_vendors import market_data as md
    return md.MINUTE_WINDOW_MAX_DAYS * 86400


@dataclass(frozen=True)
class Window:
    symbol: str
    first: _dt.date            # first trading day it holds
    last: _dt.date             # last trading day it holds
    start: int                 # epoch s, day_start_utc(first)
    end: int                   # epoch s, day_end_utc(last)

    @property
    def key(self) -> str:
        return f"{self.symbol}@1m:{self.first.isoformat()}"


def windows(symbol: str, first: _dt.date, last: _dt.date,
            cutoff: FD.Cutoff = FD.CANONICAL,
            max_seconds: Optional[int] = None) -> List[Window]:
    """Whole-trading-day windows covering `first`..`last`, each no longer
    than the vendor serves."""
    limit = max_seconds or _window_seconds()
    days = list(FD.trading_days(first, last))
    out: List[Window] = []
    i = 0
    while i < len(days):
        s = int(FD.day_start_utc(days[i], cutoff).timestamp())
        j = i
        while (j + 1 < len(days)
               and int(FD.day_end_utc(days[j + 1], cutoff).timestamp()) - s <= limit):
            j += 1
        e = int(FD.day_end_utc(days[j], cutoff).timestamp())
        out.append(Window(symbol, days[i], days[j], s, e))
        i = j + 1
    return out


def resume_day(candles: Sequence, *, last_closed: _dt.date,
               earliest: _dt.date = EARLIEST) -> Optional[_dt.date]:
    """The first trading day a pair's next fetch must cover, or None when the
    store is current. `candles` are the store's, holes included."""
    if not candles:
        return earliest
    complete = [c for c in candles if c.complete]
    nxt = (_dt.date.fromisoformat(complete[-1].date) + _dt.timedelta(days=1)
           if complete else _dt.date.fromisoformat(candles[0].date))
    tail = [d for d in FD.trading_days(nxt - _dt.timedelta(days=14), last_closed)]
    tail = tail[-REFETCH_TAIL_DAYS:]
    holes = sorted(_dt.date.fromisoformat(c.date) for c in candles
                   if not c.complete and _dt.date.fromisoformat(c.date) in tail)
    start = min([nxt] + holes)
    if start > last_closed:
        return None
    return start


def plan(symbol: str, candles: Sequence, *, observed_at,
         since: Optional[_dt.date] = None, until: Optional[_dt.date] = None,
         earliest: _dt.date = EARLIEST) -> List[Window]:
    """The windows one pair needs now, oldest first."""
    last_closed = FD.last_closed_day(observed_at)
    if until is not None:
        last_closed = min(last_closed, until)
    first = since or resume_day(candles, last_closed=last_closed, earliest=earliest)
    if first is None or first > last_closed:
        return []
    return windows(symbol, first, last_closed)


class Budget:
    """A per-run cap on requests, shared across pairs."""

    def __init__(self, max_calls: int = DEFAULT_MAX_CALLS):
        self.max_calls = int(max_calls)
        self.used = 0

    def take(self) -> bool:
        if self.used >= self.max_calls:
            return False
        self.used += 1
        return True

    @property
    def left(self) -> int:
        return self.max_calls - self.used


def memory(cache_dir) -> "object":
    """The build's own fetch memory (never the creation loop's)."""
    from adaptive_apex.data_vendors.fetch_memory import FetchMemory
    path = os.path.join(str(cache_dir), MEMORY_FILE)
    return FetchMemory(path=path, root="")


def ask(mem, window: Window, *, now: _dt.datetime) -> Tuple[bool, str]:
    """(may ask, why) — the fetch memory's decision for this window."""
    d = mem.decide(window.key, vendor=VENDOR, now=now)
    return d.ask, d.reason
