"""The fabric decision ledger — every look written at decision time, or never
learnable from at all.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The prospecting fabric's return
router (build stage 4) can only score focus decisions retroactively if their
decision-time expected value, cost vector and timing were written when the
decision was taken (P-R10: "learning is bounded by what was written at
decision time"). Nothing in this repo records fabric acts — a look taken
before this module exists is permanently unscoreable. What the system does in
its absence: nothing, because the fabric has not run yet; which is exactly why
this ledger is build stage 0 and not a late deliverable.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
On `trial_registry`'s pattern — a ledger that only records is the thing the
pre-registration literature measured and found to leak. Refusals carry the
enforcement:

* **A LOOK may not arrive without its cost vector**, with exactly the seven
  ruled budget types, or without naming its ladder stage. The objective's
  denominator is built from these records, not estimated; a costless look
  would be a subsidy the objective never sees.
* **A FOCUS_DECISION may not arrive without decision-time expected value and
  its basis** (R1: never blank). An EV attached later is a number nobody can
  check at the moment it decided something.
* **A SHADOW_PROMOTION must name the patch it displaced** — the spec's own
  wording ("logged with the displaced patch named").
* **A PIN or PARK must carry its reason** (P-R29: "logged with a one-line
  reason").
* **A hand-off LOOK must carry a strategy id.** Q4's ruling (addendum 163)
  derives P-R23's pipeline latency by joining this ledger to the creation and
  testing ledgers on strategy id; a hand-off row without one breaks the join
  the ruling depends on.
* **Entry ids may not repeat.** A resolution or correction is a new row with
  a new id; the record is append-only and an edit cannot quietly become a
  retraction.

PER-STAGE TIMESTAMPS (Q4, ruled 2026-09-01)
============================================
Every LOOK carries `stage` in {sentinel, L1, L2, L3, hand_off} and its
caller-supplied `occurred_at`. P-R23's latency is DERIVED from these rows
joined to the creation/testing ledgers — no separate latency ledger, and
`runtime/latency_monitor.py` (venue latency) is a different quantity, not
reused.

DETERMINISM
===========
No clock. `recorded_on` and `occurred_at` are threaded in by the caller on
the standing rule; entry ids are supplied, not generated. `MEASURED_FIELDS`
is a closed set and every field appears in every row, carrying None where
nothing was recorded — a row that simply omitted a field would be
indistinguishable from one where the question was never asked.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Mapping, Optional
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append


class FabricLedgerMisuse(Exception):
    """The ledger was asked to record something that would misrepresent it."""


class FabricEvent(str, Enum):
    """The ruled act kinds, from P-R10's own list plus the manual lane and
    the P-R9 acquisition proposal. An eighth kind is a governance act, not a
    new member here."""

    LOOK = "LOOK"
    INDEX_VALUE = "INDEX_VALUE"
    FOCUS_DECISION = "FOCUS_DECISION"
    LEVEL_MOVE = "LEVEL_MOVE"
    SCREEN_VERDICT = "SCREEN_VERDICT"
    SHADOW_CHALLENGE = "SHADOW_CHALLENGE"
    SHADOW_PROMOTION = "SHADOW_PROMOTION"
    BUDGET_REALLOCATION = "BUDGET_REALLOCATION"
    PIN = "PIN"
    PARK = "PARK"
    #: F327 / CL-1409, R-CL1409-1 (PROVISIONAL): returns a patch to neutral on
    #: the manual lane. Before it, the last PIN or PARK governed for ever, so a
    #: PARK could only be undone by a PIN, which ranks the patch FIRST.
    LIFT = "LIFT"
    ACQUISITION_PROPOSAL = "ACQUISITION_PROPOSAL"
    #: A proposal EXECUTED: a governed data fetch under envelope Q1
    #: (ruled 2026-09-02 addendum 166, ratified 2026-09-07 addendum 209).
    #: Carries the fetch's true cost_vector so spend_from_ledger meters
    #: it; distinct from LOOK because a fetch is an acquisition act, not
    #: a scan stage (Q4's latency joins must not see it).
    ACQUISITION_FETCH = "ACQUISITION_FETCH"


#: The seven ruled budget types, verbatim from the spec's `budget_vector`.
BUDGET_TYPES = (
    "tokens",
    "data_fetch_cost",
    "compute",
    "test_budget_trials",
    "calendar_time",
    "pilot_capital",
    "human_attention",
)

#: F326 / CL-1406: UNMETERED is written as None in a cost vector, never 0.0
#: (R4 clause c: a declared gap explains the ABSENCE of a measurement, never
#: its value). A type listed here has NO writer that meters it, so every
#: reader takes it as UNMETERED from every row, including the legacy rows
#: that stored 0.0 for it (104,491 LOOK rows to 2026-12-11, measured in
#: research/data/R-CL1406/store_2026-12-11.json). A writer that meters one of
#: these types removes it from this tuple in the same commit; that commit is
#: the cutover.
#:   compute: no writer has metered it (the envelope's own unit is
#:   "unmetered_units"; a CPU-time reading would break the parallel tick's
#:   byte-identical-ledger contract and S8).
#: `tokens` is NOT here: the fabric path makes no model call (grep of
#: adaptive_apex/prospecting and scripts/run_prospecting.py, 2026-12-11), so a
#: look's tokens 0.0 is a true zero.
UNMETERED_TYPES = ("compute",)

#: The cost vector of a look whose only spend is unmetered compute: the six
#: other types are true zeros for a statistics look.
LOOK_COST = {k: (None if k in UNMETERED_TYPES else 0.0) for k in BUDGET_TYPES}


def metered(cost_vector: Optional[Mapping[str, Optional[float]]]
            ) -> Optional[dict]:
    """The cost vector as a reader must take it: each UNMETERED_TYPES entry
    is None whatever was stored, every other value as written (None stays
    None). A row with no vector returns None."""
    if cost_vector is None:
        return None
    return {k: (None if k in UNMETERED_TYPES else v)
            for k, v in cost_vector.items()}


#: Q4's per-stage timestamp points: the fabric's own stages. Spawn, batch and
#: pilot timing live in the creation/testing ledgers and are reached by the
#: strategy-id join, deliberately not duplicated here (R-002's shape).
STAGES = ("sentinel", "L1", "L2", "L3", "hand_off")

#: Closed set — every row carries every field.
MEASURED_FIELDS = (
    "entry_id",
    "event",
    "recorded_on",
    "occurred_at",
    "patch_id",
    "stage",
    "cost_vector",
    "expected_value",
    "ev_basis",
    "findings",
    "reason",
    "strategy_id",
    "displaced_patch_id",
)


@dataclass(frozen=True)
class FabricEntry:
    """One fabric act. Validation happens in `__post_init__` so an invalid
    entry cannot exist, whether headed for a file or a test."""

    entry_id: str
    event: FabricEvent
    #: ISO date the row was written — supplied, never read from a clock.
    recorded_on: str
    #: ISO timestamp of the act itself — Q4's per-stage timing input.
    occurred_at: str
    patch_id: Optional[str] = None
    stage: Optional[str] = None
    cost_vector: Optional[Mapping[str, float]] = None
    expected_value: Optional[float] = None
    ev_basis: Optional[str] = None
    findings: Optional[str] = None
    reason: Optional[str] = None
    strategy_id: Optional[str] = None
    displaced_patch_id: Optional[str] = None

    def __post_init__(self):
        if not self.entry_id:
            raise FabricLedgerMisuse("entry_id is required and supplied, never generated")
        if not self.recorded_on or not self.occurred_at:
            raise FabricLedgerMisuse(
                f"{self.entry_id}: recorded_on and occurred_at are supplied by the "
                "caller — this module reads no clock, so it cannot fill them"
            )
        if self.event is FabricEvent.LOOK:
            self._require_look()
        if self.event is FabricEvent.FOCUS_DECISION:
            if self.expected_value is None or not (self.ev_basis or "").strip():
                raise FabricLedgerMisuse(
                    f"{self.entry_id}: a FOCUS_DECISION without decision-time "
                    "expected_value and a non-blank ev_basis is a decision the "
                    "return router can never score (P-R10, R1)"
                )
        if self.event is FabricEvent.SHADOW_PROMOTION and not self.displaced_patch_id:
            raise FabricLedgerMisuse(
                f"{self.entry_id}: a shadow promotion must name the displaced "
                "patch — the spec's own wording"
            )
        if self.event is FabricEvent.ACQUISITION_FETCH:
            if self.patch_id is None:
                raise FabricLedgerMisuse(
                    f"{self.entry_id}: an ACQUISITION_FETCH must name its "
                    "patch — spend without a patch cannot be attributed")
            cv = self.cost_vector
            if cv is None or set(cv.keys()) != set(BUDGET_TYPES):
                raise FabricLedgerMisuse(
                    f"{self.entry_id}: an ACQUISITION_FETCH cost_vector "
                    f"must carry exactly the seven ruled budget types — a "
                    "missing type would read as a measurement of zero")
            _check_values(self.entry_id, cv)
        if (self.event is FabricEvent.ACQUISITION_PROPOSAL
                and self.cost_vector is not None):
            # F326 / CL-1406: a costed proposal carries all seven types,
            # UNMETERED as None; rows before the fix carry null (legacy).
            if set(self.cost_vector) != set(BUDGET_TYPES):
                raise FabricLedgerMisuse(
                    f"{self.entry_id}: an ACQUISITION_PROPOSAL cost_vector "
                    "must carry exactly the seven ruled budget types")
            _check_values(self.entry_id, self.cost_vector)
        if (self.event in (FabricEvent.PIN, FabricEvent.PARK, FabricEvent.LIFT)
                and not (self.reason or "").strip()):
            raise FabricLedgerMisuse(
                f"{self.entry_id}: {self.event.value} without a reason — P-R29 "
                "requires the one-line reason at decision time"
            )

    def _require_look(self) -> None:
        if self.stage not in STAGES:
            raise FabricLedgerMisuse(
                f"{self.entry_id}: a LOOK must name its stage, one of {STAGES}, "
                f"got {self.stage!r} — Q4's latency derivation joins on these"
            )
        if self.patch_id is None:
            raise FabricLedgerMisuse(f"{self.entry_id}: a LOOK must name its patch")
        cv = self.cost_vector
        if cv is None or set(cv.keys()) != set(BUDGET_TYPES):
            raise FabricLedgerMisuse(
                f"{self.entry_id}: a LOOK's cost_vector must carry exactly the "
                f"seven ruled budget types {BUDGET_TYPES}; a missing type would "
                "read as a measurement of zero"
            )
        _check_values(self.entry_id, cv)
        if self.stage == "hand_off" and not self.strategy_id:
            raise FabricLedgerMisuse(
                f"{self.entry_id}: a hand_off LOOK without a strategy_id breaks "
                "the join Q4's latency ruling depends on"
            )


def _check_values(entry_id: str, cv: Mapping) -> None:
    """Each value a non-negative number, or None = UNMETERED (F326 / CL-1406)."""
    for k, v in cv.items():
        if v is None:
            continue
        if not isinstance(v, (int, float)) or v < 0:
            raise FabricLedgerMisuse(
                f"{entry_id}: cost_vector[{k!r}] = {v!r} is neither a "
                "non-negative number nor None (UNMETERED)"
            )


def _to_json(e: FabricEntry) -> dict:
    row = {f: getattr(e, f) for f in MEASURED_FIELDS}
    row["event"] = e.event.value
    row["cost_vector"] = dict(e.cost_vector) if e.cost_vector is not None else None
    return row


def _from_json(d: dict, where: str) -> FabricEntry:
    try:
        kwargs = {f: d[f] for f in MEASURED_FIELDS}
        kwargs["event"] = FabricEvent(kwargs["event"])
        return FabricEntry(**kwargs)
    except (KeyError, ValueError, TypeError, FabricLedgerMisuse) as exc:
        raise FabricLedgerMisuse(
            f"{where}: could not read row {d.get('entry_id', '<no entry_id>')!r} "
            f"— {type(exc).__name__}: {exc}. The whole file is refused rather "
            "than this row skipped: a ledger that drops what it cannot parse "
            "reports fewer acts than were taken."
        ) from exc


@dataclass
class FabricLedger:
    """Append-only JSONL at `path`. There is no update or delete method by
    construction; a correction is a new row with a new id."""

    path: Path
    _seen_ids: set = field(default_factory=set, repr=False)

    def __post_init__(self):
        self.path = Path(self.path)
        if self.path.exists():
            for row in self.read_all(self.path):
                self._seen_ids.add(row.entry_id)

    def append(self, entry: FabricEntry) -> None:
        if entry.entry_id in self._seen_ids:
            raise FabricLedgerMisuse(
                f"{entry.entry_id}: already in the ledger. A correction is a "
                "new row with a new id, never a rewrite."
            )
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open_append(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(_to_json(entry), sort_keys=True) + "\n")
        self._seen_ids.add(entry.entry_id)

    @staticmethod
    def read_all(path) -> list:
        p = Path(path)
        if not p.exists():
            return []
        entries = []
        for i, line in enumerate(_jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()), 1):
            if not line.strip():
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError as exc:
                raise FabricLedgerMisuse(f"{p}:{i}: not valid JSON — {exc}") from exc
            entries.append(_from_json(d, f"{p}:{i}"))
        return entries
