"""The prospecting frontier ledger — nothing promising is ever silently
dropped; it waits with a number attached.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The allocator focuses top-k
patches; everything else falls out of active attention, and nothing records
that it was seen, when, and at what expected value. What the system does in
its absence: a passed-over patch is indistinguishable from one never seen —
the exact silence the spec's `edge_search_frontier` node forbids.

Two behaviours, from the spec verbatim:
* every entry carries its last index, last look date and an EV note;
* **starvation guard**: any entry unvisited for a full phase gets one
  sentinel refresh, so its index stays honest.

Store posture: versioned, count-checked, revalidated on load (the
screening_store pattern). DETERMINISM: no clock; dates supplied.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

STORE_VERSION = 1


class FrontierMisuse(Exception):
    pass


@dataclass(frozen=True)
class FrontierEntry:
    patch_id: str
    last_index: float
    last_look_on: str
    #: R1 — why this lead is worth keeping, never blank.
    ev_note: str

    def __post_init__(self):
        if not (self.patch_id or "").strip() or not (self.last_look_on or "").strip():
            raise FrontierMisuse("patch_id and last_look_on are required")
        if not (self.ev_note or "").strip():
            raise FrontierMisuse(
                f"{self.patch_id}: an EV note is required — a lead without a "
                "number attached is a silent drop in waiting (R1)")


@dataclass(frozen=True)
class Frontier:
    as_of: str
    entries: Tuple[FrontierEntry, ...] = ()

    def __post_init__(self):
        seen = set()
        for e in self.entries:
            if e.patch_id in seen:
                raise FrontierMisuse(f"{e.patch_id}: appears twice")
            seen.add(e.patch_id)

    def starving(self, *, phase_started_on: str) -> Tuple[FrontierEntry, ...]:
        """Entries unvisited since before the phase began — each is owed one
        sentinel refresh this tick (spec: starvation_guard)."""
        return tuple(e for e in self.entries
                     if e.last_look_on < phase_started_on)


def save(frontier: Frontier, path) -> int:
    payload = {
        "store_version": STORE_VERSION,
        "as_of": frontier.as_of,
        "entry_count": len(frontier.entries),
        "entries": [{"patch_id": e.patch_id, "last_index": e.last_index,
                     "last_look_on": e.last_look_on, "ev_note": e.ev_note}
                    for e in frontier.entries],
    }
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(p, json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return len(frontier.entries)


def load(path) -> Frontier:
    p = Path(path)
    if not p.exists():
        raise FrontierMisuse(f"{p}: no frontier at this path — a missing "
                             "queue is not an empty queue")
    payload = json.loads(p.read_text(encoding="utf-8"))
    if payload.get("store_version") != STORE_VERSION:
        raise FrontierMisuse(f"{p}: store_version "
                             f"{payload.get('store_version')!r} unsupported")
    rows = payload.get("entries")
    if not isinstance(rows, list) or payload.get("entry_count") != len(rows):
        raise FrontierMisuse(f"{p}: entry census disagrees with rows")
    return Frontier(as_of=payload.get("as_of", ""),
                    entries=tuple(FrontierEntry(**r) for r in rows))
