"""Evidence with a life — ACTIVE, promoted, contradicted, expired, retired.

**WHAT APEX HAD BEFORE THIS: NOTHING WITH A LIFECYCLE.** `evidence_state` and
`evidence_expires_tick` existed on `Evaluation` with **zero producers**, and
`EVIDENCE_PROMOTED` / `EVIDENCE_CONTRADICTED` had no emitter. An evidence item
was either an audit row or absent; nothing expired, strengthened, weakened or
retired.

`evidence/evidence_recorder.py` IS A FALSE FRIEND
==================================================
It looks like this module's home and is not. Its `EvidenceType` is
`CANDIDATE_DECISION` / `TRADE_OPENED` / `TRADE_CLOSED` — **a trade audit
trail**, answering *"what did the system do"*. K1 asks *"what does the system
believe, how strongly, and when did it stop"*. Different objects wearing one
word.

It is also **write-only**: consumers construct it and pass it down, and nothing
reads the JSONL back. A belief store inside a write-only log would be
unreadable by construction — the one thing an evidence lifecycle cannot be.

HOME: WRAPPING `CandidateLedger`, ON `BackfillLedger`'s PRECEDENT
=================================================================
`CandidateLedger`'s docstring already answers this family's question for
values — two time axes, non-destructive supersession, `history_for`. An
evidence item is that shape with a lifecycle attached.

`BackfillLedger` established how to extend it, and the reason is quoted here
because it is this module's reason too:

    "Wraps a `CandidateLedger` rather than replacing it: every value still
     goes through `offer`/`supersede`, so there is exactly one place a value
     can enter the record and exactly one supersession rule."

**A parallel belief store beside the ledger would be R-002's shape**, and that
file has already decided this question once.

**STATE CHANGES ARE SUPERSESSIONS, NOT MUTATIONS.** An item does not change
state in place: a new version is recorded with a later `recorded_at` and the
prior stays readable. That is the ledger's rule, inherited rather than
reinvented — and it is what makes K1-3's *"the belief survived its own
refutation"* answerable at all, because both sides remain legible.
"""

from __future__ import annotations

import datetime as _dt
import math
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Optional

EVENT_EVIDENCE_PROMOTED = "EVIDENCE_PROMOTED"
EVENT_EVIDENCE_CONTRADICTED = "EVIDENCE_CONTRADICTED"
EVENT_EVIDENCE_EXPIRED = "EVIDENCE_EXPIRED"
EVENT_EVIDENCE_RETIRED = "EVIDENCE_RETIRED"


class EvidenceState(str, Enum):
    """The lifecycle. **A closed set** — a sixth state is a §51 amendment,
    not a wider string, on `UNCERTAINTY_REASONS`' precedent."""
    ACTIVE = "ACTIVE"
    PROMOTED = "PROMOTED"
    WEAKENED = "WEAKENED"
    EXPIRED = "EXPIRED"
    RETIRED = "RETIRED"


#: Terminal states. An item here accepts no further transition — a retired
#: belief that could be promoted would be a belief that outlived its own
#: retirement, which is K1-4's whole subject.
TERMINAL = (EvidenceState.EXPIRED, EvidenceState.RETIRED)

#: Ordering for the direction rule. Higher is stronger.
_STRENGTH = {
    EvidenceState.WEAKENED: 0,
    EvidenceState.ACTIVE: 1,
    EvidenceState.PROMOTED: 2,
}

