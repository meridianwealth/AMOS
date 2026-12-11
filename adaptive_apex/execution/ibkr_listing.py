"""Which IBKR LISTING a vendor suffix names, and whether a contract is on it
(F90 / CL-1364).

The estate spells an instrument the vendor's way (`0700.HK`, `AMD.US`,
`SGLN.LSE`). IBKR's `secdef/search` answers a bare ticker with every listing
that carries it, and names each row's listing exchange in its `description`
field (the venue's own `secdefSearchResponse`; measured on the store:
`secdef search STK (NASDAQ)`, `(ARCA)`, `(PINK)`, `(LSEETF)`, `(FWB)`). A name
listed on several markets therefore comes back as several rows with the same
symbol, and the first row is whichever the venue lists first: `0700.HK` was
recorded on a Frankfurt contract (`data/health/ibkr_quote_spreads.jsonl`,
run_on 2026-10-20, conid 823072172).

This module is the ONE map from a suffix to the IBKR exchange codes of that
market, and the one reader of a listing out of a search row or out of the
`conid_source` the writers record. Its users:

  * `scripts/ibkr_cost_preview.resolve_conid` keeps only rows on the suffix's
    listings, and refuses by name when none is;
  * `execution/quote_coverage.measured_spreads` and
    `research/cell_cost.quote_record` skip a stored row whose recorded listing
    is NOT the suffix's market (a row whose source names no listing, such as
    a registered conid, is kept: the registration is the operator's act).

THE RULES, from CL-1364's note (research/R-CL1364-ibkr-listing-by-suffix.md):
  * A name with NO suffix names no market, and is not checked here (`ISUS`).
  * A suffix the map does not carry is REFUSED by the resolver, never guessed
    (the cost registry's own no-default rule). Adding a market is a deliberate
    row in `SUFFIX_LISTINGS`, with its basis.
  * The class suffixes `.CC` and `.FOREX` are not equity listings and are not
    in the map; `is_listing_suffix` says so, and the resolver's CASH and CMDTY
    routes never consult it.
"""
from __future__ import annotations

import re
from typing import Dict, FrozenSet, Optional

#: Vendor suffix -> the IBKR exchange codes a PRIMARY listing on that market
#: carries in a search row's `description`.
#:
#: R1 — BASIS, per row (graded source table in the note,
#: research/R-CL1364-ibkr-listing-by-suffix.md section 8):
#:   * MEASURED on this estate (grade D, own): `.US` NASDAQ, NYSE, ARCA, PINK
#:     (artifacts/range_input_equities_2026-11-06/equity_range_broker_check.json)
#:     and OTC (data/health/ibkr_quote_spreads.jsonl, the XAUUSD STK row);
#:     `.LSE` LSEETF (ISUS conid 59731455, SGLN 86656185); FWB (the 0700.HK row).
#:   * AMEX, BATS, IEX for `.US`: the same 2026-11-06 probe's own US filter
#:     (equity_range_broker_check.py), not yet seen on a row.
#:   * LSE, IBIS/IBIS2, FWB2, SBF, AEB, EBS, CPH: grade B (eupersonalfinance.eu
#:     and bankeronwheels.com, both IBKR affiliates paid per account opened).
#:   * TSE, SEHK, ASX, KSE, SGX, TSEJ: grade E (IBKR FAQ 1112366071 seen only
#:     as a search snippet; the page refused automated fetch), to be confirmed
#:     by the first live resolve of each market. A wrong code here REFUSES that
#:     market's names by name; it never prices another listing.
#:   * VENTURE (TSX Venture) is EODHD's `.V`, not `.TO`, so `.TO` carries TSE alone.
SUFFIX_LISTINGS: Dict[str, FrozenSet[str]] = {
    ".US": frozenset({"NASDAQ", "NYSE", "ARCA", "AMEX", "BATS", "IEX",
                      "PINK", "OTC"}),
    ".LSE": frozenset({"LSE", "LSEETF"}),
    ".L": frozenset({"LSE", "LSEETF"}),
    ".HK": frozenset({"SEHK"}),
    ".TO": frozenset({"TSE"}),
    ".AU": frozenset({"ASX"}),
    ".KO": frozenset({"KSE"}),
    ".XETRA": frozenset({"IBIS", "IBIS2"}),
    ".F": frozenset({"FWB", "FWB2"}),
    ".PA": frozenset({"SBF"}),
    ".AS": frozenset({"AEB"}),
    ".SW": frozenset({"EBS"}),
    ".CO": frozenset({"CPH"}),
    ".SG": frozenset({"SGX"}),
    ".TSE": frozenset({"TSEJ"}),
}

