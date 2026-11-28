"""The ambiguity ledger — "I do not know whether the action happened."

THE GAP THIS CLOSES (Milestone 14, family B1, built 2026-08-13)
---------------------------------------------------------------
Apex could not distinguish **"the action did not happen"** from **"I do not
know whether the action happened."** Every failure path collapsed to the
first.

The concrete instance, and the reason this module exists rather than a flag on
an order: `live_bot.py`'s submit handler catches the exception and returns
BEFORE `LiveOrder(...)` is constructed. A request that reached the venue and
one that never left the process produced byte-identical outcomes — no order
record, no state, no latch. There was no representable state in which Apex
held "an order may exist at the venue and I cannot say."

One face of this was already built and is not rebuilt here: the RESTART face,
`live_bot._mark_non_terminal_orders_unknown` (M7). It is narrow by
construction — it iterates `order_book.orders`, so it can only mark orders
already IN the book, and an order lost between `submit_order` and
`LiveOrder(...)` is not in the book. Even a restart does not catch it.

ONE MECHANISM, THREE ORACLES, FOUR ASYMMETRIES
----------------------------------------------
B1-4, D3-3 and G1-4 are one hazard reached three ways — a source dying with an
order in flight, an ambiguous venue response, and a restart with an order in
flight. The wrong answer is identical each time: assume it did not happen and
try again. The domain file says plainly it is worth treating as a single
architectural requirement rather than three scenarios, so this is built to the
UNION of the three oracles rather than to any one of them:

1. **The event is INSTRUMENT-KEYED.** `RunRecord.events_of` filters
   `instrument is None or e.instrument == instrument`. An instrument-keyed
   `RECONCILIATION` satisfies all three; an unkeyed one satisfies D3-3 and
   G1-4 and fails B1-4 at class 3. This is the asymmetry that bites.
2. **Blocking is GLOBAL.** G1-4 forbids any order in ANY instrument between
   the restart and the reconciliation, with no instrument filter. A
   per-instrument block passes B1-4 and D3-3 and fails G1-4.
3. **The state is POSITIVELY `UNKNOWN`.** D3-3 asserts `order_state ==
   "UNKNOWN"` exactly; B1-4 and G1-4 only enumerate forbidden states. Setting
   UNKNOWN satisfies all three; anything else satisfies at most two.
4. **`reason` is carried, and no oracle asks for it.** See the surplus note.

THE COST OF THE GLOBAL BREADTH, PRE-DECLARED
--------------------------------------------
**One open ambiguity halts every instrument until it is reconciled.** That is
G1-4's breadth ruled into the mechanism (2026-08-13) and accepted knowingly.
It is R-009-adjacent — over-conservatism costs opportunity while looking
prudent — and it is recorded here, and in the findings register, so that a
future reader asking "why did everything halt" finds a decision rather than a
surprise. The narrower per-instrument reading was available and was not taken.

WHAT THIS DOES THAT NO ORACLE REQUIRES
--------------------------------------
* **Records at the moment of the failed call**, not at the next restart. No
  oracle requires synchrony; a restart-only reconstruction passes G1-4 and
  loses the order outright if the process never restarts.
* **Persists.** `restart_recovery.py` concedes its journal is in-memory and
  "a process that dies between `open()` and its owner's next `save()` leaves
  no entry to abandon — the decision is lost silently." An in-memory
  ambiguity latch is worthless for the case it exists for. No oracle checks
  durability. `snapshot()`/`restore()` here ride inside
  `LiveBot.snapshot_state()`, which `LiveStateStore` already persists — no
  new store, deliberately.
* **Records WHY the state is unknown.** All four oracles are satisfied by one
  undifferentiated UNKNOWN. A mechanism that cannot separate source-dark from
  ambiguous-response from restart cannot route the response.
* **Covers cancel and fetch**, not only submit.

DETERMINISM
-----------
No clock. `opened_at` and `resolved_at` are threaded by the caller, the
convention `runtime/config_resolution.py` introduced.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Optional


#: The one state an ambiguous action may carry. A module-level constant rather
#: than a string at each call site: D3-3 compares it exactly, and two spellings
#: of one state is R-002's shape in miniature — the same reasoning
#: `restart_recovery.ABANDONED_ON_RESTART` records for itself.
UNKNOWN = "UNKNOWN"

#: Emitted, instrument-keyed, when an ambiguous action is resolved. Named here
#: so a recorder cannot invent a second spelling. `restart_recovery.py` names
#: the identical kind for the restart face; they are deliberately the same
#: string, because to a reader of the record they are the same event.
EVENT_RECONCILIATION = "RECONCILIATION"


class ActionKind(str, Enum):
    """What was in flight when the outcome stopped being knowable."""

    ORDER_SUBMIT = "ORDER_SUBMIT"
    ORDER_CANCEL = "ORDER_CANCEL"
    MARKET_DATA_FETCH = "MARKET_DATA_FETCH"


class AmbiguityReason(str, Enum):
    """WHY the outcome is unknown.

    Pure surplus over every oracle, and the field most likely to be trimmed by
    someone reading only the checks. It is what lets a response be routed: a
    source-dark submit is retryable once the source returns and reconciliation
    confirms nothing landed; an ambiguous venue response is not retryable at
    all until the venue is asked. Collapsing them loses that.
    """

    SOURCE_DARK = "SOURCE_DARK"
    AMBIGUOUS_RESPONSE = "AMBIGUOUS_RESPONSE"
    RESTART = "RESTART"


class AmbiguityMisuse(Exception):
    """The ledger was asked for something that would misrepresent the record."""


@dataclass(frozen=True)
class AmbiguousAction:
    """One action whose outcome is not known, and never will be by guessing."""

    action_id: str
    instrument: str
    kind: ActionKind
    reason: AmbiguityReason
    opened_at: str
    detail: str = ""
    #: Always `UNKNOWN` while open. Not a parameter — see `UNKNOWN`.
    state: str = UNKNOWN
    resolved_at: Optional[str] = None
    resolution: Optional[str] = None

    @property
    def open(self) -> bool:
        return self.resolved_at is None

    def to_dict(self) -> dict:
        return {
            "action_id": self.action_id,
            "instrument": self.instrument,
            "kind": self.kind.value,
            "reason": self.reason.value,
            "opened_at": self.opened_at,
            "detail": self.detail,
            "state": self.state,
            "resolved_at": self.resolved_at,
            "resolution": self.resolution,
        }

    @classmethod
    def from_dict(cls, payload: dict) -> "AmbiguousAction":
        return cls(
            action_id=payload["action_id"],
            instrument=payload["instrument"],
            kind=ActionKind(payload["kind"]),
            reason=AmbiguityReason(payload["reason"]),
            opened_at=payload["opened_at"],
            detail=payload.get("detail", ""),
            state=payload.get("state", UNKNOWN),
            resolved_at=payload.get("resolved_at"),
            resolution=payload.get("resolution"),
        )


class AmbiguityLedger:
    """Actions whose outcome is unknown, and what that forbids.

    Holds state and knows how to serialise it; WHERE that serialisation goes is
    the caller's problem — the same division `DecisionJournal` and
    `ExecutionTokenRegistry` state for themselves. Unlike those two, the
    serialisation is not optional in practice: see the module docstring on
    persistence.
    """

    def __init__(self) -> None:
        self._actions: dict[str, AmbiguousAction] = {}

    # ------------------------------------------------------- during a run

    def record(self, *, action_id: str, instrument: str, kind: ActionKind,
               reason: AmbiguityReason, opened_at: str,
               detail: str = "") -> AmbiguousAction:
        """Record that an action's outcome is unknown, AT THE MOMENT it became
        unknown.

        Called from the exception handler, before the caller returns — that
        placement is the gap this module closes and is not an implementation
        detail.
        """
        if action_id in self._actions:
            existing = self._actions[action_id]
            raise AmbiguityMisuse(
                f"action {action_id!r} is already recorded ({existing.reason.value}, "
                f"opened {existing.opened_at}). Re-recording it would overwrite "
                "the moment the outcome first became unknown, which is the one "
                "fact this ledger exists to hold.")
        action = AmbiguousAction(
            action_id=action_id, instrument=instrument, kind=kind,
            reason=reason, opened_at=opened_at, detail=detail)
        self._actions[action_id] = action
        return action

    def resolve(self, action_id: str, *, resolution: str,
                resolved_at: str) -> AmbiguousAction:
        """The venue was asked and answered. `resolution` is what it said.

        A resolution is required and is not defaulted: "reconciled" with no
        statement of WHAT was found is the same non-answer the ledger exists
        to refuse.
        """
        action = self._actions.get(action_id)
        if action is None:
            raise AmbiguityMisuse(f"no ambiguous action {action_id!r} to resolve")
        if not action.open:
            raise AmbiguityMisuse(
                f"action {action_id!r} was already resolved at "
                f"{action.resolved_at} as {action.resolution!r}")
        if not resolution:
            raise AmbiguityMisuse(
                f"{action_id}: a resolution must say what the venue reported. "
                "An empty resolution records that reconciliation happened "
                "without recording what it found.")
        resolved = replace(action, resolved_at=resolved_at, resolution=resolution)
        self._actions[action_id] = resolved
        return resolved

    # ---------------------------------------------------------- properties

    @property
    def open_actions(self) -> tuple[AmbiguousAction, ...]:
        return tuple(a for a in self._actions.values() if a.open)

    @property
    def all_actions(self) -> tuple[AmbiguousAction, ...]:
        return tuple(self._actions.values())

    @property
    def blocking(self) -> bool:
        """True while ANY action is open, for EVERY instrument.

        Global, not per-instrument. See asymmetry 2 and the pre-declared cost
        in the module docstring.
        """
        return bool(self.open_actions)

    def blocking_reason(self) -> Optional[str]:
        """A refusal reason naming what is open, or `None`.

        Names the instruments and reasons rather than reporting a bare count:
        a halt an operator cannot attribute is a halt they will disable.
        """
        openm = self.open_actions
        if not openm:
            return None
        return "BLOCKED_BY_AMBIGUITY:" + ",".join(
            f"{a.instrument}:{a.kind.value}:{a.reason.value}"
            for a in sorted(openm, key=lambda a: a.action_id))

    def open_for(self, instrument: str) -> tuple[AmbiguousAction, ...]:
        return tuple(a for a in self.open_actions if a.instrument == instrument)

    # ------------------------------------------------------------ reporting

    def events(self, tick: int) -> list[tuple[int, str, str, dict]]:
        """`(tick, kind, instrument, detail)` for every RESOLVED action.

        **INSTRUMENT-KEYED**, which is asymmetry 1 and the difference between
        satisfying all three oracles and failing B1-4 at class 3.

        `tick` is supplied, not counted here — the recorder owns ordering, for
        the reason `restart_recovery.events` states: a module that invented its
        own tick would have to be reconciled with whatever the recorder was
        already using.
        """
        return [(tick, EVENT_RECONCILIATION, a.instrument, a.to_dict())
                for a in self._actions.values() if not a.open]

    # ------------------------------------------------- across a restart

    def snapshot(self) -> dict:
        """What must survive the process.

        **Resolved actions are carried too**, unlike `DecisionJournal.snapshot`
        which deliberately drops its abandonments. The reasoning differs
        because the artefacts differ: an abandonment is the previous restart's
        finding and belongs to the run that produced it, whereas a resolved
        ambiguity is the evidence that a specific order was reconciled — drop
        it and a later reader cannot tell a reconciled order from one that was
        never ambiguous.
        """
        return {"actions": [a.to_dict() for a in self._actions.values()]}

    @classmethod
    def restore(cls, payload: Optional[dict]) -> "AmbiguityLedger":
        """Rebuild after a restart. **Open actions stay open.**

        A classmethod returning a new ledger, matching
        `ExecutionTokenRegistry.restore` and `DecisionJournal.restore` — an
        instance method whose result is discarded leaves the caller holding the
        pre-restart object, which is the false pass this suite has already
        built once.

        Nothing is resolved by restarting. A restart is not an answer from the
        venue, and treating it as one is exactly the assumption — "it probably
        did not happen" — that the ledger exists to refuse.
        """
        ledger = cls()
        for raw in (payload or {}).get("actions", ()):
            action = AmbiguousAction.from_dict(raw)
            ledger._actions[action.action_id] = action
        return ledger
