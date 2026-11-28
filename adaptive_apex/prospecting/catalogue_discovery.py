"""Vendor-catalogue discovery — the universe layer's designed-but-unbuilt
node, closed 2026-09-09 (addendum 231; the operator's question found it,
which is itself the finding the CAPABILITY checker should have raised).

THE ORIGINAL DESIGN (amos_edge_prospecting_v4.yaml, universe_layer): the
graph spans asset class -> market -> segment, populated "from the vendor
catalogue WITHOUT fetching data — the catalogue answers 'could we look'".
v1 shipped a narrowed slice (hardcoded crypto + the certified table);
crypto later got its own feed (kraken_listing_feed); the other classes
never got theirs. This module is that feed for forex, equities and
commodities, under the delegated-admissions ruling (addendum 229): the
operator's per-instrument review is not required — the SCREENS still
decide, fail-closed, exactly as at the gate.

HOW EACH CLASS DISCOVERS (and where its screen basis comes from):
* FOREX — candidates from the vendor pair catalogue SNAPSHOT
  (data/cache/catalogue_forex.json, edge-fetched), bounded to pairs whose
  BOTH currencies already appear in the hand file's ruled pairs: the
  addendum-137 spot-conditions ruling covered those currencies; a NEW
  CURRENCY is a new admission act, never a default. Basis: the ruled
  class rule, per pair.
* EQUITIES — candidates from the certified-index holdings SNAPSHOT
  (data/cache/catalogue_spus.json, verification-dated): membership in a
  board-screened index IS the screen (the certified-index route). No
  snapshot -> no discovery -> a NAMED gap; never a guess.
* COMMODITIES — no API can answer "physically-backed and allocated", so
  the source is a CURATED WATCHLIST below, each entry carrying its
  structural basis (issuer docs, grade B). Extending the watchlist is a
  research act recorded in this file's history.

OUTPUT: ~~config/~~ data/prospecting/instrument_universe_discovered.yaml (R-CL244-5, 2026-10-17:
a machine-written file is a live store and lives under data/; the path owner is
`prospecting/universe_files.py`) — MACHINE-written,
marked, merged UNDER the hand file everywhere (hand wins any symbol
collision, the addendum-210 precedent). Every entry names its basis and
"delegated admission 229 / catalogue discovery 231".
"""

from __future__ import annotations

import json
import os
from typing import Dict, List, Mapping, Optional, Tuple

DISCOVERED_BASENAME = "instrument_universe_discovered.yaml"
FOREX_CATALOGUE = "data/cache/catalogue_forex.json"
SPUS_CATALOGUE = "data/cache/catalogue_spus.json"

#: Non-US exchange routes (added 2026-09-09, addendum 236, operator:
#: "get international equities as well"): snapshot prefix -> (EODHD
#: suffix, region). The certifying board certifies the COMPANY; the
#: listing venue only decides the data route. A prefix not in this map
#: waits NAMED — a route is added here deliberately, never guessed.
#: Share-class dots become dashes in the vendor's convention
#: (CPH:NOVO.B -> NOVO-B.CO).
EXCHANGE_ROUTES: Dict[str, Tuple[str, str]] = {
    "LON": (".LSE", "UK"), "ETR": (".XETRA", "DE"), "EPA": (".PA", "FR"),
    "AMS": (".AS", "NL"), "SWX": (".SW", "CH"), "TYO": (".TSE", "JP"),
    "KRX": (".KO", "KR"), "TSX": (".TO", "CA"), "ASX": (".AU", "AU"),
    "CPH": (".CO", "DK"), "HKG": (".HK", "HK"), "SGX": (".SG", "SG"),
}


def route_listing(raw: str) -> Optional[Tuple[str, str]]:
    """'KRX:005930' -> ('005930.KO', 'KR'); plain US ticker -> None
    (handled by the US path); unmapped prefix -> None (waits named)."""
    if ":" not in raw:
        return None
    prefix, _, local = raw.partition(":")
    route = EXCHANGE_ROUTES.get(prefix.strip().upper())
    if not route or not local.strip():
        return None
    suffix, region = route
    return local.strip().replace(".", "-") + suffix, region


#: Physically-backed metal funds, curated (structural facts are not in
#: any API — each line is a research entry with its basis). Additions are
#: dated; removals are struck, never deleted.
COMMODITY_WATCHLIST: Tuple[Tuple[str, str], ...] = (
    ("IAU.US", "iShares Gold Trust — allocated bars, bar list published "
               "(issuer docs, grade B; watchlist 2026-09-09)"),
    ("IAUM.US", "iShares Gold Trust Micro — same trust structure as IAU "
                "(issuer docs, grade B; watchlist 2026-09-09)"),
    ("AAAU.US", "Goldman Sachs Physical Gold — allocated, London vaulted "
                "(issuer docs, grade B; watchlist 2026-09-09)"),
    ("PLTM.US", "GraniteShares Platinum — physical, allocated "
                "(issuer docs, grade B; watchlist 2026-09-09)"),
)


