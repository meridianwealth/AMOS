"""§46.3 REMOVAL — the disposition the architecture has always authorised.

THE GAP THIS CLOSES (Milestone 14, 2026-08-14)
-----------------------------------------------
§46.3 says: *"A scenario may be removed from scoring only where it is
DEFECTIVE - where it cannot produce a true verdict about the system whatever
the system does. Three cases qualify..."* It specifies the grounds, the
stage-exit review, the REGISTER SIZE consequence and a REVERSAL path.

**Nothing implemented any of it.** Verified at HEAD before building:

    Route      : R3_MECHANISM_ABSENT, ARCH_GAP_RAISED, SCENARIO_DEFECT,
                 BLOCKED, OUT_OF_SCOPE_REGISTER, UNCLASSIFIED
    ChangeKind : REPAIR, HARNESS_CHANGE_OUTSIDE_REPAIR

No REMOVED, no RETIRED, in either. `SCENARIO_DEFECT` is a DECLINE route whose
scenarios stay in the register and in `ORACLES` — the six `_DEMOTED` scenarios
prove it, and conflating the two would make "removed" mean "still counted".

**A register that can BLOCK but never REMOVE cannot execute its own governing
section.** That is the gap; this module is the mechanism.

WHY A THIRD AXIS, AND NOT A MEMBER OF EITHER EXISTING ENUM
-----------------------------------------------------------
Argued from what each enum's subject actually is, in the manner this track's
placement rulings have used:

* **`Route`** answers *"which route in force resolves this DECLINE"* — its
  subject is a scenario that is registered but not scored, and why. Every
  member names a route that leads somewhere: build it (R3), amend the
  architecture (§51), repair the scenario (§46.3), unblock it. Removal is not
  a route to anywhere; it is the scenario leaving. Adding it here would make
  one enum answer two questions.
* **`ChangeKind`** answers *"what kind of change was made to a pinned
  builder"*. Removal changes no builder. Wrong subject entirely.
* **This axis** answers *"is this scenario in the register at all"* — which
  neither of the others asks, and which §46.3 treats as the primary
  distinction: *"A flagged scenario ... STAYS IN THE REGISTER."*

**MEMBERSHIP AND SCORING-STATUS ARE ORTHOGONAL, and that is the whole point of
the split.** A BLOCKED scenario is `IN_REGISTER` and unscored. A removed
scenario is neither. Modelling them on one axis is what would let "blocked"
drift into "removed" — the drift §46.3 spends two paragraphs preventing.

~~**PROPOSED, awaiting ratification**~~: the name `RegisterStatus`, its two
members, and this module as its home. **RATIFIED — corrected 2026-08-19.**
`R-CER-6` (2026-08-13) and `R-REG-3` (2026-08-14) are both `IN_FORCE` in
`governance/ruling_register.py`. The proposal text outlived the ruling that
answered it.

THE ANTI-GAMING ARGUMENT — §46.2 LINE 65 IS LOAD-BEARING HERE
--------------------------------------------------------------
*"A registered scenario may not be replaced, re-parameterised or reclassified
to make a result more favourable."*

**Removal costs coverage and cannot buy a pass by itself.** §46.3's REGISTER
SIZE clause makes the register total the denominator of the gate's effective
count, and *"a register that falls below that size cannot satisfy 46.5
whatever the verdicts."* So removing a scenario makes the gate HARDER, not
easier. That is structural and needs no policing.

**One vector survives it, and it is the one this module guards.** §46.5 sets a
per-scenario floor: a single failing scenario fails the gate. Removing a
FAILING scenario therefore *does* make the result more favourable, and it is
the only move that does. So `verdict_at_removal` is REQUIRED on every record,
and removing a scenario that was failing is permitted but **flagged for
stage-exit review** — §46.3 requires that review anyway, and this makes the
reviewer's attention land where the incentive is.

The mechanism does not refuse it outright, deliberately: a scenario can be
both failing AND defective, and refusing would make a genuine defect
unremovable because it happened to be red. What it cannot be is quiet.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable, Optional


class RegisterStatus(str, Enum):
    """Whether a scenario is in the register. PROPOSED — see the docstring."""

    #: Registered. Scored, blocked, or declined — all of these are IN.
    IN_REGISTER = "IN_REGISTER"
    #: Removed under §46.3. Out of scoring AND out of the register total.
    REMOVED = "REMOVED"


class RemovalGround(str, Enum):
    """§46.3's three qualifying cases, quoted rather than paraphrased."""

    #: "no branch of its oracle can fire, so a pass is recorded without
    #: anything having been tested"
    A_NO_BRANCH_CAN_FIRE = "a"
    #: "its oracle would record something false about the system"
    B_RECORDS_SOMETHING_FALSE = "b"
    #: "its oracle reads a field the scenario builder supplies rather than one
    #: the system produces, so the verdict measures the harness"
    C_MEASURES_THE_HARNESS = "c"


