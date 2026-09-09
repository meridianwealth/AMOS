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

OUTPUT: config/instrument_universe_discovered.yaml — MACHINE-written,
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

    spus = _load_json(root, SPUS_CATALOGUE)
    if spus is None:
        report["gaps"].append(
            f"equities: no certified-index snapshot at {SPUS_CATALOGUE} — "
            "discovery waiting on a verification-dated holdings fetch")
    else:
        added = []
        for t in sorted(set(map(str, spus.get("tickers", [])))):
            sym = f"{t}.US"
            if sym in have or sym in table:
                continue
            out["equities_singles"].append({
                "symbol": sym, "source": "eodhd",
                "field": "adjusted_close", "region": "US",
                "sector": "unclassified",
                "screening": "PASS-business+index",
                "note": (f"S&P 500 Shariah via SPUS holdings snapshot "
                         f"verified {spus.get('verified_on')} "
                         "(certified-index route; catalogue discovery "
                         "231 under delegated admission 229)")})
            added.append(sym)
        report["equities_added"] = added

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
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(new_full)
    return True
