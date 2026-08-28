"""The shape → family map — pre-registered, versioned, and mechanism-only.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The spawn node's rule is *"shape →
family via pre-registered shape→family map with ELEVEN slots incl. event
(mechanism decides, never score, never regime)"*, and F19 records the binding
with the map's VERSION and the convention's validation cutoff. No map existed
in code — the binding lived in each session's judgement on the day, which is
exactly what produced the 74-collapse: **wedging index-add front-running into
`breakout`** because breakout was the nearest shape someone could see
(addendum 84's own words: "precisely what produced the 74-collapse").

WHY THE MAP IS DATA AND NOT LOGIC
==================================
A function that inferred the family from the strategy's text would be a
classifier, and a classifier's boundary moves with its author. This is a
FROZEN dictionary with a version string. Changing an entry is a new version —
a governance act with a ledger record — and F19 pins each strategy to the
version that bound it, so a later map cannot silently re-file an old
strategy.

THE SHAPES, AND WHERE THE VOCABULARY COMES FROM
================================================
`edge_screen.records` names the vocabulary: *"shape (breakout / stretch /
threshold / calendar / ...)"*. The ellipsis is closed here rather than left
open, because an open vocabulary is a map with unmapped keys waiting to be
filed by judgement on the day. The eleven target families are the checklist's
own list — the AUTHORITATIVE count per addendum 95, ten price-series families
plus `event`.

**A shape the map does not know is `SPEC SILENT`, not "nearest neighbour".**
And a shape whose family carries no convention (`threshold_macro`) also
returns SPEC SILENT — the loop's own rule: the strategy waits for a ruling,
and its exploration budget re-routes (fix 5). Both cases return the SAME
refusal type so a caller cannot treat one as softer than the other.

**MECHANISM DECIDES — NEVER SCORE, NEVER REGIME.** The lookup takes a shape
string and nothing else. There is no parameter for how well the strategy did
or what regime it prefers, so the temptation is unrepresentable.

R1 PROVENANCE OF THE ENTRIES
=============================
Each mapping is CHOSEN A PRIORI on the definition of the family in the
checklist — a breakout shape is the breakout family's own definition
("close >= highest close of the prior N bars"), a calendar shape is
seasonality's ("turn of the month"), a dated-event shape is the event
family's, ratified addendum 84. None is derived from any strategy's results,
and the map was written while the calibration run's verdicts were 74 FAILED /
9 CANNOT_EVALUATE / 0 passed — there is no score here to select on even if
one wanted to.
"""

from __future__ import annotations

from dataclasses import dataclass

#: The map's identity. F19 records this beside every binding; bumping it is a
#: governance act, not an edit.
MAP_VERSION = "shape-family-map-1"

#: Families that exist but carry NO convention — spawn returns SPEC SILENT
#: for shapes landing on them, per fix 5, until a convention is authored by
#: ruling. `ratio` left this set 2026-08-26 (ledger addendum 83).
NO_CONVENTION_FAMILIES = frozenset({"threshold_macro"})

#: The closed shape vocabulary and its bindings. One entry per shape the
#: edge screen may record; the targets are E15a's eleven.
SHAPE_TO_FAMILY = {
    # price pushes through the boundary of its own recent range
    "breakout": "breakout",
    # price versus its own smoothed level
    "ma_cross": "ma_cross",
    # sign of the asset's own past return
    "trend": "ts_momentum",
    # ranking across a universe
    "cross_sectional": "xs_momentum",
    # overextension from a recent anchor, faded
    "stretch": "stretch_reversion",
    # bounded oscillator at an extreme
    "oscillator_extreme": "rsi_reversion",
    # position scaled by inverse volatility
    "inverse_volatility": "vol_target",
    # position keyed to the calendar
    "calendar": "seasonality",
    # the relative price of two legs
    "ratio": "ratio",
    # a macro series crossing a stated level
    "threshold": "threshold_macro",
    # holding around a dated exogenous event
    "dated_event": "event",
}


class SpecSilent(Exception):
    """The map declines to bind this shape. The strategy WAITS for a ruling.

    One refusal type for both causes — unknown shape, and known shape whose
    family carries no convention — so no caller can treat one as softer than
    the other and file the strategy anyway.
    """


@dataclass(frozen=True)
class FamilyBinding:
    """F19's record: the shape, the family, and the map that decided it."""

    shape: str
    family: str
    map_version: str
    #: The family convention's validation cutoff, threaded by the caller from
    #: E15a's record (R-CL-18: conventions validate before a recorded cutoff).
    convention_cutoff: str


def bind(shape: str, *, convention_cutoff: str) -> FamilyBinding:
    """The one lookup. A shape string in, a binding out — nothing else.

    `convention_cutoff` is required because F19 records it and because a
    binding without it cannot be checked against R-CL-18's pre-cutoff
    validation rule later.
    """
    key = (shape or "").strip().lower()
    if not key:
        raise SpecSilent("an empty shape cannot be bound to a family")
    if key not in SHAPE_TO_FAMILY:
        raise SpecSilent(
            f"shape {shape!r} is not in {MAP_VERSION}'s closed vocabulary "
            f"({sorted(SHAPE_TO_FAMILY)}). SPEC SILENT: the strategy waits "
            "for a ruling that either names an existing shape or extends the "
            "map — extension is a new map version, not a nearest-neighbour "
            "guess. Wedging an unknown shape into the nearest family is the "
            "documented cause of the 74-collapse.")
    family = SHAPE_TO_FAMILY[key]
    if family in NO_CONVENTION_FAMILIES:
        raise SpecSilent(
            f"shape {shape!r} maps to {family!r}, which carries NO convention. "
            "SPEC SILENT: spawn waits until a convention is authored by "
            "ruling, and this shape's exploration budget re-routes (fix 5).")
    if not (convention_cutoff or "").strip():
        raise SpecSilent(
            f"shape {shape!r} binds to {family!r} but no convention cutoff "
            "was supplied. F19 records the cutoff, and a binding without one "
            "cannot be checked against pre-cutoff validation later.")
    return FamilyBinding(shape=key, family=family, map_version=MAP_VERSION,
                         convention_cutoff=convention_cutoff)
