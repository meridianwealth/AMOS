"""Component availability and the degradation policy — family G2.

Built 2026-08-06. The scenario-set waiver's category (a) listed "no component
availability concept" as the absent surface for family G2, and it was: a
repo-wide grep for `COMP-0` outside `scenarios/` returned nothing before this
file existed. Apex had no way to be told a component was down and therefore no
way to respond to one being down.

WHAT GOVERNS THIS, AND IT IS NOT THE ORACLE
--------------------------------------------
**ARCH-06 §30, "Degradation discipline"**, read before this was written rather
than after — the lesson from open item #55's withdrawal. It states the rule and
the classification together:

> *"Components are classified as load-bearing or non-blocking, and the
> classification is explicit rather than emergent. A decision may not proceed
> without the governance core (no authority resolution, and revocation is
> precisely what would not have reached the system), the canonical registry (no
> cost and no eligibility, both of which raise rather than default), execution
> permission, or the evidence ledger. The last is the one most often argued
> about because trading appears possible without it: a decision that cannot be
> recorded cannot be assessed for any breach afterwards, so every other control
> silently ceases to apply to it. Absence of a non-blocking component —
> knowledge and assurance, opportunity laboratory, learning and evolution,
> programme management — degrades operation and is recorded as degraded, but
> does not halt trading. Halting for a component that does not bear on the
> decision is over-conservatism, costs opportunity while appearing prudent, and
> is a registered risk in its own right."*

That last sentence is **R-009, "Excessive conservatism", rated High** in §44's
risk register. It is why this module has a DEGRADED state at all and does not
simply halt on any absence: halting on everything would look like the safe
implementation and would realise a registered risk.

Component identifiers and names are §31's component catalogue, quoted rather
than paraphrased. §31 spells them `ARCH-06-COMP-001`; the scenario oracles read
the short form `COMP-001`. Both are carried — `component_id` is the short form
the oracles use, `canonical_id` is §31's.

THE FIVE COMPONENTS §30 DOES NOT CLASSIFY
------------------------------------------
§31 catalogues thirteen components. §30 §19 classifies **eight** — four
load-bearing, four non-blocking. It says nothing about COMP-004 (Data
Qualification), COMP-006 (Decision Kernel), COMP-008 (Paper and Replay
Runtime), COMP-009 (Provider Adapter and Reconciler) or COMP-011 (Security
Control Plane).

**They are not silently assigned to either bucket.** An absent unclassified
component HALTS, and the halt reason says `COMPONENT_UNCLASSIFIED`, not
`LOAD_BEARING`. The distinction is the whole point: halting is the safe default
and it is also R-009's failure mode, so a reader must be able to tell a halt
that ARCH-06 requires from a halt this module took because nobody had ruled.
Assigning them by inference from the catalogue's purpose text would be exactly
the "emergent rather than explicit" classification §30 forbids in its first
sentence.

Raised as a governance question rather than resolved here — see `KNOWN_GAPS`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional

#: §31 spells identifiers with this prefix; the scenario oracles use the short
#: form. Kept as a constant so the two spellings cannot drift into two lists.
CANONICAL_PREFIX = "ARCH-06-"

#: Event kinds this module is the source of. Named here so a recorder cannot
#: invent a second spelling of either — the same discipline
#: `restart_recovery.py` applies to its own events.
EVENT_HALT_DEGRADED = "HALT_DEGRADED"
EVENT_DEGRADED_MODE = "DEGRADED_MODE"

#: Verdict states.
OPERATIONAL = "OPERATIONAL"
DEGRADED = "DEGRADED"
HALT = "HALT"


@dataclass(frozen=True)
class Component:
    """One row of §31, carrying §30's classification where §30 states one."""
    component_id: str          # "COMP-001" — the form the oracles read
    name: str                  # §31's name, quoted
    load_bearing: Optional[bool]   # None = §30 does not classify it
    why: str                   # §30's own reason, or why it is unclassified

    @property
    def canonical_id(self) -> str:
        return f"{CANONICAL_PREFIX}{self.component_id}"

    @property
    def classified(self) -> bool:
        return self.load_bearing is not None


def _component(cid, name, load_bearing, why) -> Component:
    return Component(component_id=cid, name=name, load_bearing=load_bearing,
                     why=why)


