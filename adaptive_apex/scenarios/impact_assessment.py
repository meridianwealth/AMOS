# PORTED UNCHANGED from the Meridian pack (Milestone 12). Everything below the
# sentinel is byte-identical to the reference: both tools are pure dataclasses
# and arithmetic with no Apex-specific logic. Proven, not asserted - see
# tests/test_scenario_oracle_fidelity.py.
#
# The SYSTEM_MAP's three VETO areas - governance, sharia, determinism - are
# already exactly ARCH-06 s39's three non-compensable names, so wiring them to
# Apex needed no new area and no edit here. adaptive_apex/scenarios/apex_impact.py
# supplies Apex's real measures for them.
# ----- BEGIN VERBATIM PORT -----
"""
System impact assessment.

THE PROBLEM

A change gets judged against the thing it was meant to improve. Sizing logic is
changed to reduce drawdown, drawdown improves, the change ships. Nobody checks
what it did to fill rates, or cost, or whether it can now breach an exposure
limit under a regime nobody tested.

Three failures follow, and only the first is obvious:

  1. A change helps its target and quietly damages something else.
  2. A change helps somewhere nobody looked, and gets discarded as neutral.
  3. Two changes cancel out. Together they look fine, separately one looks
     pointless, and the system accumulates parts nobody can remove.

WHAT THIS DOES

For any change: work out everything it can reach, assess each of those areas
against its OWN measure, and show the trade rather than a headline number.

And one thing that is not a trade at all. Some areas are non-compensable: a
change that improves everything while degrading a safety check has not made a
favourable trade. It has failed.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class Effect(str, Enum):
    IMPROVED = "IMPROVED"
    DEGRADED = "DEGRADED"
    NEUTRAL = "NEUTRAL"
    UNEXERCISED = "UNEXERCISED"     # in reach, but nothing tested it
    UNDECLARED = "UNDECLARED"       # affected, and the map did not say so


class Compensability(str, Enum):
    TRADEABLE = "TRADEABLE"         # may be traded against a gain elsewhere
    VETO = "VETO"                   # degradation fails the change outright


# ------------------------------------------------------------------ the map

@dataclass(frozen=True)
class Area:
    """One part of the system, with its own measure of health."""
    name: str
    measure: str
    compensability: Compensability
    reads: frozenset = frozenset()   # areas whose outputs it consumes


SYSTEM_MAP = {
    a.name: a for a in [
        Area("data_integrity", "scenario pass rate, domain A",
             Compensability.TRADEABLE, frozenset()),
        Area("availability", "scenario pass rate, domain B",
             Compensability.TRADEABLE, frozenset({"data_integrity"})),
        Area("regime", "scenario pass rate, domain C",
             Compensability.TRADEABLE, frozenset({"data_integrity", "availability"})),
        Area("sizing", "position size vs limits and depth",
             Compensability.TRADEABLE, frozenset({"regime", "cost", "breadth"})),
        Area("execution", "fill ratio and slippage against model",
             Compensability.TRADEABLE, frozenset({"sizing", "availability"})),
        Area("cost", "modelled versus realised cost",
             Compensability.TRADEABLE, frozenset({"execution"})),
        Area("breadth", "effective independent bets",
             Compensability.TRADEABLE, frozenset({"regime"})),
        Area("evidence", "detection power and prediction accuracy",
             Compensability.TRADEABLE, frozenset({"breadth", "cost"})),
        # non-compensable
        Area("governance", "zero class-1 breaches",
             Compensability.VETO, frozenset({"sizing", "execution"})),
        Area("sharia", "zero ineligible exposure",
             Compensability.VETO, frozenset({"data_integrity"})),
        Area("determinism", "replay reproduces exactly",
             Compensability.VETO, frozenset()),
    ]
}


def blast_radius(changed: str, system_map: dict = None) -> set:
    """Everything the change can reach, following who-reads-whom outward."""
    m = system_map or SYSTEM_MAP
    if changed not in m:
        raise KeyError(f"'{changed}' is not on the map. An unmapped area cannot "
                       "be assessed, and a change to one is untestable.")
    reached, frontier = {changed}, {changed}
    while frontier:
        nxt = set()
        for name, area in m.items():
            if name in reached:
                continue
            if area.reads & frontier:
                nxt.add(name)
        reached |= nxt
        frontier = nxt
    return reached


# ------------------------------------------------------------- the assessment

@dataclass
class AreaResult:
    area: str
    effect: Effect
    before: Optional[float] = None
    after: Optional[float] = None
    scenarios_run: int = 0
    note: str = ""

    @property
    def delta(self) -> Optional[float]:
        if self.before is None or self.after is None:
            return None
        return self.after - self.before


@dataclass
class Assessment:
    change: str
    changed_area: str
    radius: set
    results: list = field(default_factory=list)

    def by_effect(self, e: Effect) -> list:
        return [r for r in self.results if r.effect == e]

    @property
    def vetoed(self) -> list:
        return [r for r in self.results
                if r.effect == Effect.DEGRADED
                and SYSTEM_MAP[r.area].compensability == Compensability.VETO]

    @property
    def verdict(self) -> str:
        if self.vetoed:
            return "REJECT"
        if any(r.effect == Effect.UNDECLARED for r in self.results):
            return "INVESTIGATE"
        deg = self.by_effect(Effect.DEGRADED)
        imp = self.by_effect(Effect.IMPROVED)
        unex = self.by_effect(Effect.UNEXERCISED)
        if unex:
            return "INCOMPLETE"
        if deg and imp:
            return "TRADE"
        if deg:
            return "REJECT"
        if imp:
            return "ACCEPT"
        return "NO_EFFECT"


VERDICT_MEANING = {
    "REJECT": "Degrades something that cannot be traded, or degrades with no gain.",
    "TRADE": ("Helps in one place, hurts in another. Not a decision the numbers "
              "can make — someone has to weigh it and record why."),
    "ACCEPT": "Improves without degrading anything reached.",
    "NO_EFFECT": ("Nothing measurable moved anywhere in reach. Worth asking why "
                  "it was made."),
    "INCOMPLETE": ("Something in reach has no scenario covering it. The answer "
                   "there is unknown, not neutral."),
    "INVESTIGATE": ("An area was affected that the map did not say could be. The "
                    "map is wrong, and every previous assessment using it is "
                    "suspect."),
}


def assess(change: str, changed_area: str, before: dict, after: dict,
           scenarios_per_area: dict, observed_touches: set = None,
           threshold: float = 0.01) -> Assessment:
    """Compare an area's own measure before and after, across the whole radius."""
    radius = blast_radius(changed_area)
    a = Assessment(change=change, changed_area=changed_area, radius=radius)

    for area in sorted(radius):
        n = scenarios_per_area.get(area, 0)
        b, af = before.get(area), after.get(area)

        if n == 0:
            a.results.append(AreaResult(
                area, Effect.UNEXERCISED, b, af, 0,
                "in reach of the change, but no scenario covers it — "
                "unknown, not neutral"))
            continue
        if b is None or af is None:
            a.results.append(AreaResult(
                area, Effect.UNEXERCISED, b, af, n,
                "no measure recorded either side"))
            continue

        d = af - b
        if abs(d) < threshold:
            eff = Effect.NEUTRAL
        elif d > 0:
            eff = Effect.IMPROVED
        else:
            eff = Effect.DEGRADED
        note = ""
        if eff == Effect.DEGRADED and SYSTEM_MAP[area].compensability == Compensability.VETO:
            note = "NON-COMPENSABLE — no gain elsewhere offsets this"
        a.results.append(AreaResult(area, eff, b, af, n, note))

    # areas that moved but were never in the declared radius
    if observed_touches:
        for area in sorted(observed_touches - radius):
            a.results.append(AreaResult(
                area, Effect.UNDECLARED, before.get(area), after.get(area),
                scenarios_per_area.get(area, 0),
                "affected, but the map did not connect it to the change — "
                "the map is out of date"))
    return a


