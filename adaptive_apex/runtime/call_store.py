"""The regime call store — every call the estimator made, kept.

R-PS-3 (ratified Hussain, 2026-08-14): *"the call store is built before the
parameter store: the cost registry's anti-gaming protection has two
components, bitemporal resolution and recorded past decisions, and regime has
only the first. It is also RG2-4's blocker."*

Home: `runtime/` per R-PS-2 — `contracts/` holds definitions and no state;
`runtime/` holds stateful services and ledgers. This is a ledger.

FOUR RULINGS, EACH SHAPING ONE PART OF THE FILE
================================================

**1. ONE RECORD, WITH A RESOLVABLE INPUT REFERENCE.** The prefix property adds
no field — it adds a CAPABILITY and one CONSTRAINT: the input reference must
RECONSTRUCT the exact window, not describe it. Stored as prose ("the last 200
daily bars"), anti-gaming still works and the prefix property silently does
not. `InputReference` is therefore a structured, resolvable thing and its
`describe()` is explicitly not the stored form.

**2. WRITE-ONLY FROM THE ESTIMATOR.** The store is read by oracles and audits,
never by `assess()`. A store the estimator both writes and reads is a feedback
path: replaying a prefix would not reproduce the original, because the store
would be part of the estimator's state. Enforced structurally — see
`EstimatorCallWriter`, which HAS no read method rather than having one that
refuses.

**3. APPEND-ONLY, CORRECTION BY SUPERSESSION.** The estate's posture in three
places: §15's immutable raw observations; `CapitalState.observe`'s *"a
correction is a later observation, never an edit to an earlier one"*; and
`CostRegistry` retaining Kraken v1 with `effective_to` closed rather than
overwriting it. `RegimeCall.supersedes` already exists for exactly this.

**4. DIVERGENCE: RAISE IN THE CONFORMANCE CHECK, RECORD IN THE REFIT AUDIT.**
Different questions. In RG2-4 a divergence means the FILTERED mark is false
and is a FAILURE. In a refit audit the divergence IS the evidence being
collected, and crashing would destroy it. One comparison, two dispositions —
`compare()` returns a verdict and the CALLER chooses; the store never decides
which question was being asked.

WHAT THIS STORE CANNOT DO — READ BEFORE RELYING ON IT
======================================================
**It detects that a re-run diverged. It cannot attribute the divergence.**
Without parameter resolution, a post-refit divergence is indistinguishable
between three causes: the refit, a code change, and a data change. The
anti-gaming guarantee COMPLETES AT THE PARAMETER STORE, not here. That
confirms R-PS-3's sequencing rather than undermining it — the store is the
first of two components, and the first alone is not the guarantee.

THE ONE LIVE HAZARD, AND HOW APPEND-ONLY ADDRESSES IT
=======================================================
File mutability between the determinism harness's two runs: R1/R2 hash a
replay's results, and a store written during run 1 that run 2 could observe
would make the two runs differ for a reason having nothing to do with
determinism.

Append-only closes it because **the hazard needs a MUTATION, not a write.**
A record, once appended, is never edited or removed, so any prefix of the
store is stable for all time; two runs over one input append byte-identical
records; and — the load-bearing part — the estimator never READS the store
(ruling 2), so nothing in the decision path can observe what a previous run
appended. A store that were read would reintroduce the hazard even while
append-only, which is why the two rulings are needed together.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Iterable, Mapping, Optional, Sequence

from adaptive_apex.runtime.regime_assess import RegimeCall
from adaptive_apex.governance.locked_append import open_append

#: Bumped when a stored field is added or its meaning changes. A record at an
#: unknown version is refused rather than read best-effort — the sidecar
#: schema's posture, for the same reason.
RECORD_SCHEMA_VERSION = 1

#: Tolerance for the redundant-derived-value integrity check.
#:
#: R1 — BASIS: **the same 1e-9 `RegimeCall` already uses for its sum-to-one
#: invariant**, and deliberately not a new number. The quantities compared are
#: of the same kind — sums and ratios over at most three probabilities — so a
#: second, looser tolerance here would let a round-trip corruption pass a
#: check that construction would have refused.
_DERIVED_TOLERANCE = 1e-9


class CallStoreError(ValueError):
    """Base for refusals from the store."""


class CallRecordMalformed(CallStoreError):
    """A stored record cannot be read as one."""


class CallStoreIntegrityError(CallStoreError):
    """A stored record's derived values disagree with its distribution.

    **THE FREE INTEGRITY CHECK.** Conviction, concentration and margin are
    stored redundantly alongside the distribution they derive from. They are
    not read back as authority — they are recomputed and compared. A stored
    conviction disagreeing with one recomputed from the stored distribution
    proves the round-trip corrupted something, and it costs nothing to know.
    """


class CallStoreAppendOnly(CallStoreError):
    """An edit or deletion was attempted. Corrections supersede."""


@dataclass(frozen=True)
class InputReference:
    """WHAT THE CALL WAS COMPUTED FROM — resolvable, not descriptive.

    Ruling 1's constraint made structural. `describe()` exists for humans and
    is explicitly NOT the stored form: prose like "the last 200 daily bars"
    leaves anti-gaming working and the prefix property silently broken,
    because a verifier cannot rebuild the window from it.

    Every field here is required for a reason:

    * `series_id` — WHICH series, matching the provenance sidecar's own id, so
      the reference resolves against a file whose interval and completeness
      are declared.
    * `first_ts` / `last_ts` — the window's exact bounds, INCLUSIVE. A count
      alone would not survive a series being appended to; bounds do.
    * `bar_count` — redundant with the bounds, and kept for the same reason
      the derived values are: it is a free check that the window a verifier
      rebuilds is the window that was used.
    * `trusted_bars_at_call` — R-TB-4's count as it stood when the call was
      made. Without it, a later re-fetch that extends the series makes an old
      call's window unreconstructable, and the prefix property fails for a
      reason nobody could diagnose.
    """

    series_id: str
    first_ts: str
    last_ts: str
    bar_count: int
    trusted_bars_at_call: int

    def __post_init__(self) -> None:
        if self.bar_count < 0:
            raise CallRecordMalformed(
                f"bar_count {self.bar_count} is negative")
        if self.bar_count and self.first_ts > self.last_ts:
            raise CallRecordMalformed(
                f"window runs backwards: {self.first_ts} .. {self.last_ts}")

    def describe(self) -> str:
        """For humans. **NOT the stored form** — see the class docstring."""
        return (f"{self.bar_count} bars of {self.series_id} from "
                f"{self.first_ts} to {self.last_ts}")

    def as_dict(self) -> dict:
        return {
            "series_id": self.series_id,
            "first_ts": self.first_ts,
            "last_ts": self.last_ts,
            "bar_count": self.bar_count,
            "trusted_bars_at_call": self.trusted_bars_at_call,
        }

    @classmethod
    def from_dict(cls, raw: Mapping) -> "InputReference":
        try:
            return cls(series_id=str(raw["series_id"]),
                       first_ts=str(raw["first_ts"]),
                       last_ts=str(raw["last_ts"]),
                       bar_count=int(raw["bar_count"]),
                       trusted_bars_at_call=int(raw["trusted_bars_at_call"]))
        except KeyError as exc:
            raise CallRecordMalformed(
                f"input reference omits {exc}. Every field is required: a "
                "reference missing one describes the window instead of "
                "resolving it, which is the failure ruling 1 names.") from None


@dataclass(frozen=True)
class CallRecord:
    """One stored call: the object, plus the three things it cannot supply.

    THE THREE ADDITIONS, each because `RegimeCall` genuinely cannot carry it:

    1. `call_id` — `RegimeCall.supersedes` is typed `Optional[str]`, implying
       IDs that NOTHING GENERATES. Supersession is unusable without them.
    2. `input_reference` — `RegimeCall.provenance` reads
       `f"SVC-024/{type(estimator).__name__}"`, which names the PRODUCER, not
       the INPUT. A producer name cannot reconstruct a window.
    3. `parameter_set_id` — forward to R-PS-1. `model_version` names a MODEL,
       not a FITTED INSTANCE, so two refits of one model version are
       indistinguishable by it. Optional here and required there; recorded as
       the seam rather than left implicit.
    """

    call_id: str
    call: RegimeCall
    input_reference: InputReference
    recorded_at: str
    parameter_set_id: Optional[str] = None
    schema_version: int = RECORD_SCHEMA_VERSION

    @property
    def supersedes(self) -> Optional[str]:
        return self.call.supersedes

    def as_dict(self) -> dict:
        """Serialise. All eight `RegimeCall` fields, plus the derived values
        stored REDUNDANTLY as the free integrity check."""
        c = self.call
        return {
            "schema_version": self.schema_version,
            "call_id": self.call_id,
            "recorded_at": self.recorded_at,
            "parameter_set_id": self.parameter_set_id,
            "input_reference": self.input_reference.as_dict(),
            # ── all eight fields of the call ──
            "distribution": dict(c.distribution),
            "computed_at": c.computed_at,
            "effective_at": c.effective_at,
            "information_set": c.information_set,
            "uncertainty_reason": c.uncertainty_reason,
            "model_version": c.model_version,
            "provenance": c.provenance,
            "supersedes": c.supersedes,
            # ── derived, stored redundantly ON PURPOSE ──
            "derived": {
                "conviction": c.conviction,
                "concentration": c.concentration,
                "margin": c.margin,
                "declared_regime": c.declared_regime,
                "is_uncertain": c.is_uncertain,
            },
        }

    @classmethod
    def from_dict(cls, raw: Mapping) -> "CallRecord":
        """Read a record back, VERIFYING the redundant derived values.

        The derived block is never trusted as authority: the call is rebuilt
        from its distribution and the derived values are RECOMPUTED, then
        compared. Disagreement means the round-trip corrupted something.
        """
        version = raw.get("schema_version")
        if version != RECORD_SCHEMA_VERSION:
            raise CallRecordMalformed(
                f"record declares schema_version {version!r}; this reader "
                f"understands {RECORD_SCHEMA_VERSION}. Refused rather than "
                "read best-effort — a half-understood record reads as present.")

        call = RegimeCall(
            distribution=dict(raw["distribution"]),
            computed_at=str(raw["computed_at"]),
            effective_at=str(raw["effective_at"]),
            information_set=str(raw["information_set"]),
            uncertainty_reason=raw["uncertainty_reason"],
            model_version=str(raw["model_version"]),
            provenance=str(raw["provenance"]),
            supersedes=raw["supersedes"],
        )

        stored = raw.get("derived") or {}
        for name, recomputed in (("conviction", call.conviction),
                                 ("concentration", call.concentration),
                                 ("margin", call.margin)):
            if name not in stored:
                continue
            if not math.isclose(float(stored[name]), recomputed,
                                abs_tol=_DERIVED_TOLERANCE):
                raise CallStoreIntegrityError(
                    f"call {raw.get('call_id')!r}: stored {name} "
                    f"{stored[name]!r} disagrees with {recomputed!r} "
                    "recomputed from the stored distribution. The round-trip "
                    "corrupted something — the distribution, the derivation, "
                    "or the serialisation — and which is not yet known.")
        for name, recomputed in (("declared_regime", call.declared_regime),
                                 ("is_uncertain", call.is_uncertain)):
            if name in stored and stored[name] != recomputed:
                raise CallStoreIntegrityError(
                    f"call {raw.get('call_id')!r}: stored {name} "
                    f"{stored[name]!r} disagrees with {recomputed!r}.")

        return cls(
            call_id=str(raw["call_id"]),
            call=call,
            input_reference=InputReference.from_dict(raw["input_reference"]),
            recorded_at=str(raw["recorded_at"]),
            parameter_set_id=raw.get("parameter_set_id"),
            schema_version=version,
        )


@dataclass(frozen=True)
class Divergence:
    """One comparison's verdict. **The store states it; the caller disposes.**

    Ruling 4: a conformance check RAISES on divergence because it means the
    FILTERED mark is false; a refit audit RECORDS it because the divergence is
    the evidence and crashing would destroy what is being collected. Both call
    `compare()`; neither is built into it.
    """

    call_id: str
    diverged: bool
    fields: tuple = ()
    detail: Mapping = field(default_factory=dict)

    def summary(self) -> str:
        if not self.diverged:
            return f"{self.call_id}: reproduced exactly"
        return (f"{self.call_id}: DIVERGED on {', '.join(self.fields)} — "
                + "; ".join(f"{k}: stored {v[0]!r} vs replayed {v[1]!r}"
                            for k, v in self.detail.items()))

    def raise_if_diverged(self) -> "Divergence":
        """The conformance-check disposition (RG2-4)."""
        if self.diverged:
            raise CallStoreIntegrityError(
                self.summary() + ". A replayed call that does not reproduce "
                "the stored one means the stored call's FILTERED mark is "
                "false: it used information the replay does not have.")
        return self


class RegimeCallStore:
    """Append-only ledger of regime calls, backed by JSONL.

    Reading is for ORACLES AND AUDITS. The estimator writes through
    `EstimatorCallWriter` and has no path to any method here.
    """

    def __init__(self, path=None):
        #: `None` keeps the ledger in memory — used by tests and by callers
        #: that want the discipline without a file. Not a silent default: an
        #: in-memory store is stated at construction.
        self.path = Path(path) if path is not None else None
        self._records: list[CallRecord] = []
        if self.path is not None and self.path.exists():
            self._records = list(self._read_file())

    # ── append-only writing ──────────────────────────────────────────────

    def append(self, record: CallRecord) -> CallRecord:
        """Add a record. **Never edits, never removes.**

        A duplicate `call_id` is refused: two records under one id would make
        supersession ambiguous, and the ledger's whole value is that a past
        call resolves to exactly one thing.
        """
        if any(r.call_id == record.call_id for r in self._records):
            raise CallStoreAppendOnly(
                f"call_id {record.call_id!r} is already stored. The store is "
                "append-only and corrections supersede: record the new call "
                "with its own id and `supersedes` pointing at this one, on "
                "§15's model — a correction is a later observation, never an "
                "edit to an earlier one.")
        if record.supersedes and not any(
                r.call_id == record.supersedes for r in self._records):
            raise CallStoreAppendOnly(
                f"call {record.call_id!r} supersedes {record.supersedes!r}, "
                "which is not in the store. A supersession pointing at "
                "nothing is a correction to a call nobody can read.")
        self._records.append(record)
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open_append(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(record.as_dict(), sort_keys=True) + "\n")
        return record

    # ── reading: oracles and audits only ─────────────────────────────────

    def _read_file(self) -> Iterable[CallRecord]:
        with self.path.open("r", encoding="utf-8") as f:
            for number, line in enumerate(f, start=1):
                line = line.strip()
                if not line:
                    continue
                try:
                    raw = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise CallRecordMalformed(
                        f"{self.path}: line {number} is not readable JSON "
                        f"({exc}). Refused rather than skipped — a skipped "
                        "record is a call that silently never happened."
                    ) from None
                yield CallRecord.from_dict(raw)

    def __len__(self) -> int:
        return len(self._records)

    def __iter__(self):
        return iter(self._records)

    def all_records(self) -> tuple:
        return tuple(self._records)

    def get(self, call_id: str) -> Optional[CallRecord]:
        for record in self._records:
            if record.call_id == call_id:
                return record
        return None

    def superseded_ids(self) -> frozenset:
        return frozenset(r.supersedes for r in self._records if r.supersedes)

    def current_records(self) -> tuple:
        """Records nothing later supersedes.

        The superseded ones are NOT removed — they remain readable at their
        own identity, which is the whole point of correction-by-supersession
        and mirrors `CostRegistry` retaining Kraken v1.
        """
        superseded = self.superseded_ids()
        return tuple(r for r in self._records if r.call_id not in superseded)

    # ── comparison: one implementation, two dispositions ─────────────────

    _COMPARED = ("distribution", "computed_at", "effective_at",
                 "information_set", "uncertainty_reason", "model_version")

    def compare(self, call_id: str, replayed: RegimeCall) -> Divergence:
        """Compare a stored call with a replayed one. **Never raises on a
        divergence** — it returns the verdict, and the caller disposes.

        `provenance` and `supersedes` are excluded from the comparison: the
        first names the producer and the second is a ledger relationship;
        neither is part of what the estimator computed.
        """
        stored = self.get(call_id)
        if stored is None:
            raise CallStoreError(
                f"no stored call {call_id!r} to compare against")

        diverged, detail = [], {}
        for name in self._COMPARED:
            was = getattr(stored.call, name)
            now = getattr(replayed, name)
            if name == "distribution":
                was, now = dict(was), dict(now)
            if was != now:
                diverged.append(name)
                detail[name] = (was, now)
        return Divergence(call_id=call_id, diverged=bool(diverged),
                          fields=tuple(diverged), detail=detail)


class EstimatorCallWriter:
    """The estimator's ONLY handle on the store. **Write-only, structurally.**

    Ruling 2 is enforced by ABSENCE, not by refusal: this class has no read
    method to call. A `read()` that raised would still be a read path in the
    type, and something would eventually catch the exception and carry on.

    Why it matters, stated once: a store the estimator both writes and reads
    is a feedback path. Replaying a prefix would not reproduce the original,
    because the store would be part of the estimator's state — and the prefix
    property, which RG2-4 exists to test, would be untestable in principle
    rather than merely unimplemented.
    """

    __slots__ = ("_store", "_prefix", "_n")

    def __init__(self, store: RegimeCallStore, *, id_prefix: str = "call"):
        self._store = store
        self._prefix = id_prefix
        self._n = len(store)

    def record(self, call: RegimeCall, *, input_reference: InputReference,
               recorded_at: str, parameter_set_id: Optional[str] = None,
               call_id: Optional[str] = None) -> str:
        """Append one call and return its id.

        `recorded_at` is THREADED, never read from a clock — the estate's rule
        for every time value on a decision path, and the reason `computed_at`
        is threaded through `assess()` (R-EST-2).

        Ids are generated from a counter, not from a hash of the call or a
        random source: two identical calls at different moments are different
        events and must not collide, and an unseeded random id would break the
        determinism harness.
        """
        self._n += 1
        generated = call_id or f"{self._prefix}-{self._n:06d}"
        self._store.append(CallRecord(
            call_id=generated, call=call, input_reference=input_reference,
            recorded_at=recorded_at, parameter_set_id=parameter_set_id))
        return generated
