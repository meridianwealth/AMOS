r"""A node can leave. Today it cannot, and the data cannot tell you which.

`CP-SURV-1` (register F04). The pin: **"a planted delisting is recorded as
a departure on the day it occurs, the prior day's snapshot still carries
the node as listed, and a carried-forward node cannot read as listed after
its venue stops listing it."**

THE GAP, NAMED BEFORE BUILDING (R3)
=====================================
**What is missing:** the departure path. Measured 2026-09-26 over the 26
dated snapshots under `data/prospecting/`:

      129 -> 1,205   nodes, 2026-09-01 to 2026-09-26
          1,076      arrivals
              0      departures
         19,280      node-observations, **every one status="listed"**

**The field a survivorship correction reads is a CONSTANT.** It has held
exactly one value across the entire history of the ledger.

**What the system does today in its absence:** the row states it exactly —
the two readings, *"nothing was delisted in 25 days"* and *"nodes are
carried forward and a departure cannot be represented"*, are
indistinguishable from the data. **Untestable by waiting; testable by
planting**, which is what `tests/test_universe_departures.py` does.

WHY THE STATUS MUST BE DERIVED AND NOT CARRIED
================================================
The third clause of the pin is the load-bearing one. A node carried
forward keeps whatever status it had, so a venue delisting changes
nothing and the node reads `listed` forever. **Carrying a status forward
is what makes a departure unrepresentable**, not the absence of a
`departed` value.

So the status is DERIVED from the venue's own listing, through
`data_vendors/listing_reconciliation` — the same reconciliation `HC-DQ-2`
built, so the estate has one answer to "does this venue list this" rather
than two.

**AND AN UNREAD LISTING DOES NOT DELIST ANYTHING.** That module already
refuses to treat an unavailable listing as an empty one; the same refusal
carries here, because a failed request must never depart the universe.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from ..data_vendors.listing_reconciliation import VendorListing, reconcile

#: The status vocabulary. `delisted` is the value the ledger has never
#: held — its absence is the defect, not a missing feature.
LISTED = "listed"
DELISTED = "delisted"
UNKNOWN = "unknown"
STATUSES = (LISTED, DELISTED, UNKNOWN)

ARRIVED = "ARRIVED"
PRESENT = "PRESENT"
DEPARTED = "DEPARTED"
TRANSITIONS = (ARRIVED, PRESENT, DEPARTED)


@dataclass(frozen=True)
class Transition:
    instrument: str
    kind: str
    on: str
    status: str
    reason: str


def _nodes(snapshot: dict) -> Dict[str, dict]:
    return {str(n.get("instrument")): n for n in snapshot.get("nodes", [])}


def diff(previous: Optional[dict], current: dict) -> List[Transition]:
    """Every node's transition between two dated snapshots.

    **A DEPARTURE is recorded on the day it occurs**, which is the day of
    the snapshot that no longer carries it as listed — not the day someone
    notices. The prior snapshot is left exactly as it was: history is not
    rewritten when a name leaves, because a breadth build as of that date
    must still see what was listed then.
    """
    on = str(current.get("taken_on", ""))
    now = _nodes(current)
    before = _nodes(previous) if previous else {}
    out: List[Transition] = []

    for instrument, node in sorted(now.items()):
        status = str(node.get("status", LISTED))
        if instrument not in before:
            out.append(Transition(instrument, ARRIVED, on, status,
                                  "absent from the prior snapshot"))
        elif (status == DELISTED
                and str(before[instrument].get("status")) != DELISTED):
            out.append(Transition(
                instrument, DEPARTED, on, DELISTED,
                "the venue stopped listing it; the node is retained so the "
                "prior day still reads listed"))
        else:
            out.append(Transition(instrument, PRESENT, on, status, ""))

    for instrument in sorted(set(before) - set(now)):
        out.append(Transition(
            instrument, DEPARTED, on, UNKNOWN,
            "the node vanished from the snapshot entirely — a departure by "
            "disappearance, which loses the date it left and is worse than "
            "a recorded delisting"))
    return out


def departures(previous: Optional[dict], current: dict) -> List[Transition]:
    return [t for t in diff(previous, current) if t.kind == DEPARTED]


def apply_listing(snapshot: dict, listing: VendorListing) -> dict:
    """A NEW snapshot whose statuses are derived from the venue's listing.

    **The input is never mutated.** A snapshot is a dated record; deriving
    a status is producing today's record, not editing yesterday's.

    An unavailable listing leaves every status untouched — `reconcile`
    already refuses to read an unread listing as an empty one, and a
    failed request must never depart the universe.
    """
    nodes = list(snapshot.get("nodes", []))
    if not listing.available:
        return {**snapshot, "nodes": [dict(n) for n in nodes],
                "listing_note": f"statuses unchanged: {listing.note}"}

    ours = [str(n.get("instrument")) for n in nodes]
    rec = reconcile(ours, listing)
    absent = set(rec.not_listed)
    out = []
    for node in nodes:
        fresh = dict(node)
        name = str(node.get("instrument", "")).strip().upper()
        if name in absent:
            fresh["status"] = DELISTED
        elif fresh.get("status") == DELISTED:
            # Relisted. Recorded rather than silently flipped back: a name
            # that leaves and returns is two facts, not a correction.
            fresh["status"] = LISTED
            fresh["relisted"] = True
        else:
            fresh["status"] = LISTED
        out.append(fresh)
    return {**snapshot, "nodes": out,
            "listing_note": f"statuses derived from {listing.vendor}"}


def survivorship_line(transitions: Sequence[Transition]) -> str:
    counts = {k: sum(1 for t in transitions if t.kind == k)
              for k in TRANSITIONS}
    return (f"UNIVERSE (CP-SURV-1): {counts[ARRIVED]} arrived, "
            f"{counts[PRESENT]} present, {counts[DEPARTED]} departed. "
            "A departure is recorded on the day the venue stops listing "
            "the name; the prior snapshot still reads listed, because a "
            "breadth build as of that date must see what was listed then.")


# ==========================================================================
# F314 / CL-1367 — THE WIRING. `run_prospecting` writes every dated snapshot
# through `write_snapshot`, so the record's status is DERIVED at the moment
# it is written, never carried as the build's constant.
# ==========================================================================
#
# THE GAP, NAMED (R3). Until 2026-12-10 nothing that writes the universe
# called this module: `build_universe_v1` never sets a status, so 101
# snapshots (109,277 node-observations) read 'listed', and the 18 nodes
# absent from 2026-11-20 that were present on 2026-11-19 left no record
# (measured by session A7, register row CL-1367).
#
# WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE.
#   * Each venue's own listing is read from the cache the estate already
#     keeps (no fetch here): Kraken's AssetPairs (`kraken_listing_feed`),
#     the EODHD US exchange list (`catalogue_discovery.US_LISTING`) and the
#     EODHD FOREX list. A route with no listing, or an unreadable one, is
#     UNAVAILABLE and departs nothing (the module's rule above).
#   * A listing testifies that a name is ABSENT only for a name it could
#     have seen: one present in the newest snapshot taken on or before the
#     listing's own fetch date (`catalogue_discovery.listing_witnesses`'
#     rule, per node). A stale list cannot delist a newer arrival.
#   * Where a route's listing is unread today, a node keeps the status the
#     previous snapshot DERIVED for it, so a delisting never flips back to
#     listed on one failed read (a relisting needs the venue to say so).
#   * Delisted nodes are RETAINED after they leave the build (P-R19:
#     `universe_graph`'s survivorship guard).
#   * The snapshot carries `departures`: every departure ever recorded,
#     cumulative, so the newest file alone answers "what left, when, why".
#     The first wired write BACKFILLS it from the history by `diff`, which
#     records the 18 of 2026-11-20 as departures by disappearance (status
#     unknown) on their own day.
#   * `listing_basis` names, per route, the vendor, the fetch date and
#     whether it was read, so a reader can tell "listed" from "not read".
#
# WHAT IT DOES NOT DO. It does not change what the hunt looks at: the
# caller keeps the BUILT snapshot for every downstream reading (the hunt
# reads `universe_files.load_universe`, not these files). Whether a name a
# venue stopped listing should leave the hunt is a universe act, asked of
# Hussain, not decided here. A listing here has no trading/halted split
# (`trading` = `all_symbols`), so a halted name reads listed: the
# conservative direction for a departure.

import json as _json
import os as _os
from pathlib import Path as _Path

ROUTE_KRAKEN = "kraken"
ROUTE_US = "us"
ROUTE_FOREX = "forex"
ROUTES = (ROUTE_KRAKEN, ROUTE_US, ROUTE_FOREX)

#: Cache files, relative to the cache directory (each written elsewhere by
#: its own feed; read here only).
_LISTING_FILES = {
    ROUTE_KRAKEN: "kraken_asset_pairs.json",
    ROUTE_US: "catalogue_us_listing.json",
    ROUTE_FOREX: "catalogue_forex.json",
}


def route_of(node) -> Optional[str]:
    """Which venue listing can speak for a node, or None (no listing: the
    node's status is never derived, only carried)."""
    sym = str(_get(node, "instrument")).upper()
    if _get(node, "asset_class") == "crypto" and _get(node, "venue") == "kraken":
        return ROUTE_KRAKEN
    if sym.endswith(".US"):
        return ROUTE_US
    if sym.endswith(".FOREX"):
        return ROUTE_FOREX
    return None


def _get(node, key):
    return node.get(key) if isinstance(node, dict) else getattr(node, key, None)


def read_listing(route: str, cache_dir) -> Tuple[VendorListing, str]:
    """(listing, fetched_on) for one route from the cache; UNAVAILABLE where
    the file is absent, unreadable or carries no fetch date."""
    path = _Path(cache_dir) / _LISTING_FILES[route]
    if not path.exists():
        return VendorListing.unavailable(route, f"no {path.name} in the cache"), ""
    try:
        # CL-351: a cache file its feed republishes is read through the
        # delete-sharing reader, never a plain open (cache_reader_census).
        from adaptive_apex.runtime.durable_replace import read_shared_text
        payload = _json.loads(read_shared_text(path, encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return VendorListing.unavailable(route, f"{path.name} unreadable: {exc}"), ""
    if route == ROUTE_KRAKEN:
        from .kraken_listing_feed import parse_usd_spot_bases
        on = str(payload.get("_fetched_on") or "")
        syms = {f"{b}-USD" for b in parse_usd_spot_bases(payload)}
    elif route == ROUTE_US:
        on = str(payload.get("fetched_on") or "")
        syms = {f"{t}.US" for t in (payload.get("venues") or {})}
    else:
        on = str(payload.get("fetched_on") or "")
        syms = {f"{p}.FOREX" for p in (payload.get("pairs") or [])}
    if not on or not syms:
        return VendorListing.unavailable(
            route, f"{path.name} names no fetch date or no symbol"), on
    return VendorListing(route, syms, set(syms),
                         note=f"{path.name} fetched {on}"), on


# ==========================================================================
# F314 / CL-1604 — A TOKEN MIGRATION IS NOT AN EXIT.
# ==========================================================================
#
# THE GAP, NAMED (R3). The status is matched to the venue listing by
# symbol, and nothing knew a rename: EOS, which Kraken migrated one-to-one
# to Vaulta (A), read as a plain departure the day it left AssetPairs, with
# no link to A-USD, so a departure count read the rename as an exit and the
# point-in-time record lost the link between the two tickers.
#
# WHAT THIS DOES. The STATUS is unchanged: `delisted` is the venue's own
# word ("we delisted all EOS spot markets"), and a breadth build as of a
# date must still see the old ticker leave. What changes is the RECORD:
#   * a departure of a declared migration's old ticker, on or after the
#     migration date, on the migration's own route, carries `migrated_to`,
#     `migrated_on` and `migration_source`, and its reason says so;
#   * the snapshot carries `migrations`: each declared migration whose old
#     ticker is a node, with whether the successor is a node and listed;
#   * `exits` is the departure list less migrations: the one count of
#     names that left without a successor.
# WHAT IT DOES NOT DO. It does not infer a rename (no symbol similarity, no
# vendor field: Kraken's AssetPairs carries none). Each migration is
# DECLARED below from the venue's own notice, quoted; an undeclared rename
# still reads as an exit, which is the conservative direction.


@dataclass(frozen=True)
class Migration:
    old: str          # the node's instrument before
    new: str          # its successor's instrument
    route: str        # the listing route that speaks for both
    on: str           # ISO date the venue delisted the old ticker
    ratio: str        # conversion, as the venue states it
    source: str       # the venue's own notice
    quote: str        # the notice's words, verbatim


#: Declared venue migrations. Each is the venue's own notice, read whole.
MIGRATIONS: Tuple[Migration, ...] = (
    Migration(
        old="EOS-USD", new="A-USD", route=ROUTE_KRAKEN, on="2025-07-14", ratio="1 EOS : 1 A",
        source="https://support.kraken.com/articles/eos-transition-to-vaulta",
        quote=("on July 14, 2025 at 2PM UTC, we delisted all EOS spot markets (EOS/USD, "
               "EOS/EUR, EOS/USDT, EOS/USDC) ... We worked with the EOS Network to migrate "
               "the balance of eligible users who held EOS at the time of the delisting. A was "
               "distributed to users by July 21, 2025, at the conversion rate of 1 EOS : 1 A.")),
)


def migration_of(instrument: str, route: Optional[str], on: str) -> Optional[Migration]:
    """The declared migration that explains `instrument` leaving `route` on
    `on`, or None. A departure dated before the migration is not it."""
    for m in MIGRATIONS:
        if m.old == instrument and m.route == route and str(on) >= m.on:
            return m
    return None


def exits(records: Iterable[Mapping]) -> List[Mapping]:
    """Departure records less those that are declared migrations."""
    return [r for r in records if not r.get("migrated_to")]


def _snapshot_files(out_dir) -> List[Tuple[str, _Path]]:
    out = []
    for p in sorted(_Path(out_dir).glob("universe_u-*.json")):
        on = p.stem[len("universe_u-"):]
        out.append((on, p))
    return out


def _read(path) -> Optional[dict]:
    try:
        return _json.loads(_Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def backfill(history: Sequence[dict]) -> List[dict]:
    """Every departure `diff` reads across consecutive snapshots of the
    history (oldest first), as records."""
    out: List[dict] = []
    for prev, cur in zip(history, history[1:]):
        out.extend(_record(t) for t in departures(prev, cur))
    return out


def _record(t: Transition) -> dict:
    return {"instrument": t.instrument, "kind": t.kind, "on": t.on,
            "status": t.status, "reason": t.reason}


def derive(built: dict, previous: Optional[dict],
           listings: Mapping, witnesses: Mapping) -> dict:
    """The record for today: `built` (the payload as built, all listed) with
    each node's status derived. `listings` maps route -> (VendorListing,
    fetched_on); `witnesses` maps route -> the instrument set of the newest
    snapshot taken on or before that listing's fetch date. Pure."""
    prev_nodes = _nodes(previous) if previous else {}
    nodes = []
    for node in built.get("nodes", []):
        fresh = dict(node)
        name = str(node.get("instrument"))
        before = str((prev_nodes.get(name) or {}).get("status") or LISTED)
        route = route_of(node)
        listing, _on = listings.get(route, (None, "")) if route else (None, "")
        if listing is None or not listing.available:
            fresh["status"] = before if name in prev_nodes else LISTED
        else:
            absent = bool(reconcile([name], listing).not_listed)
            if absent and name in witnesses.get(route, ()):
                fresh["status"] = DELISTED
            elif absent:
                fresh["status"] = before if name in prev_nodes else LISTED
            else:
                fresh["status"] = LISTED
                if before == DELISTED:
                    fresh["relisted"] = True
        nodes.append(fresh)
    have = {str(n.get("instrument")) for n in nodes}
    for name, node in sorted(prev_nodes.items()):
        if name not in have and str(node.get("status")) == DELISTED:
            nodes.append(dict(node))           # retained (P-R19)
    return {**built, "nodes": nodes, "node_count": len(nodes)}


def write_snapshot(snapshot, *, out_dir, cache_dir) -> _Path:
    """Derive today's statuses and write `universe_u-<taken_on>.json` under
    `out_dir`. `snapshot` (a `UniverseSnapshot`) is not mutated; the caller
    keeps it for every downstream reading. Returns the path written."""
    from .universe_graph import InstrumentNode, UniverseSnapshot, save
    on = str(snapshot.taken_on)
    files = [(d, p) for d, p in _snapshot_files(out_dir) if d < on]
    previous = _read(files[-1][1]) if files else None
    listings, witnesses, basis = {}, {}, {}
    for route in ROUTES:
        listing, fetched = read_listing(route, cache_dir)
        listings[route] = (listing, fetched)
        basis[route] = {"vendor": listing.vendor, "fetched_on": fetched,
                        "available": listing.available, "note": listing.note}
        if listing.available:
            older = [(d, p) for d, p in files if d <= fetched]
            w = _read(older[-1][1]) if older else None
            witnesses[route] = set(_nodes(w)) if w else set()
    built = {"taken_on": on, "nodes": [
        {"instrument": n.instrument, "venue": n.venue,
         "asset_class": n.asset_class, "market": n.market,
         "segment": n.segment, "status": n.status,
         "catalogue": dict(n.catalogue)} for n in snapshot.all_nodes]}
    today = derive(built, previous, listings, witnesses)
    if previous is not None and isinstance(previous.get("departures"), list):
        past = list(previous["departures"])
    else:
        history = [h for h in (_read(p) for _d, p in files) if h]
        past = backfill(history)
    seen = {(r["instrument"], r["on"]) for r in past}
    new = [_record(t) for t in departures(previous, today)
           if (t.instrument, t.on) not in seen]
    # A delisting found on a route's FIRST derived reading (the previous
    # snapshot never read that route's listing) is dated the day it was
    # first READ, not the day the venue stopped listing it, which is on or
    # before. Said on the record so no reader takes the date as the event.
    read_before = {r for r, v in ((previous or {}).get("listing_basis")
                                  or {}).items() if v.get("available")}
    by_name = {str(n.get("instrument")): n for n in today["nodes"]}
    for r in new:
        route = route_of(by_name.get(r["instrument"]) or {})
        if r["status"] == DELISTED and route not in read_before:
            r["first_reading"] = True
            r["reason"] += (f"; first derived reading of the {route} "
                            "listing: the venue stopped listing it on or "
                            f"before {r['on']}, date unknown")
        # CL-1604: a declared migration's old ticker leaving is recorded
        # with its successor, so no reader counts it as an exit.
        mig = (migration_of(r["instrument"], route, r["on"])
               if r["status"] == DELISTED else None)
        if mig is not None:
            r["migrated_to"] = mig.new
            r["migrated_on"] = mig.on
            r["migration_source"] = mig.source
            r["reason"] += (f"; a token migration, not an exit: the venue migrated it "
                            f"{mig.ratio} to {mig.new} on {mig.on} ({mig.source})")
    listed_now = {str(n.get("instrument")) for n in today["nodes"]
                  if n.get("status") == LISTED}
    migrations = [{"old": m.old, "new": m.new, "route": m.route, "on": m.on,
                   "ratio": m.ratio, "source": m.source,
                   "successor_in_universe": m.new in by_name,
                   "successor_listed": m.new in listed_now}
                  for m in MIGRATIONS if m.old in by_name]
    nodes = tuple(InstrumentNode(**{k: v for k, v in n.items()
                                    if k in ("instrument", "venue",
                                             "asset_class", "market",
                                             "segment", "status",
                                             "catalogue")})
                  for n in today["nodes"])
    record = UniverseSnapshot(version=snapshot.version, taken_on=on,
                              all_nodes=nodes)
    path = _Path(out_dir) / f"universe_u-{on}.json"
    save(record, path, extra={"departures": past + new,
                              "listing_basis": basis,
                              "migrations": migrations,
                              "relisted": sorted(
                                  str(n["instrument"]) for n in today["nodes"]
                                  if n.get("relisted"))})
    return path
