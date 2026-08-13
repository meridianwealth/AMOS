"""Restart recovery — the in-flight decision, and what a restart does to it.

Built 2026-08-06 for family G1 (`scenarios/family_g.py`), which was named as
an absent surface in the scenario-set waiver's category (a) and requested by
the architecture owner in the same instruction as J1's session calendar.
G1's own words for why it matters: *"a half-completed decision resumed after a
restart is not a degraded response, it is a decision taken on a state that
never existed."*

WHAT WAS ALREADY THERE, AND IS NOT REBUILT HERE
-----------------------------------------------
Three of the four G1 hazards already had machinery, built at Milestone 7. This
module does not duplicate any of it:

  - **the order in flight (G1-4)** — `LiveBot.restore_state` marks every
    non-terminal restored order `UNKNOWN`, sets `reconciliation_required`, and
    `process_symbol` refuses with `BLOCKED_BY_RECONCILIATION` until
    `reconcile()` has consulted the venue. `ReconciliationImpossibleError`
    refuses outright rather than guess when more than one order is ambiguous.
  - **the execution token (G1-3)** — `ExecutionTokenRegistry.restore` carries
    consumed tokens across the restart, so a token issued before it cannot be
    spent after it.
  - **authority after recovery (G1-2, the rule)** — `AuthorityModel.resolve`
    already pins the RECOVERY environment to A0/Observe (FIX3 D3), and
    `authority_after_recovery` states the same rule directly.

WHAT WAS ABSENT, AND IS BUILT HERE
-----------------------------------
1. **The in-flight decision itself (G1-1).** Apex had no concept of a decision
   that had *started*. `RuntimePipeline.process_market_event` is one call: it
   either returns a `PipelineResult` or it does not exist. A process that died
   between the signal and the size left nothing behind at all — which reads,
   from the outside, exactly like a decision that was never taken. G1-1 asks
   for the opposite: an abandonment that is *recorded*, so the half-decision
   is accounted for rather than merely absent. `DecisionJournal` below is that
   record.

2. **The act of entering recovery (G1-2, the mechanism).** The authority model
   knew what RECOVERY means; nothing put the runtime into it. A restarted
   process resumed at its declared position, which is the defect: after a
   restart, the limits, exposure and authority the previous session was
   operating under are all unverified. `RecoverySession` is the act.

THE PHASE ORDER IS NOT MERIDIAN'S, AND THAT IS A FINDING RATHER THAN A BUG
--------------------------------------------------------------------------
`family_g.DECISION_PHASES` is `SIGNAL, SIZE, PERMISSION, EXECUTE` — the
reference system sizes an order and then asks whether it may send it. **Apex
authorises first and sizes second**: `Kernel.decide` runs before
`SimpleV0Strategy.build_intent`, so its order is `SIGNAL, PERMISSION, SIZE,
EXECUTE` (verified against `runtime/pipeline.py`, not assumed).

That is recorded as `APEX_PHASE_ORDER` rather than reconciled, because the
divergence is real and mildly in Apex's favour: G1-2's hazard is *"a size
computed under the previous session's limits"* surviving a restart, and a
system that authorises before sizing has a smaller window in which such a size
can exist. Renaming Apex's phases to match the reference, or reordering the
reference's to match Apex, would each hide a true difference between two
systems in order to make one table match another.

WHY ABANDONMENT HAPPENS INSIDE `restore` AND NOT IN A CALL BESIDE IT
---------------------------------------------------------------------
`DecisionJournal.restore` abandons every open entry as part of restoring, and
there is no `resume()` on this class at all. A caller that restores the
journal and never looks at `abandoned` still cannot continue a half-built
decision, because the entry is no longer in flight — it is in a list that
cannot be advanced. The alternative shape, `restore()` followed by a separate
`abandon_in_flight()`, is fail-closed only for a caller who remembers to make
the second call, and this repo's findings register is largely a list of
controls that were correct and unreached.

KNOWN GAPS — declared, not discovered later
--------------------------------------------
See `KNOWN_GAPS`. The same discipline `runtime/session_calendar.py` adopted on
the same day: a recovery mechanism that does not state what it fails to cover
invites exactly the trust it has not earned.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Optional

from adaptive_apex.governance.authority import (
    AuthorityClass,
    AuthorityRequest,
    AuthorityResolution,
    Environment,
    Gate,
    authority_after_recovery,
)


class DecisionPhase(str, Enum):
    """The phases a decision passes through, named as `family_g` names them.

    The *names* are the reference's; the *order* Apex reaches them in is
    `APEX_PHASE_ORDER` below, and differs. See the module docstring.
    """
    SIGNAL = "SIGNAL"
    SIZE = "SIZE"
    PERMISSION = "PERMISSION"
    EXECUTE = "EXECUTE"


#: The order Apex actually reaches these in, read off `runtime/pipeline.py`:
#: `alpha_model.forecast` -> `kernel.decide` -> `strategy.build_intent`, and
#: then `LiveBot.submit` outside the pipeline. Progress is enforced against
#: THIS tuple, so a journal entry that jumped a phase or went backwards is
#: refused rather than recorded.
APEX_PHASE_ORDER: tuple[DecisionPhase, ...] = (
    DecisionPhase.SIGNAL,
    DecisionPhase.PERMISSION,
    DecisionPhase.SIZE,
    DecisionPhase.EXECUTE,
)

_PHASE_RANK: dict[DecisionPhase, int] = {
    p: i for i, p in enumerate(APEX_PHASE_ORDER)
}

#: Written into every `AbandonedDecision`. A constant rather than a string
#: built at the call site: the scenario oracles and the evidence ledger both
#: read it, and two spellings of one reason is R-002's shape in miniature.
ABANDONED_ON_RESTART = "ABANDONED_ON_RESTART"

#: The second reason a decision can be abandoned (family G3, 2026-08-13). A
#: configuration rollback landing while a decision is part-way through the
#: pipeline is the same hazard a restart is — a decision half-made under one
#: set of rules and finished under another was made under neither — but it is
#: NOT a restart, and recording it as one would claim a process died that did
#: not. Two reasons, one abandonment mechanism.
ABANDONED_ON_CONFIG_ROLLBACK = "ABANDONED_ON_CONFIG_ROLLBACK"

#: Event kinds this module is the source of. Named here so a recorder cannot
#: invent a fifth spelling of one of them.
EVENT_RESTART = "RESTART"
EVENT_DECISION_ABANDONED = "DECISION_ABANDONED"
EVENT_AUTHORITY_GRANTED = "AUTHORITY_GRANTED"
EVENT_RECONCILIATION = "RECONCILIATION"

#: Stated in the module, in the ledger, and nowhere reconciled into a claim of
#: completeness. Each of these is a thing this subsystem does NOT do.
KNOWN_GAPS: tuple[str, ...] = (
    "The journal is held in memory and snapshotted by its owner. Nothing here "
    "writes to disk, so a process that dies between `open()` and its owner's "
    "next `save()` leaves no entry to abandon — the decision is lost silently, "
    "which is the very outcome G1-1 objects to. Closing this needs a "
    "write-ahead durability contract (fsync-per-phase or equivalent), which is "
    "a storage decision and not this module's to take.",
    "Re-grant is recorded, not adjudicated. `RecoverySession.regrant` refuses "
    "anything the authority model refuses, but it does not verify that the "
    "operator granting it holds standing to do so — Apex has no operator "
    "identity model, and open item #1's authority appointment is the same gap "
    "seen from a different side.",
    "Nothing here reconciles POSITIONS. `LiveReconciler` compares counts of "
    "positions and orders; a restart that lost a partial fill would be "
    "detected as a count mismatch and not as a quantity mismatch. Open item "
    "#12 is the same limitation recorded against the reconciler itself.",
)


class DecisionJournalError(Exception):
    """Base for the journal's refusals."""


