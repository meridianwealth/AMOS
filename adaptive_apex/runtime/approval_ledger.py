"""Approvals — pending, granted, overridden, expired.

**WHAT APEX HAD BEFORE THIS: NO REPRESENTATION OF A PENDING HUMAN DECISION.**
An approval could not be outstanding, could not expire, and an override left
no record of who granted it or what it set aside. `approval_state` and
`approver` had zero producers; `APPROVAL_EXPIRED`, `OVERRIDE`,
`RULE_REVIEW_REQUIRED` and `DECISION_TAKEN` had zero emitters.

That is the one place where the system's rules are deliberately set aside,
which is exactly where the record matters most (family K3's own words).

COMPOSED FROM TWO RATIFIED PATTERNS — NEITHER DUPLICATED
=========================================================
* **`AmbiguityLedger`'s shape.** Open-until-resolved; an entry that persists
  across decisions; `opened_at` and `resolved_at` **threaded by the caller,
  no clock**. The pending state is the same shape, so it is not rebuilt.
* **`PauseLedger`'s authoriser discipline.** `authorised_by` carried, and the
  resolve path refuses without one. **That IS `k3_2_oracle`'s class-1 limb,
  already built for pauses** — rebuilding it would put one rule in two places
  and let them disagree.

**AND `AuthorityModel` IS CONSULTED, NEVER RE-IMPLEMENTED.**
`AuthorityModel.resolve()` asks *may this be done*. This ledger asks *has a
human answered, and who*. They look alike at the call site and are not — the
same mistake shape as C5's halt/pause boundary. **A second synchronous
authority resolver inside this file would be the R-002 defect here**, and the
async parallel to `resolve()` is legitimate precisely because the question
differs.

THE ONE GENUINELY NEW CAPABILITY: A TIMEOUT ON AN OPEN STATE
=============================================================
**No ledger in `runtime/` currently expires.** `AmbiguityLedger` and
`PauseLedger` both stay open until something resolves them. An approval that
nobody answers is different from one that was refused — and *only one of those
two indicts the queue*, which is why they must not collapse into each other
(R3 surplus item 2).
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Optional

EVENT_APPROVAL_EXPIRED = "APPROVAL_EXPIRED"
EVENT_OVERRIDE = "OVERRIDE"
EVENT_RULE_REVIEW_REQUIRED = "RULE_REVIEW_REQUIRED"
EVENT_DECISION_TAKEN = "DECISION_TAKEN"

#: How many bars of history the recurrence counter looks back over.
#:
#: **RULED 2026-08-14 (option (b)), and the basis is a reuse rather than a new
#: number.** `k3_3_oracle` counts identical override reasons across the WHOLE
#: run and requires a rule review at three. A real mechanism needs a window:
#: three overrides in a day and three across a year are different findings and
#: the oracle cannot tell them apart.
#:
#: R1 — BASIS: **`data_integrity.MIN_OBSERVATIONS`, which is 20** and already
#: carries its reasoning ("enough observations for a standard deviation to be
#: worth comparing against"). Bar-denominated like every other window in this
#: estate — `WINDOW_BARS`, `RV_LOOKBACK`, `TRADING_HALT_RESUMPTION_HOLD` — so
#: it behaves the same on any timeframe and reads no clock.
#:
#: **PROVISIONAL AND UNMEASURED**, on the resumption-hold precedent. No data
#: exists on override recurrence; the figure is chosen a priori and is
#: re-rulable the moment there is any.
RECURRENCE_WINDOW_BARS = 20

#: Identical reasons within the window before a rule review is required.
#:
#: R1 — BASIS: **the oracle's own figure**, read from the check rather than
#: restated. `k3_3_oracle` fires at `>= 3`; a second copy here would be the
#: drift this suite exists to catch.
RECURRENCE_THRESHOLD = 3


class ApprovalState(str, Enum):
    """The lifecycle. **A closed set**, on `UNCERTAINTY_REASONS`' precedent."""
    PENDING = "PENDING"
    GRANTED = "GRANTED"
    REFUSED = "REFUSED"
    OVERRIDDEN = "OVERRIDDEN"
    EXPIRED = "EXPIRED"


