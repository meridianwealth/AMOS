"""The broker's own commission estimate for a hypothetical order, WITHOUT
placing one — IBKR Client Portal API order preview ("what-if"). Research
act of 2026-09-22 (ledger addendum 326): this is what practitioners use
before a sample trade, and it is the only per-order source that is the
broker's own arithmetic rather than a published page.

WHAT IT DOES: for each (symbol, notional) it resolves the contract id
(the configured `symbol_to_conid` first, else the gateway's secdef
search, recorded), ~~reads the last price from a snapshot, sizes a
fractional-share MARKET order at the notional~~ *(struck 2026-11-20,
CL-805: a pence price was divided into a notional named USD, so every
LSE preview was about 100x too small)* asks the venue what one share
costs (a what-if at quantity 1), sizes a fractional-share MARKET order at
the notional IN THE LISTING'S CURRENCY from that, and POSTs it to
    /v1/api/iserver/account/{accountId}/orders/whatif
which returns the estimated commission and margin impact and places
NOTHING. Every response is appended RAW to data/health/ibkr_cost_
previews.jsonl beside the request, the parsed commission (as reported and
in bps of notional) and the run's date — so the cost registry's
published figures can be replaced by the broker's own, per size.

WHAT EACH ROW SAYS ABOUT ITS SIZE (CL-805): the notional asked and its
currency; how the quantity was reached (`sized_by`); the snapshot price
with its raw text and its KIND (a `C` previous close and an `H` halted
price keep their prefix); the listing's price unit as `cost_registry`
declares it and as this run derives it (`price_unit_check`); and what the
venue priced against what was asked (`size_check`). A run with a FAILED
size check or a DISAGREEING unit writes its rows and exits 3.

WHAT IT REFUSES: an unauthenticated session (the operator's login, never
assumed — the ibkr_probe_prepare.py posture); an account list that is
not exactly one; a symbol the search cannot resolve; a notional of zero.
It never calls the live orders endpoint. The endpoint's response SHAPE
is as documented for the Client Portal API as read on 2026-09-22
(`amount.commission`, `amount.amount`, `amount.total`, `equity`,
`initial`, `maintenance`, `warn`); the parser is defensive and the raw
JSON is the record whatever the shape turns out to be.

Usage:
  python scripts/ibkr_cost_preview.py --on 2026-09-23 --symbol AMD.US:33 --symbol AMD.US:1000 --symbol CHRW.US:33
  python scripts/ibkr_cost_preview.py --on 2026-11-20 --symbol ISUS:1000     (GBP 1,000: the listing's currency)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

import yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.execution import ibkr_listing as _L  # noqa: E402  (F90 / CL-1364)

CFG = os.path.join(REPO, "config", "system.yaml")
OUT = os.path.join(REPO, "data", "health", "ibkr_cost_previews.jsonl")


class PreviewRefused(Exception):
    pass


def _num(v: Any) -> Optional[float]:
    """'USD 0.35', '0.33', '0.33..0.35' (a range: take the upper) -> float."""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace(",", "")
    nums = re.findall(r"-?\d+(?:\.\d+)?", s)
    if not nums:
        return None
    return max(float(x) for x in nums)


def parse_commission(resp: Dict[str, Any]) -> Tuple[Optional[float], str]:
    """The commission the broker reports, USD, and where it was found."""
    amt = resp.get("amount") if isinstance(resp, dict) else None
    if isinstance(amt, dict):
        for key in ("commission", "Commission"):
            if key in amt:
                return _num(amt[key]), f"amount.{key}"
    for key in ("commission", "Commission", "comm"):
        if isinstance(resp, dict) and key in resp:
            return _num(resp[key]), key
    return None, "not found in response"


#: What IBKR calls each of our asset classes. **DECLARED, never guessed:** a class
#: with no entry refuses rather than falling back to STK, which is what produced
#: the 2026-09-27 crash. `crypto` is absent deliberately — Kraken is the spot route
#: for crypto under §8 and IBKR is not, so asking IBKR for a crypto conid is a
#: question the estate should not be asking.
SEC_TYPE_BY_CLASS = {
    "equity": "STK",
    "fx": "CASH",          # verified 2026-09-27: CHF/ZAR is conid 208558349,
                           # IDEALPRO, secType CASH — an authenticated read
    # ~~"commodity": "STK",    # our .COMM names are ETCs, which IBKR lists as stocks~~
    # F90 / CL-352 (2026-10-20): the premise is false since CL-301 classed the
    # universe's spot metals (XAUUSD / XAGUSD / XPTUSD / XPDUSD.FOREX)
    # `commodity`; the ETC names (SGLN, PHAU ...) are classed `equity` and keep
    # STK by that route. Searched as STK, spot gold resolved to an unrelated OTC
    # stock (conid 58430358) on the authenticated gateway. IBKR lists spot
    # London metals as secType CMDTY.
    "commodity": "CMDTY",
}

#: F90 / CL-352: the secTypes the gateway's `secdef/search` can answer. IBKR's
#: own OpenAPI spec (IB REST API 2.41.0, `POST /iserver/secdef/search`) enumerates
#: `STK`, `IND` and `BOND`; `CASH` is undocumented but MEASURED to work on the
#: authenticated gateway (CHF.ZAR, 2026-09-29). A secType outside this set has
#: NO search route: it resolves only from `ibkr.symbol_to_conid`, written from an
#: authenticated read, and that conid is checked against the contract's own
#: definition before it is used.
SEARCHABLE_SEC_TYPES = ("STK", "CASH")


def sec_type_for(symbol: str) -> Tuple[str, str]:
    """IBKR's `secType` for one of our symbols, with the basis.

    Asks `testing/asset_access.asset_class_of`, which `G13` made the authority —
    the registered schedule's own declared class first, the vendor suffix only as
    a fallback. A second suffix map here would be the duplication `G13` removed.
    """
    from adaptive_apex.testing.asset_access import asset_class_of
    cls = asset_class_of(symbol)
    if cls is None:
        raise PreviewRefused(
            f"{symbol}: no asset class resolves for it, so no secType can be "
            "chosen. A previous version defaulted to STK, which is how an fx "
            "cross came to be searched as a stock (2026-09-27).")
    if cls not in SEC_TYPE_BY_CLASS:
        raise PreviewRefused(
            f"{symbol}: asset class {cls!r} declares no IBKR secType. Declaring "
            f"one is a deliberate act; defaulting to STK is the defect.")
    return SEC_TYPE_BY_CLASS[cls], f"asset_class_of -> {cls}"


def available_cash_pairs(session, base_url: str, currency: str,
                         timeout: int) -> set:
    """Every quote currency `currency` has an IDEALPRO CASH pair against.

    **This is how an fx absence is PROVEN.** `secdef/search` answering
    "No symbol found" is the venue declining a query; `secdef/info` on the base
    contract enumerates what exists. Measured on the authenticated gateway,
    2026-09-29: CHF quotes against 11 currencies including ZAR and NOT SGD; MXN
    against JPY alone; ZAR against JPY alone; SGD against CNH, HKD and JPY.
    """
    r = session.post(f"{base_url}/v1/api/iserver/secdef/search",
                     json={"symbol": currency, "secType": "CASH"},
                     timeout=timeout)
    r.raise_for_status()
    rows = r.json()
    if not isinstance(rows, list):
        raise PreviewRefused(
            f"{currency}: the CASH search for the base returned "
            f"{type(rows).__name__}, so the pairs cannot be enumerated")
    conid = next((x.get("conid") for x in rows
                  if "IDEALPRO" in str(x.get("companyHeader", "")).upper()), None)
    if conid is None:
        raise PreviewRefused(
            f"{currency}: no IDEALPRO base contract in the CASH search, so there "
            f"is nothing to enumerate pairs from")
    info = session.get(f"{base_url}/v1/api/iserver/secdef/info",
                       params={"conid": str(conid), "secType": "CASH"},
                       timeout=timeout)
    info.raise_for_status()
    detail = info.json()
    if not isinstance(detail, list):
        raise PreviewRefused(
            f"{currency}: secdef/info returned {type(detail).__name__}, so the "
            f"pairs cannot be enumerated")
    return {str(x.get("currency")).upper() for x in detail if x.get("currency")}


def resolve_conid(session, base: str, symbol: str, timeout: int,
                  configured: Dict[str, str]) -> Tuple[str, str]:
    bare = symbol.split(".")[0]
    sec_type, basis = sec_type_for(symbol)
    if bare in configured:
        if sec_type not in SEARCHABLE_SEC_TYPES:
            _verify_registered_conid(session, base, symbol, bare, sec_type,
                                     str(configured[bare]), timeout)
        return str(configured[bare]), "config symbol_to_conid"
    if sec_type not in SEARCHABLE_SEC_TYPES:
        raise PreviewRefused(
            f"{symbol}: secType {sec_type} ({basis}) has no documented secdef "
            f"search (IBKR OpenAPI 2.41.0 lists STK, IND, BOND; CASH measured), "
            f"so it is never searched: register its conid in "
            f"ibkr.symbol_to_conid from an authenticated read. Searched as a "
            f"stock, spot gold resolved to an unrelated OTC stock (CL-352)")
    if (sec_type == "STK" and _L.is_listing_suffix(symbol)
            and _L.listings_for(symbol) is None):
        raise PreviewRefused(
            f"{symbol}: the suffix {_L.suffix_of(symbol)} names a market with no "
            f"row in execution/ibkr_listing.SUFFIX_LISTINGS, so the listing a "
            f"search row is on cannot be checked and nothing is searched. Add "
            f"the market's IBKR exchange codes there, with their basis (CL-1364)")
    # **A CASH PAIR IS SEARCHED IN ITS DOTTED FORM.** Measured against the live
    # gateway on 2026-09-29: `{"symbol": "CHF.ZAR", "secType": "CASH"}` returns the
    # cross, conid 208558349.
    #
    # The first version of this fix searched the BASE currency and matched the
    # quote currency out of the rows. **The quote currency is not in that response
    # at all** — a CASH search for `CHF` returns the Swiss-franc base contract
    # (`description: "IDEALPRO"`) plus two unrelated equities that happen to be
    # ticker CHF. So the matcher could never have worked; it passed only against my
    # own stub, written to the shape I had assumed. Its REFUSAL is what saved it
    # from pricing the base contract as the cross.
    query = f"{bare[:3]}.{bare[3:]}" if sec_type == "CASH" and len(bare) == 6 \
        else bare

    r = session.post(f"{base}/v1/api/iserver/secdef/search",
                     json={"symbol": query, "secType": sec_type},
                     timeout=timeout)
    r.raise_for_status()
    payload = r.json()

    # **THE SHAPE IS CHECKED BEFORE IT IS INDEXED.** `payload or []` guards an
    # empty body and nothing guarded a dict, so the venue's own error object
    # surfaced as `KeyError: 0` naming neither the venue, the symbol nor the
    # response (2026-09-27, `CHFZAR.FOREX`).
    if isinstance(payload, dict):
        detail = (payload.get("error") or payload.get("message")
                  or payload.get("statusCode") or payload)
        extra = ""
        if sec_type == "CASH" and len(bare) == 6:
            # **AN ABSENCE CLAIM GETS A POSITIVE SEARCH**, which is the estate's
            # own rule and not politeness: "No symbol found" is the venue declining
            # a query, and reading it as "the pair does not exist" is an inference.
            # `available_cash_pairs` enumerates what the base DOES quote against,
            # so the refusal carries the list rather than the guess.
            try:
                pairs = available_cash_pairs(session, base, bare[:3], timeout)
                extra = (f" The base {bare[:3]} quotes against "
                         f"{len(pairs)} currencies and {bare[3:]} is "
                         f"{'AMONG' if bare[3:] in pairs else 'NOT among'} them: "
                         f"{', '.join(sorted(pairs))}.")
            except Exception as exc:                        # pragma: no cover
                extra = f" (enumeration also failed: {str(exc)[:80]})"
        raise PreviewRefused(
            f"{symbol}: secdef search returned an OBJECT, not a list of "
            f"contracts — the venue declined the query rather than answering it. "
            f"secType {sec_type} ({basis}), symbol {query!r}. Response: "
            f"{str(detail)[:200]}.{extra}")
    if not isinstance(payload, list):
        raise PreviewRefused(
            f"{symbol}: secdef search returned {type(payload).__name__}, which is "
            f"neither a list of contracts nor an error object. Nothing is guessed "
            f"from it.")
    rows = payload
    if not rows:
        raise PreviewRefused(
            f"{symbol}: secdef search returned nothing for secType {sec_type} "
            f"({basis}), symbol {query!r}")

    if sec_type == "CASH" and len(bare) == 6:
        # The dotted search returns the cross itself, so the check is that the row
        # IS the cross — not that some row can be matched to it. A row whose symbol
        # is not the pair asked for would be a different contract, and substituting
        # it would price a different cross.
        want = query.upper()
        rows = [x for x in rows if str(x.get("symbol", "")).upper() == want]
        if not rows:
            raise PreviewRefused(
                f"{symbol}: the dotted CASH search for {query!r} returned rows, "
                f"but none whose symbol IS {query!r}. The cross is NOT substituted "
                f"by a near match — that would price a different pair.")

    # F90 / CL-352: THE ROW MUST BE THE CONTRACT ASKED FOR. The search returns
    # near matches (an OTC stock named like a metal, a share class, a different
    # listing); taking the first row priced whatever came back. A row is used
    # only when its own `symbol` is the one asked for and its own `sections`
    # carry the secType asked for (both properties of the documented
    # secdefSearchResponse); otherwise the near matches are named and refused.
    if not (sec_type == "CASH" and len(bare) == 6):
        want = bare.upper()
        named = [x for x in rows if str(x.get("symbol", "")).upper() == want
                 and any(str(sec.get("secType", "")).upper() == sec_type
                         for sec in (x.get("sections") or []))]
        if not named:
            seen = [(x.get("symbol"), x.get("conid"),
                     [sec.get("secType") for sec in (x.get("sections") or [])])
                    for x in rows[:5]]
            raise PreviewRefused(
                f"{symbol}: the secdef search for {query!r} returned no row whose "
                f"own symbol is {want!r} with a {sec_type} section; rows seen "
                f"{seen}. A near match is a different contract and is never "
                f"priced (CL-352)")
        rows = named

    # F90 / CL-1364: THE ROW MUST BE ON THE LISTING THE SUFFIX NAMES. CL-352's
    # filter keeps every exact-symbol row, and a name listed on several markets
    # comes back as several of them in the venue's order: `0700.HK` was taken
    # on Frankfurt (FWB), conid 823072172. Only rows on the suffix's own market
    # (`execution/ibkr_listing.SUFFIX_LISTINGS`) are kept; where the answer
    # names listings and none is the suffix's, nothing is priced. A row set
    # that names NO listing at all keeps CL-352's rule (nothing contradicts it).
    if sec_type == "STK" and _L.is_listing_suffix(symbol):
        want = _L.listings_for(symbol)
        seen = [_L.listing_of_row(x) for x in rows]
        own = [x for x, lst in zip(rows, seen) if lst is not None and lst in want]
        if own:
            rows = own
        elif any(lst is not None for lst in seen):
            raise PreviewRefused(
                f"{symbol}: the secdef search for {query!r} returned "
                f"{len(rows)} row(s) with the symbol, on listing(s) "
                f"{sorted({s for s in seen if s})}, and none on the market "
                f"{_L.suffix_of(symbol)} names ({sorted(want)}). Another "
                f"listing is another currency, fee schedule and book, and is "
                f"never priced as this instrument (CL-1364)")

    first = rows[0]
    conid = first.get("conid") or first.get("conId")
    if not conid:
        raise PreviewRefused(f"{symbol}: search row carries no conid: {first}")
    label = (first.get("description") or first.get("companyName") or "?")
    return str(conid), f"secdef search {sec_type} ({label})"


def _verify_registered_conid(session, base: str, symbol: str, bare: str,
                             sec_type: str, conid: str, timeout: int) -> None:
    """F90 / CL-352: a REGISTERED conid for a secType with no search route is
    checked against the contract's own definition (`GET /iserver/contract/
    {conid}/info`: `instrument_type`, `symbol`) before anything is priced, so a
    mistyped or stale conid is refused by name rather than priced."""
    r = session.get(f"{base}/v1/api/iserver/contract/{conid}/info", timeout=timeout)
    r.raise_for_status()
    info = r.json() if isinstance(r.json(), dict) else {}
    got_type = str(info.get("instrument_type") or "").upper()
    got_sym = str(info.get("symbol") or "").upper()
    if got_type != sec_type or got_sym != bare.upper():
        raise PreviewRefused(
            f"{symbol}: registered conid {conid} is instrument_type {got_type!r}, "
            f"symbol {got_sym!r}, not {sec_type} {bare.upper()!r}: a registered "
            f"conid that is not the contract asked for is refused, never priced "
            f"(CL-352)")


# ---------------------------------------------------------------------------
# CL-805 (register row G38 `CP-PREVIEW-PENCE`, F82, 2026-11-20): what the quote
# IS. `research/R-CL805-preview-pence.md`. Before this the snapshot price was
# divided into the notional with no unit, no currency and no kind: six stored
# LSE previews were about 100x too small (a pence price against a notional
# named USD), a `C` or `H` price was sized as a live trade with its prefix
# dropped, and a cold first snapshot refused the run.
# ---------------------------------------------------------------------------

#: Field 31's documented prefixes and the kind each names. R1 — PRIMARY SOURCE,
#: read second-hand (the doc host returns 403; note §6, S1, grade B): IBKR Web
#: API v1.0 market data fields, 31 "may contain one of the following prefixes:
#: C - Previous day's closing price. H - Trading has halted." A letter outside
#: this table is not dropped and not read as a price.
PRICE_PREFIX_KIND = {"C": "previous_close", "H": "halted"}

#: The kinds a snapshot price may SIZE an order by, on the fallback route only
#: (the main route sizes from the venue's own money price and needs no quote).
#: A previous close and a halted price are not a live trade.
SIZING_KINDS = ("last", "bid", "ask")

#: How many times the snapshot is read before it is recorded as absent, and
#: the wait between reads. R1 — CHOSEN A PRIORI on a primary source read
#: second-hand (note §6, S2, grade B): IBKR's "This initial request will not
#: deliver any data, but rather makes the stream available for future snapshot
#: requests", so ONE retry is the documented need; a third read and one second
#: are margin for a slow stream. Neither figure enters a size: a snapshot that
#: never warms leaves the unit UNCHECKED, never the order unsized.
SNAPSHOT_ATTEMPTS = 3
SNAPSHOT_WAIT_S = 1.0

#: The band a DERIVED price unit must sit in, as a multiple of the declared
#: one, to read AGREES. R1 — CHOSEN A PRIORI: a venue's price unit is a power
#: of ten of its currency (the contract's price magnifier; note §6, S3), so a
#: wrong declaration is out by 10x or 100x, and a factor of two either way
#: separates those from a day's price move between a previous close and the
#: venue's price. DERIVED FROM DATA beside it: the ten stored rows sit at
#: 0.9971 to 1.001 of their declared unit (`ibkr_cost_previews.jsonl`, note §1).
UNIT_BAND = (0.5, 2.0)

#: How far the amount the venue priced may sit from the notional asked, beyond
#: the rounding of the quantity to 4 decimals, before the size check FAILS.
#: R1 — CHOSEN A PRIORI at 1%, with its data beside it: the size comes from the
#: venue's own quantity-1 price seconds earlier, and the widest gap the store
#: holds between a price and the venue's is 0.29% (ISUS, 2026-10-01, snapshot
#: against venue; note §1). What it must catch is 10x and 100x.
SIZE_TOLERANCE = 0.01
QUANTITY_DECIMALS = 4


def parse_price(v: Any) -> Tuple[Optional[float], str]:
    """`(value, kind)` of one snapshot price field, the prefix KEPT as the kind.

    '8308.00' -> (8308.0, 'last'); 'C8308.00' -> (8308.0, 'previous_close');
    'H8308.00' -> (8308.0, 'halted'). An absent field is (None, 'absent'); a
    prefix `PRICE_PREFIX_KIND` does not declare, or text that is not one
    number, is (None, 'unknown ...') and is never read as a price. `_num`
    stays the commission reader: it takes the upper of a range and ignores
    letters, which is right for 'USD 0.35' and wrong for a quote.
    """
    if v is None or isinstance(v, bool):
        return None, "absent"
    if isinstance(v, (int, float)):
        return (float(v), "last") if v > 0 else (None, "absent")
    s = str(v).strip().replace(",", "")
    if not s:
        return None, "absent"
    m = re.fullmatch(r"([A-Za-z]?)(\d+(?:\.\d+)?)", s)
    if not m:
        return None, f"unknown text {str(v)[:20]!r}"
    prefix, value = m.group(1), float(m.group(2))
    if prefix and prefix not in PRICE_PREFIX_KIND:
        return None, f"unknown prefix {prefix!r}"
    if value <= 0:
        return None, "absent"
    return value, PRICE_PREFIX_KIND.get(prefix, "last")


def snapshot_price(session, base: str, conid: str, timeout: int,
                   sleep=None) -> Dict[str, Any]:
    """The snapshot's price with what it IS: value, kind, field, raw text, the
    raw row and how many reads it took. Field 31 first, then bid (84), then
    ask (86). The first read is IBKR's pre-flight and may carry nothing, so it
    is read up to `SNAPSHOT_ATTEMPTS` times; a snapshot that never carries a
    price returns `price` None and its last raw row, and the caller decides."""
    import time
    sleep = sleep or time.sleep
    out = {"price": None, "kind": "absent", "field": None, "raw": None,
           "attempts": 0, "raw_row": None}
    for attempt in range(1, SNAPSHOT_ATTEMPTS + 1):
        r = session.get(f"{base}/v1/api/iserver/marketdata/snapshot",
                        params={"conids": conid, "fields": "31,84,86"}, timeout=timeout)
        r.raise_for_status()
        payload = r.json()
        row = payload[0] if isinstance(payload, list) and payload \
            and isinstance(payload[0], dict) else {}
        out["attempts"], out["raw_row"] = attempt, row
        unread = None
        for field, as_kind in (("31", None), ("84", "bid"), ("86", "ask")):
            value, kind = parse_price(row.get(field))
            if value is not None:
                out.update(price=value, kind=as_kind or kind, field=field,
                           raw=str(row.get(field)))
                return out
            if kind != "absent" and unread is None:
                unread = (field, kind, str(row.get(field)))
        if unread is not None:          # a field is there and is not a price
            out.update(kind=unread[1], field=unread[0], raw=unread[2])
            return out
        if attempt < SNAPSHOT_ATTEMPTS:
            sleep(SNAPSHOT_WAIT_S)
    return out


def declared_listing(symbol: str) -> Tuple[Optional[float], Optional[str]]:
    """`(price units per listing-currency unit, listing currency)` as the cost
    registry DECLARES them for this symbol on IBKR, each None when undeclared.
    The one table (`cost_registry.PRICE_UNITS_PER_LISTING_UNIT`, CL-713) and
    the one currency map; a second copy here would be R-002."""
    from adaptive_apex.execution.cost_registry import (
        LISTING_CURRENCY, PRICE_UNITS_PER_LISTING_UNIT)
    return (PRICE_UNITS_PER_LISTING_UNIT.get(("ibkr", str(symbol))),
            LISTING_CURRENCY.get(str(symbol)) or None)


def unit_check(declared: Optional[float], derived: Optional[float]) -> str:
    """AGREES / DISAGREES / UNDECLARED / UNCHECKED, with the figures."""
    if derived is None:
        return ("UNCHECKED: no snapshot price and money price to derive the "
                "unit from in this run")
    if declared is None:
        return (f"UNDECLARED: this run derives {derived:.4g} price units per "
                f"currency unit; declare the listing in cost_registry."
                f"PRICE_UNITS_PER_LISTING_UNIT from it")
    lo, hi = UNIT_BAND
    if lo <= derived / declared <= hi:
        return "AGREES"
    return (f"DISAGREES: cost_registry declares {declared:g} and this run "
            f"derives {derived:.4g}; two owners disagree and neither is taken "
            f"as right here")


def size_check(notional: float, notional_ccy: Optional[str], quantity: float,
               ordered: Optional[float], ordered_ccy: Optional[str]) -> str:
    """OK / FAILED / UNCHECKED: what the venue priced against what was asked."""
    if ordered is None:
        return "UNCHECKED: the venue stated no amount for the order it priced"
    if notional_ccy is None:
        return "UNCHECKED: the notional's currency is not known for this listing"
    if ordered_ccy != notional_ccy:
        return (f"FAILED: asked {notional:,.2f} {notional_ccy}, the venue "
                f"priced {ordered:,.2f} {ordered_ccy}")
    allowed = SIZE_TOLERANCE + 0.5 * 10 ** -QUANTITY_DECIMALS / quantity
    off = abs(ordered / notional - 1.0)
    if off > allowed:
        return (f"FAILED: asked {notional:,.2f} {notional_ccy}, the venue "
                f"priced {ordered:,.2f} ({ordered / notional:.4g}x; allowed "
                f"within {allowed:.2%})")
    return "OK"


def failed_checks(rows: List[dict]) -> List[str]:
    """One line per row whose size check FAILED or whose unit DISAGREES."""
    out = []
    for r in rows:
        for key in ("size_check", "price_unit_check"):
            word = str(r.get(key) or "")
            if word.startswith(("FAILED", "DISAGREES")):
                out.append(f"{r.get('symbol')} {r.get('side')} {key}: {word}")
    return out



#: `Y08 CP-PREVIEW-UNITS` (2026-10-01, addendum 473). What the venue says it
#: actually priced. IBKR returns `amount.amount` as e.g.
#: "10.03 GBP (0.1222 Shares)" — the notional in the CONTRACT's currency, which
#: is not necessarily the one the caller asked in.
_ORDERED_AMOUNT = re.compile(
    r"^\s*([0-9][0-9,]*\.?[0-9]*)\s+([A-Z]{3})\b")


def parse_ordered_amount(response: Dict[str, Any]) -> Tuple[Optional[float],
                                                            Optional[str]]:
    """`(amount, currency)` the venue says it priced, or `(None, None)`.

    The request asks for a notional in one currency and the venue sizes in the
    contract's. Reading it back is the only way to know what was ordered
    without an FX rate and a minor-unit guess, and the venue states it plainly.
    """
    amount = (response or {}).get("amount") or {}
    text = str(amount.get("amount") or "")
    m = _ORDERED_AMOUNT.match(text)
    if not m:
        return None, None
    try:
        return float(m.group(1).replace(",", "")), m.group(2)
    except ValueError:
        return None, None

def preview(session, base: str, account: str, conid: str, side: str,
            quantity: float, timeout: int) -> Dict[str, Any]:
    body = {"orders": [{"conid": int(conid), "orderType": "MKT", "side": side,
                        "quantity": quantity, "tif": "DAY"}]}
    r = session.post(f"{base}/v1/api/iserver/account/{account}/orders/whatif",
                     json=body, timeout=timeout)
    r.raise_for_status()
    return {"request": body, "response": r.json()}


def _size(session, base: str, account: str, conid: str, symbol: str,
          notional: float, timeout: int, sleep) -> Dict[str, Any]:
    """The quantity for `notional`, and everything the row says about how it
    was reached (CL-805).

    THE ROUTE: ask the venue what ONE share costs (a what-if at quantity 1,
    which places nothing) and divide the notional by that. The answer is in
    the listing's own currency and in money, so no price unit and no rate is
    guessed; the notional is therefore IN THE LISTING'S CURRENCY, as the venue
    names it. This is how the 2026-10-05 ISUS tier run was sized by hand
    (`artifacts/ibkr_tier_2026-10-05/measurement.json`: the share price
    "DERIVED FROM THE BROKER'S OWN RESPONSE").

    THE SNAPSHOT is read for the record and for one check: its price over the
    venue's money price is the listing's price unit, compared with the one
    `cost_registry` declares. A snapshot that never warms costs the check,
    not the measurement.

    THE FALLBACK, when the venue's quantity-1 answer states no amount: the
    snapshot price over the DECLARED unit, only for a live price kind. With
    no declared unit a stock is refused; a secType whose unit was never the
    question (fx, metals) is sized as it always was, and the row says so.
    """
    unit, declared_ccy = declared_listing(symbol)
    snap = snapshot_price(session, base, conid, timeout, sleep)
    px = snap["price"]
    out = {"last_price": px, "price_kind": snap["kind"], "price_raw": snap["raw"],
           "price_field": snap["field"], "snapshot_attempts": snap["attempts"],
           "snapshot_raw": snap["raw_row"], "price_unit_declared": unit,
           "price_unit_derived": None, "venue_price_per_share": None}
    try:
        probe = preview(session, base, account, conid, "BUY", 1, timeout)
        money, ccy = parse_ordered_amount(probe["response"])
        out["probe"] = probe
    except Exception as exc:                 # noqa: BLE001 - recorded, then the fallback
        money, ccy = None, None
        out["probe"] = {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}
    if money and money > 0:
        if declared_ccy and ccy != declared_ccy:
            raise PreviewRefused(
                f"{symbol}: the venue prices this contract in {ccy} and "
                f"cost_registry.LISTING_CURRENCY declares {declared_ccy}. It is "
                f"a different contract or a wrong declaration; neither is "
                f"priced. Nothing written.")
        qty = round(notional / money, QUANTITY_DECIMALS)
        if qty <= 0:
            raise PreviewRefused(
                f"{symbol}: {notional:,.2f} {ccy} is under {10 ** -QUANTITY_DECIMALS:g} "
                f"of a share at {money:,.2f} {ccy}; nothing to size")
        if px:
            out["price_unit_derived"] = px / money
        out.update(quantity=qty, notional_currency=ccy, venue_price_per_share=money,
                   sized_by="venue what-if at quantity 1 (the venue's own money "
                            "price per share, in the listing's currency)",
                   price_unit_check=unit_check(unit, out["price_unit_derived"]))
        return out
    # ---- the fallback: no money price from the venue
    try:
        sec_type = sec_type_for(symbol)[0]
    except PreviewRefused:
        sec_type = "STK"
    if unit is None and sec_type == "STK":
        raise PreviewRefused(
            f"{symbol}: the venue's quantity-1 what-if stated no amount, and the "
            f"listing's price unit is not declared (cost_registry."
            f"PRICE_UNITS_PER_LISTING_UNIT), so a snapshot price cannot be "
            f"turned into a size without guessing pence or pounds. Nothing "
            f"written.")
    if not px:
        raise PreviewRefused(
            f"{symbol}: no money price from the venue and no price in "
            f"{snap['attempts']} snapshot read(s) ({snap['kind']}); cannot size")
    if snap["kind"] not in SIZING_KINDS:
        raise PreviewRefused(
            f"{symbol}: the only price is a {snap['kind']} ({snap['raw']!r}), "
            f"which is not a live trade, and the venue's quantity-1 what-if "
            f"stated no amount; it is not sized from")
    qty = round(notional / (px / (unit or 1.0)), QUANTITY_DECIMALS)
    if qty <= 0:
        raise PreviewRefused(f"{symbol}: {notional:,.2f} sizes to no quantity at {px}")
    out.update(quantity=qty, notional_currency=declared_ccy if unit is not None else None,
               sized_by=("snapshot price over the declared unit (the venue's "
                         "quantity-1 what-if stated no amount)" if unit is not None else
                         f"snapshot price, unit not declared for secType {sec_type} "
                         f"(as before CL-805; the size is unchecked)"),
               price_unit_check=unit_check(unit, None))
    return out


def run(*, on: str, specs: List[Tuple[str, float]], session, base: str,
        timeout: int, configured: Dict[str, str], out_path: str = OUT,
        sleep=None) -> List[dict]:
    r = session.post(f"{base}/v1/api/iserver/auth/status", timeout=timeout)
    if r.status_code != 200 or not (r.json() or {}).get("authenticated"):
        raise PreviewRefused(f"session NOT authenticated (http {r.status_code}); "
                             f"log in at {base} first. Nothing written.")
    r = session.get(f"{base}/v1/api/iserver/accounts", timeout=timeout)
    r.raise_for_status()
    accts = (r.json() or {}).get("accounts") or []
    if len(accts) != 1:
        raise PreviewRefused(f"expected exactly one account, got {accts!r}")
    account = accts[0]
    rows = []
    for symbol, notional in specs:
        if notional <= 0:
            raise PreviewRefused(f"{symbol}: notional must be positive")
        conid, how = resolve_conid(session, base, symbol, timeout, configured)
        sized = _size(session, base, account, conid, symbol, notional, timeout, sleep)
        px, qty, notional_ccy = sized["last_price"], sized["quantity"], sized["notional_currency"]
        for side in ("BUY", "SELL"):
            got = preview(session, base, account, conid, side, qty, timeout)
            comm, where = parse_commission(got["response"])
            # `Y08 CP-PREVIEW-UNITS` (2026-10-01, addendum 473): size is in the
            # CONTRACT's currency and quote unit, which is not necessarily the
            # one the caller asked in — a requested USD 1,000 on ISUS (GBP,
            # quoted in pence) was priced by the venue as "10.03 GBP". So the
            # bps is computed against what was ORDERED, and is withheld with a
            # reason when the currencies differ rather than printed wrong.
            ordered, ordered_ccy = parse_ordered_amount(got["response"])
            bps, bps_absent = None, None
            if comm is None:
                bps_absent = "no commission in the response"
            elif ordered is None:
                bps_absent = ("the response did not state the amount it priced, "
                              "so the true notional is unknown")
            elif ordered_ccy != "USD":
                bps_absent = (f"the venue priced {ordered:,.2f} {ordered_ccy} "
                              f"while the commission is USD; no rate is "
                              f"applied here, so no bps is claimed")
            else:
                bps = comm / ordered * 1e4
            # CL-805: what the venue priced against what was asked. A FAILED
            # row is still a record of the venue's answer, and claims no bps.
            sized_ok = size_check(notional, notional_ccy, qty, ordered, ordered_ccy)
            if sized_ok.startswith("FAILED"):
                bps, bps_absent = None, f"the size check failed ({sized_ok[8:]})"
            row = {"run_on": on, "symbol": symbol, "conid": conid, "conid_source": how,
                   "side": side,
                   # CL-805: `notional_usd` is a number only when the notional
                   # IS dollars. It was written for GBP orders before; the
                   # asked figure and its currency are `notional` and
                   # `notional_currency` on every row.
                   "notional_usd": notional if notional_ccy == "USD" else None,
                   "notional": notional, "notional_currency": notional_ccy,
                   "last_price": px, "price_kind": sized["price_kind"],
                   "price_raw": sized["price_raw"], "price_field": sized["price_field"],
                   "snapshot_attempts": sized["snapshot_attempts"],
                   "snapshot_raw": sized["snapshot_raw"],
                   "sized_by": sized["sized_by"],
                   "venue_price_per_share": sized["venue_price_per_share"],
                   "probe": sized["probe"],
                   "price_unit_declared": sized["price_unit_declared"],
                   "price_unit_derived": sized["price_unit_derived"],
                   "price_unit_check": sized["price_unit_check"],
                   "size_check": sized_ok,
                   "quantity": qty, "commission_usd": comm,
                   "ordered_amount": ordered, "ordered_currency": ordered_ccy,
                   "commission_bps": bps,
                   "commission_bps_absent": bps_absent,
                   "commission_found_at": where, "request": got["request"],
                   "raw_response": got["response"],
                   "basis": "IBKR Client Portal API order preview (whatif): the broker's "
                            "own estimate; no order placed. **commission_bps is "
                            "against the amount the VENUE says it priced "
                            "(`ordered_amount`), never the requested notional** — "
                            "the two differ whenever the contract's currency or "
                            "quote unit differs from the request, and the bps is "
                            "withheld with a stated reason rather than printed "
                            "wrong (Y08, addendum 473). **The notional is in "
                            "`notional_currency`, the listing's own, and the "
                            "quantity comes from `sized_by`** (CL-805)"}
            rows.append(row)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    from adaptive_apex.governance.locked_append import open_append
    with open_append(out_path, "a", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
            fh.flush()  # F98 / CL-336: one write call per record
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", required=True)
    ap.add_argument("--symbol", action="append", required=True,
                    help="SYMBOL:NOTIONAL in the LISTING's currency, e.g. AMD.US:33 "
                         "is USD 33 and ISUS:1000 is GBP 1,000 (repeatable)")
    args = ap.parse_args(argv)
    cfg = yaml.safe_load(open(CFG, encoding="utf-8"))
    ib = cfg.get("ibkr") or {}
    base = (ib.get("gateway_url") or "").rstrip("/")
    if not base:
        print("no ibkr.gateway_url in config/system.yaml")
        return 2
    import requests
    s = requests.Session()
    s.verify = bool(ib.get("verify_tls", False))
    s.headers["User-Agent"] = "adaptive-apex-cost-preview"
    specs = []
    for item in args.symbol:
        sym, _, notional = item.partition(":")
        specs.append((sym, float(notional or 0)))
    try:
        rows = run(on=args.on, specs=specs, session=s, base=base,
                   timeout=int(ib.get("timeout_s", 10)),
                   configured=dict(ib.get("symbol_to_conid") or {}))
    except PreviewRefused as exc:
        print(f"REFUSED: {exc}")
        return 1
    for r in rows:
        print(f"{r['symbol']:10s} {r['side']:4s} {r['notional_currency'] or '???'} "
              f"{r['notional']:>9.2f} qty {r['quantity']:>9.4f} "
              f"commission {r['commission_usd']} USD "
              + (f"({r['commission_bps']:.4g} bps) "
                 if r.get('commission_bps') is not None
                 else f"[no bps: {r['commission_bps_absent']}] ")
              + f"via {r['commission_found_at']}"
              + (f" | venue priced {r['ordered_amount']:,.2f} "
                 f"{r['ordered_currency']}"
                 if r.get('ordered_amount') is not None else ""))
    print(f"{len(rows)} preview(s) appended to {OUT}")
    failed = failed_checks(rows)
    for line in failed:
        print(f"CHECK: {line}")
    for r in rows[::2]:
        if str(r.get("price_unit_check") or "").startswith(("UNDECLARED", "UNCHECKED")):
            print(f"NOTE: {r['symbol']} price unit {r['price_unit_check']}")
    return 3 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
