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
        taken = set()
        for pair in sorted(set(map(str, fx.get("pairs", [])))):
            if len(pair) != 6 or pair[:3] not in ccys or pair[3:] not in ccys:
                continue     # a new currency is a new admission act
            sym = f"{pair}.FOREX"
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
        for board, s in snaps:
            snap_dates.append(str(s.get("verified_on")))
            for t in set(map(str, s.get("tickers", []))):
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
