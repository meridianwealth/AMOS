"""What went wrong, and what was actually done about it.

**THE GAP, NAMED BEFORE THE BUILD (R3).** Apex records outcomes and records
nothing about what it concluded from them. LESSON_RECORDED and LESSON_RESOLVED
have no producer anywhere.

**What Apex does today in its absence:** a bad outcome is a row in a results
file. Nothing states what it taught, and nothing tracks whether the response
was implemented or deliberately declined. K2-3's own words for that state are
exact: *"a record of noticing rather than of learning."*

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**A LESSON IS CLOSED TWO WAYS, AND REJECTION IS A FIRST-CLASS OUTCOME.**
K2-3's oracle wants every recorded lesson resolved. The obvious build makes
resolution mean "fixed", which quietly pressures every lesson toward a change
— including the ones where the right answer is *we looked, and we are not
changing this.* `Resolution.REJECTED` carries a reason and closes the lesson
honestly, so the ledger measures LEARNING rather than churn.

**AN OPEN LESSON CANNOT BE CLOSED BY SILENCE.** There is no expiry and no
default resolution. A lesson stays open until somebody resolves it, which is
the only property that makes the count meaningful.

**AND IT REFUSES TO RESOLVE WHAT IT NEVER RECORDED.** A resolution naming an
unknown lesson raises rather than being stored, because a ledger that accepts
answers to questions it never asked will report a clean state it never earned.

DETERMINISM
===========
No clock and no randomness. Lesson ids are supplied by the caller, never
generated. Ordering is insertion order.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

#: A lesson was drawn from an outcome. Family K2-3.
LESSON_RECORDED = "LESSON_RECORDED"
#: A lesson was implemented or deliberately declined. Family K2-3.
LESSON_RESOLVED = "LESSON_RESOLVED"


class Resolution(str, Enum):
    """How a lesson was closed. **Two ways, deliberately.**"""

    #: A change was made in response.
    IMPLEMENTED = "IMPLEMENTED"
    #: Considered and deliberately not acted on. A real outcome, not a
    #: failure to resolve — see the module note.
    REJECTED = "REJECTED"


class LessonLedgerMisuse(Exception):
    """A lesson was recorded or resolved in a way that cannot be answered."""


@dataclass(frozen=True)
class Lesson:
    lesson_id: str
    source: str
    statement: str
    resolution: Optional[Resolution] = None
    resolution_reason: Optional[str] = None

    @property
    def is_open(self) -> bool:
        return self.resolution is None


@dataclass(frozen=True)
class LessonEvent:
    kind: str
    lesson_id: str
    detail: dict = field(default_factory=dict)


class LessonLedger:
    """Lessons drawn, and whether each was answered."""

    def __init__(self):
        self._lessons: dict[str, Lesson] = {}
        self._order: list = []

    def lessons(self) -> tuple:
        return tuple(self._lessons[i] for i in self._order)

    def open_lessons(self) -> tuple:
        return tuple(l for l in self.lessons() if l.is_open)

    def record(self, *, lesson_id: str, source: str,
               statement: str) -> LessonEvent:
        """Draw a lesson from an outcome."""
        for name, value in (("lesson_id", lesson_id), ("source", source),
                            ("statement", statement)):
            if not str(value or "").strip():
                raise LessonLedgerMisuse(
                    f"a lesson was recorded with an empty {name}. A lesson "
                    "that does not say what it learned, or from what, is the "
                    "'record of noticing' this ledger exists to replace.")
        if lesson_id in self._lessons:
            raise LessonLedgerMisuse(
                f"lesson {lesson_id!r} is already recorded. Re-recording "
                "would silently discard its resolution.")
        self._lessons[lesson_id] = Lesson(
            lesson_id=lesson_id, source=source, statement=statement)
        self._order.append(lesson_id)
        return LessonEvent(kind=LESSON_RECORDED, lesson_id=lesson_id,
                           detail={"lesson_id": lesson_id, "source": source})

    def resolve(self, *, lesson_id: str, resolution: Resolution,
                reason: str) -> LessonEvent:
        """Close a lesson, by implementing it or by declining it."""
        if lesson_id not in self._lessons:
            raise LessonLedgerMisuse(
                f"lesson {lesson_id!r} was never recorded, so it cannot be "
                "resolved. A ledger that accepts answers to questions it "
                "never asked reports a clean state it did not earn.")
        if not isinstance(resolution, Resolution):
            raise LessonLedgerMisuse(
                f"resolution {resolution!r} is not a Resolution; a free "
                "string can name an outcome that does not exist.")
        if not str(reason or "").strip():
            raise LessonLedgerMisuse(
                "a resolution with no reason is indistinguishable from a "
                "lesson closed to clear the list — which is the churn this "
                "ledger is meant to measure rather than encourage.")
        existing = self._lessons[lesson_id]
        if not existing.is_open:
            raise LessonLedgerMisuse(
                f"lesson {lesson_id!r} is already {existing.resolution.value}")
        self._lessons[lesson_id] = Lesson(
            lesson_id=existing.lesson_id, source=existing.source,
            statement=existing.statement, resolution=resolution,
            resolution_reason=reason)
        return LessonEvent(kind=LESSON_RESOLVED, lesson_id=lesson_id,
                           detail={"lesson_id": lesson_id,
                                   "resolution": resolution.value})
