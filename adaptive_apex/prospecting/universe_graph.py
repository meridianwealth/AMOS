"""The hierarchical universe graph — what the fabric may look at, versioned.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The fabric allocates attention at
every level of the hierarchy (P-R8: class -> market -> segment -> instrument),
and no type in the repo carries an instrument WITH its place in that
hierarchy, its catalogue metadata, and its listing status.
`compliance/instrument_catalogue.py` enumerates what Apex COULD trade;
`data_vendors/base.ListedInstrument` is a venue's own listing row. Neither is
a patch structure. What the system does in its absence: attention has nothing
to be allocated OVER.

Deliberately v1-small. The graph carries structure and metadata; it computes
nothing. Sentinel statistics, indices and screening verdicts are other
modules' facts that reference these nodes by patch id.

* **Catalogue metadata rides without a fetch** — fields offered, history
  depth, bar sizes, fetch cost, licence — an L0 input, priced into the index
  before a byte is pulled. It is supplied by the caller from the vendor
  catalogue; this module never touches the network.
* **Survivorship guard (P-R19):** snapshots are versioned and delisted nodes
  are RETAINED — there is no method that removes one, and `all_nodes` always
  includes them; `listed()` is a view, not the record. Base rates computed
  over a snapshot see the dead.
* **Dual taxonomy (P-R20), v1 seam:** `segment` is the semantic label;
  return-based cluster labels are a later, versioned addition and their
  absence is declared here rather than faked with a copy of `segment`.

DETERMINISM: no clock; `taken_on` and `version` are supplied.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional, Tuple

STORE_VERSION = 1

#: The asset classes a node carries, spelled as the universe builder writes
#: them (`emission.build_universe_v1`) and so as every patch id begins.
#: Derived from code and data (F324 / CL-1404): the builder's literals, and
#: the live `universe_u-2026-12-11.json` (crypto 556, equity 534, forex 76,
#: commodity 21). NOT the compliance vocabulary: `compliance/universe.py`
#: spells forex "fx", and a fabric key copied from it seeds nothing. Nodes
#: are not refused for another class; a reader keyed by class checks its
#: own keys against this (`cold_start.check_class_keys`).
ASSET_CLASSES = ("crypto", "equity", "forex", "commodity")


class UniverseGraphMisuse(Exception):
    """The graph was asked to hold something that would misrepresent it."""


@dataclass(frozen=True)
class InstrumentNode:
    instrument: str
    venue: str
    asset_class: str
    market: str
    segment: str
    #: "listed" or "delisted" — delisted nodes stay (P-R19).
    status: str = "listed"
    #: Vendor-catalogue metadata, supplied without fetching: fields offered,
    #: history depth, bar sizes, fetch cost, licence terms.
    catalogue: Mapping[str, object] = field(default_factory=dict)

    def __post_init__(self):
        for name in ("instrument", "venue", "asset_class", "market", "segment"):
            if not (getattr(self, name) or "").strip():
                raise UniverseGraphMisuse(
                    f"{self.instrument or '<blank>'}: {name} is required — a "
                    "node outside the hierarchy cannot receive attention (P-R8)"
                )
        if self.status not in ("listed", "delisted"):
            raise UniverseGraphMisuse(
                f"{self.instrument}: status {self.status!r} is neither listed "
                "nor delisted"
            )

    @property
    def patch_id(self) -> str:
        return f"{self.asset_class}/{self.market}/{self.segment}"

    @property
    def node_id(self) -> str:
        return f"{self.patch_id}/{self.instrument}@{self.venue}"


@dataclass(frozen=True)
class UniverseSnapshot:
    version: str
    taken_on: str
    all_nodes: Tuple[InstrumentNode, ...] = ()

    def __post_init__(self):
        if not (self.version or "").strip() or not (self.taken_on or "").strip():
            raise UniverseGraphMisuse(
                "version and taken_on are supplied, never generated — an "
                "unversioned snapshot cannot be compared with its successor"
            )
        seen = set()
        for n in self.all_nodes:
            key = (n.instrument, n.venue)
            if key in seen:
                raise UniverseGraphMisuse(
                    f"{n.instrument}@{n.venue}: appears twice in one snapshot"
                )
            seen.add(key)

    def listed(self) -> Tuple[InstrumentNode, ...]:
        """A view. The record is `all_nodes`, dead included (P-R19)."""
        return tuple(n for n in self.all_nodes if n.status == "listed")

    def patches(self) -> Mapping[str, Tuple[InstrumentNode, ...]]:
        out: dict = {}
        for n in self.all_nodes:
            out.setdefault(n.patch_id, []).append(n)
        return {k: tuple(v) for k, v in out.items()}


def _node_to_json(n: InstrumentNode) -> dict:
    return {
        "instrument": n.instrument, "venue": n.venue,
        "asset_class": n.asset_class, "market": n.market,
        "segment": n.segment, "status": n.status,
        "catalogue": dict(n.catalogue),
    }


def save(snapshot: UniverseSnapshot, path,
         extra: Optional[Mapping[str, object]] = None) -> int:
    """Write the dated snapshot. `extra` adds record keys beside the core
    ones and may not replace any (F314 / CL-1367: `departures.write_snapshot`
    adds `departures`, `listing_basis`, `relisted`); `load` ignores them."""
    payload = {
        "store_version": STORE_VERSION,
        "version": snapshot.version,
        "taken_on": snapshot.taken_on,
        "node_count": len(snapshot.all_nodes),
        "nodes": [_node_to_json(n) for n in snapshot.all_nodes],
    }
    for key, value in (extra or {}).items():
        if key in payload:
            raise UniverseGraphMisuse(
                f"{key}: an extra key may not replace a core snapshot key")
        payload[key] = value
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(p, json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return len(snapshot.all_nodes)


def load(path) -> UniverseSnapshot:
    p = Path(path)
    if not p.exists():
        raise UniverseGraphMisuse(f"{p}: no universe snapshot at this path")
    try:
        payload = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise UniverseGraphMisuse(f"{p}: not valid JSON — {exc}") from exc
    if payload.get("store_version") != STORE_VERSION:
        raise UniverseGraphMisuse(
            f"{p}: store_version {payload.get('store_version')!r}, this reader "
            f"handles {STORE_VERSION}. Refused, never best-effort parsed."
        )
    nodes_json = payload.get("nodes")
    if not isinstance(nodes_json, list):
        raise UniverseGraphMisuse(f"{p}: 'nodes' is not a list")
    if payload.get("node_count") != len(nodes_json):
        raise UniverseGraphMisuse(
            f"{p}: header states {payload.get('node_count')} nodes, file holds "
            f"{len(nodes_json)}"
        )
    try:
        nodes = tuple(InstrumentNode(**d) for d in nodes_json)
        return UniverseSnapshot(version=payload["version"],
                                taken_on=payload["taken_on"],
                                all_nodes=nodes)
    except (KeyError, TypeError) as exc:
        raise UniverseGraphMisuse(
            f"{p}: node or header refused on load — {type(exc).__name__}: {exc}"
        ) from exc
