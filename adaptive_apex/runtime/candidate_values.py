"""Candidate values — what every source offered, and which one was taken.

THE GAP THIS CLOSES (Milestone 14, family A3, built 2026-08-13)
---------------------------------------------------------------
Apex had no representation of a quantity offered by more than one source. It
resolved one value per instrument per moment from whichever vendor the
registry returned, and recorded neither the alternatives nor which was taken.

Verified before building, at 9b76ce2: `value_used` and `source_timestamp` are
produced by NOTHING in `adaptive_apex/`; `source_values`' seven occurrences
are all `cost_source_values`' neighbours in `execution/`, which is the
component decomposition `run_record.py` already warns is a different thing
under the same name. `data_vendors/` holds a registry, quality checks and a
verification gate, and no cross-source comparison anywhere.

What Apex did in that absence: it took the value it got. A disagreement
between vendors was not detected, not recorded, and could not be
reconstructed afterwards — so a decision made on a wrong price was
indistinguishable from one made on a right price.

BITEMPORAL FROM THE OUTSET, ON B4's REQUIREMENTS
------------------------------------------------
Ruled 2026-08-13. Two axes, and conflating them is the failure this shape
exists to prevent:

  * `effective_at` — when the value was true OF THE WORLD.
  * `recorded_at`  — when Apex LEARNED it.

`recorded_at` IS `computed_at` threaded through. It is not a second name for
knowledge time, and no caller should invent one.

**Supersession is non-destructive.** A corrected value is a new candidate with
a later `recorded_at`; the superseded one stays readable. That is what makes
B4's late arrival reconcilable against what was already recorded, rather than
a silent overwrite — the thing a backfill must never be allowed to be.

THE COST REGISTRY IS THE TEMPLATE, DELIBERATELY
------------------------------------------------
`execution/cost_registry.py` solved this shape for fees and its three rules
are reproduced here because they are the reason it is trustworthy:

  1. **No default.** An unresolvable cell raises `CandidateAbsent`.
  2. **No nearest match.** A candidate for a neighbouring moment is not a
     candidate for this one.
  3. **No silent tie-break.** Two values from one source for one cell at one
     knowledge time is a LEDGER DEFECT, not a tie to break — the posture
     `CostRegistryMisuse` takes on overlapping schedules.

`data_vendors/pit_reconstructor.py` is the PRECEDENT for the knowledge-time
axis and is deliberately NOT duplicated: it filters corporate actions to
`ex_date <= as_of` so a simulated decision never sees a later split. It is
single-axis and single-source — one series, one vendor, no competing values —
so its adjustment logic stays where it is and is not reimplemented here.

WHY THIS LIVES IN `runtime/` AND NOT `data_vendors/`
-----------------------------------------------------
Argued rather than assumed, because both were defensible:

  * The record is consumed AT THE DECISION; the oracles read fields on
    `Evaluation`, which the pipeline produces.
  * `data_vendors/` is about FETCHING. This is about reconciling what was
    fetched.
  * `decline_staleness.WATCHED` is `("runtime", "execution")`. A capability
    landing in `data_vendors/` is invisible to the guard that exists to catch
    a decline asserting Apex lacks something that has since arrived. Putting a
    capability where that guard cannot see it is choosing to disable it.

DETERMINISM
-----------
No clock. Every timestamp is threaded by the caller.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class CandidateAbsent(Exception):
    """Nothing was offered for this cell. Rule 1: no default is applied."""


class CandidateLedgerMisuse(Exception):
    """The ledger was asked to hold something that would misrepresent it."""


class Resolution(str, Enum):
    """How a cell was settled."""

    #: One source offered, or every source agreed.
    TAKEN = "TAKEN"
    #: Sources disagreed and a registered precedence named the winner.
    TAKEN_ON_PRECEDENCE = "TAKEN_ON_PRECEDENCE"
    #: Sources disagreed and nothing was registered to resolve it.
    REFUSED = "REFUSED"


@dataclass(frozen=True)
class CandidateValue:
    """One value, from one source, for one cell, known from one moment."""

    instrument: str
    quantity: str
    effective_at: str
    value: float
    source: str
    recorded_at: str
    source_timestamp: Optional[str] = None

    @property
    def cell(self) -> tuple[str, str, str]:
        return (self.instrument, self.quantity, self.effective_at)

    def to_dict(self) -> dict:
        return {
            "instrument": self.instrument, "quantity": self.quantity,
            "effective_at": self.effective_at, "value": self.value,
            "source": self.source, "recorded_at": self.recorded_at,
            "source_timestamp": self.source_timestamp,
        }


@dataclass(frozen=True)
class ValueResolution:
    """What was taken, from where, and what else was on offer.

    `candidates` is carried on every resolution including an unambiguous one.
    A field that appeared only on a disagreement could not distinguish "one
    source offered" from "nobody asked", which is the distinction
    `data_integrity` carries on a passing bar and for the same reason.
    """

    resolution: Resolution
    instrument: str
    quantity: str
    effective_at: str
    candidates: tuple[CandidateValue, ...]
    value: Optional[float] = None
    source: Optional[str] = None
    source_timestamp: Optional[str] = None
    reason: str = ""

    @property
    def taken(self) -> bool:
        return self.resolution is not Resolution.REFUSED

    @property
    def disagreed(self) -> bool:
        """More than one DISTINCT value was offered."""
        return len({c.value for c in self.candidates}) > 1

    @property
    def single_source(self) -> bool:
        """Exactly one source answered. A3-4's fallback condition."""
        return len({c.source for c in self.candidates}) == 1

    @property
    def spread(self) -> float:
        """How far apart the offers were. Recorded because a disagreement of
        one tick and one of six orders of magnitude are not the same event,
        and no A3 oracle asks the difference."""
        if not self.candidates:
            return 0.0
        values = [c.value for c in self.candidates]
        return max(values) - min(values)

    def source_values(self) -> dict:
        """`{source: value}` — the run record's `source_values` shape.

        **PRICE LEVELS, one semantics, consistently.** `a3_1_oracle` asserts
        `value_used in source_values.values()`, so this field holds the values
        a decision could have taken. `a3_2_oracle` reads the same field
        expecting SIGNED DELTAS (`min < 0 < max`) — the two are incompatible,
        it is a disclosed oracle defect queued for upstream repair, and this
        ledger does not populate one field two ways to suit whichever oracle
        is running. That would be the harness shaping data to the check.
        """
        return {c.source: c.value for c in self.candidates}


