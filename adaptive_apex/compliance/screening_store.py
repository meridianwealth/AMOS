"""Durable screening records — so an instrument is screened once, not once per strategy.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `EligibilityRegistry` holds its
records in `self._records`, an in-memory dict populated at import by
`build_default_registry()`. Nothing persists a screening. So a screening
performed for one strategy is gone when the process exits, and the next
strategy that wants the same instrument pays the whole cost again — a
per-issuer filing pull and the §4 ratio calculation, repeated for an answer
that has not changed.

**What Apex does today in its absence:** three instruments, hardcoded in
module-level constructor functions. That works at three. It does not work at
the scale the catalogue makes possible, and hardcoding several hundred would
put a screening result in a source file where a code review is the only thing
standing between an edit and a compliance claim.

**THIS IS NOT A SECOND REGISTRY, AND THAT DISTINCTION IS THE WHOLE DESIGN.**
A parallel store of eligibility records beside `eligibility_registry.py` would
be R-002 exactly — two sources of truth for whether an instrument is screened,
drifting apart the first time one is updated alone. This module holds NO
records. It is input/output for the registry that exists: `save()` reads a
registry, `load()` returns one, and the records live in exactly one type
throughout.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**Loading re-validates.** Every record read from disk goes back through
`EligibilityRegistry.register()`, so a hand-edited file cannot inject a record
the registry would have refused — an APPROVED with no ruling authority, a
SCREENED with no source_ref, an expiry preceding its assessment. A store that
merely reconstructed objects would make the file a way around every rule
`register()` enforces, and the file is the easiest surface in the system to
edit.

That property is why `load()` is deliberately slower and louder than a
`pickle` round-trip would be, and why it refuses the whole file rather than
skipping a bad row: a store that silently drops what it cannot parse reports a
smaller universe as though it were the real one.

WHAT THIS DELIBERATELY DOES NOT DO
===================================
**It does not decide expiry.** `EligibilityRegistry.resolve()` owns that, and
it is date-threaded (`as_of` on every lookup) precisely so a screening cannot
answer for a date it was not assessed for. A store that filtered expired
records on load would be deciding a question the registry answers, at a moment
when no `as_of` exists to decide it with — and would make the SAME file mean
different things on different days. Expired records are persisted and
reloaded like any other; `resolve()` reports them EXPIRED when asked about a
date they do not cover.

**It does not stamp its own timestamps.** `saved_on` is supplied by the
caller. No wall clock is read anywhere in this module, per the standing rule.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Optional

from adaptive_apex.compliance.eligibility_registry import (
    CertificationLevel,
    EligibilityRecord,
    EligibilityRegistry,
    Evidence,
    Levels,
    RegistryMisuse,
    Status,
)

#: Bumped when the on-disk shape changes in a way an older reader would
#: misread. A file with an unknown version is refused, never best-effort
#: parsed — `cost_registry`'s no-nearest-match rule applied to a file format.
STORE_VERSION = 1


class ScreeningStoreCorrupt(Exception):
    """The file could not be read as a screening store.

    Distinct from `RegistryMisuse`: that means a record is invalid, this means
    the container is. They are kept apart because they call for different
    work — fixing one record versus distrusting the whole file.
    """


def _record_to_json(r: EligibilityRecord) -> dict:
    return {
        "asset_id": r.asset_id,
        "venue": r.venue,
        "status": r.status.value,
        "evidence": r.evidence.value,
        "levels": asdict(r.levels),
        "assessed_on": r.assessed_on.isoformat(),
        "expires_on": r.expires_on.isoformat(),
        "ruling_authority": r.ruling_authority,
        "source_ref": r.source_ref,
        "certification_level": r.certification_level.value,
        "certification_note": r.certification_note,
        "conditions": list(r.conditions),
        "reason_codes": list(r.reason_codes),
        "notes": r.notes,
    }


def _record_from_json(d: dict, where: str) -> EligibilityRecord:
    try:
        return EligibilityRecord(
            asset_id=d["asset_id"],
            venue=d["venue"],
            status=Status(d["status"]),
            evidence=Evidence(d["evidence"]),
            levels=Levels(**d["levels"]),
            assessed_on=date.fromisoformat(d["assessed_on"]),
            expires_on=date.fromisoformat(d["expires_on"]),
            ruling_authority=d.get("ruling_authority"),
            source_ref=d.get("source_ref"),
            certification_level=CertificationLevel(
                d.get("certification_level", CertificationLevel.INCOMPLETE.value)),
            certification_note=d.get("certification_note"),
            conditions=list(d.get("conditions") or []),
            reason_codes=list(d.get("reason_codes") or []),
            notes=d.get("notes", ""),
        )
    except (KeyError, ValueError, TypeError) as exc:
        raise ScreeningStoreCorrupt(
            f"{where}: could not read record {d.get('asset_id', '<no asset_id>')!r} "
            f"— {type(exc).__name__}: {exc}. The whole file is refused rather "
            "than this row skipped: a store that drops what it cannot parse "
            "reports a smaller universe as though it were the real one."
        ) from exc


def save(registry: EligibilityRegistry, path, *, saved_on: date,
         note: str = "") -> int:
    """Write every record the registry holds. Returns the count written.

    `saved_on` is supplied, never read from a clock — the standing
    determinism rule, and it also makes a save reproducible in a test.
    """
    if not isinstance(saved_on, date):
        raise ValueError("saved_on is required — this module reads no clock")

    # `records` is a copy keyed (asset_id, venue) — sorted so a save is
    # byte-stable for the same registry, which is what lets a diff of this
    # file be read as "what screening changed" rather than as key churn.
    records = [_record_to_json(r)
               for _, r in sorted(registry.records.items())]
    payload = {
        "store_version": STORE_VERSION,
        "saved_on": saved_on.isoformat(),
        "record_count": len(records),
        "note": note,
        "records": records,
    }
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return len(records)


def load(path, *, traded_universe: Optional[frozenset] = None
         ) -> EligibilityRegistry:
    """Rebuild a registry from disk, re-validating every record.

    Every row goes through `EligibilityRegistry.register()`, so the file
    cannot carry a record the registry would refuse. See the module note —
    this is the reason the store exists in this shape rather than as a
    serialiser.
    """
    p = Path(path)
    if not p.exists():
        raise ScreeningStoreCorrupt(
            f"{p}: no screening store at this path. Absence of a store is not "
            "an empty universe — it is a missing file, and the two must not "
            "read the same."
        )
    try:
        payload = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ScreeningStoreCorrupt(f"{p}: not valid JSON — {exc}") from exc

    if not isinstance(payload, dict):
        raise ScreeningStoreCorrupt(f"{p}: top level is not an object")

    version = payload.get("store_version")
    if version != STORE_VERSION:
        raise ScreeningStoreCorrupt(
            f"{p}: store_version {version!r}, this reader handles "
            f"{STORE_VERSION}. Refused rather than parsed best-effort — an "
            "older reader guessing at a newer shape is how a screening record "
            "silently changes meaning."
        )

    rows = payload.get("records")
    if not isinstance(rows, list):
        raise ScreeningStoreCorrupt(f"{p}: 'records' is not a list")

    stated = payload.get("record_count")
    if stated != len(rows):
        raise ScreeningStoreCorrupt(
            f"{p}: header states {stated} records, file holds {len(rows)}. A "
            "census that disagrees with what it counts is evidence of neither."
        )

    registry = EligibilityRegistry(traded_universe=traded_universe)
    for row in rows:
        record = _record_from_json(row, str(p))
        try:
            registry.register(record)
        except RegistryMisuse as exc:
            # Deliberately re-raised rather than skipped. A file is the
            # easiest surface in this system to edit, so a record it holds
            # that `register()` refuses is exactly the case this re-validation
            # exists to catch.
            raise ScreeningStoreCorrupt(
                f"{p}: record {record.asset_id!r}@{record.venue!r} was "
                f"refused by the registry on load — {exc}. The store does not "
                "grant what the registry withholds."
            ) from exc
    return registry
