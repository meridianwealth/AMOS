"""Does the candidate sit on a plateau, or on a peak it will fall off?

**THE GAP, NAMED BEFORE THE BUILD (R3).** R-CL-15 makes the parameter plateau
gate 1's second door — *"fail if score turns negative one step away in any
parameter"* — and R-CL-12 makes the same sweep F28's parameter dial, *"± steps
per parameter before sign flip"*. Neither existed:
`capability_inventory --check` returns nothing for `parameter sensitivity` or
`robustness`, and the one module matching `plateau` is `research/edge_decay`,
which is about fading over time rather than over parameter space.

**The door and the dial are ONE sweep** and are built together here: the dial
is how many steps until the sign flips, and the door is that dial being
greater than one on every axis.

THE STEPS COME FROM THE REGISTERED GRID, AND NOTHING ELSE
=========================================================
**This never evaluates a parameter combination that was not pre-registered.**
It reads scores for points the family's own grid already contains and looks up
neighbours within it.

That is not fastidiousness. A plateau test that synthesised its own
perturbations would be running trials nobody registered, at the exact moment
the system is trying to establish how many trials it has run — the failure the
KC4 pool exists to catch, committed by the check that is supposed to catch it.
So a candidate at the edge of its grid has NO neighbour in that direction, and
this reports that rather than inventing one.

COLLINEAR PARAMETERS ARE ONE AXIS, NOT TWO
===========================================
**The documented failure mode, and this estate has it.** The practitioner
literature on parameter stability warns that observed flatness *"can be
collinearity wearing a robustness costume rather than true stability"* —
**grade B**, practitioner-measured and self-published, several of the sources
selling optimisation tooling.

**Measured here, and it is not hypothetical.** `rsi_reversion`'s grid holds
nine points over what looks like three parameters — `n`, `lower`, `upper` —
but `lower` and `upper` move together in every registered point: (20, 80),
(30, 70), (35, 65). They are one symmetric band, not two axes. Treating them
as independent would report a plateau across two dimensions that is really one,
which is the costume exactly.

So axes are DISCOVERED from the grid rather than assumed from the parameter
names: any set of parameters that co-varies perfectly across every registered
point is collapsed into a single axis, and the number of axes is reported so a
reader can see when it is fewer than the number of parameters.

WHAT THIS DOES THAT THE DOOR DOES NOT REQUIRE
==============================================
The door needs one bit: does any immediate neighbour score negative. This also
returns **per-axis step counts in both directions**, because F28's dial needs
them and because a strategy that survives one step and dies at two is a
different object from one that survives to the edge of its grid. The door
cannot see that difference; the decay monitor later depends on it.

And it distinguishes **"no neighbour"** from **"neighbour scores positive"**.
A candidate at the edge of its grid is untested in that direction, not proven
robust in it, and reporting the two the same way would let an unexplored axis
read as a passed one.

DETERMINISM
===========
No clock, no randomness, no I/O. Scores are supplied by the caller — this
module runs no backtest, which is what keeps it from consuming trials.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional, Sequence


class ParameterPlateauMisuse(Exception):
    """The plateau test was asked for something it cannot honestly answer."""


@dataclass(frozen=True)
class AxisProfile:
    """One axis of the grid, and how far the candidate survives along it."""

    #: The parameter names that move together on this axis. More than one
    #: means they are collinear and were collapsed.
    parameters: tuple
    #: Ordered distinct values of this axis across the grid.
    values: tuple
    #: The candidate's position in `values`.
    position: int
    #: Steps DOWN before the score turns negative. None where the candidate
    #: sits at the low end and there is nothing to step onto.
    steps_down: Optional[int]
    #: Steps UP before the score turns negative. None at the high end.
    steps_up: Optional[int]
    #: True where an immediate neighbour in either direction scores negative.
    fails_at_one_step: bool
    #: Grid points on this axis whose score the caller did not supply.
    unscored: tuple = ()

    @property
    def is_collinear_group(self) -> bool:
        return len(self.parameters) > 1


@dataclass(frozen=True)
class PlateauVerdict:
    """Gate 1's second door, and F28's parameter dial, from one sweep."""

    #: **The door.** False where any axis fails at one step.
    passed: bool
    axes: tuple
    #: Distinct parameter names in the grid, before collapsing.
    parameter_count: int
    #: Axes after collapsing collinear parameters. Fewer means the grid
    #: explores less than its parameter list suggests.
    axis_count: int
    reason: str = ""

    @property
    def collapsed_axes(self) -> tuple:
        """Axes that absorbed more than one parameter — the collinear ones."""
        return tuple(a for a in self.axes if a.is_collinear_group)

    @property
    def dial(self) -> dict:
        """F28's parameter dial: steps to sign flip, per axis, both ways."""
        return {a.parameters: (a.steps_down, a.steps_up) for a in self.axes}


def _key(params: Mapping) -> tuple:
    return tuple(sorted((k, _hashable(v)) for k, v in params.items()))


def _hashable(value):
    """A grid value as something a dict can key on.

    Lists and dicts appear in real grids — `aux_xs` carries a dict-valued
    parameter — and both must hash stably. Nested structures recurse.
    """
    if isinstance(value, list):
        return tuple(_hashable(v) for v in value)
    if isinstance(value, dict):
        return tuple(sorted((k, _hashable(v)) for k, v in value.items()))
    return value


