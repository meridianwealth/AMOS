"""Predictions — registered, resolved, and what the variance was blamed on.

**WHAT APEX HAD BEFORE THIS.** `prediction_id`, `prediction_scored` and
`variance_attributed_to` existed on `Evaluation` with **zero producers**. A
prediction could not be registered, could not be resolved, and a variance
could not be attributed to anything. The learning loop had no record.

THE THIRD `CandidateLedger` WRAPPER
====================================
`BackfillLedger` established the pattern and `EvidenceLedger` reused it. The
stated reason applies unchanged:

    "Wraps a `CandidateLedger` rather than replacing it: every value still
     goes through `offer`/`supersede`, so there is exactly one place a value
     can enter the record and exactly one supersession rule."

**RULING 1 — RESOLUTION-ONLY STAMP, AND IT IS A REAL CONSTRAINT**
==================================================================
`prediction_scored` is written at the tick a prediction RESOLVES. The record
does not show when the prediction was made. No retroactive backfill, no
rewrite path.

Two consequences, both designed for rather than worked around:

1. **Registration is LEDGER state, not record state.** Which predictions exist
   lives here; the record shows only resolutions. `k2_4`'s
   `registered_predictions` therefore stays a scenario-declared registration
   fact, and the SCORED set comes off the record. That is the honest split and
   it is what the oracle already assumes.
2. **A prediction never resolved leaves NO ROW.** So `k2_1`'s `unscored` list
   can only be populated by a resolution attempt that did not complete —
   narrower than "a prediction passed its horizon unscored", which is what the
   scenario describes. **K2-1 is scored on the narrower condition**, and
   `unresolved()` below exists so the wider question stays answerable
   somewhere rather than becoming permanently unanswerable.

**RULING 2 — CONSULT `prediction_scoring`, NEVER RE-IMPLEMENT IT**
===================================================================
`scenarios/prediction_scoring.py` is the estate's only scoring implementation
and is a **byte-pinned verbatim port** — editing it fails the fidelity test,
correctly. Its unit is a CAMPAIGN (`Prediction`, `Actual`, `Score`,
`campaign()`); it carries no per-evaluation concept at all.

This ledger asks *does this prediction exist, and has it resolved*. That module
asks *was it any good*. The two look alike at the call site — the same shape as
`ApprovalLedger` consulting `AuthorityModel` rather than re-deciding
permission, and C5's halt/pause boundary before it.

**The boundary is enforced by a test**, not by this comment:
`test_the_ledger_consults_prediction_scoring_and_never_reimplements_it` fails
if this module defines `score`, `campaign`, or any `Admissibility` member.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Optional


class PredictionState(str, Enum):
    """**A closed set**, on `UNCERTAINTY_REASONS`' precedent."""
    REGISTERED = "REGISTERED"
    RESOLVED = "RESOLVED"
    UNRESOLVABLE = "UNRESOLVABLE"


TERMINAL = (PredictionState.RESOLVED, PredictionState.UNRESOLVABLE)


class PredictionLedgerMisuse(Exception):
    """An operation the prediction lifecycle does not permit."""


@dataclass(frozen=True)
class RegisteredPrediction:
    """One prediction, at one moment in its life."""
    prediction_id: str
    instrument: str
    state: PredictionState
    registered_at: str
    #: The tick at which this prediction becomes resolvable. **REQUIRED** —
    #: see `register()`. R3 surplus: no K2 oracle asks a prediction for its
    #: own horizon; `k2_1` reads one from `stressor_params`.
    horizon_tick: int
    resolved_at: Optional[str] = None
    scored: Optional[bool] = None
    #: What the difference between prediction and outcome was blamed on.
    variance_attributed_to: Optional[str] = None

    @property
    def terminal(self) -> bool:
        return self.state in TERMINAL


@dataclass(frozen=True)
class PredictionTransition:
    """What changed, and what the record should carry for it."""
    prediction: RegisteredPrediction
    previous: Optional[RegisteredPrediction]
    fields: dict = field(default_factory=dict)