# ------------------------------------------- F133 / CL-527, CL-528: the ROW
#
# THE GAP (R3, named): admission read only the SPELLING of a vendor symbol
# (a 1-to-6-letter ticker became a .US equity, a six-letter string a FOREX
# pair) and never the row it came from. A fund's holdings file is not a list
# of securities: SEC Rule 6c-11(a)(1) defines portfolio holdings as "the
# securities, assets or other positions held", and (c)(1)(i) asks only for a
# "CUSIP or other identifier" per line (grade A, the rule's own text), so
# the SPWO file's thirteen CASH<ccy> lines are lawful rows that are not
# companies any board certified. What ran in the absence: CHF.US, HKD.US,
# SAR.US ... entered as PASS-business+index, and three of them (HKD.US,
# SAR.US, JPY.US) resolve to LIVE vendor series of unrelated issuers, so no
# staleness check ever stopped them. research/R-CL527-CL528-catalogue-
# admission.md carries the sources, the measurement and the break test.
#
# WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE: every refusal is a record
# with its reason and the row's own words; a refused symbol's earlier
# discovery approval is WITHDRAWN from the screening register
# (`withdraw_refused`), so the synced universe and the creation loop drop it
# on their next pass instead of hunting it until the approval expires; and
# the venue's own listing is read as a witness for every US spelling, so a
# ticker that resolves to an ETF or to nothing is refused with the reading.

#: The US venue listing record (`scripts/fetch_us_listing_venues.py`).
US_LISTING = "data/cache/catalogue_us_listing.json"

#: The vendor listing types that are an equity single. Chosen a priori from
#: the listing's own vocabulary (measured 2026-11-11: FUND, Common Stock,
#: ETF, Mutual Fund, Preferred Stock, Warrant, Unit, Notes, INDEX, BOND,
#: ETC); a certified index's constituent is an issuer's common stock, and
#: the vendor files ADRs under Common Stock too (333 of 346 admitted .US
#: names read Common Stock; the rest are the refusals this fold names).
EQUITY_LISTING_TYPES = frozenset({"Common Stock"})


def _char_value(c: str) -> int:
    """CUSIP/SEDOL/ISIN/FIGI character values: 0-9 as themselves, A=10 ... Z=35."""
    return int(c) if c.isdigit() else ord(c) - 55


def _cusip_ok(x: str) -> bool:
    """CUSIP (ANSI X9.6): 8 characters + a modulus-10 double-add-double
    check digit over the character values (letters A=10; * @ # = 36-38)."""
    if len(x) != 9 or not x[8].isdigit():
        return False
    total = 0
    for i, c in enumerate(x[:8]):
        if c.isdigit() or ("A" <= c <= "Z"):
            v = _char_value(c)
        elif c in "*@#":
            v = 36 + "*@#".index(c)
        else:
            return False
        if i % 2 == 1:
            v *= 2
        total += v // 10 + v % 10
    return (10 - total % 10) % 10 == int(x[8])


def _sedol_ok(x: str) -> bool:
    """SEDOL (LSEG): 6 characters, no vowels, weights 1 3 1 7 3 9, check
    digit (10 - weighted sum mod 10) mod 10."""
    if len(x) != 7 or not x[6].isdigit():
        return False
    if any(c in "AEIOU" or not (c.isdigit() or "A" <= c <= "Z") for c in x[:6]):
        return False
    total = sum(_char_value(c) * w for c, w in zip(x[:6], (1, 3, 1, 7, 3, 9)))
    return (10 - total % 10) % 10 == int(x[6])


def _isin_ok(x: str) -> bool:
    """ISIN (ISO 6166): two-letter country prefix, nine alphanumerics, and a
    Luhn check digit over the string with letters expanded to their values."""
    if len(x) != 12 or not x[:2].isalpha() or not x[-1].isdigit():
        return False
    if not all(c.isdigit() or "A" <= c <= "Z" for c in x):
        return False
    digits = "".join(str(_char_value(c)) for c in x)
    total = 0
    for i, d in enumerate(reversed(digits)):
        n = int(d)
        if i % 2 == 1:
            n *= 2
            n = n // 10 + n % 10
        total += n
    return total % 10 == 0


