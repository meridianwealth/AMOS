"""The data-shortfall remedy branch — the ruled routes, walked, not quoted.

F03 (CL-54; CL-39 sub-rulings 3 and 4, ledger addendum 665, 2026-10-09). The
spec's `not_ready_remedy` node:

    *routes_in_order: 1 pool the family rule across more instruments; 2 source
    more history; 3 change bar size (a NEW hypothesis); 4 park, record
    shortfall, budget goes elsewhere; never: lower the coverage floor*

as amended by Hussain:

* **sub-ruling 3** — a FIFTH route, for DEFECTS rather than shortfalls:
  *"repair by a dated record, or refetch"*, which is CL-40's record-driven
  repair. *"A series refused as unexplained, or failing its identity check,
  goes to a refetch rather than being parked forever."*
* **sub-ruling 4** — the bar-size route NARROWED: *"never offered for a
  history or MinTRL shortfall. It remains only for bar sizes BEYOND the five
  hunted, each a new hypothesis and each counted as a trial."*

THE GAP, NAMED (R3). `research/data_gate.REMEDY_ROUTES` was a string tuple
written onto every not-ready verdict; its two consumers copied it into a
record and nothing walked it (CL-54: 16,229 cells died at the data floor with
the list attached). This module is the walk: for a gap of a given CLASS it
returns the ordered routes that FIT it, each with whether the estate can take
it today — EXECUTABLE (the loop does it), OWED (a build or a data act names
the owner), or NOT_APPLICABLE (the ruling excludes it, with the reason) — and
the route TAKEN, which is the first executable one. Route 4 (park) is always
executable, so every walk ends somewhere and nothing dies silently.

WHAT IT DOES THAT A LIST DOES NOT. It distinguishes a defect from a shortfall
(pooling or re-barring around a seam LAUNDERS it — CL-39 break-test §3), it
refuses route 3 for calendar gaps by construction, and it names the KNOCK-AGAIN
trigger for every park: new bars for a shortfall (the loop's own
`reask_min_new_bars`, 21), a changed series record for a defect (a refetch or a
repair writes a new sidecar).

"Never lower the floor" is structural: no function here takes a threshold.

DETERMINISM. Pure functions of their arguments.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

#: The spec's four, verbatim (as `research/data_gate.REMEDY_ROUTES`), plus
#: sub-ruling 3's fifth.
ROUTE_POOL = "1 pool the family rule across more instruments (width instead of length)"
ROUTE_SOURCE = "2 source more history (a costed feasibility task)"
ROUTE_REBAR = "3 change bar size — treated as a NEW hypothesis, costs rise"
ROUTE_PARK = "4 park; record shortfall; budget goes elsewhere"
ROUTE_REPAIR = "5 repair by a dated record, or refetch (CL-39 sub-ruling 3)"

EXECUTABLE = "EXECUTABLE"
OWED = "OWED"
NOT_APPLICABLE = "NOT_APPLICABLE"

#: The gap classes a refusal can carry (config/data_gate_checks.yaml `gap`).
DEFECT_REPAIRABLE = "DEFECT_REPAIRABLE"   # a seam or quantisation: repair, else refetch
DEFECT_REFETCH = "DEFECT_REFETCH"         # stale, frozen, identity: refetch
HISTORY = "HISTORY"                       # under the duration floor
DEPTH = "DEPTH"                           # door power at the park Sharpe: calendar
VARIANT_CAP = "VARIANT_CAP"               # MinBTL cap spent: calendar
FIELD = "FIELD"                           # a field the rule reads is absent
TRADE_COUNT = "TRADE_COUNT"               # too few trades at this bar size
GAP_CLASSES = (DEFECT_REPAIRABLE, DEFECT_REFETCH, HISTORY, DEPTH, VARIANT_CAP,
               FIELD, TRADE_COUNT)

#: The five intervals the hunt already covers for every class
#: (`config/hunt_config.yaml`, measured: `artifacts/cl39_data_gate_2026-10-09/C_trials.json`).
HUNTED_INTERVALS = ("15m", "1h", "4h", "8h", "1d")

#: Knock-again on new bars: the loop's own re-ask floor (`hunt_config.yaml`
#: `reask_min_new_bars`). R1 — the loop's existing ruled figure, read by the
#: caller and stated here only as the default the walk names.
REASK_MIN_NEW_BARS = 21


class RemedyMisuse(Exception):
    pass


@dataclass(frozen=True)
class Step:
    route: str
    state: str
    why: str

    def as_dict(self) -> dict:
        return {"route": self.route, "state": self.state, "why": self.why}


@dataclass(frozen=True)
class Walk:
    gap: str
    steps: Tuple[Step, ...]
    knock_again: str

    @property
    def taken(self) -> Step:
        for s in self.steps:
            if s.state == EXECUTABLE:
                return s
        raise RemedyMisuse(f"{self.gap}: no executable route (park is always one)")

    def as_dict(self) -> dict:
        return {"gap": self.gap, "taken": self.taken.route,
                "steps": [s.as_dict() for s in self.steps],
                "knock_again": self.knock_again}


_POOL_OWED = Step(ROUTE_POOL, OWED,
                  "the pooled fit across a pre-registered class-wide pool is "
                  "CL-45's build; not run by the loop today")
_SOURCE_OWED = Step(ROUTE_SOURCE, OWED,
                    "a deeper vendor history is a data act, surfaced as a "
                    "data-gap open item with its opportunity cost; an "
                    "extension goes to DEVELOPMENT only, the holdout boundary "
                    "fixed by date (CL-39 break-test section 3)")
_PARK = Step(ROUTE_PARK, EXECUTABLE,
             "parked with the shortfall recorded; budget goes elsewhere")
_REBAR_NEVER = Step(ROUTE_REBAR, NOT_APPLICABLE,
                    "sub-ruling 4: never offered for a history or MinTRL "
                    "shortfall — a finer bar adds trades, not calendar")


def walk(gap: str, *, interval: str = "1d",
         reask_min_new_bars: int = REASK_MIN_NEW_BARS,
         repair_available: bool = False) -> Walk:
    """The ordered routes for one gap class, and the one taken."""
    if gap not in GAP_CLASSES:
        raise RemedyMisuse(f"unknown gap class {gap!r}")
    bars = f"{reask_min_new_bars} new bars on the series"
    if gap in (DEFECT_REPAIRABLE, DEFECT_REFETCH):
        rep = Step(ROUTE_REPAIR,
                   EXECUTABLE if repair_available else OWED,
                   ("repaired by a dated record (CL-40 five-step design)"
                    if repair_available else
                    "no dated record repairs this defect: the series is "
                    "marked for REFETCH; a refetch writes a new sidecar"))
        return Walk(gap, (
            rep,
            Step(ROUTE_POOL, NOT_APPLICABLE,
                 "pooling around a defect launders it (CL-39 break-test 3)"),
            Step(ROUTE_REBAR, NOT_APPLICABLE,
                 "re-barring around a defect launders it"),
            _PARK),
            "the series record changes (a refetch or a repair writes a new "
            "sidecar), never the passage of time alone")
    if gap in (HISTORY, DEPTH, VARIANT_CAP):
        first = (_POOL_OWED, _SOURCE_OWED) if gap == DEPTH else (_SOURCE_OWED, _POOL_OWED)
        return Walk(gap, first + (_REBAR_NEVER, _PARK),
                    f"{bars}: calendar is the only cure for a calendar gap "
                    "(addendum 614)")
    if gap == FIELD:
        return Walk(gap, (
            Step(ROUTE_SOURCE, OWED,
                 "the missing field needs a source (a vendor with the field, "
                 "or a proxy); surfaced as a data-gap open item"),
            Step(ROUTE_POOL, NOT_APPLICABLE, "pooling adds no field"),
            Step(ROUTE_REBAR, NOT_APPLICABLE, "a bar size adds no field"),
            _PARK),
            "a source for the field is added (the cell returns automatically)")
    # TRADE_COUNT: route 3 only to an interval beyond the five hunted.
    beyond = Step(ROUTE_REBAR, OWED,
                  "only to a bar size BEYOND the five hunted "
                  f"{HUNTED_INTERVALS}, as a new hypothesis counted as a "
                  "trial (sub-ruling 4); none is queued")
    return Walk(gap, (_POOL_OWED, beyond, _SOURCE_OWED, _PARK),
                f"{bars}")