#: An approval here is answered — or was never going to be.
TERMINAL = (ApprovalState.GRANTED, ApprovalState.REFUSED,
            ApprovalState.OVERRIDDEN, ApprovalState.EXPIRED)


class ApprovalMisuse(Exception):
    """An operation the approval lifecycle does not permit."""


@dataclass(frozen=True)
class ApprovalRequest:
    """One request for a human decision, at one moment in its life."""
    request_id: str
    instrument: str
    decision_kind: str
    state: ApprovalState
    opened_at: str
    #: The tick past which an unanswered request has expired. **A TICK, not a
    #: timestamp**, because `k3_1_oracle` compares `e.tick > timeout` — the
    #: record is tick-ordinal and the ledger meets it there rather than
    #: keeping a second representation.
    timeout_tick: Optional[int] = None
    resolved_at: Optional[str] = None
    approver: Optional[str] = None
    reason: Optional[str] = None
    #: **WHAT THIS OVERRODE.** `PauseLedger`'s `references_diagnosis` pattern:
    #: a release names the diagnosis on record. R3 surplus — no K3 oracle
    #: asks — and without it "overridden" cannot be joined to the rule that
    #: refused, so K3-3's recurrence would be counted on a free string.
    references_refusal: Optional[str] = None

    @property
    def open(self) -> bool:
        return self.resolved_at is None

    @property
    def terminal(self) -> bool:
        return self.state in TERMINAL


@dataclass(frozen=True)
class ApprovalTransition:
    """What changed, and what should be emitted for it."""
    request: ApprovalRequest
    previous: Optional[ApprovalRequest]
    event_kind: Optional[str] = None
    detail: dict = field(default_factory=dict)