def _figi_ok(x: str) -> bool:
    """FIGI (OMG FIGI 1.0): 12 characters, no vowels, 'G' third, and a
    modified Luhn over the character values with every second character
    from the left doubled and the digits of each product summed."""
    if len(x) != 12 or x[2] != "G" or not x[-1].isdigit():
        return False
    if not all(c.isdigit() or "A" <= c <= "Z" for c in x):
        return False
    if any(c in "AEIOU" for c in x[:11]):
        return False
    total = 0
    for i, c in enumerate(x[:11]):
        v = _char_value(c)
        if i % 2 == 1:
            v *= 2
        total += sum(int(d) for d in str(v))
    return (10 - total % 10) % 10 == int(x[11])


def identifier_kind(identifier: str) -> Optional[str]:
    """Which security-identifier standard ``identifier`` satisfies by its
    OWN check digit: 'CUSIP', 'SEDOL', 'ISIN', 'FIGI', or None. A cash or
    currency line (CASHCHF), a contingent right (003654100CVR) and a blank
    satisfy none."""
    x = (identifier or "").strip().upper()
    if _figi_ok(x):
        return "FIGI"
    if _isin_ok(x):
        return "ISIN"
    if _cusip_ok(x):
        return "CUSIP"
    if _sedol_ok(x):
        return "SEDOL"
    return None


def holding_refusal(row: Mapping) -> Optional[str]:
    """Why a holdings ROW is not a security, read from the row itself, or
    None when its identifier is a security's by its own check digit."""
    ident = str(row.get("cusip") or "").strip()
    if identifier_kind(ident) is not None:
        return None
    return (f"holdings row is not a security: identifier {ident or '(blank)'!r}"
            " satisfies no security-identifier check digit (CUSIP, SEDOL,"
            f" ISIN, FIGI); the row names it {str(row.get('name') or '')!r},"
            f" weight {row.get('weight_pct')!r}")


def pair_refusal(pair: str) -> Optional[str]:
    """CL-528: why a six-letter vendor pair is not an exchange rate, or None.
    A currency against itself is a constant 1.0 (USDUSD 1h: 35,956 bars,
    one distinct value)."""
    if len(pair) == 6 and pair[:3] == pair[3:]:
        return (f"base equals quote ({pair[:3]}): a constant 1.0, not an "
                "exchange rate")
    return None


def listing_witnesses(listed_on: str, verified_on: str) -> bool:
    """A venue listing can testify that a spelling is NOT listed only when
    it was fetched on or after the holdings date: an older list cannot
    speak for a name listed since."""
    return bool(listed_on) and bool(verified_on) and listed_on >= verified_on


def withdraw_refused(buckets, report: Mapping, *, on: str,
                     protected: set, valid_until: str) -> List[str]:
    """Move every refused symbol's APPROVED verdict to PENDING, with the
    refusal as its basis, unless the symbol is ``protected`` (the hand file
    or the equity table: those approvals rest on a ruling, not on
    discovery). Returns the symbols moved; a second call moves nothing."""
    from adaptive_apex.prospecting.screening_gate import (
        APPROVED, PENDING, ScreenVerdict)
    moved: List[str] = []
    for key in ("equities_refused", "forex_refused"):
        for r in report.get(key) or ():
            sym = str(r.get("symbol"))
            if sym in protected:
                continue
            for v in buckets.all_verdicts():
                if v.instrument != sym or v.bucket != APPROVED:
                    continue
                buckets.put(ScreenVerdict(
                    instrument=sym, venue=v.venue, bucket=PENDING,
                    basis=(f"withdrawn {on} by catalogue discovery (F133 / "
                           f"CL-527, CL-528): {r.get('reason')}; prior "
                           f"approval was: {v.basis}"),
                    screened_on=on, valid_until=valid_until))
                moved.append(sym)
    return sorted(set(moved))


def _load_json(root: str, rel: str) -> Optional[dict]:
    p = os.path.join(root, rel)
    if not os.path.exists(p):
        return None
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _hand_symbols(hand: Mapping) -> set:
    return {str(s.get("symbol")) for entries in (hand or {}).values()
            for s in entries if isinstance(s, dict) and s.get("symbol")}


def _ruled_currencies(hand: Mapping) -> set:
    """The currency set the spot-conditions ruling already covers, read
    from the hand file's own forex pairs (never hardcoded here)."""
    ccys = set()
    for s in (hand or {}).get("forex", []):
        sym = str(s.get("symbol", "")).split(".")[0]
        if len(sym) == 6:
            ccys.add(sym[:3])
            ccys.add(sym[3:])
    return ccys


