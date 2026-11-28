"""Which session a live order belongs to (CL-479).

THE GAP THIS CLOSES. Every live order was built `MKT` and sent `DAY` with no
session attribute, so an equity order sent after its venue's close was HELD by
the broker and filled in continuous trading just after the next open. That is
the widest-spread minute of the day (McInish & Wood 1992, JF; Chan, Chung &
Johnson 1995, JFQA), and nobody chose it or recorded it. This module is the ONE
place an order's session is decided. `resolve` reads the venue calendar at the
time it is GIVEN, never the wall clock. Every caller stamps the result on the
order and on its journal intent.

THE SESSIONS (R-CL479-1, self-resolved, PROVISIONAL; research note
`research/R-CL479-equity-order-session.md`):

* `CONTINUOUS`: a venue with no session (Kraken), crypto anywhere, or a
  declared FX / spot commodity instrument on IBKR while the fx calendar is
  open. The order is unchanged.
* `IN_SESSION`: an equity whose listing calendar reads open now. The order is
  MKT DAY and fills now.
* `NEXT_OPEN_AUCTION`: an equity whose listing is closed now, sent no later
  than its declared last-submit time. The order is MKT with time in force OPG:
  a market-on-open order, filled at the opening cross's single price. IBKR's
  OpenAPI lists OPG in the order `tif` enum. The adapter sends it only if the
  CONTRACT's own `tifTypes` allow it.
* `REFUSED`: anything else, with the reason. An equity no listing declares, a
  listing without an opening auction (an OTC ADR), and a closed venue inside
  the cutoff margin are each refused rather than guessed.

**Not adopted, and measured:** market-on-close from a pre-close signal. It
matched the judge's same-close convention on the exchange-listed passes
(decisions disagree on 0.2% to 0.7% of days), but no live path computes a
signal before 15:50 ET, and the Web API's MOC order string is unverified. It
is Hussain's option, raised with the measurement
(`scripts/measure_cl479_order_session.py`).
"""
from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass
from typing import Optional
from zoneinfo import ZoneInfo

from adaptive_apex.runtime import session_calendar as sc

CONTINUOUS = "CONTINUOUS"
IN_SESSION = "IN_SESSION"
NEXT_OPEN_AUCTION = "NEXT_OPEN_AUCTION"
REFUSED = "REFUSED"
SESSIONS = (CONTINUOUS, IN_SESSION, NEXT_OPEN_AUCTION, REFUSED)

#: The time-in-force values IBKR's order endpoint accepts (OpenAPI enum for
#: `/iserver/account/{accountId}/orders`, read 2026-11-02; PAX is crypto-only).
IBKR_TIFS = frozenset({"DAY", "GTC", "OPG", "IOC", "PAX"})


@dataclass(frozen=True)
class Listing:
    """Where an instrument's session comes from, with the basis for it."""
    calendar: str              # a `session_calendar` venue id
    asset_class: str           # "equity", "fx", "commodity" or "crypto"
    opening_auction: bool      # does the listing hold an opening cross?
    basis: str


#: The last moment a market-on-open order is sent, local to the calendar.
#: US: Nasdaq accepts MOO orders until 09:28 ET (Nasdaq Opening Cross guide,
#: primary). 09:20 is CHOSEN A PRIORI, with eight minutes of margin for the
#: broker's own cutoff, which is earlier and unverified.
#: LSE: the opening auction call runs 07:50-08:00 London (LSE published
#: hours). 07:45 is CHOSEN A PRIORI so the order is in before the call opens.
#: IBKR's LSE cutoff is unverified, and the contract-rules check guards it.
LAST_SUBMIT = {"ibkr": _dt.time(9, 20), "lse": _dt.time(7, 45)}

_US = "US-listed (NYSE/Nasdaq); opening cross: Nasdaq Opening Cross / NYSE opening auction"
_OTC = ("OTC ADR: the cost registry's own row reads 'thin OTC ADR'; OTC Link "
        "runs no opening auction (OTC Markets product page, grade B)")
_LSE = "LSE ETF/ETC, conid comment in config/system.yaml (LSEETF); LSE opening auction 07:50-08:00"
_FX = "IBKR IDEALPRO cash FX (config/system.yaml conid comment); continuous 24/5"