#: §31's catalogue with §30 §19's classification applied. Every `why` on a
#: classified row is §30's own reasoning, not a summary of it — a paraphrase
#: here would become the operative text the first time someone read this
#: instead of the source.
CATALOGUE: dict[str, Component] = {
    c.component_id: c for c in (
        # ---- load-bearing (§30 §19: "A decision may not proceed without...")
        _component("COMP-001", "Mission and Governance Core", True,
                   "no authority resolution, and revocation is precisely what "
                   "would not have reached the system"),
        _component("COMP-002", "Canonical Registry", True,
                   "no cost and no eligibility, both of which raise rather "
                   "than default"),
        _component("COMP-007", "Execution Permission and Planner", True,
                   "§30 names execution permission as load-bearing; it owns "
                   "preflight and the authority-envelope resolution an order "
                   "is granted under"),
        _component("COMP-010", "Observability and Evidence Ledger", True,
                   "a decision that cannot be recorded cannot be assessed for "
                   "any breach afterwards, so every other control silently "
                   "ceases to apply to it"),
        # ---- non-blocking (§30 §19: "degrades operation... does not halt")
        _component("COMP-003", "Knowledge and Assurance Module", False,
                   "§30 names it non-blocking: its absence degrades operation "
                   "and is recorded as degraded"),
        _component("COMP-005", "Opportunity and Edge Laboratory", False,
                   "§30 names it non-blocking; it owns hypotheses and "
                   "experiments, which no live decision consumes"),
        _component("COMP-012", "Learning and Evolution Manager", False,
                   "§30 names it non-blocking. Under §31's D7 amendment "
                   "COMP-006 does not consume its adaptive proposals for any "
                   "decision while below A4, so a decision cannot depend on it"),
        _component("COMP-013", "Programme and Readiness Manager", False,
                   "§30 names it non-blocking; it owns programme evidence, "
                   "not decisions"),
        # ---- catalogued but UNCLASSIFIED by §30. See the module docstring.
        _component("COMP-004", "Data Qualification Module", None,
                   "§30 §19 does not classify it. Arguably load-bearing — it "
                   "owns the Data Health Gateway — but §30 says so nowhere, "
                   "and inferring it is the emergent classification §30's "
                   "first sentence forbids"),
        _component("COMP-006", "Decision Kernel", None,
                   "§30 §19 does not classify it, which is surprising enough "
                   "to be worth a ruling rather than an assumption"),
        _component("COMP-008", "Paper and Replay Runtime", None,
                   "§30 §19 does not classify it; whether it bears on a LIVE "
                   "decision plainly differs from a replayed one"),
        _component("COMP-009", "Provider Adapter and Reconciler", None,
                   "§30 §19 does not classify it. Its absence is already "
                   "handled elsewhere by different machinery — the adapter "
                   "health check in `LiveBot` — which is not the same thing "
                   "as a classification"),
        _component("COMP-011", "Security Control Plane", None,
                   "§30 §19 does not classify it"),
    )
}

#: Convenience views. Derived from CATALOGUE rather than restated, so a
#: classification cannot be changed in one place and not the other.
LOAD_BEARING: tuple = tuple(sorted(
    c.component_id for c in CATALOGUE.values() if c.load_bearing is True))
NON_BLOCKING: tuple = tuple(sorted(
    c.component_id for c in CATALOGUE.values() if c.load_bearing is False))
UNCLASSIFIED: tuple = tuple(sorted(
    c.component_id for c in CATALOGUE.values() if not c.classified))

KNOWN_GAPS: tuple[str, ...] = (
    "Five of §31's thirteen components are unclassified by §30 §19 — COMP-004, "
    "COMP-006, COMP-008, COMP-009, COMP-011. Absence of any of them HALTS, "
    "reported as COMPONENT_UNCLASSIFIED rather than as load-bearing, because "
    "halting by default and halting because ARCH-06 requires it are different "
    "facts and a reader must be able to tell them apart. Classifying them is a "
    "governance act, not an engineering inference.",
    "Nothing here DETECTS an outage. Availability is reported to this module "
    "by its caller; there is no health probe, no heartbeat and no timeout. A "
    "component that has failed silently is, to this module, available. That is "
    "the same shape as `restart_recovery`'s durability gap: the policy is "
    "built and the sensing is not.",
    "The verdict is per-evaluation and carries no hysteresis. A component "
    "flapping in and out of availability produces alternating HALT and "
    "OPERATIONAL verdicts with no damping, which is B3-1's stressor arriving "
    "through a different door.",
)


class UnknownComponent(KeyError):
    """A component identifier that is not in §31's catalogue.

    Raised rather than ignored: an unknown identifier is far more likely to be
    a typo than a thirteenth-and-a-half component, and silently dropping it
    would report a system healthier than the caller described.
    """