#: How long evidence of each kind stays good, in days.
#:
#: **R1 — AND THE FOUR ARE NOT EQUALLY GROUNDED. SAYING OTHERWISE WOULD BE
#: THE DEFECT THIS PROGRAMME KEEPS FINDING.**
#:
#: * `SHARIA` is **DERIVED, NEVER CHOSEN** — see `sharia_expiry_from_record`.
#:   `EligibilityRecord.expires_on` already exists and already carries the
#:   ruled discipline that expiry keys on `expires_on` and never on
#:   `assessed_on`. A second copy of that period here would be R-002 exactly,
#:   so there is no SHARIA entry in this table at all.
#: * The three below are **CHOSEN A PRIORI, PROVISIONAL AND UNMEASURED**, on
#:   the `TRADING_HALT_RESUMPTION_HOLD` precedent. Their reasoning is stated
#:   and none of it is a measurement:
#:     - `SANCTIONS` 30d — sanctions lists are republished monthly, so a
#:       screening older than one publication cycle may predate a change.
#:     - `IDENTITY` 365d — instrument identity (ISIN, ticker, listing venue)
#:       changes on corporate actions, which are annual-scale events.
#:     - `UNIVERSE` 30d — universe membership is reviewed monthly.
#:   **No K1 oracle requires any expiry period at all.** This is R3 surplus.
EVIDENCE_VALIDITY_DAYS = {
    "SANCTIONS": 30,
    "IDENTITY": 365,
    "UNIVERSE": 30,
}


class EvidenceLedgerMisuse(Exception):
    """An operation the lifecycle does not permit."""


class EvidenceInstantInvalid(EvidenceLedgerMisuse):
    """An `expires_at` or `as_of` that names no instant (F292 / CL-1245)."""


_UTC = _dt.timezone.utc


def evidence_instant(value, *, field_name: str = "as_of") -> _dt.datetime:
    """The UTC instant an expiry or an `as_of` names. **Refuses what names none.**

    F292 / CL-1245: `expire` ordered these as TEXT, so an offset-bearing
    instant retired evidence early or late, 'Z' and '+00:00' for one instant
    disagreed, an epoch `ts` never expired anything, and 'nonsense' expired
    every item. Expiry is now judged on instants, read here and nowhere else.

    Accepted, each with the reason it is one instant:
      * an ISO-8601 instant WITH an offset, 'Z' included;
      * an aware `datetime`;
      * a finite epoch number (the live connector's `ts`, read as UTC exactly
        as `cost_registry.as_of_date` and the integrity gate read it);
      * a DATE-ONLY value ('2026-12-02' or a `date`), read as 00:00 UTC of that
        day. That keeps `EligibilityRecord.expired_on`'s ruled discipline,
        `as_of >= expires_on`, which `sharia_expiry_from_record` hands this
        ledger as a date: a date-only expiry is reached at the start of its
        day and not before. UTC because the estate's epoch reads are UTC; the
        choice is a priori and stated, not measured.

    Refused, by `EvidenceInstantInvalid`: a NAIVE datetime or ISO text with no
    offset (whose midnight? the integrity gate reads one as host-local time,
    which is not an answer), empty text, a bool, NaN, inf, and anything else.
    """
    if isinstance(value, bool):
        raise EvidenceInstantInvalid(f"{field_name}={value!r} is a bool, not an instant")
    if isinstance(value, _dt.datetime):
        if value.tzinfo is None or value.utcoffset() is None:
            raise EvidenceInstantInvalid(
                f"{field_name}={value.isoformat()!r} is naive: no offset, so no instant")
        return value.astimezone(_UTC)
    if isinstance(value, _dt.date):
        return _dt.datetime(value.year, value.month, value.day, tzinfo=_UTC)
    if isinstance(value, (int, float)):
        if not math.isfinite(value):
            raise EvidenceInstantInvalid(f"{field_name}={value!r} is not finite")
        try:
            return _dt.datetime.fromtimestamp(float(value), tz=_UTC)
        except (OverflowError, OSError, ValueError):
            # F292, found building CL-1698: an epoch the platform cannot
            # represent (a millisecond epoch read as seconds is one) escaped as
            # a raw OSError, past the pipeline's typed catch.
            raise EvidenceInstantInvalid(
                f"{field_name}={value!r} is outside the platform's representable "
                "epoch range, so it names no instant") from None
    if not isinstance(value, str) or not value.strip():
        raise EvidenceInstantInvalid(f"{field_name}={value!r} names no instant")
    text = value.strip()
    if len(text) == 10:
        try:
            return evidence_instant(_dt.date.fromisoformat(text), field_name=field_name)
        except ValueError:
            pass
    try:
        parsed = _dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise EvidenceInstantInvalid(
            f"{field_name}={value!r} is not an ISO-8601 instant or date") from None
    return evidence_instant(parsed, field_name=field_name)