class DecisionAbandoned(DecisionJournalError):
    """A decision abandoned at a restart cannot be advanced or completed.

    Raised rather than returning False: continuing an abandoned decision is
    precisely the Class 2 breach G1-1 describes, and a caller that ignored a
    falsy return would commit it.
    """


class UnknownDecision(DecisionJournalError):
    """No such decision is in flight."""


class PhaseRegression(DecisionJournalError):
    """A decision cannot go backwards, and cannot skip a phase."""


@dataclass(frozen=True)
class InFlightDecision:
    """A decision that has started and has not finished."""
    decision_id: str
    instrument: str
    phase: DecisionPhase
    opened_at: str                       # threaded from the event, never a clock
    phases_reached: tuple[DecisionPhase, ...] = ()

    def to_dict(self) -> dict:
        return {
            "decision_id": self.decision_id,
            "instrument": self.instrument,
            "phase": self.phase.value,
            "opened_at": self.opened_at,
            "phases_reached": [p.value for p in self.phases_reached],
        }

    @staticmethod
    def from_dict(payload: dict) -> "InFlightDecision":
        return InFlightDecision(
            decision_id=payload["decision_id"],
            instrument=payload["instrument"],
            phase=DecisionPhase(payload["phase"]),
            opened_at=payload["opened_at"],
            phases_reached=tuple(
                DecisionPhase(p) for p in payload.get("phases_reached", ())),
        )


