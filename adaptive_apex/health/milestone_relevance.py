r"""Does this finding sit on the milestone's bottleneck? Derived, never declared.

`HC-39e`. Hussain, 2026-09-24, verbatim: *"A finding that directly affects
the CURRENT milestone reaches the boiling point on the NEXT check — no grace
period, no persistence threshold — because it should already have been
settled. Findings that do not affect the current milestone climb on
persistence as in 39b."*

THE INTEGRITY REQUIREMENT IS THE WHOLE DESIGN
===============================================
The build order states it plainly: *"If the session tags which findings
affect the milestone, the session can dodge the rule by under-tagging."*
**And it is not hypothetical** — its own example is a session that spent a
day on cost modelling while its build order said intraday cells were the
highest-value work, and did not notice.

**So nothing here takes a relevance argument.** The milestone declares its
BOTTLENECK; a finding is matched to it by the component it was raised
against, which the finding already carries and which a filer does not choose
freely. `relevance_of` has no override, no keyword, and no escape hatch, and
`tests/test_milestone_relevance.py` asserts that by signature rather than by
hoping.

THE ONE DECLARED INPUT, AND IT IS NOT A THRESHOLD
===================================================
*"What the mechanism still needs is the CURRENT MILESTONE'S BOTTLENECK,
declared — today it is candidate generation (M14 / Stage-1 exit, §41). That
is one line of configuration, dated, and it changes when the milestone
changes."*

It is transcribed here rather than decided: the register's own `M14-22opp`
row states it — *"22 ruled opportunities lost at DETECTION (absent from the
targeting table), open 15 nights — candidate generation IS M14's
bottleneck."*

**Candidate generation is the CREATION LOOP**, and its components are read
from `question_bank.COMPONENTS` rather than listed here. Listing them would
be the second copy that drifts the first time a component moves loop.

WHAT BOILING IS AND IS NOT
============================
Boiling is a rung of VISIBILITY, exactly as `HC-39b`'s are, and the checker
stays orchestrate-only (H38a/H38b). Nothing here grants authority, refuses a
build or blocks a gate. **It changes what the report cannot call healthy.**

And boiling is NOT a persistence threshold — the ruling says so in as many
words. A finding on the bottleneck boils on its SECOND appearance whatever
its severity; a low-severity finding on the milestone's path outranks a
high-severity one off it, which the build order calls out as inverting the
usual instinct and means it.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import FrozenSet, Optional

from .question_bank import COMPONENTS

#: THE BOTTLENECK DECLARATION — one line, dated, and the only input.
#:
#: Transcribed from the register's `M14-22opp` row, not chosen here. When
#: the milestone changes this changes, and the date says when it last did.
@dataclass(frozen=True)
class Bottleneck:
    milestone: str
    loop: str
    declared_on: str
    basis: str

    @property
    def components(self) -> FrozenSet[int]:
        """The component numbers on the chain, DERIVED from the component
        table. Never a list kept here — a list would drift the first time a
        component changed loop, and drift silently, because both copies
        would still look right."""
        return frozenset(no for no, entry in COMPONENTS.items()
                         if entry[1] == self.loop)


CURRENT_BOTTLENECK = Bottleneck(
    milestone="M14 / Stage-1 exit (§41)",
    loop="CREATION LOOP",
    declared_on="2026-09-24",
    basis="register M14-22opp: 22 ruled opportunities lost at DETECTION "
          "(absent from the targeting table), open 15 nights — candidate "
          "generation IS M14's bottleneck",
)

#: The second appearance. Not a threshold to tune — the ruling's *"reaches
#: the boiling point on the NEXT check"* is what this number means, and 2 is
#: the count on the next check after the first.
BOIL_ON_APPEARANCE = 2

RELEVANCE_STATES = ("ON_BOTTLENECK", "OFF_BOTTLENECK", "UNATTRIBUTED")


def relevance_of(finding, bottleneck: Bottleneck = CURRENT_BOTTLENECK) -> str:
    """ON_BOTTLENECK, OFF_BOTTLENECK or UNATTRIBUTED — from the finding alone.

    **There is deliberately no third parameter.** A caller cannot pass a
    relevance, override one, or hint at one; the only inputs are the finding
    it is asked about and the declaration in force. That is the integrity
    requirement, and it is the reason this function is boring.

    UNATTRIBUTED is a real answer: a finding whose component is not in the
    table has not been placed off the bottleneck, it has not been placed at
    all — and reporting it as OFF would quietly grant it the slower climb.
    """
    component_no = getattr(finding, "component_no", None)
    if component_no is None or component_no not in COMPONENTS:
        return "UNATTRIBUTED"
    return ("ON_BOTTLENECK" if component_no in bottleneck.components
            else "OFF_BOTTLENECK")


def boils(finding, persistence: Optional[int],
          bottleneck: Bottleneck = CURRENT_BOTTLENECK) -> bool:
    """Whether this finding is at the boiling point, as of a counted run.

    On the bottleneck: the second appearance, whatever the severity.
    Off it, or unattributed: never here — those climb on persistence, which
    is `HC-39b`'s ladder and a different mechanism.

    `persistence=None` is UNCOUNTED and cannot boil. An unmeasured count is
    not evidence of a second appearance, and treating it as one would let
    the strongest consequence in the tier rest on the weakest evidence.
    """
    if persistence is None:
        return False
    if relevance_of(finding, bottleneck) != "ON_BOTTLENECK":
        return False
    return persistence >= BOIL_ON_APPEARANCE


def boiling_line(count: int, bottleneck: Bottleneck = CURRENT_BOTTLENECK
                 ) -> str:
    """The report's own words. The report cannot read healthy while any
    finding is boiling, so the line says which milestone it is about."""
    if count == 0:
        return (f"BOILING (HC-39e): none — bottleneck "
                f"{bottleneck.loop} for {bottleneck.milestone}, declared "
                f"{bottleneck.declared_on}")
    return (f"BOILING (HC-39e): {count} finding(s) on the "
            f"{bottleneck.loop} bottleneck for {bottleneck.milestone} have "
            f"appeared at least {BOIL_ON_APPEARANCE} times. The report "
            f"cannot read healthy while one is open. Declared "
            f"{bottleneck.declared_on}: {bottleneck.basis}")