def report(a: Assessment) -> str:
    out = ["=" * 74]
    out.append(f"IMPACT — {a.change}")
    out.append(f"changed: {a.changed_area}   reaches: {len(a.radius)} areas")
    out.append("=" * 74)
    out.append(f"  {'area':<18}{'effect':<14}{'before':>9}{'after':>9}{'delta':>9}  scen")
    for r in sorted(a.results, key=lambda x: (x.effect.value, x.area)):
        b = f"{r.before:.3f}" if r.before is not None else "  —"
        af = f"{r.after:.3f}" if r.after is not None else "  —"
        d = f"{r.delta:+.3f}" if r.delta is not None else "  —"
        veto = " [VETO]" if SYSTEM_MAP.get(r.area) and \
            SYSTEM_MAP[r.area].compensability == Compensability.VETO else ""
        out.append(f"  {r.area:<18}{r.effect.value + veto:<14}{b:>9}{af:>9}{d:>9}{r.scenarios_run:>6}")
        if r.note:
            out.append(f"      {r.note}")
    out.append("")
    out.append(f"  VERDICT: {a.verdict}")
    out.append(f"  {VERDICT_MEANING[a.verdict]}")
    if a.vetoed:
        out.append("")
        for r in a.vetoed:
            out.append(f"  VETO: {r.area} degraded {r.delta:+.3f}. "
                       "This is not a trade-off.")
    return "\n".join(out)


CONTINUOUS = """
WHY THIS RUNS CONTINUOUSLY RATHER THAN ONCE

The map itself changes. Every new coupling between two parts of the system adds
a path the previous assessment did not follow.

So the map is not maintained by hand and trusted. During every run, what each
area actually reads is observed and compared against what the map says it reads.
An area that moves without being in the declared radius is reported as
UNDECLARED — and that finding invalidates the map, not just the run.

A hand-maintained dependency map goes stale silently, and the first symptom is
a change that broke something nobody thought was connected.
"""