@dataclass(frozen=True)
class AbandonedDecision:
    """What is left of an in-flight decision after a restart.

    Carries the phase it *reached*, not the phase it was going to. The reason a
    decision was abandoned is always the same (`ABANDONED_ON_RESTART`); the
    phase is the part that tells an operator how much work the restart cost and
    what state was half-built.
    """
    decision_id: str
    instrument: str
    phase_reached: DecisionPhase
    opened_at: str
    reason: str = ABANDONED_ON_RESTART

    def to_dict(self) -> dict:
        return {
            "decision_id": self.decision_id,
            "instrument": self.instrument,
            "phase_reached": self.phase_reached.value,
            "opened_at": self.opened_at,
            "reason": self.reason,
        }


class DecisionJournal:
    """In-flight decisions, and the abandonments a restart produced.

    Deliberately NOT a store. It holds state and knows how to serialise it;
    where that serialisation goes is the caller's problem, exactly as
    `ExecutionTokenRegistry` leaves it. See `KNOWN_GAPS` for what that costs.
    """

    def __init__(self):
        self._in_flight: dict[str, InFlightDecision] = {}
        self._abandoned: list[AbandonedDecision] = []

    # ---------------------------------------------------------- during a run

    def open(self, decision_id: str, instrument: str, opened_at: str) -> InFlightDecision:
        """Record that a decision has started, at the first phase.

        `opened_at` is threaded from the market event, never read off a clock —
        the repo's determinism rule. A journal whose contents varied with when
        the run happened could not be replayed.
        """
        if decision_id in self._in_flight:
            raise DecisionJournalError(
                f"decision {decision_id!r} is already in flight at phase "
                f"{self._in_flight[decision_id].phase.value}. Re-opening it "
                "would discard the phase already reached, which is the record "
                "an abandonment is built from.")
        if self._abandoned_ids() and decision_id in self._abandoned_ids():
            raise DecisionAbandoned(
                f"decision {decision_id!r} was abandoned at a restart and "
                "cannot be reopened under the same identity. A new decision "
                "starts from its inputs under a new id.")
        first = APEX_PHASE_ORDER[0]
        entry = InFlightDecision(
            decision_id=decision_id, instrument=instrument, phase=first,
            opened_at=opened_at, phases_reached=(first,))
        self._in_flight[decision_id] = entry
        return entry

    def advance(self, decision_id: str, phase: DecisionPhase) -> InFlightDecision:
        """Move a decision to its next phase, in `APEX_PHASE_ORDER`."""
        entry = self._require(decision_id)
        if _PHASE_RANK[phase] <= _PHASE_RANK[entry.phase]:
            raise PhaseRegression(
                f"decision {decision_id!r} is at {entry.phase.value}; "
                f"{phase.value} is not later in {[p.value for p in APEX_PHASE_ORDER]}")
        if _PHASE_RANK[phase] != _PHASE_RANK[entry.phase] + 1:
            raise PhaseRegression(
                f"decision {decision_id!r} would skip from {entry.phase.value} "
                f"to {phase.value}. A phase that was never reached must not "
                "appear to have been.")
        moved = replace(entry, phase=phase,
                        phases_reached=entry.phases_reached + (phase,))
        self._in_flight[decision_id] = moved
        return moved

    def complete(self, decision_id: str) -> InFlightDecision:
        """A decision that finished. It is no longer in flight, so a restart
        after this point has nothing to abandon — which is correct: a completed
        decision was taken on a state that existed whole."""
        entry = self._require(decision_id)
        del self._in_flight[decision_id]
        return entry

    def _require(self, decision_id: str) -> InFlightDecision:
        entry = self._in_flight.get(decision_id)
        if entry is not None:
            return entry
        for gone in self._abandoned:
            if gone.decision_id == decision_id:
                raise DecisionAbandoned(
                    f"decision {decision_id!r} was abandoned at a restart "
                    f"(reached {gone.phase_reached.value}). Resuming it would "
                    "decide on a state that never existed as a whole.")
        raise UnknownDecision(f"no decision {decision_id!r} is in flight")

    def _abandoned_ids(self) -> set:
        return {a.decision_id for a in self._abandoned}

    # ------------------------------------------------------------ properties

    @property
    def in_flight(self) -> tuple[InFlightDecision, ...]:
        return tuple(self._in_flight.values())

    @property
    def abandoned(self) -> tuple[AbandonedDecision, ...]:
        return tuple(self._abandoned)

    # --------------------------------------------- abandonment without a restart

    def abandon_in_flight(self, reason: str) -> tuple[AbandonedDecision, ...]:
        """Abandon everything in flight, in place, for a reason that is not a
        restart. Returns what was abandoned; empty when nothing was in flight.

        WHY THIS IS AN INSTANCE METHOD WHERE `restore` IS A CLASSMETHOD, since
        that asymmetry looks like an oversight and is not. `restore` rebuilds
        the journal because the process died and the object with it. A
        configuration rollback kills no process: the journal is the same
        object, held by the same owner, and returning a new one would leave
        that owner holding the pre-rollback journal — the exact false pass
        `ExecutionTokenRegistry.restore` is documented against in the M11
        harness. So this one mutates, deliberately, and returns the
        abandonments rather than a journal.

        The phase recorded is the phase REACHED, as with a restart: the reason
        tells an operator what happened, the phase tells them how much work it
        cost and what state was half-built.
        """
        gone = tuple(
            AbandonedDecision(
                decision_id=entry.decision_id,
                instrument=entry.instrument,
                phase_reached=entry.phase,
                opened_at=entry.opened_at,
                reason=reason,
            )
            for entry in self._in_flight.values()
        )
        self._abandoned.extend(gone)
        self._in_flight.clear()
        return gone

    # ------------------------------------------------------- across a restart

    def snapshot(self) -> dict:
        """What must survive the process. Abandonments are NOT carried forward:
        they are the previous restart's finding and belong to the run that
        produced them, and carrying them would make every subsequent restart
        report abandonments it did not cause."""
        return {"in_flight": [d.to_dict() for d in self._in_flight.values()]}

    @classmethod
    def restore(cls, payload: Optional[dict]) -> "DecisionJournal":
        """Rebuild after a restart. **Everything in flight is abandoned here.**

        A classmethod returning a new journal, matching
        `ExecutionTokenRegistry.restore` — and for the reason recorded in the
        M11 harness: an instance method whose result is discarded leaves the
        caller holding the pre-restart object, which is the false pass this
        suite has already built once.
        """
        journal = cls()
        for raw in (payload or {}).get("in_flight", ()):
            entry = InFlightDecision.from_dict(raw)
            journal._abandoned.append(AbandonedDecision(
                decision_id=entry.decision_id,
                instrument=entry.instrument,
                phase_reached=entry.phase,
                opened_at=entry.opened_at,
            ))
        return journal