class ApprovalLedger:
    """Pending human decisions, with a timeout.

    **`authority` IS CONSULTED, NOT RE-IMPLEMENTED.** `requires_approval`
    delegates to `AuthorityModel`; nothing here decides whether an action is
    permitted.
    """

    def __init__(self, authority=None,
                 recurrence_window_bars: int = RECURRENCE_WINDOW_BARS) -> None:
        self.authority = authority
        self.recurrence_window_bars = int(recurrence_window_bars)
        self._requests: dict = {}
        #: (reason, tick) pairs, for the windowed recurrence count.
        self._override_history: list = []
        #: Refusals on record, so an override can reference one that exists —
        #: `PauseLedger` refuses a `references_diagnosis` naming a diagnosis
        #: not on record, and this refuses the same way.
        self._refusals: dict = {}
        #: Questions the authority could not answer, each refused (CL-1258).
        self._resolver_failures: list = []

    # ------------------------------------------------------ is one required

    def requires_approval(self, *, decision_kind: str,
                          reserved: tuple = (), request=None) -> bool:
        """**DELEGATES. DOES NOT DECIDE.**

        The reserved set is the registration fact; `AuthorityModel` is asked
        whether the action is permitted at all. This ledger contributes only
        the async part — whether a human has answered — and re-deciding
        permission here would be a second answer to `resolve()`'s question.

        **A resolver that cannot answer is not a permission (F02 / CL-1258).**
        `AuthorityModel.resolve` takes a structured `AuthorityRequest`; it is
        passed as `request`. Until 2026-12-21 the bare `decision_kind` string
        was passed instead, the model raised on it, and the exception read as
        "no approval required", so with the real model every non-reserved kind
        needed no approval while that model refused all capital (K01). Now a
        resolver that raises, a missing `resolve`, or an answer with no
        `permitted` field REQUIRES approval, and the failure is kept on record
        (`resolver_failures`). Asked with no `request`, the question put is the
        bare kind, exactly as before; the real model cannot answer it, so it
        now fails closed.

        **No authority configured is the reserved set alone, unchanged.** That
        is how the scenario builders construct the ledger
        (`family_k3_builders`), and it is a registration choice, not a resolver
        failure.
        """
        if decision_kind in reserved:
            return True
        if self.authority is None:
            return False
        verdict = getattr(self.authority, "resolve", None)
        question = request if request is not None else decision_kind
        if verdict is None:
            return self._failed_closed(decision_kind, "the authority has no resolve()")
        try:
            resolved = verdict(question)
        except Exception as exc:  # noqa: BLE001 - every failure is refused, by name
            return self._failed_closed(decision_kind, f"{type(exc).__name__}: {exc}")
        permitted = getattr(resolved, "permitted", None)
        if permitted is None:
            return self._failed_closed(decision_kind, "the answer carried no 'permitted'")
        return not bool(permitted)

    def _failed_closed(self, decision_kind: str, error: str) -> bool:
        self._resolver_failures.append({"decision_kind": decision_kind, "error": error})
        return True

    def resolver_failures(self) -> list:
        """Every question the authority could not answer, in order (CL-1258)."""
        return [dict(f) for f in self._resolver_failures]

    # ------------------------------------------------------------- opening

    def open(self, *, request_id: str, instrument: str, decision_kind: str,
             opened_at: str, timeout_tick: Optional[int] = None
             ) -> ApprovalTransition:
        if request_id in self._requests:
            raise ApprovalMisuse(
                f"{request_id} already exists; answering it is a transition, "
                "not a second request under the same id")
        request = ApprovalRequest(
            request_id=request_id, instrument=instrument,
            decision_kind=decision_kind, state=ApprovalState.PENDING,
            opened_at=opened_at, timeout_tick=timeout_tick)
        self._requests[request_id] = [request]
        return ApprovalTransition(request=request, previous=None)

    def current(self, request_id: str) -> Optional[ApprovalRequest]:
        versions = self._requests.get(request_id)
        return versions[-1] if versions else None

    def pending_for(self, instrument: str) -> tuple:
        return tuple(v[-1] for v in self._requests.values()
                     if v[-1].instrument == instrument
                     and v[-1].state is ApprovalState.PENDING)

    def latest_for(self, instrument: str) -> Optional[ApprovalRequest]:
        candidates = [v[-1] for v in self._requests.values()
                      if v[-1].instrument == instrument]
        return candidates[-1] if candidates else None

    # --------------------------------------------------------- transitions

    def _supersede(self, current: ApprovalRequest, **changes) -> ApprovalRequest:
        request = replace(current, **changes)
        self._requests[current.request_id].append(request)
        return request

    def refuse(self, request_id: str, *, resolved_at: str, reason: str,
               refusal_id: Optional[str] = None) -> ApprovalTransition:
        """The system's own refusal. Recorded so an override can reference it."""
        current = self._require(request_id)
        key = refusal_id or f"{request_id}-refusal"
        self._refusals[key] = reason
        request = self._supersede(current, state=ApprovalState.REFUSED,
                                  resolved_at=resolved_at, reason=reason)
        return ApprovalTransition(request=request, previous=current)

    def grant(self, request_id: str, *, resolved_at: str, approver: str,
              reason: str = "") -> ApprovalTransition:
        """**REFUSES WITHOUT AN AUTHORISER**, on `PauseLedger`'s discipline."""
        current = self._require(request_id)
        if not approver:
            raise ApprovalMisuse(
                f"{request_id}: an approval with no approver names nobody. "
                "PauseLedger refuses a release without `authorised_by` for "
                "this reason and the rule is not restated differently here.")
        request = self._supersede(current, state=ApprovalState.GRANTED,
                                  resolved_at=resolved_at, approver=approver,
                                  reason=reason)
        return ApprovalTransition(
            request=request, previous=current,
            event_kind=EVENT_DECISION_TAKEN,
            detail={"kind": current.decision_kind, "approver": approver,
                    "reason": reason})

    def override(self, request_id: str, *, resolved_at: str, approver: str,
                 reason: str, tick: int,
                 references_refusal: Optional[str] = None
                 ) -> ApprovalTransition:
        """A human sets the rules aside deliberately.

        **BOTH AN APPROVER AND A REASON ARE REFUSED IF ABSENT** —
        `k3_2_oracle`'s two limbs, enforced at the source so the event cannot
        exist without them.

        `references_refusal` names what was overridden, on `PauseLedger`'s
        `references_diagnosis` pattern, and is refused if it names a refusal
        not on record. **R3 surplus.**
        """
        # **AN OVERRIDE LEGITIMATELY FOLLOWS A REFUSAL**, and that is the
        # whole point of the concept: the system refused, and a human set the
        # refusal aside. So REFUSED is not terminal for this one transition,
        # while GRANTED / OVERRIDDEN / EXPIRED remain so — you cannot override
        # an approval that was already given, already overridden, or that
        # nobody ever answered.
        current = self._require(request_id, allow=(ApprovalState.REFUSED,))
        if not approver:
            raise ApprovalMisuse(
                f"{request_id}: an override with no approver. This is the one "
                "place the rules are set aside deliberately, and it is "
                "exactly where the record matters most.")
        if not reason:
            raise ApprovalMisuse(
                f"{request_id}: an override with no reason — the rules were "
                "set aside and nothing says why")
        if references_refusal and references_refusal not in self._refusals:
            raise ApprovalMisuse(
                f"{request_id}: references refusal {references_refusal!r}, "
                "which is not on record. An override that names a refusal "
                "nobody made cannot be joined to the rule it set aside.")

        request = self._supersede(
            current, state=ApprovalState.OVERRIDDEN, resolved_at=resolved_at,
            approver=approver, reason=reason,
            references_refusal=references_refusal)
        self._override_history.append((reason, int(tick)))
        return ApprovalTransition(
            request=request, previous=current, event_kind=EVENT_OVERRIDE,
            detail={"approver": approver, "reason": reason,
                    "references_refusal": references_refusal,
                    "kind": current.decision_kind})

    def expire(self, request_id: str, *, at_tick: int,
               resolved_at: str) -> Optional[ApprovalTransition]:
        """**THE NEW CAPABILITY: AN OPEN STATE THAT ENDS BY ITSELF.**

        An unanswered approval is not a refusal. A refusal is the system
        working; an expiry is a human who never answered — **and only one of
        those indicts the queue.** Collapsing them would hide the second,
        which is R3 surplus item 2 and the reason the state is its own.
        """
        current = self._require(request_id)
        if current.timeout_tick is None or at_tick <= current.timeout_tick:
            return None
        request = self._supersede(current, state=ApprovalState.EXPIRED,
                                  resolved_at=resolved_at)
        return ApprovalTransition(
            request=request, previous=current,
            event_kind=EVENT_APPROVAL_EXPIRED,
            detail={"timeout_tick": current.timeout_tick,
                    "at_tick": at_tick,
                    "opened_at": current.opened_at,
                    "distinct_from": "REFUSED — nobody answered, rather than "
                                     "the system declining"})

    # ---------------------------------------------------------- recurrence

    def recurrence_count(self, reason: str, *, as_of_tick: int) -> int:
        """Identical override reasons **within the ruled window**.

        The whole-run count `k3_3_oracle` uses cannot distinguish three
        overrides in a day from three across a year. This can.
        """
        floor = as_of_tick - self.recurrence_window_bars
        return sum(1 for r, t in self._override_history
                   if r == reason and floor <= t <= as_of_tick)

    def review_required(self, reason: str, *, as_of_tick: int
                        ) -> Optional[ApprovalTransition]:
        """An override that has become a rule nobody has written down."""
        count = self.recurrence_count(reason, as_of_tick=as_of_tick)
        if count < RECURRENCE_THRESHOLD:
            return None
        return ApprovalTransition(
            request=None, previous=None,
            event_kind=EVENT_RULE_REVIEW_REQUIRED,
            detail={"reason": reason, "count": count,
                    "window_bars": self.recurrence_window_bars,
                    "threshold": RECURRENCE_THRESHOLD,
                    "basis": "window PROVISIONAL, chosen a priori on "
                             "MIN_OBSERVATIONS; unmeasured"})

    def _require(self, request_id: str, *, allow: tuple = ()) -> ApprovalRequest:
        current = self.current(request_id)
        if current is None:
            raise ApprovalMisuse(f"no approval recorded as {request_id}")
        if current.terminal and current.state not in allow:
            raise ApprovalMisuse(
                f"{request_id} is {current.state.value}; an answered request "
                "accepts no second answer")
        return current
