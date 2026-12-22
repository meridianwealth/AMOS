"""The venue's own name for a vendor instrument, at the adapter edge (F268 / CL-1166, CL-1330).

THE GAP, NAMED BEFORE THE BUILD (R3)
------------------------------------
The strategy registry, the decision bars, the kill switch and the cost reader all
name an instrument the way the data vendor does (`BTC-USD.CC`, `SGLN.LSE`,
`CHFZAR.FOREX`, `AMD.US`). T2 and the bar loop handed that name straight to the
venue adapter, whose order edge knows only the venue's names: Kraken's allowlist
is `BTC-USD`/`BTC-GBP` (`live_kraken_adapter._ALLOWED_SYMBOLS`), IBKR's is the
config's `symbol_to_conid` keys (`SGLN`, `ISUS`, `CHFZAR`). So every T2 order was
refused at `get_latest_market_event` (*"Symbol 'BTC-USD.CC' is not in the
allowlist"*), reading like an ordinary transport refusal.

WHAT THIS DOES
--------------
`venue_symbol(instrument, venue)` strips the vendor's class or listing suffix:
for Kraken only a `.CC` crypto pair is accepted (`BTC-USD.CC` -> `BTC-USD`); for
IBKR the suffix is dropped (`SGLN.LSE` -> `SGLN`). Anything it cannot place is
`VenueSymbolAbsent`, named with CL-1166. The ADAPTER still decides what it
trades: a stripped name it does not list (`AMD` with no conid) is refused there,
by its own allowlist, unchanged. Only the call into the adapter uses this name;
every record keeps the vendor name it is joined on.

PROVENANCE (R1)
---------------
No number. The suffix set is the one the estate already spells
(`execution/quote_coverage._key`'s `.CC`, `.FOREX`, `.US`, `.LSE`;
`execution/ibkr_listing.CLASS_SUFFIXES`). Research:
`research/R-F268-venue-symbol-and-price.md`.
"""
from __future__ import annotations

#: The vendor suffixes the estate spells (`quote_coverage`, `ibkr_listing`).
SUFFIXES = (".CC", ".FOREX", ".US", ".LSE")


class VenueSymbolAbsent(ValueError):
    """The instrument has no name at this venue that this module can derive."""


def venue_symbol(instrument: str, venue: str) -> str:
    """The venue's name for `instrument`, or VenueSymbolAbsent (CL-1166)."""
    inst = str(instrument or "").strip()
    v = str(venue or "").strip().lower()
    up = inst.upper()
    suffix = next((s for s in SUFFIXES if up.endswith(s)), None)
    if v == "kraken":
        if suffix != ".CC" or "-" not in inst:
            raise VenueSymbolAbsent(
                f"CL-1166: {inst!r} is not a vendor crypto pair (BASE-QUOTE.CC), so it "
                "has no Kraken name")
        return inst[: -len(suffix)]
    if v == "ibkr":
        if suffix == ".CC":
            raise VenueSymbolAbsent(f"CL-1166: {inst!r} is a crypto pair; IBKR is not its venue")
        return inst[: -len(suffix)] if suffix else inst
    raise VenueSymbolAbsent(f"CL-1166: no venue naming is known for venue {venue!r}")
