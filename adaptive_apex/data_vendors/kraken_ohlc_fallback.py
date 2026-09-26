r"""When Binance does not list it, ask the venue we actually trade on.

`CP-VENDOR-2` (register E03). The pin, both clauses: **"a `.CC` intraday
request falls back Binance -> Kraken and the 270 acquire intraday; and the
RULED bound holds — a component whose declared bar floor exceeds 720 at the
interval requested is REFUSED AND NAMED, never silently truncated."**

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** the fallback. 287 crypto symbols return 400 from
Binance because they are not listed there, and **270 of them ARE listed on
Kraken** — our execution venue. So 270 tradeable instruments are
intraday-blind while the data sits at the venue we place orders on.

**What the system does today in its absence:** a `.CC` intraday request
goes to Binance, is refused, and stops. The instrument is recorded as
having no intraday data, which is true of Binance and false of the estate.

**IT COULD NOT BE BUILT BEFORE E01, AND ADDENDUM 409 FOUND THAT BY READING
CODE RATHER THAN THE REGISTER.** The refusal key was `sym@interval` with no
vendor in it, so a fallback *"cannot tell 'try the other one' from 'already
tried both', and a success on the second vendor cannot clear the first's
mark."* `routing.refusal_key` now carries the vendor, which is what makes
this row startable.

THE RULED BOUND, AND WHY IT IS A REFUSAL RATHER THAN A TRUNCATION
===================================================================
Addendum 406 ruled it: Kraken may serve warm-up **bounded by the requesting
component's OWN declared floor**. Kraken's public OHLC returns 720 candles
per interval and cannot page backwards — measured: `since` does not walk
history, and there is no 8h interval at all (`interval=480` returns
`EGeneral:Invalid arguments`, struck on the row 2026-09-25, so it is **120
days at 4h**, not the 240 first recorded).

**A component asking for more than 720 bars is REFUSED AND NAMED.** Silent
truncation is the failure mode: a strategy whose floor is 1,000 bars, handed
720 without being told, would compute its indicators on a shorter history
than it declared and nothing would say so. The deepest declared floor in the
pipeline is the sentinel's 250, so 720 is 2.88x headroom — but headroom is
not a licence to truncate the one component that asks for more.

WHAT IT DOES THAT THE PIN DOES NOT REQUIRE
============================================
  1. **The fallback is declared in the routing table, not here.** This
     module reads `route_for(...).fallback` rather than naming Kraken, so
     a second vendor decision cannot appear in a second place.
  2. **A fallback SUCCESS clears the first vendor's mark for that
     (instrument, interval) only** — never symbol-wide, which is E01's
     first clause and the reason 116 daily-capable symbols were not
     deleted.
  3. **The 8h interval is refused before a request is made.** Kraken does
     not have it; asking and reading the error would be a round trip to
     learn something already measured.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Sequence, Tuple

from .routing import asset_class_of, refusal_key, route_for

#: Kraken's public OHLC cap, measured. It cannot page backwards, so this is
#: a hard ceiling rather than a page size.
KRAKEN_OHLC_CANDLES = 720

#: Kraken's native intervals in minutes. **8h is absent because Kraken does
#: not have it** — `interval=480` returns `EGeneral:Invalid arguments`,
#: measured 2026-09-25. The row's original "240 days at 8h" was struck for
#: this reason; it is 120 days at 4h.
KRAKEN_INTERVAL_MINUTES: Dict[str, int] = {
    "15m": 15, "1h": 60, "4h": 240,
}


class FallbackRefused(RuntimeError):
    """The fallback cannot serve this request, and says exactly why."""


@dataclass(frozen=True)
class FallbackPlan:
    """What the fallback would do, decided before anything is fetched."""

    symbol: str
    interval: str
    primary: str
    fallback: str
    candles_available: int
    days_available: float
    floor_bars: Optional[int]

    @property
    def clears_floor(self) -> bool:
        return (self.floor_bars is None
                or self.floor_bars <= self.candles_available)


def plan(symbol: str, interval: str, floor_bars: Optional[int] = None
         ) -> FallbackPlan:
    """The fallback decision, made from declarations and measurements only.

    Raises rather than returning a plan that would truncate — the ruled
    bound is a refusal, not a warning attached to a short series.
    """
    route = route_for(asset_class_of(symbol), interval)
    if not route.fallback:
        raise FallbackRefused(
            f"no fallback is declared for {asset_class_of(symbol)}/"
            f"{interval} — the routing table is where a second vendor is "
            "decided, and it names none here")
    if interval not in KRAKEN_INTERVAL_MINUTES:
        raise FallbackRefused(
            f"{route.fallback} has no {interval} interval — measured "
            "2026-09-25, interval=480 returns EGeneral:Invalid arguments. "
            "Refused before the request rather than after reading the "
            "error back")
    minutes = KRAKEN_INTERVAL_MINUTES[interval]
    days = KRAKEN_OHLC_CANDLES * minutes / (60 * 24)
    if floor_bars is not None and floor_bars > KRAKEN_OHLC_CANDLES:
        raise FallbackRefused(
            f"the requesting component declares a floor of {floor_bars} "
            f"bars and {route.fallback} serves {KRAKEN_OHLC_CANDLES} at "
            f"{interval} and cannot page backwards. REFUSED AND NAMED "
            "(addendum 406) — silent truncation would hand it a shorter "
            "history than it declared, and nothing would say so")
    return FallbackPlan(
        symbol=symbol, interval=interval, primary=route.vendor,
        fallback=route.fallback, candles_available=KRAKEN_OHLC_CANDLES,
        days_available=round(days, 1), floor_bars=floor_bars)


def should_try_fallback(symbol: str, interval: str,
                        refused_keys: Sequence[str]) -> bool:
    """Has the primary refused, and has the fallback not been tried?

    **This is the question a vendorless key could not answer.** Both parts
    are read from keys that name their vendor, so *"try the other one"* and
    *"already tried both"* are distinguishable.
    """
    try:
        route = route_for(asset_class_of(symbol), interval)
    except Exception:
        return False
    if not route.fallback:
        return False
    marks = set(refused_keys)
    primary_refused = refusal_key(symbol, interval, route.vendor) in marks
    fallback_tried = refusal_key(symbol, interval, route.fallback) in marks
    return primary_refused and not fallback_tried


def clears_on_success(symbol: str, interval: str, vendor: str,
                      refused_keys: Sequence[str]) -> Tuple[str, ...]:
    """Which marks a success at `vendor` clears. **Never symbol-wide.**

    Only the key for this exact (instrument, interval, vendor). E01's first
    clause is that a symbol unavailable at one interval stays available at
    another — 116 of the 287 work fine on daily, and a symbol-wide clear
    (or a symbol-wide verdict) is what would have deleted them.
    """
    mine = refusal_key(symbol, interval, vendor)
    return tuple(k for k in refused_keys if k == mine)


def fallback_line(plans: Sequence[FallbackPlan],
                  refused: Sequence[str] = ()) -> str:
    if not plans:
        return ("INTRADAY FALLBACK (CP-VENDOR-2): none planned this sweep; "
                f"{len(refused)} vendor-keyed refusal(s) on record")
    first = plans[0]
    return (f"INTRADAY FALLBACK (CP-VENDOR-2): {len(plans)} symbol(s) "
            f"routed {first.primary} -> {first.fallback}; "
            f"{first.candles_available} candles = "
            f"{first.days_available} days at {first.interval}. A component "
            "whose declared floor exceeds that is REFUSED AND NAMED, never "
            "silently truncated.")