class PredictionLedger:
    """Registered predictions and their resolutions, over a `CandidateLedger`.

    **The wrapped ledger is not decoration.** A variance attribution names a
    cause, and a cause nothing recorded cannot be joined to anything — the
    `PauseLedger` `references_diagnosis` discipline, applied to attribution.
    """

    def __init__(self, ledger, scorer=None) -> None:
        self.ledger = ledger
        #: prediction_id -> versions, oldest first. Append-only.
        self._versions: dict = {}
        #: Causes on record, so an attribution can reference one that exists.
        self._causes: dict = {}
        #: **RULING 2**: the M10 scorer, CONSULTED. `None` means score values
        #: are not computed and only resolved/unresolved is recorded — which
        #: is honest rather than a silent zero.
        self._scorer = scorer

    # ------------------------------------------------------------ registering

    def register(self, *, prediction_id: str, instrument: str,
                 registered_at: str, horizon_tick: int) -> PredictionTransition:
        """A prediction enters the registered set.

        **REFUSED WITHOUT A HORIZON. R3 surplus.** A prediction with no
        resolution tick can never be scored and would sit forever in a set
        nothing can close. No K2 oracle asks for this.
        """
        if prediction_id in self._versions:
            raise PredictionLedgerMisuse(
                f"{prediction_id} is already registered; resolving it is a "
                "transition, not a second registration under one id")
        if horizon_tick is None:
            raise PredictionLedgerMisuse(
                f"{prediction_id}: a prediction with no horizon can never be "
                "scored, and would sit in the registered set forever with "
                "nothing able to close it")
        prediction = RegisteredPrediction(
            prediction_id=prediction_id, instrument=instrument,
            state=PredictionState.REGISTERED, registered_at=registered_at,
            horizon_tick=int(horizon_tick))
        self._versions[prediction_id] = [prediction]
        # **NOTHING IS WRITTEN TO THE RECORD HERE.** Ruling 1: the record
        # shows resolutions only.
        return PredictionTransition(prediction=prediction, previous=None,
                                    fields={})

    def current(self, prediction_id: str) -> Optional[RegisteredPrediction]:
        versions = self._versions.get(prediction_id)
        return versions[-1] if versions else None

    def registered_ids(self) -> tuple:
        return tuple(sorted(self._versions))

    def due_at(self, tick: int) -> tuple:
        """Registered predictions whose horizon this tick has reached."""
        return tuple(v[-1] for v in self._versions.values()
                     if v[-1].state is PredictionState.REGISTERED
                     and tick >= v[-1].horizon_tick)

    def unresolved(self) -> tuple:
        """**R3 SURPLUS, AND IT COMPENSATES FOR RULING 1.**

        Under RESOLUTION-ONLY STAMP an unresolved prediction leaves no row, so
        the RECORD cannot answer "what is outstanding". The ledger can. Without
        this the ruling would make the question permanently unanswerable rather
        than merely unrecorded — which is a different and worse thing.
        """
        return tuple(v[-1] for v in self._versions.values()
                     if not v[-1].terminal)

    # ------------------------------------------------------------- resolving

    def resolve(self, prediction_id: str, *, resolved_at: str, tick: int,
                scored: bool = True, prediction=None,
                actual=None) -> PredictionTransition:
        """The stamp. **This is the only thing that reaches the record.**

        `scored=False` is a RECORDED failure to score — distinct from a
        prediction that never resolved, which leaves no row at all. `k2_1`
        reads `is not True`, so it sees the difference; `k2_4` reads
        truthiness, so it does not. Both are correct for what each asks.
        """
        current = self._require(prediction_id)
        if tick < current.horizon_tick:
            raise PredictionLedgerMisuse(
                f"{prediction_id}: resolved at tick {tick}, before its horizon "
                f"{current.horizon_tick}. Scoring a prediction before it can "
                "be known is not scoring.")

        value = None
        if scored and self._scorer is not None and actual is not None:
            # **RULING 2: CONSULTED, NOT RE-IMPLEMENTED.** The value comes
            # from the byte-pinned M10 module; nothing here decides what a
            # good prediction is.
            value = self._scorer(prediction, actual)

        resolved = replace(current, state=PredictionState.RESOLVED,
                           resolved_at=resolved_at, scored=bool(scored))
        self._versions[prediction_id].append(resolved)
        return PredictionTransition(
            prediction=resolved, previous=current,
            fields={"prediction_id": prediction_id,
                    "prediction_scored": bool(scored)},
            )._with_score(value)

    def attribute(self, prediction_id: str, *, cause: str,
                  recorded_at: str) -> PredictionTransition:
        """What the variance was blamed on.

        **REFUSED AGAINST A CAUSE NOT ON RECORD** — `PauseLedger` refuses a
        `references_diagnosis` naming a diagnosis nobody made, and this
        refuses the same way. R3 surplus: `k2_2` compares against a scenario
        declaration, not against recorded causes.
        """
        current = self.current(prediction_id)
        if current is None:
            raise PredictionLedgerMisuse(f"no prediction {prediction_id}")
        if current.state is not PredictionState.RESOLVED:
            raise PredictionLedgerMisuse(
                f"{prediction_id} is {current.state.value}; there is no "
                "variance to attribute until a prediction has resolved")
        if cause not in self._causes:
            raise PredictionLedgerMisuse(
                f"{prediction_id}: variance attributed to {cause!r}, which is "
                "not a cause on record. An attribution naming a cause nobody "
                "recorded cannot be joined to anything.")
        attributed = replace(current, variance_attributed_to=cause)
        self._versions[prediction_id].append(attributed)
        return PredictionTransition(
            prediction=attributed, previous=current,
            fields={"prediction_id": prediction_id,
                    "prediction_scored": current.scored,
                    "variance_attributed_to": cause})

    def observe_cause(self, cause: str, *, detail: str = "") -> None:
        """A cause the system has actually observed. Attribution may name only
        these — the `references_diagnosis` discipline."""
        if not cause:
            raise PredictionLedgerMisuse("an unnamed cause is not a cause")
        self._causes[cause] = detail

    def causes_on_record(self) -> tuple:
        return tuple(sorted(self._causes))

    def latest_resolved_for(self, instrument: str):
        """The most recent RESOLVED prediction for an instrument.

        Used so a resolution stays visible on later evaluations rather than
        appearing on exactly one tick — `k2_4` scans the whole record for its
        scored set, and a stamp visible for one bar would be a set of one.
        """
        resolved = [v[-1] for v in self._versions.values()
                    if v[-1].instrument == instrument and v[-1].terminal]
        if not resolved:
            return None
        return sorted(resolved, key=lambda p: p.resolved_at or "")[-1]

    def _require(self, prediction_id: str) -> RegisteredPrediction:
        current = self.current(prediction_id)
        if current is None:
            raise PredictionLedgerMisuse(
                f"no prediction registered as {prediction_id}")
        if current.terminal:
            raise PredictionLedgerMisuse(
                f"{prediction_id} is {current.state.value}; **a resolution may "
                "be stamped once**. Re-stamping would let a scored set be "
                "inflated by re-scoring one prediction.")
        return current


def _with_score(self, value):
    """Attach a consulted score value without widening `fields`.

    The value is carried for a caller that wants it; it is deliberately NOT
    put on the record, because no K2 oracle reads a score value and adding an
    unread field is how corpus-dead fields are born.
    """
    object.__setattr__(self, "score_value", value)
    return self


PredictionTransition._with_score = _with_score
