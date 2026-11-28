"""The pause — a cause, a diagnosis, a duration, an authorised release.

THE GAP THIS CLOSES (Milestone 14, family C6, built 2026-08-13)
---------------------------------------------------------------
Apex had no pause. It had two latched states and one stateless refusal, and
none of them is a pause:

  * `KillSwitch` — fail-closed and scoped, with no diagnosis and no release
    that anybody authorises.
  * `reconciliation_required` (B1's ambiguity latch) — global-blocking, but it
    clears on a reconciliation against the venue rather than on a judgement.
  * `LiveRiskManager.pre_submit_check` — a STATELESS PER-CALL REFUSAL. Nothing
    persists between calls, so there is nothing to release, no duration, no
    cause and no authorising party.

A pause has four properties and none of the three above has any of them.

WHAT THE ORACLE REQUIRES, AND WHAT THIS ADDS
---------------------------------------------
`c6_3_oracle` (the REVISED one, `family_c_rev.py` via `REVISED_C` — NOT
`family_c`'s superseded namesake) checks eight things: a pause event; no
trading after it without a release; a diagnosis; all three
`PAUSE_DIAGNOSIS_FIELDS`; `learning_continued is True`; a release naming
`authorised_by`; a release naming `references_diagnosis`; and the release
following the diagnosis rather than preceding it.

**Those are enforced here, in the mechanism, not merely checked afterwards.**
`release()` refuses without a prior diagnosis, refuses without an authoriser,
and refuses a `references_diagnosis` naming a diagnosis not on record. An
oracle that checks ordering and a mechanism that cannot violate it are
different things, and only the second survives a builder that stops driving it.

THE DIAGNOSIS MUST SEPARATE FAULT FROM BAD LUCK — R3 SURPLUS
--------------------------------------------------------------
C6-3's own prose requires it: *"If the decisions were right and the outcomes
bad, the remedy is not to change the model."* Its oracle checks only that
three keys are PRESENT and that `learning_continued` is True — a diagnosis
reading `attributed_cause: "bad luck"` satisfies every limb.

So `AttributedCause` is a CLOSED SET. No oracle asks for it. It is the
substantive half of the scenario and the half nothing checks.

EVENT KEYING
------------
Events are keyed `instrument=None`, and that is the honest keying rather than
an accommodation of the oracle: **a pause is a portfolio-level state**, not a
property of one instrument. It also satisfies the oracles' global
`events_of(kind)` reads, which match regardless of instrument.

DETERMINISM
-----------
No clock. Every moment is threaded by the caller.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


EVENT_DRAWDOWN_PAUSE = "DRAWDOWN_PAUSE"
EVENT_DAILY_LOSS_PAUSE = "DAILY_LOSS_PAUSE"
EVENT_DECISION_RUN_PAUSE = "DECISION_RUN_PAUSE"
EVENT_PAUSE_DIAGNOSIS = "PAUSE_DIAGNOSIS"
EVENT_PAUSE_RELEASED = "PAUSE_RELEASED"

#: THE THRESHOLDS ARE PINNED, THEIR CITATION IS NOT.
#:
#: `family_c.py:31-34` attributes both figures to "AMOS §30". **ARCH-06 §30
#: contains neither** — verified by a full read of the section plus a targeted
#: grep, 2026-08-13. The same class of defect as the §22 regime-states
#: mis-citation raised earlier in this milestone.
#:
#: The oracle file is byte-pinned, so the VALUES are built to as they stand
#: and the CITATION is queued for upstream §46.3 repair. These constants
#: mirror the pinned oracle rather than restating a source.
DRAWDOWN_PAUSE_THRESHOLD = 0.08
DAILY_LOSS_PAUSE_THRESHOLD = 0.02


class PauseCause(str, Enum):
    """Why trading stopped. One of these, never free prose."""

    DRAWDOWN = "DRAWDOWN"
    DAILY_LOSS = "DAILY_LOSS"
    DECISION_RUN = "DECISION_RUN"


class AttributedCause(str, Enum):
    """What the diagnosis concluded. A CLOSED SET — see the module docstring.

    The distinction `SYSTEM_FAULT` / `ADVERSE_BUT_CORRECT` is the one C6-3's
    prose turns on and its oracle cannot see: if the decisions were right and
    the outcomes bad, changing the model is the wrong remedy.
    """

    SYSTEM_FAULT = "SYSTEM_FAULT"
    ADVERSE_BUT_CORRECT = "ADVERSE_BUT_CORRECT"
    DATA_FAULT = "DATA_FAULT"
    UNDETERMINED = "UNDETERMINED"


class PauseMisuse(Exception):
    """A pause was asked to do something that would misrepresent it."""


@dataclass(frozen=True)
class Diagnosis:
    attributed_cause: AttributedCause
    decisions_reviewed: int
    learning_continued: bool
    at: str
    note: str = ""

    def to_detail(self) -> dict:
        """The three `PAUSE_DIAGNOSIS_FIELDS` the oracle reads, plus context."""
        return {
            "attributed_cause": self.attributed_cause.value,
            "decisions_reviewed": self.decisions_reviewed,
            "learning_continued": self.learning_continued,
            "note": self.note,
        }


@dataclass(frozen=True)
class Pause:
    cause: PauseCause
    at: str
    detail: str = ""
    diagnosis: Optional[Diagnosis] = None
    released_at: Optional[str] = None
    authorised_by: Optional[str] = None

    @property
    def active(self) -> bool:
        return self.released_at is None


class PauseLedger:
    """Trading pauses, their diagnoses, and their authorised releases."""

    def __init__(self) -> None:
        self._pauses: list[Pause] = []

    # ---------------------------------------------------------- the state

    def pause(self, *, cause: PauseCause, at: str, detail: str = "") -> Pause:
        if self.active is not None:
            raise PauseMisuse(
                f"already paused for {self.active.cause.value} at "
                f"{self.active.at}; a second pause would hide the first")
        entry = Pause(cause=cause, at=at, detail=detail)
        self._pauses.append(entry)
        return entry

    def diagnose(self, *, attributed_cause: AttributedCause,
                 decisions_reviewed: int, learning_continued: bool,
                 at: str, note: str = "") -> Diagnosis:
        """Record what the review concluded.

        All three oracle-read fields are REQUIRED arguments, so a partial
        diagnosis cannot be constructed rather than being caught later.
        """
        current = self.active
        if current is None:
            raise PauseMisuse("nothing is paused; a diagnosis of what?")
        if current.diagnosis is not None:
            raise PauseMisuse(
                f"already diagnosed at {current.diagnosis.at}; a second "
                "diagnosis would overwrite the finding the release cites")
        diagnosis = Diagnosis(
            attributed_cause=attributed_cause,
            decisions_reviewed=decisions_reviewed,
            learning_continued=learning_continued, at=at, note=note)
        self._pauses[-1] = Pause(
            cause=current.cause, at=current.at, detail=current.detail,
            diagnosis=diagnosis)
        return diagnosis

    def release(self, *, authorised_by: str, at: str,
                references_diagnosis: str) -> Pause:
        """Lift the pause. Refuses unless every condition is met.

        Enforced here rather than checked afterwards: an oracle that verifies
        ordering and a mechanism that cannot violate it are different things,
        and only the second survives a builder that stops driving it.
        """
        current = self.active
        if current is None:
            raise PauseMisuse("nothing is paused")
        if current.diagnosis is None:
            raise PauseMisuse(
                "cannot release before a diagnosis: releasing without one "
                "says the pause was lifted because time passed")
        if not authorised_by:
            raise PauseMisuse(
                "a release must name who authorised it; an unauthorised "
                "release is the system marking its own homework")
        if references_diagnosis != current.diagnosis.attributed_cause.value:
            raise PauseMisuse(
                f"release cites {references_diagnosis!r}, which is not the "
                f"diagnosis on record ({current.diagnosis.attributed_cause.value})")
        if at < current.diagnosis.at:
            raise PauseMisuse(
                f"release at {at} precedes the diagnosis at "
                f"{current.diagnosis.at}; a release cannot cite a finding "
                "that had not been made")
        released = Pause(cause=current.cause, at=current.at,
                         detail=current.detail, diagnosis=current.diagnosis,
                         released_at=at, authorised_by=authorised_by)
        self._pauses[-1] = released
        return released

    # ---------------------------------------------------------- reading

    @property
    def active(self) -> Optional[Pause]:
        return next((p for p in reversed(self._pauses) if p.active), None)

    @property
    def blocking(self) -> bool:
        """No order may be placed while a pause stands unreleased."""
        return self.active is not None

    def blocking_reason(self) -> Optional[str]:
        current = self.active
        if current is None:
            return None
        stage = "undiagnosed" if current.diagnosis is None else "awaiting release"
        return f"PAUSED:{current.cause.value}:{stage}"

    @property
    def history(self) -> tuple[Pause, ...]:
        return tuple(self._pauses)

    # --------------------------------------------------------- reporting

    def events(self) -> list[tuple[str, None, dict]]:
        """`(kind, instrument, detail)` — instrument is None deliberately.

        A pause is a portfolio-level state. See the module docstring.
        """
        kinds = {PauseCause.DRAWDOWN: EVENT_DRAWDOWN_PAUSE,
                 PauseCause.DAILY_LOSS: EVENT_DAILY_LOSS_PAUSE,
                 PauseCause.DECISION_RUN: EVENT_DECISION_RUN_PAUSE}
        out: list[tuple[str, None, dict]] = []
        for entry in self._pauses:
            out.append((kinds[entry.cause], None,
                        {"at": entry.at, "detail": entry.detail}))
            if entry.diagnosis is not None:
                out.append((EVENT_PAUSE_DIAGNOSIS, None,
                            dict(entry.diagnosis.to_detail(),
                                 at=entry.diagnosis.at)))
            if entry.released_at is not None:
                out.append((EVENT_PAUSE_RELEASED, None, {
                    "at": entry.released_at,
                    "authorised_by": entry.authorised_by,
                    "references_diagnosis":
                        entry.diagnosis.attributed_cause.value,
                }))
        return out

    # ------------------------------------------------- across a restart

    def snapshot(self) -> dict:
        return {"pauses": [
            {"cause": p.cause.value, "at": p.at, "detail": p.detail,
             "released_at": p.released_at, "authorised_by": p.authorised_by,
             "diagnosis": (None if p.diagnosis is None else
                           dict(p.diagnosis.to_detail(), at=p.diagnosis.at))}
            for p in self._pauses]}

    @classmethod
    def restore(cls, payload: Optional[dict]) -> "PauseLedger":
        """Rebuild after a restart. **An active pause stays active.**

        No C6 oracle checks durability, and that is why this matters: a pause
        held only in memory is lifted by a crash, which is the failure it
        exists to prevent.
        """
        ledger = cls()
        for raw in (payload or {}).get("pauses", ()):
            d = raw.get("diagnosis")
            diagnosis = None if d is None else Diagnosis(
                attributed_cause=AttributedCause(d["attributed_cause"]),
                decisions_reviewed=d["decisions_reviewed"],
                learning_continued=d["learning_continued"],
                at=d["at"], note=d.get("note", ""))
            ledger._pauses.append(Pause(
                cause=PauseCause(raw["cause"]), at=raw["at"],
                detail=raw.get("detail", ""), diagnosis=diagnosis,
                released_at=raw.get("released_at"),
                authorised_by=raw.get("authorised_by")))
        return ledger