def discover_axes(grid: Sequence[Mapping]) -> tuple:
    """Group parameters that co-vary perfectly across the grid into one axis.

    Returns a tuple of tuples of parameter names. A parameter that never
    varies is dropped: it is a constant of the family, not an axis the
    candidate could step along, and reporting it as an untestable axis would
    bury the real ones.
    """
    if not grid:
        raise ParameterPlateauMisuse(
            "an empty grid has no axes. A family with no registered variant "
            "set cannot be tested for a plateau, and reporting one would "
            "claim robustness nothing measured.")
    names = sorted({k for p in grid for k in p})
    varying = [n for n in names
               if len({_hashable(p.get(n)) for p in grid}) > 1]

    signature: dict = {}
    for name in varying:
        column = tuple(_hashable(p.get(name)) for p in grid)
        ranks = {v: i for i, v in enumerate(sorted(set(column), key=_sort_key))}
        pattern = tuple(ranks[v] for v in column)
        # **Collinear includes ANTI-collinear, and the estate's own grid is the
        # proof.** rsi_reversion's band is (20,80), (30,70), (35,65): `lower`
        # RISES as `upper` FALLS, so their rank patterns are reflections, not
        # copies. They are still one axis — the band tightens as one motion —
        # and a signature that only matched identical patterns would have
        # reported them as two. Canonicalise each pattern against its
        # reflection and take whichever sorts first.
        top = max(pattern)
        reflection = tuple(top - r for r in pattern)
        signature.setdefault(min(pattern, reflection), []).append(name)
    return tuple(tuple(v) for v in signature.values())


def _sort_key(value):
    return (0, value, "") if isinstance(value, (int, float)) else (1, 0, str(value))


def evaluate(grid: Sequence[Mapping], candidate: Mapping,
             scores) -> PlateauVerdict:
    """The door and the dial, from scores the caller already computed.

    `scores` is an iterable of `(params, score)` pairs — pairs rather than a
    mapping, because a dict cannot key on a dict and forcing callers to build
    tuple keys would push `_key`'s definition into every caller, which is how
    two key functions drift apart. A mapping with hashable keys is also
    accepted for convenience.
    """
    if not grid:
        raise ParameterPlateauMisuse("an empty grid has no plateau")
    pairs = scores.items() if hasattr(scores, "items") else scores
    scored = {_key(p): s for p, s in pairs}
    if _key(candidate) not in {_key(p) for p in grid}:
        raise ParameterPlateauMisuse(
            f"the candidate {dict(candidate)} is not a point in the registered "
            "grid. A plateau measured around an unregistered point would be "
            "measured around a trial nobody counted.")
    if _key(candidate) not in scored:
        raise ParameterPlateauMisuse(
            "the candidate itself has no score. The door asks whether the "
            "score turns negative one step away, which is unanswerable "
            "without knowing where it started.")

    axis_groups = discover_axes(grid)
    by_key = {_key(p): p for p in grid}
    profiles = []

    for group in axis_groups:
        lead = group[0]
        values = tuple(sorted({_hashable(p.get(lead)) for p in grid}, key=_sort_key))
        here = _hashable(candidate.get(lead))
        position = values.index(here)

        # Points differing from the candidate ONLY on this axis.
        others = [g for g in axis_groups if g is not group]
        fixed = {n: _hashable(candidate.get(n)) for g in others for n in g}
        line: dict = {}
        unscored = []
        for key, point in by_key.items():
            if any(_hashable(point.get(n)) != v for n, v in fixed.items()):
                continue
            idx = values.index(_hashable(point.get(lead)))
            if key in scored:
                line[idx] = scored[key]
            else:
                unscored.append(idx)

        steps_down = _steps(line, position, -1)
        steps_up = _steps(line, position, +1)
        fails = _turns_negative_at(line, position, -1) or _turns_negative_at(line, position, +1)
        profiles.append(AxisProfile(
            parameters=tuple(sorted(group)), values=values, position=position,
            steps_down=steps_down, steps_up=steps_up,
            fails_at_one_step=fails, unscored=tuple(sorted(unscored))))

    failed = [a for a in profiles if a.fails_at_one_step]
    reason = ""
    if failed:
        reason = ("score turns negative one step away on: "
                  + "; ".join("/".join(a.parameters) for a in failed))
    return PlateauVerdict(
        passed=not failed, axes=tuple(profiles),
        parameter_count=len({k for p in grid for k in p}),
        axis_count=len(axis_groups), reason=reason)


def _steps(line: Mapping, position: int, direction: int) -> Optional[int]:
    """How many steps in `direction` before the score turns negative.

    None where there is no point to step onto at all — **untested in that
    direction, which is not the same as robust in it**, and the caller must be
    able to tell them apart.
    """
    steps = 0
    index = position + direction
    if index not in line:
        return None
    while index in line:
        if line[index] < 0:
            return steps
        steps += 1
        index += direction
    return steps


def _turns_negative_at(line: Mapping, position: int, direction: int) -> bool:
    """Whether the IMMEDIATE neighbour scores negative. R-CL-15's door.

    A missing neighbour is False: it is not evidence of failure. It is also not
    evidence of a plateau, which is why `steps_*` reports None separately.
    """
    neighbour = position + direction
    return neighbour in line and line[neighbour] < 0
