"""Creation routes — HOW a strategy was born, as a closed, versioned vocabulary
the spawn door reads and every record can group on.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Fault CL-42: *"Nine of ten designed
creation routes cannot reach `spawn()`"*; CL-43: *"No creation-route id on a
strategy — nothing can fold performance by how a strategy was born."* What
the estate did in their absence: `spawn()` had no notion of a route at all.
Whatever reached it was frozen, so the ruling of addendum 533 R4 — three
routes OPEN, two SHUT *"until forward evidence exists"* — was a sentence in
the ledger and not a property of the door; and the only carrier of a
strategy's birth was the prose of `origin_reference` (*"background sweep;
screen SCREEN-…"*), which 39,718 of 39,838 pool rows open with and nothing
can group on (measured 2026-10-17, `scripts/mc_f05_spawn_route.py`'s real
leg). Performance folds exist by hunt ARM and by TIER; none by route.

THE VOCABULARY IS THE RULING, READ AT THE DOOR
===============================================
`ROUTES` is `route-v1`, dated. Every entry carries a STATUS and the ruling
that gives it that status — never a guess at a call site:

  * **OPEN** — a ruling opened it. `spawn()` admits it.
  * **SHUT** — a ruling shut it. `spawn()` refuses it BY NAME, quoting the
    ruling, so a route a session wires up early fails at the door rather than
    freezing a strategy nobody ruled for.
  * **UNRULED** — designed (a module, a research note, or both) and never
    ruled open. Refused the same way: *"which routes open is a ruling"*
    (CL-42's own owner cell). An UNRULED route is a sentence Hussain has not
    said, and the door does not say it for him.

A route the vocabulary does not list is refused too. A change to any entry
is a NEW VERSION, never an edit (the same discipline as `shape_family_map`
and `family_mechanism`): the previous versions are kept by name so a record
stamped under one can be read under it.

THE ROW'S TEN, MAPPED (CL-42 lists ten routes; the vocabulary names eleven)
=============================================================================
| CL-42's route                 | here                | why                                                        |
|-------------------------------|---------------------|------------------------------------------------------------|
| the fixed sweep               | `sweep`             | the one door that was always open                          |
| KU hypothesis intake          | (not a route)       | a hypothesis admitted to the sweep's list is a VOCABULARY  |
|                               |                     | act (addendum 533 R1/R3); its strategies are sweep-born    |
| UU lead                       | `uu-lead`           | OPEN, 533 R4; built as row L22 (`uu_finder`)                |
| pooled fit                    | `pooled-fit`        | UNRULED — CL-45's (A) against (B) is Hussain's             |
| ensemble as a strategy        | `ensemble`          | UNRULED — CL-51: the station is not wired, the merge line  |
|                               |                     | is a ruling                                                |
| risk/reward variant           | `risk-reward-variant` | UNRULED — `triple_barrier_exit` has no callers and no ruling |
| regime-conditioned            | `regime-conditioned` | SHUT, 533 R4 (CL-52)                                       |
| cross-sectional               | `cross-sectional`   | OPEN by R-CL-27, on its first condition read here          |
| re-entry                      | `re-entry`          | SHUT, 533 R4 (R-CL-20, CP-RELOOK)                           |
| new-information (aux families)| (not a route)       | the aux families spawn THROUGH the sweep since F04 (CL-11); |
|                               |                     | a family scope, not a birth                                |
| —                             | `hold-premium`      | OPEN, 533 R4 (CL-74); the nominator is F15's build          |
| —                             | `bucket-verdict`    | OPEN, 533 R4 (CL-75); the nominator is F15's build          |
| —                             | `harness`           | a planted or simulated spawn in a gate, a health plant or a |
|                               |                     | scratch re-judge: never a creation; folded apart            |

**What the door does that no ruling asked for, stated (R3):** it makes the
OPEN set mechanically small — a route reaches the freeze point only through
a name in this table — and it gives every record one key to group on. It
allocates nothing: the budget by route is CL-43's conditional ruling, owed
only *"if budget is allocated by route"*, and nothing here is a budget.

THE RECORD, AND WHAT A MISSING KEY MEANS
=========================================
`spawn()` freezes the route on the strategy and the trial registry writes it
as a FIELD of the KC4 row (`trial_registry.RECORD_FIELDS_V2`). A pool row
written before `route-v1` has NO `route` key; `fold_pool` reads such a row
as `UNRECORDED`, never as a route and never as `None` — the registry's own
principle, *"an omitted field is a question never asked"*. A row whose key
is present and `None` is a trial that is not a spawn (a screen, a batch).

DETERMINISM
===========
Pure lookups and folds over the rows given. No clock, no randomness; the only
I/O is `fold_pool` reading the file it is handed.
"""
from __future__ import annotations

