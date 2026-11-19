"""The Kraken listings feed — the venue PROPOSES, the board rules, the
graph stays sovereign. Built 2026-09-08 (addendum 213).

THE GAP (R3, named): the screening board can only rule on candidates it
is GIVEN, and its candidate table was hand-curated — so the venue's
remaining listings were never offered for screening at all. This feed
offers them, and nothing more: a listed pair whose base has NO CATEGORY
in the board's table is queued AWAITING_CATEGORY and admitted NOWHERE
(fail-closed). Category assignment is a Sharia-function judgment
(grade-B practitioner framework, crypto_category_screen's own header)
— a governance act, never this feed's.

FLOW: Kraken public AssetPairs (free, keyless — the ratified
crypto-uncapped lane; cached once per data day) -> USD spot pairs ->
base symbols normalised (Kraken's XBT/XDG legacy names mapped) -> minus
everything already ratified, candidate-listed or screened -> the
remainder queued ONCE each in data/compliance/kraken_listing_queue.jsonl.
When a queued symbol later gains a category in CANDIDATES, the existing
machinery takes over end to end: board verdict -> universe graph ->
screen-on-touch -> synced universe -> hunt. This module never touches
the universe, the buckets or the candidates table.
"""

from __future__ import annotations

import json
import os
from typing import Callable, Dict, List, Optional, Set, Tuple
from adaptive_apex.governance.locked_append import open_append

QUEUE_PATH = "data/compliance/kraken_listing_queue.jsonl"
CACHE_PATH = "data/cache/kraken_asset_pairs.json"

#: Kraken legacy asset codes -> common symbols (the venue's own X/Z
#: prefixed names; grade A in the sense of being Kraken's documented
#: convention, mapped explicitly rather than by prefix-stripping
#: heuristics that would mangle names like XRP).
KRAKEN_ALIASES = {"XBT": "BTC", "XDG": "DOGE"}


def parse_usd_spot_bases(pairs_payload: dict) -> Set[str]:
    """Base symbols of USD-quoted SPOT pairs from Kraken's AssetPairs
    result. The wsname ("GRT/USD") is the clean human pair; dark-pool
    ids carry a '.d' suffix and are excluded; non-USD quotes excluded."""
    bases: Set[str] = set()
    for pair_id, info in (pairs_payload.get("result") or {}).items():
        if pair_id.endswith(".d"):
            continue
        ws = str(info.get("wsname") or "")
        if "/" not in ws:
            continue
        base, quote = ws.split("/", 1)
        if quote != "USD":
            continue
        base = KRAKEN_ALIASES.get(base, base)
        if base and base.isascii():
            bases.add(base)
    return bases


def known_symbols(buckets_path: str = "data/prospecting/screen_buckets.json",
                  ) -> Set[str]:
    """Everything already ratified, candidate-listed, or screened —
    symbols the board has ALREADY seen, which this feed must not
    re-propose."""
    from adaptive_apex.compliance.crypto_screening import (
        GROUP_A_SPOT_ROUTE, GROUP_B_RESEARCH_ONLY,
        RATIFIED_EXTENSION_2026_08_30)
    from adaptive_apex.compliance.crypto_category_screen import CANDIDATES
    known = set(GROUP_A_SPOT_ROUTE) | set(GROUP_B_RESEARCH_ONLY) \
        | set(RATIFIED_EXTENSION_2026_08_30) \
        | {sym for sym, _cat, _rank in CANDIDATES}
    if os.path.exists(buckets_path):
        with open(buckets_path, encoding="utf-8") as fh:
            for v in json.load(fh).get("verdicts", []):
                inst = str(v.get("instrument", ""))
                if inst.endswith("-USD"):
                    known.add(inst[:-4])
    return known


def queued_symbols(queue_path: str = QUEUE_PATH) -> Set[str]:
    if not os.path.exists(queue_path):
        return set()
    from adaptive_apex.governance import jsonl_rows as _jr
    out = set()
    for row in _jr.rows(queue_path):
        out.add(row.get("symbol"))
    return out


def fetch_asset_pairs(on: str, *, cache_path: str = CACHE_PATH,
                      fetch_fn: Optional[Callable[[], dict]] = None) -> dict:
    """Cached once per data day. The live fetch is Kraken's public,
    keyless AssetPairs endpoint — the ratified zero-cost crypto lane."""
    if os.path.exists(cache_path):
        with open(cache_path, encoding="utf-8") as fh:
            cached = json.load(fh)
        if cached.get("_fetched_on") == on:
            return cached
    if fetch_fn is not None:
        payload = fetch_fn()
    else:
        import urllib.request
        req = urllib.request.Request(
            "https://api.kraken.com/0/public/AssetPairs",
            headers={"User-Agent": "apex-listing-feed"})
        with urllib.request.urlopen(req, timeout=30) as r:
            payload = json.loads(r.read())
    payload["_fetched_on"] = on
    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(cache_path, json.dumps(payload), encoding="utf-8")
    return payload


def run_feed(on: str, *, queue_path: str = QUEUE_PATH,
             buckets_path: str = "data/prospecting/screen_buckets.json",
             cache_path: str = CACHE_PATH,
             fetch_fn: Optional[Callable[[], dict]] = None,
             ) -> Dict[str, int]:
    """One pass: propose every USD spot base the board has never seen.
    Idempotent — a symbol queues once, ever. Returns counts."""
    payload = fetch_asset_pairs(on, cache_path=cache_path,
                                fetch_fn=fetch_fn)
    bases = parse_usd_spot_bases(payload)
    known = known_symbols(buckets_path)
    queued = queued_symbols(queue_path)
    new = sorted(bases - known - queued)
    if new:
        os.makedirs(os.path.dirname(queue_path), exist_ok=True)
        with open_append(queue_path, "a", encoding="utf-8") as fh:
            for sym in new:
                fh.write(json.dumps({
                    "symbol": sym, "pair": f"{sym}/USD",
                    "first_seen": on, "status": "AWAITING_CATEGORY",
                    "note": ("Kraken-listed USD spot pair never offered "
                             "to the screening board; category assignment "
                             "is a Sharia-function judgment (governance "
                             "act) — once the symbol gains a category in "
                             "the CANDIDATES table, the board rules and "
                             "the pipeline runs end to end unaided.")},
                    ensure_ascii=False) + "\n")
                fh.flush()  # F98 / CL-336: one write call per record
    return {"listed_usd_spot": len(bases), "already_known": len(bases & known),
            "previously_queued": len(bases & queued), "newly_queued": len(new)}
