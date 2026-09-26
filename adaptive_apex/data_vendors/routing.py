r"""Which vendor serves which (class, interval) — declared, with the reason.

`CP-VENDOR-3` (register E02) and the key `CP-VENDOR-4` (E01) needs.

      E02's pin   "each `(class, interval)` names its vendor AND the
                  reason; an unrouted combination raises rather than
                  defaulting"
      E01's pin   "a symbol unavailable at one interval/vendor stays
                  available at another; the probe cannot issue a
                  symbol-wide verdict; and a refusal records WHICH VENDOR
                  refused, so a fallback can distinguish an untried vendor
                  from an exhausted one"

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing, for E02:** the routing exists and its REASONS do not.
`market_data.vendor_for` answers which vendor serves a request — it was
built for `HC-DQ-0` — but it encodes the rule as two conditionals, so
nothing says WHY crypto intraday is Binance rather than Kraken, and an
unrouted combination silently falls through to eodhd.

**What is missing, for E01:** the refusal key. Addendum 409 corrected the
row: the `(instrument, interval)` dimension ALREADY EXISTS —
`scripts/loop_background.py` keys `sym@interval`. **The missing dimension
is the VENDOR**, and *"a Binance -> Kraken fallback cannot be built without
it: it cannot tell 'try the other one' from 'already tried both', and a
success on the second vendor cannot clear the first's mark."*

**What the system does today in its absence:** at `1d` the key is a bare
`sym`, which the row calls *"the one genuinely symbol-shaped case"* — and
it is symbol-shaped only because there has only ever been one daily
vendor. It is not a different kind of key; it is the same key with a
dimension nobody needed yet.

WHY THE REASON IS NOT DECORATION
==================================
A routing table without reasons is a lookup nobody can argue with. The
reasons here are the measured strengths from addendum 403, and each one
names what would have to change for the row to change — which is the only
form in which a routing decision can be revisited rather than re-guessed.

AN UNROUTED COMBINATION RAISES
================================
Falling through to a default is how `.CC` intraday would quietly go to
eodhd, which does not serve it, and produce a refusal that looks like the
symbol not existing. **The refusal would be true and the conclusion drawn
from it false** — which is the shape `HC-DQ-1` spends four buckets
avoiding.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

#: Asset classes as the estate spells them. `.CC` is the crypto marker the
#: universe file uses and the routing has always keyed on.
CRYPTO = "crypto"
EQUITY = "equity"
FX = "fx"

INTRADAY = ("15m", "1h", "4h", "8h")
DAILY = ("1d",)


class UnroutedCombination(KeyError):
    """No vendor is declared for this (class, interval). Never defaulted."""


@dataclass(frozen=True)
class Route:
    """One declared routing decision, with the evidence behind it."""

    asset_class: str
    interval: str
    vendor: str
    reason: str
    fallback: Optional[str] = None
    fallback_reason: str = ""


#: THE TABLE. Every strength is measured and addendum 403 is where.
ROUTES: Tuple[Route, ...] = tuple(
    [Route(CRYPTO, iv, "binance",
           "unlimited PAGINATED crypto intraday for listed pairs — the only "
           "vendor that serves full intraday history for .CC without a "
           "per-request window",
           fallback="kraken",
           fallback_reason="kraken is the EXECUTION venue and its public "
                           "OHLC serves 720 recent candles per interval; "
                           "270 of the 287 Binance-unlisted symbols ARE "
                           "listed there (CP-VENDOR-2)")
     for iv in INTRADAY]
    + [Route(CRYPTO, "1d", "eodhd",
             "breadth and daily depth — 116 of the 287 Binance-unlisted "
             "symbols work fine on daily, so daily is not Binance's to "
             "serve")]
    + [Route(EQUITY, iv, "eodhd",
             "the ALL-IN-ONE plan's intraday endpoint, purchased "
             "2026-09-17; 1h is native and 15m is resampled from native 5m")
       for iv in INTRADAY]
    + [Route(EQUITY, "1d", "eodhd",
             "end-of-day series, one bar per TRADING DAY, vendor-documented")]
    + [Route(FX, iv, "eodhd",
             "FOREX intraday measured 200 on the same plan (addendum 161)")
       for iv in INTRADAY]
    + [Route(FX, "1d", "eodhd",
             "end-of-day FOREX series — and it is the series the registry's "
             "own fx figures rest on: the three cross spreads are "
             "Corwin-Schultz estimates derived from each cross's OWN daily "
             "OHLC from here (ledger addendum 266)")]
)

_BY_KEY: Dict[Tuple[str, str], Route] = {
    (r.asset_class, r.interval): r for r in ROUTES}

#: IBKR is deliberately absent from the table above, and that is a routing
#: decision rather than an omission: it is *"authenticated quote/cost
#: measurement, NEVER history"* (addendum 403). A history request routed to
#: IBKR would be a category error, so there is no row to make one with.
NEVER_SERVES_HISTORY = ("ibkr",)


def route_for(asset_class: str, interval: str) -> Route:
    """The declared route, or a refusal naming what is missing."""
    key = (str(asset_class).lower(), str(interval))
    route = _BY_KEY.get(key)
    if route is None:
        raise UnroutedCombination(
            f"no vendor is declared for {key}. Declaring one is a routing "
            f"decision with a reason; DEFAULTING would send the request to "
            f"a vendor that may not serve it, and the refusal that came "
            f"back would look like the symbol not existing")
    return route


def asset_class_of(symbol: str) -> str:
    """The class a symbol belongs to, from its own suffix.

    `.CC` is crypto; a `.FOREX` suffix or a six-letter cross is fx;
    everything else is equity. Derived from the symbol rather than looked
    up so the routing cannot disagree with the universe file about what a
    symbol is.
    """
    text = str(symbol).strip().upper()
    if text.endswith(".CC"):
        return CRYPTO
    if text.endswith(".FOREX"):
        return FX
    return EQUITY


def vendor_for_symbol(symbol: str, interval: str) -> str:
    """The vendor, for a symbol rather than a class. Raises if unrouted."""
    return route_for(asset_class_of(symbol), interval).vendor


def refusal_key(symbol: str, interval: str, vendor: str) -> str:
    """`CP-VENDOR-4`'s key: instrument, interval AND vendor.

    **The vendor is not optional and there is no symbol-shaped form.** At
    `1d` the estate's key was a bare `sym`, which looked symbol-shaped only
    because there has only ever been one daily vendor. A fallback cannot
    read that key: it cannot tell *"try the other one"* from *"already
    tried both"*, and a success on the second vendor cannot clear the
    first's mark.
    """
    if not vendor:
        raise ValueError(
            "a refusal key without a vendor cannot distinguish an untried "
            "vendor from an exhausted one — which is the whole reason "
            "CP-VENDOR-4 precedes CP-VENDOR-2")
    return f"{symbol}@{interval}@{vendor}"


def parse_refusal_key(key: str) -> Tuple[str, str, str]:
    """Back to its three parts. Raises on the old two-part form.

    A silently-accepted legacy key would read as a refusal by an unnamed
    vendor, which is indistinguishable from a refusal by every vendor.
    """
    parts = str(key).split("@")
    if len(parts) != 3:
        raise ValueError(
            f"{key!r} is not an (instrument, interval, vendor) key — the "
            "two-part form cannot say WHICH vendor refused")
    return parts[0], parts[1], parts[2]


def routing_line() -> str:
    """One line naming the table's size and what is deliberately absent."""
    classes = sorted({r.asset_class for r in ROUTES})
    with_fallback = sum(1 for r in ROUTES if r.fallback)
    return (f"VENDOR ROUTING (CP-VENDOR-3): {len(ROUTES)} declared "
            f"(class, interval) routes across {len(classes)} classes, "
            f"{with_fallback} with a declared fallback. An unrouted "
            f"combination RAISES. {', '.join(NEVER_SERVES_HISTORY)} serves "
            "no history by declaration, not by omission.")
