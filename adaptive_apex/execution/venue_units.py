"""F317 / CL-1379 — the smallest quantity a venue takes to OPEN a position, DECLARED per listing.

Read `research/R-CL1379-framework-unit-feasibility.md` before adding a row here.

WHY A DECLARATION. The capital framework (`testing/framework_deployment.deploy`) turns a GBP share of
the book into a position. A GBP figure that buys less than one unit the venue takes is a position
that cannot exist, and its cost dial, SESOI and budget are computed at it. The venue's units are a
venue fact, read once at Hussain's sitting (`audit/venue_reads/ibkr_contract_details_2026-12-10.json`,
addendum 1654, an untracked live-tree read). They are carried here so that a release can read them.
A release cannot read the live tree.

DECLARED, NEVER INFERRED (`runtime/sizing.py`'s rule, kept). A row goes in only where BOTH hold:
  1. the venue's own read shows WHOLE units (`fraqTypes` empty, `fraqInt` 0: no fractional order
     type is offered for the listing), and
  2. the size of the unit has a source that says an opening order below it is not matched.
**What is NOT a unit, measured on the read:** IBKR's `sizeIncrement` is 40 for AAPL, 10 for AZO and
100 for TJX. Those are the SEC's tiered US round lots (Cboe Reg NMS round-lot FAQ, grade A), a
QUOTING unit; an odd lot is still an order (SEC final rule, 89 FR 81620, grade A). Reading
`sizeIncrement` as the unit would refuse every US leg. And every US, Euronext, LSE, SIX and TSX leg
on the read lists fractional order types. What IBKR's `fraqTypes` admits is unsourced, because
IBKR's pages returned 403 on 2026-12-24. Those listings are therefore UNDECLARED, not "one share".

UNDECLARED is reported, never read as a pass and never read as a block: `min_open_unit` returns
(None, why), and the framework writes the why on the record.

DETERMINISM: a frozen declaration and pure arithmetic. No clock, no network, no randomness.
"""
from __future__ import annotations

import math
from typing import Optional, Tuple

#: The read the rows stand on, named once.
READ = ("audit/venue_reads/ibkr_contract_details_2026-12-10.json (live tree, Hussain's sitting, "
        "ledger addendum 1654)")

#: (venue, instrument) -> (the smallest opening quantity, in units of the instrument; its basis).
MIN_OPEN_UNIT = {
    ("ibkr", "1308.HK"): (
        1000.0,
        f"SEHK board lot: sizeIncrement 1000, fraqTypes [] and fraqInt 0 on {READ}; HKEX "
        "(30 June 2026 market communication, grade A): automatic odd-lot matching is only 'considered "
        "to be launched earliest by the third quarter of 2027', so an order below one board lot has "
        "no automatic match today. The board-lot framework changes in phases from 2 July 2026: "
        "re-read the lot before relying on it after a change"),
    ("ibkr", "BHP.AU"): (
        1.0,
        f"whole shares: sizeIncrement 1, fraqTypes [] and fraqInt 0 on {READ}. The ASX opening "
        "parcel (A$500) is NOT declared: its only source is grade B, and the same source says it "
        "may not apply under a custodial model"),
    ("ibkr", "PME.AU"): (
        1.0,
        f"whole shares: sizeIncrement 1, fraqTypes [] and fraqInt 0 on {READ}. The ASX opening "
        "parcel (A$500) is NOT declared, as for BHP.AU"),
}

#: Why each listing class on the read is NOT declared, so the record names the reason.
_UNDECLARED_WHY = (
    "no opening unit is declared for this listing. On the 2026-12-10 read, US, Euronext, LSE, SIX "
    "and TSX listings show fractional order types (fraqTypes non-empty), and what they admit is "
    "unsourced (IBKR's pages returned 403). sizeIncrement is a round lot there, not a minimum "
    "(research/R-CL1379-framework-unit-feasibility.md)")


#: Currencies held inside a published band against an anchor, for a day the fx cache carries no
#: rate: currency -> (anchor, units per anchor at the strong side, at the weak side, basis). The
#: deploy check takes the WEAK side, which gives the most units, so the band can only fund a leg
#: the true rate would fund. It never drops one.
PEGGED_BANDS = {
    "HKD": ("USD", 7.75, 7.85,
            "HKMA, Linked Exchange Rate System page (last revision 27 June 2024, grade A): 'the "
            "LERS ensures that the Hong Kong dollar exchange rate remains stable within a band of "
            "HK$7.75-7.85 to one US dollar'"),
}


def min_open_unit(instrument: str, venue: Optional[str]) -> Tuple[Optional[float], str]:
    """(smallest opening quantity, basis), or (None, why) where none is declared."""
    key = (str(venue or ""), str(instrument or "").strip().upper())
    got = MIN_OPEN_UNIT.get(key)
    if got is None:
        return None, f"{key[0]} {key[1]}: {_UNDECLARED_WHY}"
    return got


def units_of(notional_gbp: float, price_listing: float, gbp_per_listing: float) -> float:
    """Units of the instrument a GBP notional buys: GBP -> listing currency -> units.

    `price_listing` is the price in the listing currency's MAJOR unit (pounds, not pence), and
    `gbp_per_listing` is GBP per ONE unit of that currency (`budget_estimator.cached_gbp_rate`)."""
    n, p, r = float(notional_gbp), float(price_listing), float(gbp_per_listing)
    if not (math.isfinite(n) and math.isfinite(p) and math.isfinite(r)) or p <= 0 or r <= 0 or n < 0:
        raise ValueError(f"notional {n!r}, price {p!r} and rate {r!r} must be finite, price and rate > 0")
    return (n / r) / p


def held_units(quantity: float, unit: float) -> float:
    """The quantity the venue would take, rounded DOWN to whole opening units (0 below one unit)."""
    if not (math.isfinite(unit) and unit > 0):
        raise ValueError(f"unit {unit!r} is not positive")
    return math.floor(float(quantity) / float(unit) + 1e-9) * float(unit)
