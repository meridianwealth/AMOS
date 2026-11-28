"""CL-479 gate: does the order-session resolver send every order into a session that exists?

Walks every 10-minute send time across 2026 (plus a seeded random sample of
20,000 instants drawn from 2025-2027) for every declared listing and two
undeclared names, and checks the SHIPPED `order_session.resolve` against
invariants read from the calendar ITSELF, not from the resolver:

  I1  IN_SESSION only while the listing's calendar is tradeable
  I2  an equity order is never MKT DAY while its listing is closed (today's
      broker-held fill, which nobody chose)
  I3  NEXT_OPEN_AUCTION only for a listing with an opening auction, only
      while closed, and never between the last-submit time and the open on
      a day the venue opens
  I4  FX and spot gold are refused while the fx calendar is closed, and
      CONTINUOUS otherwise; Kraken is always CONTINUOUS
  I5  an undeclared equity is always REFUSED
  I6  the same input gives the same output (no clock inside)

Three plants must go RED: the status quo (MKT DAY always), a resolver
without the cutoff margin, and one that sends OPG to an OTC ADR.

Run: py -3.14 scripts/mc_cl479_order_session.py   (exit 0 GREEN, 1 RED)
"""
from __future__ import annotations

import datetime as _dt
import random
import sys
from dataclasses import replace
from pathlib import Path
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.execution import order_session as osn  # noqa: E402
from adaptive_apex.runtime import session_calendar as sc  # noqa: E402

UTC = ZoneInfo("UTC")
SEED = 479
CAL = sc.build_default_session_calendar()
NAMES = tuple(osn.LISTINGS) + ("MSFT.US", "UNKNOWN")


def _instants():
    t = _dt.datetime(2026, 1, 1, tzinfo=UTC)
    while t.year == 2026:
        yield t
        t += _dt.timedelta(minutes=10)
    rng = random.Random(SEED)
    lo = _dt.datetime(2025, 1, 1, tzinfo=UTC).timestamp()
    hi = _dt.datetime(2028, 1, 1, tzinfo=UTC).timestamp()
    for _ in range(20000):
        yield _dt.datetime.fromtimestamp(rng.uniform(lo, hi), tz=UTC)


def _in_margin(listing, at) -> bool:
    vc = CAL.for_venue(listing.calendar)
    here = at.astimezone(ZoneInfo(vc.timezone))
    opens = here.weekday() in vc.trading_weekdays and here.date() not in vc.holidays(here.year)
    return opens and osn.LAST_SUBMIT[listing.calendar] < here.time() < vc.open_time


def check(resolve) -> list:
    bad = []
    for at in _instants():
        for name in NAMES:
            venue = "ibkr"
            r = resolve(name, venue, at)
            listing = osn.LISTINGS.get(name)
            def fail(inv):
                if len(bad) < 12:
                    bad.append(f"{inv} {name} {at.isoformat()} -> {r.session} {r.tif}")
                else:
                    bad.append(inv)
            if listing is None:
                if r.session != osn.REFUSED:
                    fail("I5")
                continue
            if listing.asset_class == "crypto":
                if r.session != osn.CONTINUOUS:
                    fail("I4 crypto")
                continue
            if listing.asset_class != "equity":
                fx_open = sc.is_tradeable(CAL.for_venue("fx").state_at(at))
                if r.session != (osn.CONTINUOUS if fx_open else osn.REFUSED):
                    fail("I4")
                continue
            open_now = sc.is_tradeable(CAL.for_venue(listing.calendar).state_at(at))
            if r.session == osn.IN_SESSION and not open_now:
                fail("I1")
            if not open_now and r.tif in (None, "DAY") and r.session != osn.REFUSED:
                fail("I2")
            if r.session == osn.NEXT_OPEN_AUCTION and (
                    open_now or not listing.opening_auction or _in_margin(listing, at)):
                fail("I3")
        if resolve("BTC-USD", "kraken", at).session != osn.CONTINUOUS:
            bad.append("I4 kraken")
    at = _dt.datetime(2026, 3, 9, 21, 0, tzinfo=UTC)
    if resolve("AMD.US", "ibkr", at) != resolve("AMD.US", "ibkr", at):
        bad.append("I6")
    return bad


def _status_quo(symbol, venue, at, **_):
    return osn.OrderSession(osn.IN_SESSION, "MKT", "DAY", "plant: status quo")


def _no_margin(symbol, venue, at, **_):
    saved = dict(osn.LAST_SUBMIT)
    try:
        osn.LAST_SUBMIT.update({k: _dt.time(23, 59) for k in saved})
        return osn.resolve(symbol, venue, at)
    finally:
        osn.LAST_SUBMIT.clear()
        osn.LAST_SUBMIT.update(saved)


def _otc_auction(symbol, venue, at, **_):
    listings = {k: (replace(v, opening_auction=True) if v.asset_class == "equity" else v)
                for k, v in osn.LISTINGS.items()}
    return osn.resolve(symbol, venue, at, calendar=CAL, listings=listings)


def main() -> int:
    shipped = check(lambda s, v, a: osn.resolve(s, v, a, calendar=CAL))
    print(f"SHIPPED: {'GREEN' if not shipped else 'RED'} ({len(shipped)} violations)")
    for line in shipped[:12]:
        print("   ", line)
    ok = not shipped
    for name, plant in (("status_quo", _status_quo), ("no_margin", _no_margin),
                        ("otc_auction", _otc_auction)):
        red = check(plant)
        print(f"PLANT {name}: {'RED (caught)' if red else 'GREEN (MISSED)'} "
              f"first: {red[0] if red else '-'}")
        ok = ok and bool(red)
    print("GATE", "GREEN" if ok else "RED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