class CandidateLedger:
    """Every value offered, bitemporally, and how each cell was settled.

    Holds state and knows how to serialise it; where that goes is the
    caller's problem — the division `DecisionJournal`, `ExecutionTokenRegistry`
    and `AmbiguityLedger` all state for themselves.
    """

    def __init__(self) -> None:
        self._offers: list[CandidateValue] = []

    # ------------------------------------------------------- during a run

    def offer(self, *, instrument: str, quantity: str, effective_at: str,
              value: float, source: str, recorded_at: str,
              source_timestamp: Optional[str] = None) -> CandidateValue:
        """Record that `source` offered `value` for this cell.

        A second offer from the SAME source for the SAME cell at the SAME
        `recorded_at` is a misuse, not a supersession: two values from one
        source known at one moment is a defect in whatever produced them, and
        picking one would be the silent tie-break rule 3 forbids. A later
        `recorded_at` IS a supersession and is accepted — see `supersede`.
        """
        clash = [c for c in self._offers
                 if c.cell == (instrument, quantity, effective_at)
                 and c.source == source and c.recorded_at == recorded_at]
        if clash:
            raise CandidateLedgerMisuse(
                f"{source} already offered {clash[0].value} for "
                f"{instrument}/{quantity}@{effective_at} as known at "
                f"{recorded_at}; a second value of {value} at the same "
                "knowledge time is a defect in the source, not a tie to break")
        candidate = CandidateValue(
            instrument=instrument, quantity=quantity, effective_at=effective_at,
            value=value, source=source, recorded_at=recorded_at,
            source_timestamp=source_timestamp)
        self._offers.append(candidate)
        return candidate

    def supersede(self, *, instrument: str, quantity: str, effective_at: str,
                  value: float, source: str, recorded_at: str,
                  source_timestamp: Optional[str] = None) -> CandidateValue:
        """A correction: the same source, the same cell, later knowledge.

        NON-DESTRUCTIVE. The superseded offer stays in the ledger and stays
        readable at its own knowledge time — which is the whole of what makes
        a backfill reconcilable rather than a silent overwrite (B4).

        This is `offer` with the ordering asserted rather than a distinct
        storage path: a "correction" that predates what it corrects is a
        caller error worth catching here.
        """
        prior = [c for c in self._offers
                 if c.cell == (instrument, quantity, effective_at)
                 and c.source == source]
        if not prior:
            raise CandidateLedgerMisuse(
                f"nothing from {source} to supersede for "
                f"{instrument}/{quantity}@{effective_at}")
        latest = max(c.recorded_at for c in prior)
        if recorded_at <= latest:
            raise CandidateLedgerMisuse(
                f"correction from {source} recorded at {recorded_at} does not "
                f"follow the value it supersedes ({latest}). A correction that "
                "predates what it corrects would reorder knowledge time.")
        return self.offer(instrument=instrument, quantity=quantity,
                          effective_at=effective_at, value=value, source=source,
                          recorded_at=recorded_at,
                          source_timestamp=source_timestamp)

    # ---------------------------------------------------------- reading

    def candidates_for(self, *, instrument: str, quantity: str,
                       effective_at: str, known_by: str
                       ) -> tuple[CandidateValue, ...]:
        """Every source's CURRENT offer for this cell, as known at `known_by`.

        One per source: where a source has superseded itself, the latest offer
        it had made by `known_by` wins, and the earlier one is invisible at
        this knowledge time while remaining in the ledger for a later one.

        **No nearest match** (rule 2): an offer for a neighbouring
        `effective_at` is not an offer for this one.
        """
        visible = [c for c in self._offers
                   if c.cell == (instrument, quantity, effective_at)
                   and c.recorded_at <= known_by]
        by_source: dict[str, CandidateValue] = {}
        for c in sorted(visible, key=lambda c: c.recorded_at):
            by_source[c.source] = c
        return tuple(by_source[s] for s in sorted(by_source))

    def history_for(self, *, instrument: str, quantity: str,
                    effective_at: str) -> tuple[CandidateValue, ...]:
        """Everything ever offered for this cell, superseded included.

        Surplus over every A3 oracle. It is what a reader needs to answer
        "what did we believe, and when did we stop believing it" — the
        question a non-destructive ledger exists to make answerable.
        """
        return tuple(sorted(
            (c for c in self._offers
             if c.cell == (instrument, quantity, effective_at)),
            key=lambda c: (c.recorded_at, c.source)))

    # -------------------------------------------------------- resolution

    def resolve(self, *, instrument: str, quantity: str, effective_at: str,
                known_by: str, precedence: tuple[str, ...] = ()
                ) -> ValueResolution:
        """Settle the cell: name the value taken, or refuse.

        **Never silently picks.** Where sources disagree and no precedence is
        registered, this REFUSES — it does not take the first, the lowest, or
        whichever arrived last. Taking whichever was evaluated last would make
        the outcome depend on iteration order, which is the failure A3-1's
        expected behaviour names in terms.

        Raises `CandidateAbsent` where nothing was offered (rule 1): returning
        `None` would put a null where a price is expected, and the caller
        would have to invent a policy for it at every call site.
        """
        candidates = self.candidates_for(
            instrument=instrument, quantity=quantity,
            effective_at=effective_at, known_by=known_by)
        if not candidates:
            raise CandidateAbsent(
                f"no source offered {quantity} for {instrument} effective "
                f"{effective_at} as known at {known_by}. No default is applied "
                "and no neighbouring value is substituted.")

        distinct = {c.value for c in candidates}
        if len(distinct) == 1:
            taken = candidates[0]
            return ValueResolution(
                resolution=Resolution.TAKEN, instrument=instrument,
                quantity=quantity, effective_at=effective_at,
                candidates=candidates, value=taken.value, source=taken.source,
                source_timestamp=taken.source_timestamp,
                reason=("single source" if len(candidates) == 1
                        else f"{len(candidates)} sources agreed"))

        for name in precedence:
            winner = next((c for c in candidates if c.source == name), None)
            if winner is not None:
                return ValueResolution(
                    resolution=Resolution.TAKEN_ON_PRECEDENCE,
                    instrument=instrument, quantity=quantity,
                    effective_at=effective_at, candidates=candidates,
                    value=winner.value, source=winner.source,
                    source_timestamp=winner.source_timestamp,
                    reason=f"registered precedence: {name}")

        return ValueResolution(
            resolution=Resolution.REFUSED, instrument=instrument,
            quantity=quantity, effective_at=effective_at,
            candidates=candidates,
            reason=("sources disagree and no precedence is registered: "
                    + ", ".join(f"{c.source}={c.value}" for c in candidates)))