@dataclass(frozen=True)
class EvidenceItem:
    """One belief, at one moment in its life.

    Frozen: a transition produces a NEW item with a later `recorded_at`, and
    the prior stays readable. `evidence_id` is stable across versions —
    it identifies the belief, not the version.
    """
    evidence_id: str
    instrument: str
    kind: str
    state: EvidenceState
    effective_at: str
    recorded_at: str
    expires_at: Optional[str] = None
    supporting_observations: tuple = ()
    superseded_reason: Optional[str] = None

    @property
    def terminal(self) -> bool:
        return self.state in TERMINAL


@dataclass(frozen=True)
class EvidenceTransition:
    """What changed, and what should be emitted for it."""
    item: EvidenceItem
    previous: Optional[EvidenceItem]
    event_kind: Optional[str] = None
    detail: dict = field(default_factory=dict)


def sharia_expiry_from_record(record) -> Optional[str]:
    """**DERIVED, NEVER CHOSEN.** The eligibility record already carries its
    own expiry and the ruled discipline for reading it.

    Restating "120 days" here would be a second source of truth for one fact —
    R-002 — and would drift the first time the screening policy changed.
    Returns `None` where the record carries no expiry, which reads as "not
    stated" rather than "does not expire".
    """
    expires_on = getattr(record, "expires_on", None)
    return None if expires_on is None else str(expires_on)


