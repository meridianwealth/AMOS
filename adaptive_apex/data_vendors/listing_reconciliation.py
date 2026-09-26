r"""Ask the vendor what it lists — once — before asking for 287 things it doesn't.

`HC-DQ-2`. The pin: **"ONE report line and ONE work order on the SET, never
287 findings; Kraken AssetPairs the same way."**

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** nothing asks a vendor what it lists. The pipeline
discovers that a symbol is unlisted by requesting its bars and reading the
refusal — once per symbol, per interval, per sweep.

**What the system does today in its absence**, verified in addendum 404:
`exchangeInfo?permissions=SPOT` costs **weight 20** and returns 3,673
symbols (1,368 TRADING, 2,305 BREAK), and **all 287 of our unlisted symbols
are absent from it**. So one request of weight 20 replaces **574 weight
units** of klines calls that were always going to fail — and replaces 287
separate discoveries with one.

WHY THIS IS NOT JUST A SAVING
===============================
The cost was never only the weight. Each of those 287 refusals became its
own row, and `HC-DQ-1` had to classify them one at a time to stop them
becoming 287 tickets. **A pre-flight check turns 287 discoveries into one
fact about a SET**, which is the only form in which it is actionable: the
answer to "287 symbols are not on Binance" is one decision about the
universe, not 287 investigations.

THE FETCH IS A SEAM, AND DELIBERATELY SO
==========================================
This module reconciles; it does not call a vendor. The listing is passed
in. That keeps the whole mechanism testable against planted listings
without a network, and it means the two vendors differ only in the adapter
that produces a set of symbols — *"Kraken AssetPairs the same way"* is one
function call, not a second implementation.

WHAT IT REPORTS THAT THE PIN DOES NOT REQUIRE
===============================================
  1. **The three-way split, not two.** LISTED, NOT_LISTED and
     LISTED_NOT_TRADING are different facts: Binance's 2,305 `BREAK`
     symbols exist and are halted, which is not the same as absent, and
     merging them would delete the distinction the venue is drawing.
  2. **The set is named, capped and counted.** A work order carrying 287
     symbol names is unreadable; one carrying a count and the first few is
     actionable. The count is exact, the sample is bounded, and the line
     says which it is.
  3. **An unavailable listing is UNKNOWN, never empty.** An empty listing
     would say every symbol is unlisted and condemn the whole universe on
     a failed request.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Set

#: How many names a work order carries before it stops being readable.
#: Chosen a priori and recorded as such (R1) — the alternative was 287.
SAMPLE_CAP = 8

LISTED = "LISTED"
NOT_LISTED = "NOT_LISTED"
LISTED_NOT_TRADING = "LISTED_NOT_TRADING"
UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class VendorListing:
    """What a vendor says it has. `trading` is a subset of `all_symbols`.

    Both sets are required. A listing that knows what exists but not what
    is trading cannot tell NOT_LISTED from LISTED_NOT_TRADING, and would
    have to guess — so it says so instead, by being constructed with
    `available=False`.
    """

    vendor: str
    all_symbols: Set[str]
    trading: Set[str]
    available: bool = True
    note: str = ""

    @classmethod
    def unavailable(cls, vendor: str, note: str) -> "VendorListing":
        """**The listing could not be read. NOT an empty listing.**

        An empty set would classify every symbol as NOT_LISTED and condemn
        the universe on one failed request.
        """
        return cls(vendor=vendor, all_symbols=set(), trading=set(),
                   available=False, note=note)


@dataclass(frozen=True)
class Reconciliation:
    vendor: str
    listed: List[str]
    not_listed: List[str]
    listed_not_trading: List[str]
    unknown: List[str]
    available: bool
    note: str

    @property
    def actionable(self) -> bool:
        """One work order, on the SET, and only when there is a set."""
        return self.available and bool(self.not_listed)


def _norm(symbol: str) -> str:
    return str(symbol).strip().upper()


def reconcile(ours: Sequence[str], listing: VendorListing) -> Reconciliation:
    """Our symbols against the vendor's own listing. One pass, no requests."""
    if not listing.available:
        return Reconciliation(
            vendor=listing.vendor, listed=[], not_listed=[],
            listed_not_trading=[], unknown=sorted({_norm(s) for s in ours}),
            available=False,
            note=listing.note or "the listing could not be read")

    have = {_norm(s) for s in listing.all_symbols}
    trading = {_norm(s) for s in listing.trading}
    listed, absent, halted = [], [], []
    for raw in ours:
        symbol = _norm(raw)
        if symbol not in have:
            absent.append(symbol)
        elif symbol in trading:
            listed.append(symbol)
        else:
            halted.append(symbol)
    return Reconciliation(
        vendor=listing.vendor, listed=sorted(set(listed)),
        not_listed=sorted(set(absent)),
        listed_not_trading=sorted(set(halted)), unknown=[],
        available=True, note=listing.note)