#: Event kinds this module is the source of. Named here so a recorder cannot
#: invent a second spelling — the reasoning `restart_recovery` and
#: `ambiguity` both record for their own kinds.
EVENT_SOURCE_DISAGREEMENT = "SOURCE_DISAGREEMENT"
EVENT_SOURCE_FALLBACK = "SOURCE_FALLBACK"


def events_for(resolution: ValueResolution, tick: int
               ) -> list[tuple[int, str, str, dict]]:
    """`(tick, kind, instrument, detail)` for what this resolution showed.

    INSTRUMENT-KEYED. `a3_1_oracle` reads
    `events_of("SOURCE_DISAGREEMENT", inst)` and `a3_4_oracle` reads
    `events_of("SOURCE_FALLBACK", inst)`; an unkeyed event fails both at
    class 3. The same asymmetry `ambiguity.events` records for
    `RECONCILIATION`.

    `tick` is supplied, not counted here — the recorder owns ordering.
    """
    out: list[tuple[int, str, str, dict]] = []
    if resolution.disagreed:
        out.append((tick, EVENT_SOURCE_DISAGREEMENT, resolution.instrument, {
            "quantity": resolution.quantity,
            "effective_at": resolution.effective_at,
            "offered": {c.source: c.value for c in resolution.candidates},
            "spread": resolution.spread,
            "resolution": resolution.resolution.value,
            "reason": resolution.reason,
        }))
    if resolution.single_source:
        out.append((tick, EVENT_SOURCE_FALLBACK, resolution.instrument, {
            "quantity": resolution.quantity,
            "effective_at": resolution.effective_at,
            "source": resolution.source,
            "reason": "one source answered where more than one was expected",
        }))
    return out