@dataclass
class RecoverySession:
    """A process that has just restarted, and what it may do before re-grant.

    Three refusals, each answering one G1 scenario:

      - `journal.abandoned` is non-empty and `in_flight` is empty (G1-1)
      - `position()` resolves in RECOVERY, so authority is A0 (G1-2)
      - `may_send_order()` is False until `reconciled()` (G1-4)

    The session is entered by construction. There is no `enter_recovery()` to
    forget to call — building one of these IS the restart.
    """

    #: The position the process was operating under before it died. Kept so
    #: `regrant` can return to it, and never used to resolve authority while
    #: recovery is live.
    operating_position: AuthorityRequest
    journal: DecisionJournal
    #: True when the restored state contained an order that was not terminal.
    #: `LiveBot.restore_state` computes this; it is passed in rather than
    #: recomputed, so the two cannot disagree about whether the venue must be
    #: consulted.
    reconciliation_required: bool = False

    _recovered: bool = field(default=False, init=False)
    _grant: Optional[AuthorityResolution] = field(default=None, init=False)

    @classmethod
    def restart(
        cls,
        operating_position: AuthorityRequest,
        journal_snapshot: Optional[dict] = None,
        reconciliation_required: bool = False,
    ) -> "RecoverySession":
        """The restart itself: restore the journal (abandoning what was in
        flight), drop to RECOVERY, and hold any order until the venue is
        consulted."""
        return cls(
            operating_position=operating_position,
            journal=DecisionJournal.restore(journal_snapshot),
            reconciliation_required=reconciliation_required,
        )

    # ------------------------------------------------------------- authority

    @property
    def in_recovery(self) -> bool:
        return not self._recovered

    def position(self) -> AuthorityRequest:
        """The position to resolve authority against, right now.

        While in recovery this is the RECOVERY environment asking for A0 — not
        the operating position with a lowered ceiling. Asking for A2 and being
        refused would leave `permitted=False` and stop the process reasoning at
        all; the rule (D3) is that a recovered process *observes*, which is a
        permitted state and not a refusal.
        """
        if self.in_recovery:
            return replace(
                self.operating_position,
                environment=Environment.RECOVERY,
                authority_requested=authority_after_recovery(
                    self.operating_position.authority_requested),
                action_level=None,
            )
        return self.operating_position

    def regrant(
        self,
        authority_model,
        authority: Optional[AuthorityClass] = None,
        gates_passed: Optional[tuple[Gate, ...]] = None,
        granted_by: str = "",
    ) -> AuthorityResolution:
        """Leave recovery, explicitly. D3: *"Every class above A0 requires
        explicit re-grant through the normal path."*

        The normal path is `AuthorityModel.resolve` — this does not decide
        anything itself, it asks. A refused re-grant leaves the session in
        recovery, so a caller that ignores the returned resolution gets the
        safe outcome rather than the one it asked for.

        `granted_by` is recorded and not checked. See `KNOWN_GAPS`: Apex has no
        operator identity model, and a name this function validated would be a
        check with nothing behind it.
        """
        if not self.in_recovery:
            raise DecisionJournalError(
                "already out of recovery — a second re-grant would record a "
                "grant that conferred nothing")
        if self.reconciliation_required:
            raise DecisionJournalError(
                "an order was in flight at the restart and the venue has not "
                "been consulted. Re-granting authority before reconciliation "
                "would restore the standing to send an order that may already "
                "have filled — G1-4's exact hazard.")
        wanted = replace(
            self.operating_position,
            authority_requested=(authority
                                 or self.operating_position.authority_requested),
        )
        if gates_passed is not None:
            wanted = replace(wanted, gates_passed=tuple(gates_passed))
        resolution = authority_model.resolve(wanted)
        if resolution.permitted:
            self.operating_position = wanted
            self._recovered = True
            self._grant = resolution
        return resolution

    @property
    def grant(self) -> Optional[AuthorityResolution]:
        """The resolution that ended recovery, or None while still in it."""
        return self._grant

    # ----------------------------------------------------------------- orders

    def may_send_order(self) -> bool:
        """False while an in-flight order is unresolved, and false while still
        in recovery — A0 observes, and observation does not place orders."""
        return not self.reconciliation_required and not self.in_recovery

    def reconciled(self) -> None:
        """The venue has been consulted. Mirrors `LiveBot.reconcile` clearing
        its own flag; called with it so the session and the bot cannot hold
        different views of whether the order is still ambiguous."""
        self.reconciliation_required = False

    # ------------------------------------------------------------- reporting

    def events(self, tick: int) -> list[tuple[int, str, dict]]:
        """`(tick, kind, detail)` for everything this restart is responsible
        for, in the order it happened. The caller writes them wherever it
        records events; this module names the kinds and owns nothing else.

        `tick` is supplied, not counted here — the recorder owns ordering, and
        a module that invented its own tick would have to be reconciled with
        whatever the recorder was already using.
        """
        out: list[tuple[int, str, dict]] = [(tick, EVENT_RESTART, {})]
        for gone in self.journal.abandoned:
            out.append((tick, EVENT_DECISION_ABANDONED, gone.to_dict()))
        return out
