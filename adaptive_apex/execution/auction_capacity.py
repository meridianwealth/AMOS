"""The opening-auction SIZE CAP on an unpriced after-close order (CL-479, R-CL479-2).

THE GAP THIS CLOSES. `order_session.resolve` sends an equity order that arrives
after its listing's close to the NEXT OPENING AUCTION as a market-on-open order:
unpriced, filled at the cross's one price. That is sound where the auction is
deep. In a thin one, an unpriced order large against the auction moves the
very price it takes, and nothing bounded its size. This module is the bound,
and the ONE place it is decided.

THE RULE, ruled by Hussain (ledger addendum 1028, R-CL479-2, item i): an
unpriced after-close order on any auction listing is sent only when its
notional is at most `AUCTION_CAP` of the EXPECTED opening auction:

    room = AUCTION_CAP x auction share x median daily traded value

The auction share is a MEASURED share where one exists (`MEASURED_AUCTION_SHARE`,
empty: none is measured yet), else the stated assumption per calendar with its
basis named (`ASSUMED_AUCTION_SHARE`). Over the cap the send is REFUSED with the
cap and every figure named. The caller records the refusal, and the target is
re-decided at the next tick: once the listing is in session, `order_session`
resolves IN_SESSION and the cap does not apply, because the order then meets
the continuous book.

FAIL CLOSED. An auction order whose notional, price or daily traded value
cannot be read is REFUSED with the reason, never sent on a guess.

The median daily traded value is DERIVED FROM DATA: the cache's daily OHLCV
file (`market_data.cache_path(symbol, "ohlcv")`), the last `ADV_WINDOW` days
strictly before the send date, each day's notional through
`impact_estimate.daily_notional` (which refuses a volume column of the wrong
units). The send date is the caller's clock, threaded. Nothing here reads the
wall clock.

The research, the break test and the simulation are
`research/R-CL479-equity-order-session.md` sections 9 to 12. The acceptance gate
is `scripts/mc_cl479_close_safety.py`.
"""
from __future__ import annotations

import csv
import datetime as _dt
import io
import statistics
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable, Optional

from adaptive_apex.execution import order_session as osn

#: RULED (addendum 1028, R-CL479-2): an unpriced after-close order may be at
#: most 10% of the expected opening auction. Chosen a priori in the research
#: note (section 11) and ruled as proposed.
AUCTION_CAP = 0.10

#: The opening auction's share of a day's traded value, ASSUMED per calendar
#: until a share is measured. LSE: 1.3%, the stated assumption the ruling
#: names (Dimensional's European opening-auction average, grade B, inferred and
#: not measured for ISUS: addendum 1028's LEFTOVERS). US: 1.0%, the
#: pre-registered gate's figure (NYSE and Nasdaq research on the opening
#: cross's share, grade B). It is lower than 1.3%, so the cap is tighter.
ASSUMED_AUCTION_SHARE = {
    "lse": (0.013, "assumed 1.3% of daily value (Dimensional's European "
                   "opening-auction average, grade B; not measured for this listing)"),
    "ibkr": (0.010, "assumed 1.0% of daily value (NYSE and Nasdaq opening-cross "
                    "research, grade B; not measured for this listing)"),
}

#: symbol -> (share, basis), a share MEASURED on the listing's own auction
#: prints. Empty: none is measured yet. A measured share replaces the
#: assumption and the cap follows it (addendum 1028, LEFTOVERS).
MEASURED_AUCTION_SHARE: dict = {}

#: One unit of the listing's quoted price in GBP. LSE: ETF prices are quoted
#: in pence (the cache's ISUS close reads 7836 for GBP 78.36). US: USD at
#: 1.30 a pound, CHOSEN A PRIORI (the rounding `testing/budget_estimator.py`
#: uses). While sterling buys fewer than 1.30 dollars the GBP value read here
#: is too SMALL and the cap too tight, the safe way; above 1.30 it is too
#: large by the same ratio (at 1.40, by 7.7%), which a 10% cap absorbs only
#: in part. Stated, not measured.
TO_GBP = {"lse": (0.01, "LSE price in pence"),
          "ibkr": (1 / 1.30, "USD at 1.30 a pound, a priori")}