#: Suffixes that name an asset CLASS, not a listing: never checked here.
CLASS_SUFFIXES = frozenset({".CC", ".FOREX"})

_SOURCE = re.compile(r"\(([^()]*)\)\s*$")
#: An IBKR exchange code: one token, letters then letters or digits
#: (NASDAQ, LSEETF, FWB2, IBIS2). Chosen a priori from the codes on the store.
_CODE = re.compile(r"^[A-Z][A-Z0-9]{1,11}$")


def suffix_of(symbol: str) -> Optional[str]:
    """'0700.HK' -> '.HK'; 'ISUS' -> None. Upper-cased."""
    s = str(symbol)
    if "." not in s:
        return None
    return "." + s.rsplit(".", 1)[1].upper()


def is_listing_suffix(symbol: str) -> bool:
    """True when the symbol carries a suffix that names a MARKET (anything
    but no suffix or a class suffix)."""
    suf = suffix_of(symbol)
    return suf is not None and suf not in CLASS_SUFFIXES


def listings_for(symbol: str) -> Optional[FrozenSet[str]]:
    """The exchange codes the symbol's suffix names, or None where the suffix
    is absent, a class suffix, or not in the map (the caller decides what an
    unmapped market means; the resolver refuses it)."""
    suf = suffix_of(symbol)
    if suf is None or suf in CLASS_SUFFIXES:
        return None
    return SUFFIX_LISTINGS.get(suf)


def listing_of_row(row: dict) -> Optional[str]:
    """The listing exchange a `secdef/search` row names: its `description`,
    else the tail of `companyHeader` ('TENCENT HOLDINGS LTD - SEHK'). None
    where the row names none.

    Only a single exchange-code token is read as a listing (`_CODE`): a
    field holding free text ('ADVANCED MICRO DEVICES') names no listing, and
    a row naming none is never read as a contradiction."""
    desc = str(row.get("description") or "").strip().upper()
    if _CODE.match(desc):
        return desc
    head = str(row.get("companyHeader") or "").strip()
    tail = ""
    if head.endswith(")") and "(" in head:      # 'APPLE INC (NASDAQ)'
        tail = head.rsplit("(", 1)[1][:-1]
    elif " - " in head:                          # 'TENCENT HOLDINGS LTD - SEHK'
        tail = head.rsplit(" - ", 1)[1]
    tail = tail.strip().upper()
    return tail if _CODE.match(tail) else None


def listing_from_source(conid_source: object) -> Optional[str]:
    """The listing a writer recorded in `conid_source`
    ('secdef search STK (FWB)' -> 'FWB'). None for a registered conid
    ('config symbol_to_conid') or a row whose listing was unknown ('(?)')."""
    m = _SOURCE.search(str(conid_source or ""))
    if not m:
        return None
    code = m.group(1).strip().upper()
    return code if _CODE.match(code) else None


def contradicts(symbol: str, listing: Optional[str]) -> bool:
    """True only on POSITIVE evidence of another listing: the suffix names a
    mapped market and `listing` is a code outside it. An unknown listing, an
    unmapped suffix or no suffix is never a contradiction here."""
    want = listings_for(symbol)
    return bool(want) and listing is not None and listing.upper() not in want


def stored_row_is_other_listing(row: dict) -> bool:
    """A stored quote or preview row whose own `conid_source` names a listing
    outside its symbol's market: read by the store readers to skip it."""
    sym = str(row.get("symbol") or row.get("instrument") or "")
    return contradicts(sym, listing_from_source(row.get("conid_source")))