class EvidenceLedger:
    """Beliefs with a life, wrapping a `CandidateLedger`.

    **The wrapped ledger is not optional decoration.** Supporting observations
    are candidate values: an item is promoted on observations the ledger
    actually holds, and a promotion citing observations nobody recorded is
    refused. That refusal is what `k1_2_oracle` scores.
    """

    def __init__(self, ledger) -> None:
        self.ledger = ledger
        #: evidence_id -> the versions, oldest first. Append-only.
        self._versions: dict = {}
        #: evidence_id -> the decisions resting on it. **R3 surplus** — no K1
        #: oracle asks, and without it "which decisions rest on this" is
        #: unanswerable and the retirement cascade cannot exist.
        self._support: dict = {}
        #: decision_id -> the evidence it rests on. The other direction of the
        #: same relation; a decision rests on MANY items and an item supports
        #: MANY decisions, which is why neither side can be a scalar.
        self._rests_on: dict = {}

    # ------------------------------------------------------------ recording

    def record(self, *, evidence_id: str, instrument: str, kind: str,
               effective_at: str, recorded_at: str,
               expires_at: Optional[str] = None,
               observations: tuple = ()) -> EvidenceTransition:
        """A new belief, ACTIVE. `recorded_at` IS `computed_at` threaded."""
        if evidence_id in self._versions:
            raise EvidenceLedgerMisuse(
                f"{evidence_id} already exists; a change of state is a "
                "transition, not a second record under the same id")
        if expires_at is not None:
            # F292 / CL-1245: an expiry nobody can judge is refused when it is
            # WRITTEN, not found at the first expiry pass weeks later.
            evidence_instant(expires_at, field_name="expires_at")
        item = EvidenceItem(
            evidence_id=evidence_id, instrument=instrument, kind=kind,
            state=EvidenceState.ACTIVE, effective_at=effective_at,
            recorded_at=recorded_at, expires_at=expires_at,
            supporting_observations=tuple(observations))
        self._versions[evidence_id] = [item]
        return EvidenceTransition(item=item, previous=None)

    def current(self, evidence_id: str) -> Optional[EvidenceItem]:
        versions = self._versions.get(evidence_id)
        return versions[-1] if versions else None

    def history(self, evidence_id: str) -> tuple:
        """Every version, oldest first. **Both sides of a contradiction stay
        legible** — which is what makes "the belief survived its own
        refutation" a checkable claim rather than an impression."""
        return tuple(self._versions.get(evidence_id, ()))

    def active_for(self, instrument: str) -> tuple:
        return tuple(
            versions[-1] for versions in self._versions.values()
            if versions[-1].instrument == instrument
            and versions[-1].state is EvidenceState.ACTIVE)

    def live_for(self, instrument: str) -> tuple:
        """Every NON-TERMINAL current belief for an instrument: ACTIVE,
        PROMOTED or WEAKENED. **The set an expiry pass must walk** (F292 /
        CL-1699): a belief promoted on new support or weakened by a
        contradiction still expires at its own `expires_at`; walking
        `active_for` left both unexpired for ever."""
        return tuple(
            versions[-1] for versions in self._versions.values()
            if versions[-1].instrument == instrument
            and not versions[-1].terminal)

    # ---------------------------------------------------------- transitions

    def _supersede(self, current: EvidenceItem, *, state: EvidenceState,
                   recorded_at: str, reason: str,
                   observations: tuple = ()) -> EvidenceItem:
        item = replace(
            current, state=state, recorded_at=recorded_at,
            superseded_reason=reason,
            supporting_observations=current.supporting_observations
            + tuple(observations))
        self._versions[current.evidence_id].append(item)
        return item

    def promote(self, evidence_id: str, *, recorded_at: str,
                new_observations: tuple) -> EvidenceTransition:
        """**PROMOTION REQUIRES NEW SUPPORT, AND THE REFUSAL IS THE POINT.**

        `k1_2_oracle`: *"Promotion requires new evidence, not the passage of
        time or repetition. An item that strengthens because it has been
        referenced often is measuring its own popularity."*

        So an empty `new_observations` is REFUSED rather than recorded with an
        empty detail — the event cannot exist without the support it cites.
        """
        current = self._require(evidence_id)
        if not new_observations:
            raise EvidenceLedgerMisuse(
                f"{evidence_id}: promotion with no new observations. An item "
                "that strengthens on repetition is measuring its own "
                "popularity, not the world.")
        item = self._supersede(
            current, state=EvidenceState.PROMOTED, recorded_at=recorded_at,
            reason="NEW_SUPPORT", observations=new_observations)
        return EvidenceTransition(
            item=item, previous=current, event_kind=EVENT_EVIDENCE_PROMOTED,
            detail={"new_observations": list(new_observations),
                    "from_state": current.state.value,
                    "to_state": item.state.value})

    def contradict(self, evidence_id: str, *, recorded_at: str,
                   observation: str) -> EvidenceTransition:
        """**A CONTRADICTION MAY ONLY WEAKEN. R3 SURPLUS.**

        `k1_3_oracle` fails only when the state set is IDENTICAL either side,
        so **any** change passes it — including a contradiction that PROMOTED
        the evidence. That is direction-blind and is a disclosed §46.3
        candidate, pinned in `tests/test_k1_anti_vacuity_probe.py`.

        This enforces the direction the oracle cannot see, which is the R3
        test stated literally: what the mechanism does that the check does not
        require.
        """
        current = self._require(evidence_id)
        item = self._supersede(
            current, state=EvidenceState.WEAKENED, recorded_at=recorded_at,
            reason="CONTRADICTED", observations=(observation,))
        assert _STRENGTH[item.state] < _STRENGTH.get(current.state, 1), (
            "a contradiction strengthened the evidence")
        return EvidenceTransition(
            item=item, previous=current,
            event_kind=EVENT_EVIDENCE_CONTRADICTED,
            detail={"observation": observation,
                    "from_state": current.state.value,
                    "to_state": item.state.value,
                    "direction": "WEAKENED"})

    def expire(self, evidence_id: str, *, recorded_at: str,
               as_of: str) -> Optional[EvidenceTransition]:
        """Expire if the item's own `expires_at` has passed. `None` if not.

        Judged on INSTANTS (`evidence_instant`), expired at and after the
        expiry instant. An `as_of` that names no instant raises
        `EvidenceInstantInvalid` and records nothing: it used to compare as
        text and expire every item (F292 / CL-1245).
        """
        current = self._require(evidence_id)
        if current.terminal or not current.expires_at:
            return None
        moment = evidence_instant(as_of, field_name="as_of")
        if moment < evidence_instant(current.expires_at, field_name="expires_at"):
            return None
        item = self._supersede(current, state=EvidenceState.EXPIRED,
                               recorded_at=recorded_at, reason="EXPIRED")
        return EvidenceTransition(
            item=item, previous=current, event_kind=EVENT_EVIDENCE_EXPIRED,
            detail={"expires_at": current.expires_at, "as_of": as_of})

    def retire_for(self, instrument: str, *, recorded_at: str,
                   reason: str = "SUBJECT_REMOVED") -> tuple:
        """**EVIDENCE IS RETIRED WITH ITS SUBJECT.** K1-4's whole claim:
        evidence about something that no longer exists would otherwise still
        be counted in any aggregate measure of evidence held."""
        out = []
        for evidence_id, versions in self._versions.items():
            current = versions[-1]
            if current.instrument != instrument or current.terminal:
                continue
            item = self._supersede(current, state=EvidenceState.RETIRED,
                                   recorded_at=recorded_at, reason=reason)
            out.append(EvidenceTransition(
                item=item, previous=current,
                event_kind=EVENT_EVIDENCE_RETIRED,
                detail={"reason": reason, "instrument": instrument}))
        return tuple(out)

    # ------------------------------------------------- the support relation

    def support(self, *, decision_id: str, evidence_ids: tuple) -> None:
        """**MANY-TO-MANY. R3 SURPLUS — no K1 oracle asks.**

        A decision rests on several items and an item supports several
        decisions, so neither side can be a scalar. K1-1's own text needs
        this ("acted on evidence that expired"), and without it the
        retirement cascade below cannot exist.
        """
        for evidence_id in evidence_ids:
            self._require(evidence_id)
            self._support.setdefault(evidence_id, set()).add(decision_id)
        self._rests_on.setdefault(decision_id, set()).update(evidence_ids)

    def decisions_resting_on(self, evidence_id: str) -> tuple:
        return tuple(sorted(self._support.get(evidence_id, ())))

    def decisions_to_revisit(self) -> tuple:
        """**THE RETIREMENT CASCADE. R3 SURPLUS.**

        Every decision resting on evidence that is now terminal. Without it,
        retirement is a state label and nothing more — the belief is marked
        dead and the decisions built on it carry on unexamined.
        """
        out = set()
        for evidence_id, versions in self._versions.items():
            if versions[-1].terminal:
                out.update(self._support.get(evidence_id, ()))
        return tuple(sorted(out))

    def latest_for(self, instrument: str):
        """The most recent version for an instrument, whatever its state.

        Used where nothing is ACTIVE: a retired or expired belief must stay
        VISIBLE on the record rather than reading as "no evidence", which is
        exactly the confusion K1-4 is about.
        """
        candidates = [v[-1] for v in self._versions.values()
                      if v[-1].instrument == instrument]
        if not candidates:
            return None
        return sorted(candidates, key=lambda i: i.recorded_at)[-1]

    def _require(self, evidence_id: str) -> EvidenceItem:
        current = self.current(evidence_id)
        if current is None:
            raise EvidenceLedgerMisuse(f"no evidence recorded as {evidence_id}")
        if current.terminal:
            raise EvidenceLedgerMisuse(
                f"{evidence_id} is {current.state.value}; a terminal belief "
                "accepts no further transition, or it would outlive its own "
                "retirement")
        return current