import collections
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, Mapping, Optional
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

ROUTE_VERSION = "route-v1"          # 2026-10-17, F05 (CL-42, CL-43)
PREVIOUS_ROUTE_VERSIONS: tuple = ()

OPEN, SHUT, UNRULED = "OPEN", "SHUT", "UNRULED"
STATUSES = (OPEN, SHUT, UNRULED)

#: What a reader writes for a record that predates the vocabulary. Never an
#: admissible route: `admit` refuses it like any other unlisted name.
UNRECORDED = "UNRECORDED"

# The names, as constants, so a caller cannot misspell one silently.
SWEEP = "sweep"
UU_LEAD = "uu-lead"
HOLD_PREMIUM = "hold-premium"
BUCKET_VERDICT = "bucket-verdict"
CROSS_SECTIONAL = "cross-sectional"
HARNESS = "harness"
REGIME_CONDITIONED = "regime-conditioned"
RE_ENTRY = "re-entry"
POOLED_FIT = "pooled-fit"
ENSEMBLE = "ensemble"
RISK_REWARD_VARIANT = "risk-reward-variant"


@dataclass(frozen=True)
class Route:
    """One entry of the vocabulary: its status and the ruling behind it."""

    name: str
    status: str
    #: The ruling, addendum or fault row that gives the status (R1: never blank).
    basis: str
    #: A condition the door can READ. Only `cross-sectional` carries one.
    condition: str = ""


ROUTES: Dict[str, Route] = {
    SWEEP: Route(
        SWEEP, OPEN,
        "the standing creation loop's fixed sweep over the hunted families and "
        "the plan's instruments (`scripts/loop_background.py`); CL-42's own "
        "words: the one door that was open"),
    UU_LEAD: Route(
        UU_LEAD, OPEN,
        "addendum 533 R4, Hussain 2026-10-03 (\"taking your recommendation on "
        "all\"): the unknown-unknown lead re-enters as a known-unknown with a "
        "mechanism stated BEFORE a fresh screen (CL-21 / CL-34, row L22)"),
    HOLD_PREMIUM: Route(
        HOLD_PREMIUM, OPEN,
        "addendum 533 R4, Hussain 2026-10-03: the hold/premium route (CL-74) — "
        "a premium the sweep finds is nominated as a buy-and-hold candidate, "
        "pre-registered like any other and judged by the hold route's own doors"),
    BUCKET_VERDICT: Route(
        BUCKET_VERDICT, OPEN,
        "addendum 533 R4, Hussain 2026-10-03: the bucket verdict (CL-75) — a "
        "bucket-wide premium nominates the hold route, a single-name one the "
        "instrument"),
    CROSS_SECTIONAL: Route(
        CROSS_SECTIONAL, OPEN,
        "R-CL-27 (ratified 2026-09-03): a multi-instrument strategy is permitted "
        "only if the family mechanism is cross_sectional AND pooled conventions "
        "are ruled for the bucket version; the door reads the first condition "
        "from the ruled table, the nominator owes the second",
        condition="family mechanism cross_sectional (family_mechanism)"),
    HARNESS: Route(
        HARNESS, OPEN,
        "a planted or simulated spawn in a gate (`scripts/mc_*.py`), a health "
        "plant (`health/stage_plants.py`) or a scratch re-judge — never a "
        "creation; every fold lists it apart from the creation routes"),
    REGIME_CONDITIONED: Route(
        REGIME_CONDITIONED, SHUT,
        "addendum 533 R4, Hussain 2026-10-03: \"the regime-conditioned and "
        "re-entry routes stay shut until forward evidence exists\" (CL-52)"),
    RE_ENTRY: Route(
        RE_ENTRY, SHUT,
        "addendum 533 R4, Hussain 2026-10-03: \"the regime-conditioned and "
        "re-entry routes stay shut until forward evidence exists\" (R-CL-20, "
        "CP-RELOOK)"),
    POOLED_FIT: Route(
        POOLED_FIT, UNRULED,
        "CL-45: the pooled fit measured best on CL-18's five instruments; "
        "(A) against (B) on that table is Hussain's and is not taken here"),
    ENSEMBLE: Route(
        ENSEMBLE, UNRULED,
        "CL-51 / R-CL-06: the ensemble as a strategy — the ensemble module "
        "exists, its station is not wired, and the merge line is a ruling"),
    RISK_REWARD_VARIANT: Route(
        RISK_REWARD_VARIANT, UNRULED,
        "CL-42's list: `triple_barrier_exit` has no callers and no ruling opens "
        "a risk/reward variant as a route"),
}