#: Days of traded value the median is taken over (one trading year), and the
#: fewest days that make a median at all. Both chosen a priori.
ADV_WINDOW = 252
ADV_MIN_DAYS = 60


@dataclass(frozen=True)
class AuctionRoom:
    """How much an unpriced order may be in this listing's next opening auction."""
    symbol: str
    room_gbp: Optional[float]          # None: it could not be read; see `reason`
    share: Optional[float]
    share_basis: str
    adv_gbp: Optional[float]
    days: int
    source: str
    reason: str

    def record(self) -> dict:
        return {"cap": AUCTION_CAP, "room_gbp": self.room_gbp, "share": self.share,
                "share_basis": self.share_basis, "adv_gbp": self.adv_gbp,
                "days": self.days, "source": self.source, "reason": self.reason}


def vendor_symbol(symbol: str, calendar: str) -> str:
    """The vendor spelling whose cache file holds this listing's OHLCV."""
    return f"{symbol}.LSE" if calendar == "lse" else symbol


def _ohlcv_path(symbol: str, calendar: str) -> Path:
    from adaptive_apex.data_vendors import market_data
    return market_data.cache_path(vendor_symbol(symbol, calendar), "ohlcv")


#: (symbol, date, path, size, mtime) -> AuctionRoom. A bot ticking through a
#: closed market asks the same question every tick; the answer changes only
#: with the date or the file, both in the key.
_MEMO: dict = {}


def auction_room(symbol: str, on: _dt.date, *, listings: Optional[dict] = None,
                 path: Optional[Path] = None) -> AuctionRoom:
    """The room in `symbol`'s next opening auction, from the days strictly
    before `on` (the send date in the listing's own calendar)."""
    if listings is None:
        listing = osn.LISTINGS.get(symbol)
        p = path or (_ohlcv_path(symbol, listing.calendar) if listing else None)
        try:
            st = Path(p).stat() if p else None
        except OSError:
            st = None
        if st is not None:
            key = (symbol, on, str(p), st.st_size, st.st_mtime_ns)
            if key not in _MEMO:
                if len(_MEMO) > 256:
                    _MEMO.clear()
                _MEMO[key] = _auction_room(symbol, on, osn.LISTINGS, p)
            return _MEMO[key]
    return _auction_room(symbol, on, osn.LISTINGS if listings is None else listings, path)


def _auction_room(symbol: str, on: _dt.date, listings: dict,
                  path: Optional[Path]) -> AuctionRoom:
    listing = listings.get(symbol)
    if listing is None:
        return AuctionRoom(symbol, None, None, "", None, 0, "",
                           f"no listing declared for {symbol!r}")
    measured = MEASURED_AUCTION_SHARE.get(symbol)
    share, share_basis = measured if measured else ASSUMED_AUCTION_SHARE.get(
        listing.calendar, (None, f"no auction share stated for calendar {listing.calendar!r}"))
    fx, _fx_basis = TO_GBP.get(listing.calendar, (None, ""))
    p = path or _ohlcv_path(symbol, listing.calendar)
    if share is None or fx is None:
        return AuctionRoom(symbol, None, share, share_basis, None, 0, str(p),
                           f"no auction share or GBP rate stated for calendar {listing.calendar!r}")
    from adaptive_apex.execution.impact_estimate import ImpactMisuse, daily_notional
    from adaptive_apex.runtime.durable_replace import read_shared_text
    try:
        text = read_shared_text(p)
    except OSError as exc:
        return AuctionRoom(symbol, None, share, share_basis, None, 0, str(p),
                           f"daily traded value unreadable: {type(exc).__name__}: {p.name}")
    cutoff = on.isoformat()
    values = []
    try:
        for r in csv.DictReader(io.StringIO(text)):
            if str(r.get("date", "")) >= cutoff:
                continue
            try:
                close, vol = float(r["close"]), float(r["volume"])
            except (KeyError, TypeError, ValueError):
                continue
            if close > 0 and vol > 0:
                values.append((r["date"], daily_notional(close, vol, instrument=symbol)))
    except ImpactMisuse as exc:
        return AuctionRoom(symbol, None, share, share_basis, None, 0, str(p),
                           f"daily traded value refused: {exc}")
    values.sort()
    window = [v for _d, v in values[-ADV_WINDOW:]]
    if len(window) < ADV_MIN_DAYS:
        return AuctionRoom(symbol, None, share, share_basis, None, len(window), str(p),
                           f"{len(window)} day(s) of traded value before {cutoff}, "
                           f"fewer than {ADV_MIN_DAYS}")
    adv = statistics.median(window) * fx
    room = AUCTION_CAP * share * adv
    return AuctionRoom(symbol, room, share, share_basis, adv, len(window), str(p),
                       f"{AUCTION_CAP:.0%} x {share:.1%} x median daily value "
                       f"GBP {adv:,.0f} over {len(window)} days before {cutoff}")