#: Keyed by the symbol the order router is given. An equity absent here is
#: REFUSED: its listing is a fact nobody has stated.
LISTINGS = {
    "AMD.US": Listing("ibkr", "equity", True, _US),
    "CHRW.US": Listing("ibkr", "equity", True, _US),
    "SPY.US": Listing("ibkr", "equity", True, _US),
    "AIQUY.US": Listing("ibkr", "equity", False, _OTC),
    "ATEYY.US": Listing("ibkr", "equity", False, _OTC),
    "ISUS": Listing("lse", "equity", True, _LSE),
    "SGLN": Listing("lse", "equity", True, _LSE),
    "CHFZAR": Listing("ibkr", "fx", False, _FX),
    "CHFSGD": Listing("ibkr", "fx", False, _FX),
    "MXNZAR": Listing("ibkr", "fx", False, _FX),
    "EURUSD": Listing("ibkr", "fx", False, _FX),
    "XAUUSD": Listing("ibkr", "commodity", False, "IBKR spot gold, continuous 23/5"),
    "BTC-USD": Listing("kraken", "crypto", False,
                       "crypto through IBKR trades 24/7, like Kraken; the session is continuous"),
}


@dataclass(frozen=True)
class OrderSession:
    session: str
    order_type: Optional[str]
    tif: Optional[str]
    reason: str

    def fields(self) -> dict:
        """What the router stamps on the order request."""
        out = {"session": self.session, "session_reason": self.reason}
        if self.order_type:
            out["order_type"] = self.order_type
        if self.tif:
            out["tif"] = self.tif
        return out


def resolve(symbol: str, venue: str, at: Optional[_dt.datetime],
            calendar: Optional[sc.SessionCalendar] = None,
            listings: Optional[dict] = None) -> OrderSession:
    """The session an order for `symbol` at `venue` belongs to, sent at `at`.

    `at` must be timezone-aware. It is the caller's clock, threaded in, and is
    never read here. Kraken is the one venue that needs no time (it has no
    session); for every other venue a missing time is REFUSED."""
    if venue == "kraken":
        return OrderSession(CONTINUOUS, None, None, "kraken is 24/7")
    if at is None:
        return OrderSession(REFUSED, None, None,
                            f"no send time for {symbol!r} at {venue}: the session cannot be read")
    if at.tzinfo is None:
        raise ValueError("order_session.resolve needs a timezone-aware time")
    cal = calendar or sc.build_default_session_calendar()
    listings = LISTINGS if listings is None else listings
    listing = listings.get(symbol)
    if listing is None:
        return OrderSession(REFUSED, None, None,
                            f"no listing declared for {symbol!r} at {venue}: its session is unstated")
    if listing.asset_class == "crypto":
        return OrderSession(CONTINUOUS, None, None, listing.basis)
    if listing.asset_class in ("fx", "commodity"):
        # Continuous through the week, but not at the weekend: the `fx`
        # calendar's own hours decide. Spot gold reads the same calendar,
        # which is close to IBKR's 23/5 metals hours but not identical
        # (LIMIT, stated in the research note).
        fx_state = cal.for_venue("fx").state_at(at)
        if not sc.is_tradeable(fx_state):
            return OrderSession(REFUSED, None, None,
                                f"the fx calendar reads {fx_state.value} at send")
        return OrderSession(CONTINUOUS, None, None, listing.basis)
    venue_cal = cal.for_venue(listing.calendar)
    state = venue_cal.state_at(at)
    if sc.is_tradeable(state):
        return OrderSession(IN_SESSION, "MKT", "DAY",
                            f"{listing.calendar} reads {state.value} at send")
    if not listing.opening_auction:
        return OrderSession(REFUSED, None, None,
                            f"{listing.calendar} closed at send and {symbol} has no "
                            f"opening auction ({listing.basis})")
    here = at.astimezone(ZoneInfo(venue_cal.timezone))
    last = LAST_SUBMIT[listing.calendar]
    opens_today = (here.weekday() in venue_cal.trading_weekdays
                   and here.date() not in venue_cal.holidays(here.year))
    if opens_today and venue_cal.open_time > here.time() > last:
        return OrderSession(REFUSED, None, None,
                            f"{listing.calendar} opens at {venue_cal.open_time}; a market-on-open "
                            f"order is not sent after {last} (cutoff margin)")
    return OrderSession(NEXT_OPEN_AUCTION, "MKT", "OPG",
                        f"{listing.calendar} closed at send: market-on-open at the next opening auction")


def opg_permitted(tif_types) -> Optional[bool]:
    """Read IBKR's `tifTypes` (e.g. ["OPG/LIMIT,MARKET,a", "DAY/o,a"]). True if
    OPG allows MARKET, False if it does not, None if the answer is not a list."""
    if not isinstance(tif_types, list):
        return None
    for entry in tif_types:
        head, _, kinds = str(entry).partition("/")
        if head.strip().upper() == "OPG":
            return "MARKET" in {k.strip().upper() for k in kinds.split(",")}
    return False