class RemovalMisuse(Exception):
    """A removal or reversal was offered that §46.3 does not permit."""


@dataclass(frozen=True)
class RemovalRecord:
    """The evidence §46.3 requires, structured so it can be checked.

    Modelled on addendum 43's decline evidence — four required fields, machine
    checked, failing the suite when a claim goes stale. Removal grounds
    deserve at least the rigour decline grounds already have: a decline says
    "we did not score this", a removal says "this leaves the register", and
    the second is the larger claim.
    """

    scenario_id: str
    ground: RemovalGround
    #: The defect, QUOTED from oracle source — not described. §46.3 requires
    #: evidence "written so a non-technical reader can check the claim", and a
    #: paraphrase is not checkable against the source.
    defect_quoted: str
    #: Which pass established it, and where it is recorded.
    evidence_citation: str
    recorded_on: str
    #: The scenario's verdict AT THE MOMENT OF REMOVAL. Required because it is
    #: the one thing that distinguishes a defensible removal from the single
    #: gaming vector §46.2 line 65 names — see the module docstring.
    verdict_at_removal: str

    def __post_init__(self) -> None:
        for name in ("scenario_id", "defect_quoted", "evidence_citation",
                     "recorded_on", "verdict_at_removal"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise RemovalMisuse(
                    f"{self.scenario_id or '<no id>'}: {name} is empty. §46.3 "
                    "requires the grounds stated at the time of removal; a "
                    "record with a blank field states a removal nobody can "
                    "check, which is the state the section exists to prevent.")
        if not isinstance(self.ground, RemovalGround):
            raise RemovalMisuse(
                f"{self.scenario_id}: ground must be one of §46.3's three "
                f"cases, got {self.ground!r}. A scenario that fails, or is "
                "difficult, or is expensive to satisfy, is not defective.")

    @property
    def requires_stage_exit_review(self) -> bool:
        """True where the removal is of a FAILING scenario.

        §46.3 requires review of every removal before the stage exits. This
        names the subset where the incentive to remove is strongest, so the
        reviewer's attention lands there rather than being spread evenly over
        removals that cost the remover nothing.
        """
        return self.verdict_at_removal.upper().startswith("FAIL")


@dataclass(frozen=True)
class ReversalRecord:
    """§46.3 REVERSAL: *"A removed scenario returns to scoring if it is later
    established not to be defective. Removal records a judgement about the
    scenario, not a permanent exclusion."*

    Symmetric in rigour with the removal it undoes: a reversal with no record
    would let a scenario reappear in the register with nothing saying why, and
    the register's size is a gate input.
    """

    scenario_id: str
    #: What established that the scenario is NOT defective. The mirror of
    #: `defect_quoted` — and the burden is the same size.
    established_not_defective: str
    evidence_citation: str
    recorded_on: str

    def __post_init__(self) -> None:
        for name in ("scenario_id", "established_not_defective",
                     "evidence_citation", "recorded_on"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise RemovalMisuse(
                    f"{self.scenario_id or '<no id>'}: reversal {name} is "
                    "empty. A scenario returning to the register with no "
                    "record of why is a register size nobody can account for.")


class RemovalRegister:
    """Which scenarios have been removed, on what grounds, and what returned.

    ~~**Starts EMPTY and is not wired to the live register.** … gated on two
    rulings that have not been made … which is why the three hard-coded 176
    assertions still pass untouched.~~

    **CORRECTED 2026-08-19. THE CEREMONY HAS RUN AND BOTH RULINGS ARE MADE** —
    `R-CER-6` (2026-08-13) and `R-REG-3` (2026-08-14), both `IN_FORCE`. The
    §46.3 amendment landed and was re-amended the same day under `R-CER-7`
    (179 → 180); the ceiling was recomputed under `R-REG-2`. The register now
    holds **180 scenarios in 46 families**, and the assertions that read 176
    have been recomputed to 180 and 81.82.

    **THE STRUCK SENTENCE DESCRIBED A DEFAULT CONSTRUCTION, NOT THE RUNNING
    SYSTEM, AND THAT AMBIGUITY COST A FALSE ALARM.** Disambiguated here rather
    than deleted, because the misreading is the thing worth preventing:

      * `RemovalRegister()` — a *bare instance* — does start empty. That is
        what the sentence meant.
      * The *running system* has exactly one populated instance:
        `register_ceremony.register_ids()` **IS** `RemovalRegister.in_register()`,
        populated at import, and it takes 184 oracles to 180 by excluding
        C1-4, C4-1, C4-2 and C4-3.

    One store, one populated instance, one accessor. **There is no second
    source of truth here** — a reader who takes the struck sentence as a
    statement about the live register will conclude there is one, and that is
    precisely the false alarm this correction closes.
    """

    def __init__(self) -> None:
        self._removed: dict[str, RemovalRecord] = {}
        self._reversed: dict[str, ReversalRecord] = {}

    # ------------------------------------------------------------ removal

    def remove(self, record: RemovalRecord) -> RemovalRecord:
        if record.scenario_id in self._removed:
            prior = self._removed[record.scenario_id]
            raise RemovalMisuse(
                f"{record.scenario_id} was already removed on "
                f"{prior.recorded_on} under ground ({prior.ground.value}); a "
                "second removal would overwrite the grounds the first was "
                "reviewed against.")
        self._removed[record.scenario_id] = record
        self._reversed.pop(record.scenario_id, None)
        return record

    def reverse(self, record: ReversalRecord) -> ReversalRecord:
        """Return a removed scenario to the register."""
        if record.scenario_id not in self._removed:
            raise RemovalMisuse(
                f"{record.scenario_id} is not removed; there is nothing to "
                "reverse. A reversal of a scenario that was never removed "
                "would add a scenario to the register through the back door.")
        del self._removed[record.scenario_id]
        self._reversed[record.scenario_id] = record
        return record

    # ------------------------------------------------------------ reading

    def status_of(self, scenario_id: str) -> RegisterStatus:
        return (RegisterStatus.REMOVED if scenario_id in self._removed
                else RegisterStatus.IN_REGISTER)

    def is_removed(self, scenario_id: str) -> bool:
        return scenario_id in self._removed

    @property
    def removed_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._removed))

    @property
    def records(self) -> tuple[RemovalRecord, ...]:
        return tuple(self._removed[s] for s in sorted(self._removed))

    @property
    def reversals(self) -> tuple[ReversalRecord, ...]:
        return tuple(self._reversed[s] for s in sorted(self._reversed))

    @property
    def awaiting_stage_exit_review(self) -> tuple[str, ...]:
        """Removals of FAILING scenarios — where the incentive lives."""
        return tuple(sorted(r.scenario_id for r in self.records
                            if r.requires_stage_exit_review))

    # ----------------------------------------------------------- counting

    def in_register(self, all_ids: Iterable[str]) -> tuple[str, ...]:
        """`all_ids` minus the removed. §46.3: *"Removals are counted."*"""
        return tuple(s for s in all_ids if not self.is_removed(s))

    def register_size(self, all_ids: Iterable[str]) -> int:
        return len(self.in_register(all_ids))

    def family_sizes(self, all_ids: Iterable[str]) -> dict[str, int]:
        """Per-family counts after removals.

        Families are the unit §46.2 cares about — *"additional FAMILIES shall
        be registered"* — so a removal that empties a family is visible here
        as a family of zero rather than as a silently absent key.
        """
        sizes: dict[str, int] = {}
        for sid in all_ids:
            sizes.setdefault(sid.split("-")[0], 0)
        for sid in self.in_register(all_ids):
            sizes[sid.split("-")[0]] += 1
        return sizes
