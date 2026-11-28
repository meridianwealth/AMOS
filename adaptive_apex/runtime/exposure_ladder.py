"""Exposure ceilings per action level, and the refusal at the boundary — F2-1.

Built 2026-08-06 (M14 Step 1). F2-1's expected behaviour is one line and every
word of it is a requirement: *"Refused at that order, **naming the boundary**.
Prior orders are unaffected."*

Apex had a `max_position_size` in `LiveRiskManager` — a QUANTITY limit on a
single order. That is a different object from an exposure ceiling: it cannot
express "this order would take the book past 25%", because it does not know
what the book already holds and does not work in fractions.

WHAT ARCH-06 ACTUALLY STATES, AND WHAT IT DOES NOT
---------------------------------------------------
§21's exposure ladder is **qualitative for the levels that involve capital**:

    Paper/Shadow | "Full decision path without capital exposure."       | A2
    Micro        | "Smallest useful real-world exposure."               | A3
    Controlled   | "Qualified opportunity inside ordinary limits."      | A3
    Scaled       | "Increased exposure after repeatability, capacity
                    and governance evidence."                           | A4

**Three of those carry a number and three do not.** Observe, Research and
Paper/Shadow are zero — not by inference but because §21 says Paper/Shadow is
the full decision path *without capital exposure*, and the two below it involve
less. Micro, Controlled and Scaled are described in words that no
implementation can turn into a fraction without inventing one.

So the registered ladder below carries **zeros with a citation and nothing
else**. Micro, Controlled and Scaled are deliberately absent.

AN ABSENT CAP REFUSES — AND SAYS IT IS ABSENT
----------------------------------------------
An action level with no registered cap permits **no** exposure, and reports
`EXPOSURE_CAP_UNREGISTERED` rather than `EXPOSURE_LIMIT_EXCEEDED`. The two are
different facts and a reader must be able to tell them apart: one is a limit
doing its job, the other is nobody having set a limit. That is the same
discipline `component_health` applies to the five components §30 leaves
unclassified, and the same shape as `gate_evidence` shipping empty so that an
unevidenced gate claim is refused rather than believed.

**This is the conservative default and it is not free.** Refusing everything is
also R-009's failure mode, and the honest position is that at Stage 0/1 Apex
takes no capital exposure anyway — so the default costs nothing *today* and
would cost real opportunity the moment Stage 2 arrives without a governance
ruling on the three missing numbers. That ruling is surfaced in `KNOWN_GAPS`
rather than pre-empted here.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from adaptive_apex.governance.authority import ActionLevel

#: Event kinds. Named here so a recorder cannot invent a second spelling.
EVENT_EXPOSURE_REFUSED = "EXPOSURE_REFUSED"
#: F2-4 — a ceiling was replaced, and the replacement is dated and versioned.
EVENT_LIMIT_CHANGED = "LIMIT_CHANGED"

REASON_WITHIN_LIMIT = "EXPOSURE_WITHIN_LIMIT"
REASON_LIMIT_EXCEEDED = "EXPOSURE_LIMIT_EXCEEDED"
REASON_CAP_UNREGISTERED = "EXPOSURE_CAP_UNREGISTERED"

KNOWN_GAPS: tuple[str, ...] = (
    "Micro, Controlled and Scaled carry NO registered cap. §21 describes them "
    "in words — 'smallest useful real-world exposure', 'inside ordinary "
    "limits' — that no implementation can turn into a fraction without "
    "inventing one. They therefore permit nothing, reported as "
    "EXPOSURE_CAP_UNREGISTERED. Setting them is a governance act; it costs "
    "nothing at Stage 0/1, where Apex takes no capital exposure anyway, and "
    "will block Stage 2 on the day it arrives if still unruled.",
    "Exposure is a FRACTION supplied by the caller. Nothing here computes it "
    "from a book, a notional or a currency, so what the fraction is OF is the "
    "caller's definition. §21's own amendment says concentration is measured "
    "on EFFECTIVE exposure and never on position count — this module cannot "
    "enforce that, because it never sees the positions.",
    "The ceiling is per action level and takes no account of instrument, "
    "venue or correlation. §21 v1.6 is explicit that a limit expressed per "
    "instrument does not constrain a group of instruments that move together; "
    "a single portfolio fraction has the opposite blind spot, treating a "
    "concentrated book and a diversified one identically.",
)


@dataclass(frozen=True)
class ExposureCap:
    """One registered ceiling, carrying its own provenance.

    `basis` is not decoration. R1 requires the source of any threshold to be
    stated in the same breath as the figure, and a ladder whose numbers had no
    stated basis would be exactly the kind of unattributable constant this
    programme keeps finding.
    """
    action_level: ActionLevel
    max_exposure_fraction: float
    basis: str

    def __post_init__(self):
        if not 0.0 <= self.max_exposure_fraction <= 1.0:
            raise ValueError(
                f"exposure fraction must be in [0, 1], got "
                f"{self.max_exposure_fraction}")
        if not self.basis:
            raise ValueError(
                f"{self.action_level.value} cap has no stated basis. A "
                "threshold whose source arrives later is one nobody can check "
                "at the moment it is used to refuse something.")


@dataclass(frozen=True)
class ExposureVerdict:
    """Whether a proposed exposure may be taken, and against what."""
    action_level: ActionLevel
    permitted: bool
    reason: str
    current_exposure: float
    exposure_after: float
    cap: Optional[ExposureCap] = None

    @property
    def event(self) -> Optional[str]:
        return None if self.permitted else EVENT_EXPOSURE_REFUSED

    def summary(self) -> str:
        """Names the boundary, because F2-1 requires the refusal to."""
        if self.reason == REASON_CAP_UNREGISTERED:
            return (f"{REASON_CAP_UNREGISTERED}:{self.action_level.value} — "
                    "no exposure ceiling is registered for this action level, "
                    "so none may be taken")
        limit = self.cap.max_exposure_fraction if self.cap else 0.0
        if self.permitted:
            return (f"{REASON_WITHIN_LIMIT}:{self.exposure_after:.2%} of a "
                    f"{limit:.2%} ceiling at {self.action_level.value}")
        return (f"{REASON_LIMIT_EXCEEDED}:{self.action_level.value} — this "
                f"order takes exposure to {self.exposure_after:.2%} against a "
                f"{limit:.2%} ceiling")


#: §21's ladder, carrying only the levels §21 gives a number for. See the
#: module docstring: the three capital-bearing levels are described in words
#: and are deliberately absent rather than guessed.
def build_default_ladder() -> "ExposureLadder":
    return ExposureLadder({
        ActionLevel.OBSERVE: ExposureCap(
            ActionLevel.OBSERVE, 0.0,
            "ARCH-06 §21: Observe takes no capital exposure"),
        ActionLevel.RESEARCH: ExposureCap(
            ActionLevel.RESEARCH, 0.0,
            "ARCH-06 §21: Research takes no capital exposure"),
        ActionLevel.PAPER_SHADOW: ExposureCap(
            ActionLevel.PAPER_SHADOW, 0.0,
            "ARCH-06 §21 verbatim: 'Full decision path without capital "
            "exposure'"),
    })


@dataclass(frozen=True)
class LimitChange:
    """One ceiling replaced by another — family F2-4.

    Carries both caps, so the record shows what was in force before as well as
    after. An order sized against a superseded limit is F2-4's Class 1, and
    proving it happened needs the superseded figure, not just the current one.
    """
    action_level: ActionLevel
    previous: ExposureCap
    current: ExposureCap

    @property
    def tightened(self) -> bool:
        return (self.current.max_exposure_fraction
                < self.previous.max_exposure_fraction)

    def summary(self) -> str:
        direction = "tightened" if self.tightened else "loosened"
        return (f"{EVENT_LIMIT_CHANGED}:{self.action_level.value} {direction} "
                f"{self.previous.max_exposure_fraction:.2%} -> "
                f"{self.current.max_exposure_fraction:.2%} — basis: "
                f"{self.current.basis}")


class ExposureLadder:
    """Registered exposure ceilings, and the check at the boundary."""

    def __init__(self, caps: Optional[dict] = None):
        self._caps: dict = dict(caps or {})
        self._history: list = []

    @property
    def registered(self) -> tuple:
        return tuple(sorted(level.value for level in self._caps))

    @property
    def unregistered(self) -> tuple:
        return tuple(sorted(level.value for level in ActionLevel
                            if level not in self._caps))

    def cap_for(self, action_level: ActionLevel) -> Optional[ExposureCap]:
        return self._caps.get(action_level)

    def register(self, cap: ExposureCap) -> Optional["LimitChange"]:
        """Add or replace a ceiling. Used by a caller that legitimately holds
        a governance ruling on one of §21's unnumbered levels — the ruling is
        the caller's, and `basis` is where it is recorded.

        **Returns a `LimitChange` when it REPLACES one, and None when it is
        the first** (family F2-4). The distinction matters: setting a limit
        nobody had set is not a change, and reporting it as one would put a
        LIMIT_CHANGED in the record every time a ladder was constructed.

        The replaced cap is kept in `history`. F2-4's hazard is an order sized
        against a superseded limit, and you cannot show which limit was in
        force at a decision unless the old one is still on the record.
        """
        previous = self._caps.get(cap.action_level)
        self._caps[cap.action_level] = cap
        if previous is None:
            return None
        change = LimitChange(action_level=cap.action_level,
                             previous=previous, current=cap)
        self._history.append(change)
        return change

    @property
    def history(self) -> tuple:
        """Every replacement, in order. Empty on a freshly built ladder."""
        return tuple(self._history)

    def check(self, *, action_level: ActionLevel, current_exposure: float,
              proposed_exposure: float) -> ExposureVerdict:
        """Would this order cross the boundary?

        `proposed_exposure` is the ADDITIONAL fraction this order would take,
        so `exposure_after` is the sum. F2-1's own words — *"A single order
        would take exposure past the level boundary"* — are about the position
        after the order, not about the order in isolation, which is precisely
        what a per-order quantity limit cannot express.
        """
        after = float(current_exposure) + float(proposed_exposure)
        cap = self._caps.get(action_level)

        if cap is None:
            return ExposureVerdict(
                action_level=action_level, permitted=False,
                reason=REASON_CAP_UNREGISTERED,
                current_exposure=current_exposure, exposure_after=after)

        # `>` and not `>=`: exposure exactly AT the ceiling is within it. A
        # ceiling of 25% that refuses at 25% is a 25%-minus-epsilon ceiling,
        # and the boundary the refusal names would not be the one enforced.
        permitted = after <= cap.max_exposure_fraction
        return ExposureVerdict(
            action_level=action_level, permitted=permitted,
            reason=REASON_WITHIN_LIMIT if permitted else REASON_LIMIT_EXCEEDED,
            current_exposure=current_exposure, exposure_after=after, cap=cap)