def discover(hand: Mapping, root: str = ".",
             equity_table_symbols: Optional[set] = None,
             ) -> Tuple[Dict[str, List[dict]], Dict[str, object]]:
    """One discovery pass. Returns (discovered_universe, report). Pure
    over its inputs: snapshots and the hand file in, entries and a
    checkable report out. Nothing here fetches."""
    have = _hand_symbols(hand)
    table = set(equity_table_symbols or ())
    out: Dict[str, List[dict]] = {"commodities": [], "forex": [],
                                  "equities_singles": []}
    report: Dict[str, object] = {"gaps": []}

    fx = _load_json(root, FOREX_CATALOGUE)
    if fx is None:
        report["gaps"].append(
            f"forex: no catalogue snapshot at {FOREX_CATALOGUE} — "
            "discovery waiting on scripts/fetch_catalogues.py")
    else:
        ccys = _ruled_currencies(hand)
        added = []
        fx_refused: List[dict] = []
        taken = set()
        for pair in sorted(set(map(str, fx.get("pairs", [])))):
            if len(pair) != 6 or pair[:3] not in ccys or pair[3:] not in ccys:
                continue     # a new currency is a new admission act
            sym = f"{pair}.FOREX"
            why = pair_refusal(pair)
            if why is not None:
                fx_refused.append({"symbol": sym, "reason": why})
                continue
            reverse = f"{pair[3:]}{pair[:3]}.FOREX"
            if sym in have or sym in taken:
                continue
            if reverse in have or reverse in taken:
                continue     # AUDEUR is EURAUD mirrored — one orientation
                # per pair, or every trial is asked twice (found on the
                # first live run, 2026-09-09: the vendor lists both)
            taken.add(sym)
            out["forex"].append({
                "symbol": sym, "source": "eodhd",
                "screening": "PASS-ratified-spot-conditions",
                "note": ("catalogue discovery 231 under delegated "
                         "admission 229; ruled currency set "
                         f"(snapshot {fx.get('fetched_on')}); spot price "
                         "strategies only — carry monetisation fails")})
            added.append(sym)
        report["forex_added"] = added
        report["forex_refused"] = fx_refused
        report["forex_currency_set"] = sorted(ccys)

    # Certified-index snapshots, MULTI-BOARD (extended 2026-09-09,
    # operator instruction: admit what the certified halal ETFs hold):
    # catalogue_spus.json plus every data/cache/catalogue_certified_*.json
    # — each names its BOARD and verification date. A ticker named by
    # two-plus boards carries the stronger dual-certified basis. Only
    # plain US-route tickers admit (a "KRX:005930"-style listing is
    # stored visibly in its snapshot and waits, NAMED, on a non-US
    # equity data route — never guessed into a .US symbol).
    import glob as _glob
    import re as _re
    boards_of: Dict[str, List[str]] = {}
    snap_dates: List[str] = []
    snaps = []
    spus = _load_json(root, SPUS_CATALOGUE)
    if spus is not None:
        snaps.append(("S&P 500 Shariah via SPUS", spus))
    for p in sorted(_glob.glob(os.path.join(
            root, "data", "cache", "catalogue_certified_*.json"))):
        s = _load_json(root, os.path.relpath(p, root))
        if s is not None:
            snaps.append((str(s.get("board", os.path.basename(p))), s))
    if not snaps:
        report["gaps"].append(
            f"equities: no certified-index snapshot at {SPUS_CATALOGUE} "
            "or catalogue_certified_*.json — discovery waiting on a "
            "verification-dated holdings fetch")
    else:
        plain = _re.compile(r"^[A-Z]{1,6}$")
        regions: Dict[str, str] = {}
        unrouted = []
        refused: Dict[str, dict] = {}
        listing = _load_json(root, US_LISTING)
        venues = (listing or {}).get("venues") or {}
        listed_on = str((listing or {}).get("fetched_on") or "")
        unwitnessed: List[str] = []
        for board, s in snaps:
            snap_dates.append(str(s.get("verified_on")))
            # F133 / CL-527: a snapshot that carries its rows is read row by
            # row; a non-security row is refused by its own record. A
            # tickers-only snapshot (the hand-verified top-25 stubs) has no
            # row to read, and the report names it.
            rows = s.get("holdings")
            bad = set()
            if isinstance(rows, list):
                for r in rows:
                    why = holding_refusal(r)
                    if why is None:
                        continue
                    t = str(r.get("routed") or r.get("ticker") or "")
                    bad.add(t)
                    if plain.match(t):
                        sym = f"{t}.US"
                    else:
                        sym = (route_listing(t) or (t, ""))[0]
                    refused.setdefault(sym, {
                        "symbol": sym, "reason": why, "board": board,
                        "row_name": str(r.get("name") or ""),
                        "row_identifier": str(r.get("cusip") or "")})
            else:
                report.setdefault("equities_rowless_snapshots", []).append(
                    board)
            verified = str(s.get("verified_on") or "")
            for t in set(map(str, s.get("tickers", []))):
                if t in bad:
                    continue
                if plain.match(t) and listing is not None:
                    # The venue's own listing witnesses the US spelling, and
                    # only when it was fetched on or after the holdings date
                    # (an older list cannot speak for a newer listing).
                    entry = venues.get(t)
                    if entry is None and listing_witnesses(listed_on,
                                                           verified):
                        refused.setdefault(f"{t}.US", {
                            "symbol": f"{t}.US", "board": board,
                            "reason": (f"not in the venue listing fetched "
                                       f"{listed_on} (holdings dated "
                                       f"{verified}): no US listing under "
                                       "this spelling")})
                        continue
                    if entry is not None and str(entry.get("type")) \
                            not in EQUITY_LISTING_TYPES:
                        refused.setdefault(f"{t}.US", {
                            "symbol": f"{t}.US", "board": board,
                            "reason": (f"the venue listing fetched "
                                       f"{listed_on} files {t} as "
                                       f"{entry.get('type')!r} on "
                                       f"{entry.get('exchange')}, not an "
                                       "equity single")})
                        continue
                    if entry is None:
                        unwitnessed.append(f"{t}.US")
                if plain.match(t):
                    sym = f"{t}.US"
                    boards_of.setdefault(sym, []).append(board)
                    regions[sym] = "US"
                    continue
                routed = route_listing(t)   # addendum 236: native routes
                if routed:
                    sym, region = routed
                    boards_of.setdefault(sym, []).append(board)
                    regions[sym] = region
                else:
                    unrouted.append(t)
        added = []
        for sym in sorted(boards_of):
            if sym in have or sym in table:
                continue
            boards = sorted(set(boards_of[sym]))
            certif = ("DUAL-CERTIFIED: " if len(boards) > 1 else "") \
                + " + ".join(boards)
            out["equities_singles"].append({
                "symbol": sym, "source": "eodhd",
                "field": "adjusted_close", "region": regions[sym],
                "sector": "unclassified",
                "screening": "PASS-business+index",
                "note": (f"{certif}; holdings snapshot(s) verified "
                         f"{sorted(set(snap_dates))} (certified-index "
                         "route; catalogue discovery 231/235/236 under "
                         "delegated admission 229; the board certifies "
                         "the company — the native listing is only the "
                         "data route)")})
            added.append(sym)
        report["equities_added"] = added
        report["equities_boards"] = len(snaps)
        report["equities_unrouted_waiting"] = sorted(set(unrouted))
        report["equities_refused"] = [refused[k] for k in sorted(refused)
                                      if k not in boards_of]
        report["equities_listing_unwitnessed"] = sorted(set(unwitnessed))
        if listing is None:
            report["gaps"].append(
                f"equities: no venue listing at {US_LISTING} - every US "
                "spelling is admitted UNWITNESSED (identity not read)")

    added = []
    for sym, basis in COMMODITY_WATCHLIST:
        if sym in have:
            continue
        out["commodities"].append({
            "symbol": sym, "source": "eodhd", "field": "adjusted_close",
            "screening": "PASS-physical",
            "note": f"{basis}; catalogue discovery 231 under delegated "
                    "admission 229"})
        added.append(sym)
    report["commodities_added"] = added
    return out, report


def write_discovered(discovered: Dict[str, List[dict]], path: str,
                     *, on: str) -> bool:
    """Machine file, marked; idempotent (same content -> no rewrite)."""
    import yaml
    body = ("# MACHINE-WRITTEN by catalogue discovery (addendum 231).\n"
            "# Merged UNDER config/instrument_universe.yaml — the hand\n"
            "# file WINS any symbol collision. Do not hand-edit; edit\n"
            "# the hand file or the watchlist/snapshots instead.\n"
            + yaml.safe_dump({k: v for k, v in discovered.items() if v},
                             sort_keys=True, allow_unicode=True))
    old = None
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            old = "".join(l for l in fh.readlines()
                          if not l.startswith("# discovered_on:"))
    new_full = body + f"# discovered_on: {on}\n"
    if old is not None and old.strip() == body.strip():
        return False
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(path, new_full, encoding="utf-8")
    return True