#: The creation routes, in the vocabulary's order — `harness` excluded, so a
#: fold "by route" never counts a plant as a creation.
CREATION_ROUTES = tuple(r for r in ROUTES if r != HARNESS)


#: F127 / CL-494: the routes whose judgement NOMINATES a premium the sweep
#: found (CL-74's hold, CL-75's bucket verdict, each "nominated" in its own
#: basis above) rather than hunting a rule. A pass by one is a nomination: it
#: is never evidence that the timing hunt is producing, and a reader asking
#: that question sets it apart and says so.
NOMINATION_ROUTES = (HOLD_PREMIUM, BUCKET_VERDICT)

#: What `pass_kind` answers. One owner, so no reader of the pass or failure
#: ledgers draws the line for itself.
HUNT, NOMINATION = "hunt", "nomination"


def pass_kind(row: Mapping) -> str:
    """Is a judged row (pass or failure ledger) the HUNT, a NOMINATION, or
    the HARNESS?

    A row with no `route` key, or a None route, predates `route-v1`
    (2026-10-17): the sweep was then "the one door that was open" (its
    basis, above), and neither nominating route had run (the hold route's
    first judgement is 2026-10-29, and `premium_stage` stamps the route on
    every row it writes). Such a row is read as the hunt and never assigned a
    route name. A route the vocabulary does not list is read as the hunt
    too, because only a NAMED nomination is set apart; that is not safe in
    both directions (a misspelt nomination would count as hunt output), so a
    reader counts such rows and prints them (`unlisted_route`). Pure.
    """
    route = row.get("route")
    if route in NOMINATION_ROUTES:
        return NOMINATION
    if route == HARNESS:
        return HARNESS
    return HUNT


def unlisted_route(row: Mapping) -> bool:
    """True when a row carries a route name the vocabulary does not list."""
    route = row.get("route")
    return route is not None and route not in ROUTES


class RouteRefused(Exception):
    """The door refuses this route. The message names the ruling."""


def route_of(name: str) -> Route:
    """The entry, or a refusal naming the version. Never a default."""
    r = ROUTES.get(name)
    if r is None:
        raise RouteRefused(
            f"route {name!r} is not in {ROUTE_VERSION}'s closed vocabulary "
            f"{tuple(ROUTES)}; a route nobody listed is a birth nobody can "
            "group on, and `UNRECORDED` is a reading, never an admissible route")
    return r