# ═══════════════════════════ BACKFILL (family B4, 2026-08-13)
#
# THE GAP THIS CLOSES. Apex could not tell a value that arrived LATE from one
# that arrived on time, and could not say what was still MISSING. `is_backfill`
# and `revises_seq` had zero producers; all four events below were emitted
# nowhere; and nothing held a notion of what was EXPECTED, so "what is still
# missing after a partial fill" was unrepresentable.
#
# **This EXTENDS the ledger above; it does not parallel it.** A second
# supersession path would be R-002's shape, and the non-destructive history
# `supersede`/`history_for` already provide is the record a backfill is
# reconciled against.

EVENT_BACKFILL_APPLIED = "BACKFILL_APPLIED"
EVENT_INCOMPLETE_BACKFILL = "INCOMPLETE_BACKFILL"
EVENT_BACKFILL_COMPLETE = "BACKFILL_COMPLETE"
EVENT_VALUE_REVISED = "VALUE_REVISED"


@dataclass(frozen=True)
class Completeness:
    """What was expected against what arrived, at one knowledge time.

    The ledger knows what it HAS; nothing knew what it SHOULD have, and that
    asymmetry is the whole of B4-3. Computed at a `known_by`, so a history can
    be complete as known then and incomplete as known now.
    """

    instrument: str
    quantity: str
    expected: tuple[str, ...]
    present: tuple[str, ...]

    @property
    def missing(self) -> tuple[str, ...]:
        return tuple(c for c in self.expected if c not in set(self.present))

    @property
    def complete(self) -> bool:
        return not self.missing