def cap_session(session: osn.OrderSession, symbol: str, notional_gbp: Optional[float],
                room: Optional[AuctionRoom]) -> osn.OrderSession:
    """Apply the cap to a resolved session. Anything but NEXT_OPEN_AUCTION is
    returned unchanged. An auction order is REFUSED over the cap, or when its
    notional or room cannot be read, and otherwise carries the figures in its
    reason so the order and its journal intent record them."""
    if session.session != osn.NEXT_OPEN_AUCTION:
        return session
    if notional_gbp is None or not notional_gbp > 0:
        return osn.OrderSession(osn.REFUSED, None, None,
                                f"auction size cap: the order's GBP notional for {symbol} "
                                f"cannot be read, so its size against the opening auction is unknown")
    if room is None or room.room_gbp is None:
        why = room.reason if room is not None else "no auction room read"
        return osn.OrderSession(osn.REFUSED, None, None,
                                f"auction size cap: the opening auction for {symbol} cannot be "
                                f"sized ({why})")
    if notional_gbp > room.room_gbp:
        return osn.OrderSession(osn.REFUSED, None, None,
                                f"auction size cap: GBP {notional_gbp:,.2f} exceeds the "
                                f"{AUCTION_CAP:.0%} cap of the expected opening auction for "
                                f"{symbol}, GBP {room.room_gbp:,.2f} ({room.reason}; "
                                f"{room.share_basis}); re-decided at the next in-session tick")
    return replace(session, reason=(f"{session.reason}; within the auction size cap: GBP "
                                    f"{notional_gbp:,.2f} of GBP {room.room_gbp:,.2f} "
                                    f"({room.reason})"))


def resolve(symbol: str, venue: str, at: Optional[_dt.datetime], notional_gbp: Optional[float],
            *, room_reader: Optional[Callable[[str, _dt.date], AuctionRoom]] = None,
            **kwargs) -> osn.OrderSession:
    """`order_session.resolve`, then the cap. The one call an order sender
    makes. `room_reader` defaults to `auction_room` and is read only when the
    session is an auction."""
    session = osn.resolve(symbol, venue, at, **kwargs)
    if session.session != osn.NEXT_OPEN_AUCTION:
        return session
    listing = (kwargs.get("listings") or osn.LISTINGS).get(symbol)
    from zoneinfo import ZoneInfo
    from adaptive_apex.runtime import session_calendar as sc
    cal = kwargs.get("calendar") or sc.build_default_session_calendar()
    local = at.astimezone(ZoneInfo(cal.for_venue(listing.calendar).timezone)).date()
    room = (room_reader or auction_room)(symbol, local)
    return cap_session(session, symbol, notional_gbp, room)


def notional_gbp(symbol: str, quantity: float, price: Optional[float], *,
                 listings: Optional[dict] = None) -> Optional[float]:
    """An order's GBP notional from its quantity and the listing's quoted
    price, or None when either is missing (which the cap reads as unknown)."""
    listing = (osn.LISTINGS if listings is None else listings).get(symbol)
    try:
        q, p = float(quantity), float(price)
    except (TypeError, ValueError):
        return None
    if listing is None or q <= 0 or p <= 0:
        return None
    fx = TO_GBP.get(listing.calendar, (None, ""))[0]
    return None if fx is None else q * p * fx
