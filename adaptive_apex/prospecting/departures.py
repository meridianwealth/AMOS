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
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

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