def work_order_body(rec: Reconciliation) -> Optional[str]:
    """ONE order on the SET, or None. Never one per symbol.

    The count is exact and the sample is capped, because an order carrying
    287 names is not something a person reads.
    """
    if not rec.actionable:
        return None
    sample = ", ".join(rec.not_listed[:SAMPLE_CAP])
    more = (f" and {len(rec.not_listed) - SAMPLE_CAP} more"
            if len(rec.not_listed) > SAMPLE_CAP else "")
    return (f"{len(rec.not_listed)} symbol(s) in our universe are absent "
            f"from {rec.vendor}'s own listing: {sample}{more}. One decision "
            "about the universe, not one investigation per symbol — and "
            "every bar request for these was always going to be refused.")


def reconciliation_line(rec: Reconciliation) -> str:
    """ONE report line per vendor per sweep."""
    if not rec.available:
        return (f"LISTING (HC-DQ-2) {rec.vendor}: UNKNOWN — {rec.note}. "
                f"{len(rec.unknown)} symbol(s) unchecked; an unread listing "
                "is not an empty one.")
    return (f"LISTING (HC-DQ-2) {rec.vendor}: {len(rec.listed)} listed and "
            f"trading, {len(rec.listed_not_trading)} listed but halted, "
            f"{len(rec.not_listed)} absent. One request per vendor per "
            "sweep; one order on the set.")


def binance_listing(payload: dict) -> VendorListing:
    """`exchangeInfo?permissions=SPOT` to a listing. Parses; never fetches.

    Verified in addendum 404: weight 20, 3,673 symbols, 1,368 TRADING and
    2,305 BREAK. `BREAK` is LISTED_NOT_TRADING — the symbol exists and is
    halted, which the venue is distinguishing and we do not flatten.
    """
    symbols = payload.get("symbols")
    if not isinstance(symbols, list):
        return VendorListing.unavailable(
            "binance", "exchangeInfo carried no symbols array")
    all_s, trading = set(), set()
    for row in symbols:
        name = _norm(row.get("symbol", ""))
        if not name:
            continue
        all_s.add(name)
        if str(row.get("status", "")).upper() == "TRADING":
            trading.add(name)
    return VendorListing("binance", all_s, trading,
                         note=f"exchangeInfo: {len(all_s)} symbols, "
                              f"{len(trading)} TRADING")


def kraken_listing(payload: dict) -> VendorListing:
    """`AssetPairs` the same way — one function, not a second design.

    Kraken signals in the body, so an `error` array with content means the
    listing was NOT read, whatever the HTTP status said.
    """
    if payload.get("error"):
        return VendorListing.unavailable(
            "kraken", f"AssetPairs returned {payload['error']}")
    result = payload.get("result")
    if not isinstance(result, dict):
        return VendorListing.unavailable(
            "kraken", "AssetPairs carried no result object")
    all_s, trading = set(), set()
    for name, row in result.items():
        key = _norm(row.get("altname", name))
        all_s.add(key)
        if str(row.get("status", "online")).lower() == "online":
            trading.add(key)
    return VendorListing("kraken", all_s, trading,
                         note=f"AssetPairs: {len(all_s)} pairs, "
                              f"{len(trading)} online")