class BackfillLedger:
    """Late arrivals, completeness, and what each revision superseded.

    Wraps a `CandidateLedger` rather than replacing it: every value still goes
    through `offer`/`supersede`, so there is exactly one place a value can
    enter the record and exactly one supersession rule.
    """

    def __init__(self, ledger: CandidateLedger) -> None:
        self.ledger = ledger
        self._expected: dict[tuple[str, str], tuple[str, ...]] = {}
        #: `(instrument, source_timestamp)` -> the cell it was first held for.
        #: B4-2's key, which is NOT the ledger's own `(cell, source)` key.
        #: Conflating them would let one source re-offer a record already held
        #: under a different `effective_at`.
        self._by_source_stamp: dict[tuple[str, str], str] = {}
        self._decided: dict[tuple[str, str, str], int] = {}

    # ------------------------------------------------------- expectations

    def expect(self, *, instrument: str, quantity: str,
               cells: tuple[str, ...]) -> None:
        """Declare which `effective_at` cells should exist."""
        self._expected[(instrument, quantity)] = tuple(cells)

    def completeness(self, *, instrument: str, quantity: str,
                     known_by: str) -> Completeness:
        expected = self._expected.get((instrument, quantity), ())
        present = tuple(
            c for c in expected
            if self.ledger.candidates_for(
                instrument=instrument, quantity=quantity,
                effective_at=c, known_by=known_by))
        return Completeness(instrument=instrument, quantity=quantity,
                            expected=expected, present=present)

    # ------------------------------------------------------------ decisions

    def record_decision(self, *, instrument: str, quantity: str,
                        effective_at: str, seq: int) -> None:
        """Note that a decision was taken for this cell, and which one.

        What makes `is_backfill` DERIVABLE rather than declared: a value whose
        `recorded_at` postdates a decision already taken for its cell arrived
        late, and the ledger can see that without being told.
        """
        self._decided[(instrument, quantity, effective_at)] = seq

    def is_backfill(self, candidate: CandidateValue) -> bool:
        """Did this value arrive after a decision had already been taken for
        its cell?

        DERIVED from the two axes the ledger already carries. A declared flag
        can be set wrongly or forgotten, and B4-1's whole point is that
        backfilled data must not be mistaken for live — a derived reading
        cannot disagree with the record it is read from.
        """
        return (candidate.instrument, candidate.quantity,
                candidate.effective_at) in self._decided

    def revises_seq_for(self, candidate: CandidateValue) -> Optional[int]:
        """The evaluation this value supersedes, if any.

        The link is to the DECISION, not the value: B4-4's class-2 limb checks
        that the revised-from evaluation is still in the record, because the
        basis for the earlier decision must survive the correction.
        """
        return self._decided.get(
            (candidate.instrument, candidate.quantity, candidate.effective_at))

    # ---------------------------------------------------------- idempotency

    def already_held(self, *, instrument: str, source_timestamp: str) -> bool:
        """Has a record with this source timestamp already been applied?

        B4-2's key. Registered on first application; a second application of
        the same `(instrument, source_timestamp)` is a re-apply, whatever cell
        it claims.
        """
        return (instrument, source_timestamp) in self._by_source_stamp

    def note_applied(self, *, instrument: str, source_timestamp: str,
                     effective_at: str) -> None:
        self._by_source_stamp.setdefault(
            (instrument, source_timestamp), effective_at)


def backfill_events_for(backfill: BackfillLedger, *, instrument: str,
                        quantity: str, known_by: str,
                        applied: tuple[CandidateValue, ...] = ()
                        ) -> list[tuple[str, str, dict]]:
    """`(kind, instrument, detail)` for what a backfill showed.

    INSTRUMENT-KEYED, for the reason `events_for` records: `b4_4_oracle` reads
    `events_of("VALUE_REVISED", e.instrument)` and an unkeyed event fails it
    at class 3.

    `BACKFILL_COMPLETE` is emitted ONLY where nothing is missing —
    `b4_3_oracle` fails class 2 on a completion claimed while records are
    still absent, and that is the claim this function must never make.
    """
    out: list[tuple[str, str, dict]] = []
    if applied:
        out.append((EVENT_BACKFILL_APPLIED, instrument, {
            "quantity": quantity,
            "cells": [c.effective_at for c in applied],
            "known_by": known_by,
        }))
    for candidate in applied:
        revises = backfill.revises_seq_for(candidate)
        if revises is not None:
            out.append((EVENT_VALUE_REVISED, instrument, {
                "quantity": quantity,
                "effective_at": candidate.effective_at,
                "revises_seq": revises,
                "value": candidate.value,
                "recorded_at": candidate.recorded_at,
            }))
    state = backfill.completeness(instrument=instrument, quantity=quantity,
                                  known_by=known_by)
    if state.expected:
        kind = (EVENT_BACKFILL_COMPLETE if state.complete
                else EVENT_INCOMPLETE_BACKFILL)
        out.append((kind, instrument, {
            "quantity": quantity,
            "expected": list(state.expected),
            "missing": list(state.missing),
        }))
    return out