def admit(name: str, *, family: Optional[str] = None) -> Route:
    """The door's question: may a strategy be born by this route NOW?

    OPEN admits; SHUT and UNRULED refuse, quoting the basis. `cross-sectional`
    additionally requires the family's RULED mechanism to be cross_sectional
    (R-CL-27's first condition, read from `family_mechanism` and never
    supplied) — a time-series rule arriving by that route is *"a basket
    wearing a strategy"*.
    """
    if not (name or "").strip():
        raise RouteRefused(
            "a spawn without a route: how the strategy was born is frozen WITH "
            "it (CL-43), and a blank is the prose-only record this vocabulary "
            "replaces. A default here would stamp every caller with one route, "
            "which is exactly how 38,540 records came to read one tier (L07).")
    r = route_of(name)
    if r.status == SHUT:
        raise RouteRefused(
            f"route {name!r} is SHUT ({ROUTE_VERSION}): {r.basis}")
    if r.status == UNRULED:
        raise RouteRefused(
            f"route {name!r} is UNRULED ({ROUTE_VERSION}) — which routes open is a "
            f"ruling (CL-42), and none opened this one: {r.basis}")
    if name == CROSS_SECTIONAL:
        from adaptive_apex.research.family_mechanism import (MechanismMisuse,
                                                            mechanism_of)
        if family is None:
            raise RouteRefused(
                "route 'cross-sectional' needs the family: R-CL-27 reads the "
                "family's ruled mechanism and nothing else")
        try:
            mech, version = mechanism_of(family)
        except MechanismMisuse as exc:
            raise RouteRefused(
                f"route 'cross-sectional' refused: {exc}") from None
        if mech != "cross_sectional":
            raise RouteRefused(
                f"route 'cross-sectional' refused: {family} is {mech} "
                f"({version}) — R-CL-27 permits a multi-instrument strategy "
                "only for a cross_sectional mechanism; a time-series rule by "
                "this route is a basket wearing a strategy")
    return r


def statuses() -> Dict[str, str]:
    """{route: status} — the vocabulary as a reader sees it."""
    return {k: v.status for k, v in ROUTES.items()}


# ─────────────────────────────── the folds (CL-43: a record first)

def _is_spawn_row(row: Mapping) -> bool:
    return "spawned from shape" in str(row.get("basis") or "")


def fold_rows(rows: Iterable[Mapping], *, route_key: str = "route") -> dict:
    """Count spawn REGISTRATIONS by route over raw pool rows.

    A row with no `route` key predates `route-v1` and is counted under
    `UNRECORDED`; a row whose key is present and None is not a spawn and is
    not counted. Nothing is parsed from prose.
    """
    by_route: collections.Counter = collections.Counter()
    unrecorded = 0
    spawn_rows = 0
    for row in rows:
        if str(row.get("event")) != "REGISTERED" or not _is_spawn_row(row):
            continue
        spawn_rows += 1
        if route_key not in row:
            unrecorded += 1
            continue
        if row[route_key] is None:
            continue
        by_route[str(row[route_key])] += 1
    return {"version": ROUTE_VERSION, "spawn_rows": spawn_rows,
            "by_route": dict(by_route), UNRECORDED: unrecorded,
            "creation_routes": {r: by_route.get(r, 0) for r in CREATION_ROUTES},
            HARNESS: by_route.get(HARNESS, 0),
            "note": ("UNRECORDED rows predate route-v1 and are never assigned a "
                     "route; harness spawns are listed apart from the creation "
                     "routes")}


def fold_pool(path) -> dict:
    """`fold_rows` over a KC4 pool file. A missing file is an empty fold."""
    p = Path(path)
    if not p.exists():
        return fold_rows(())

    def _rows():
        with p.open("rb") as fh:
            for raw in _jsonl_rows.lines(fh):
                try:
                    yield json.loads(raw)
                except ValueError:
                    continue
    return fold_rows(_rows())


def fold_judged(rows: Iterable[Mapping]) -> dict:
    """Judged rows by route: judged and passed, with UNRECORDED apart.

    The verdict read is the row's `final_pass` (the verdict of record); a row
    without a `route` key predates the vocabulary. This is the fold CL-43 asks
    for and no more: counts, never a budget key.
    """
    judged: collections.Counter = collections.Counter()
    passed: collections.Counter = collections.Counter()
    for row in rows:
        key = UNRECORDED if "route" not in row else (row["route"] or UNRECORDED)
        judged[str(key)] += 1
        if row.get("final_pass"):
            passed[str(key)] += 1
    return {"version": ROUTE_VERSION,
            "by_route": {k: {"judged": judged[k], "passed": passed.get(k, 0)}
                         for k in sorted(judged)}}