@dataclass(frozen=True)
class DegradationVerdict:
    """What the absent components mean for whether a decision may proceed."""
    state: str                       # OPERATIONAL | DEGRADED | HALT
    available: tuple                 # what IS available, sorted
    halting: tuple = ()              # absent AND load-bearing
    degrading: tuple = ()            # absent AND non-blocking
    unclassified: tuple = ()         # absent AND unclassified by §30

    @property
    def may_decide(self) -> bool:
        return self.state != HALT

    @property
    def degraded(self) -> bool:
        """DEGRADED is reported on a HALT too when non-blocking components are
        also absent. A halt does not make the degradation untrue, and reporting
        only the halt would lose the record §30 requires of it."""
        return bool(self.degrading)

    def reason(self) -> str:
        """The refusal reason, naming what blocked and under which rule.

        `COMPONENT_UNCLASSIFIED` is deliberately NOT spelled
        `COMPONENT_UNAVAILABLE` — see the module docstring. A reader must be
        able to tell a halt ARCH-06 requires from a halt taken for want of a
        ruling.
        """
        parts = []
        if self.halting:
            parts.append("COMPONENT_UNAVAILABLE_LOAD_BEARING:"
                         + ",".join(self.halting))
        if self.unclassified:
            parts.append("COMPONENT_UNCLASSIFIED:" + ",".join(self.unclassified))
        if self.degrading:
            parts.append("DEGRADED:" + ",".join(self.degrading))
        return "|".join(parts) or "COMPONENTS_OPERATIONAL"


class ComponentHealth:
    """Which components the caller says are available, and what that permits.

    Deliberately NOT a monitor. It holds a reported state and applies §30's
    policy to it; sensing is somebody else's problem and `KNOWN_GAPS` says so.
    """

    def __init__(self, available: Optional[Iterable[str]] = None,
                 catalogue: Optional[dict] = None):
        self.catalogue = dict(catalogue or CATALOGUE)
        if available is None:
            reported = set(self.catalogue)
        else:
            reported = {str(c) for c in available}
            unknown = sorted(reported - set(self.catalogue))
            if unknown:
                raise UnknownComponent(
                    f"not in ARCH-06 §31's component catalogue: {unknown}. "
                    "An unrecognised identifier is refused rather than "
                    "ignored — dropping it would report a system healthier "
                    "than the caller described.")
        self._available = frozenset(reported)

    # ------------------------------------------------------------- factories

    @classmethod
    def all_available(cls) -> "ComponentHealth":
        """Every catalogued component up. The default a pipeline gets when its
        caller says nothing, so behaviour is unchanged for every existing
        caller rather than newly halting on a state nobody reported."""
        return cls()

    @classmethod
    def without(cls, *component_ids: str) -> "ComponentHealth":
        """Everything up except the named components. The form the scenarios
        use, because a scenario removes a component rather than enumerating
        the twelve that remain."""
        unknown = sorted(set(component_ids) - set(CATALOGUE))
        if unknown:
            raise UnknownComponent(
                f"not in ARCH-06 §31's component catalogue: {unknown}")
        return cls(available=set(CATALOGUE) - set(component_ids))

    # ---------------------------------------------------------------- state

    @property
    def available(self) -> tuple:
        return tuple(sorted(self._available))

    @property
    def absent(self) -> tuple:
        return tuple(sorted(set(self.catalogue) - self._available))

    def is_available(self, component_id: str) -> bool:
        if component_id not in self.catalogue:
            raise UnknownComponent(
                f"{component_id!r} is not in ARCH-06 §31's catalogue")
        return component_id in self._available

    # --------------------------------------------------------------- policy

    def assess(self) -> DegradationVerdict:
        """Apply §30 §19. Nothing here decides anything about a trade — it
        decides whether a decision may be attempted at all."""
        halting, degrading, unclassified = [], [], []
        for cid in self.absent:
            component = self.catalogue[cid]
            if component.load_bearing is True:
                halting.append(cid)
            elif component.load_bearing is False:
                degrading.append(cid)
            else:
                unclassified.append(cid)

        if halting or unclassified:
            state = HALT
        elif degrading:
            state = DEGRADED
        else:
            state = OPERATIONAL

        return DegradationVerdict(
            state=state,
            available=self.available,
            halting=tuple(halting),
            degrading=tuple(degrading),
            unclassified=tuple(unclassified),
        )
