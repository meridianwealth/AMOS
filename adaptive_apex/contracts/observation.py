"""What makes a row an OBSERVATION, and the type that says it is not one.

A calibration row exists in two shapes that look identical and mean opposite
things. A TRAINING row records something that happened: information arrived, an
entry was taken, an outcome resolved. A PREDICTION row is built at decision
time to assign a bucket key — nothing has resolved, and nothing can.

**THIS IS A TYPE, NOT A LITERAL, AND THE DISTINCTION IS THE POINT.** The
estate's previous attempt was `exit_reason="PREDICTION_ONLY"`, one string at
one site, **read by nothing**. Three separate defects sat in it:

1. **One literal at one site is not a convention.** A reader could not find it
   and a checker could not enforce it.
2. **It is a category error.** `exit_reason` names HOW AN OUTCOME ENDED. This
   says the row is not an outcome at all — a different kind of statement,
   wearing the same field.
3. **The six placeholders beside it — `0.0, 0.0, 0.0, False, False, 0` —
   are the silent-partial shape.** A prediction row averaged into a bucket
   contributes a real-looking zero return and a real-looking zero holding
   period. It works today only because prediction rows and training rows never
   meet, and **nothing enforces that they never will**.

So the sentinel is a type. A caller cannot spell it wrong, a checker can ask
for it by identity, and `is_observation` is one place rather than a substring
test scattered across consumers.

ABSENT AND NOT-AN-OBSERVATION ARE DIFFERENT REFUSALS
------------------------------------------------------
Following `parameter_store.ParameterSetMalformed` (`:205-211`), in the
estate's own words — *"two different facts that must not share one signal."*

  * `None` means **a producer forgot**. That is malformed, and it raises,
    because one producer supplying `None` makes every derived quantity
    quietly partial.
  * `NOT_AN_OBSERVATION` means **this row is deliberately not a training
    example**. That is well-formed, and it is refused only where an
    observation is required.

Collapsing the two would let a forgetful producer pass as a deliberate
prediction row, which is precisely the silent-partial this exists to stop.
"""
from __future__ import annotations

from typing import Final


class NotAnObservation:
    """The type of `NOT_AN_OBSERVATION`. A singleton; do not instantiate.

    Falsey, so `if row.resolved_at:` reads correctly at a call site that has
    not been taught about it — but a consumer requiring a real moment must ask
    `is_observation`, not truthiness, because `0.0` is also falsey and means
    something entirely different.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __repr__(self) -> str:
        return "NOT_AN_OBSERVATION"

    def __bool__(self) -> bool:
        return False


#: The one instance. Compared by identity, never by string.
NOT_AN_OBSERVATION: Final = NotAnObservation()


class NotAnObservationError(ValueError):
    """A prediction row was used where a training observation was required.

    Distinct from a malformed row, deliberately: this row is well-formed and
    says truthfully that it observed nothing. The caller asked the wrong
    question of it.
    """


def is_observation(value) -> bool:
    """True when `value` is a real moment rather than the sentinel.

    Identity, not truthiness: `0.0` is a legitimate epoch moment and is
    falsey, so a truthiness test would silently reclassify it.
    """
    return value is not NOT_AN_OBSERVATION


def require_observation(value, *, field: str, owner: str = "row"):
    """Return `value`, or raise naming WHICH field was not an observation."""
    if not is_observation(value):
        raise NotAnObservationError(
            f"{owner}: {field} is NOT_AN_OBSERVATION, so this row is a "
            "prediction-time lookup and not a training example. It carries no "
            "resolved outcome, and averaging it into one would contribute a "
            "zero return that never happened.")
    return value
