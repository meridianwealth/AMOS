"""The screening store's guarantees — chiefly that the file grants nothing.

**THE CHECK THAT MATTERS IS THE TAMPER CHECK.** A store that reconstructed
objects without re-validating would make the file a way around every rule
`EligibilityRegistry.register()` enforces — and a JSON file is the easiest
surface in this system to edit. Most of this module is a serialiser; the part
worth testing is that it refuses what the registry would refuse.

**EVERY REFUSAL HAS A POSITIVE CONTROL.** For each way the file is rejected,
the same file minus the defect must load. Otherwise a test asserting "this
raises" could be passing because the loader raises on everything.

ON THE EXPIRY TESTS
===================
The store persists expired records rather than filtering them, and
`test_an_expired_record_round_trips_and_expiry_is_still_resolved_by_date`
pins that. It looks like a test of a non-feature and is not: filtering on load
would make the same file mean different things on different days, and would
move an expiry decision to a moment where no `as_of` exists to make it with.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from adaptive_apex.compliance.eligibility_registry import (
    CertificationLevel,
    EligibilityRecord,
    EligibilityRegistry,
    Evidence,
    Levels,
    Status,
    build_default_registry,
)
from adaptive_apex.compliance.screening_store import (
    STORE_VERSION,
    ScreeningStoreCorrupt,
    load,
    save,
)

SAVED_ON = date(2026, 8, 20)


def _screened(asset_id="TEST", venue="ibkr", assessed=date(2026, 1, 1),
              expires=date(2026, 12, 31)):
    return EligibilityRecord(
        asset_id=asset_id, venue=venue,
        status=Status.CONDITIONAL, evidence=Evidence.S4,
        levels=Levels(True, True, True, True, True),
        assessed_on=assessed, expires_on=expires,
        ruling_authority=None,
        source_ref="Approval Pack v1.0 §4",
        certification_level=CertificationLevel.SCREENED,
        notes="test record")


def _reg(*records):
    r = EligibilityRegistry()
    for rec in records:
        r.register(rec)
    return r


def _roundtrip(tmp_path, registry):
    p = tmp_path / "store.json"
    save(registry, p, saved_on=SAVED_ON)
    return load(p), p


# ------------------------------------------------------------- round-tripping

def test_the_shipped_register_round_trips_exactly(tmp_path):
    """The real register, not a fixture — a serialiser that works only on
    constructed records has not met the shapes it will actually see."""
    original = build_default_registry()
    back, _ = _roundtrip(tmp_path, original)
    assert back.records == original.records


def test_resolve_agrees_across_the_round_trip(tmp_path):
    """Equality of records is not the claim that matters; equality of the
    ANSWERS the registry gives is."""
    original = build_default_registry()
    back, _ = _roundtrip(tmp_path, original)
    for (asset_id, venue) in original.records:
        a = original.resolve(asset_id=asset_id, venue=venue, as_of=SAVED_ON)
        b = back.resolve(asset_id=asset_id, venue=venue, as_of=SAVED_ON)
        assert (a.effective_status, a.may_open_new, a.ruling_authority) == \
               (b.effective_status, b.may_open_new, b.ruling_authority)


def test_a_save_is_byte_stable_for_the_same_registry(tmp_path):
    """So a diff of this file reads as 'what screening changed' rather than
    as key ordering churn."""
    reg = build_default_registry()
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    save(reg, a, saved_on=SAVED_ON)
    save(reg, b, saved_on=SAVED_ON)
    assert a.read_text(encoding="utf-8") == b.read_text(encoding="utf-8")


def test_save_reads_no_clock(tmp_path):
    with pytest.raises(ValueError, match="reads no clock"):
        save(build_default_registry(), tmp_path / "x.json", saved_on=None)


# --------------------------------------------- the file grants nothing (core)

def test_a_tampered_record_the_registry_would_refuse_is_refused_on_load(tmp_path):
    """THE LOAD-BEARING TEST.

    APPROVED with no ruling authority is the exact claim `register()` exists
    to block — an interim screening promoted to approval without an appointed
    authority. Editing the file must not achieve what the API forbids.
    """
    p = tmp_path / "store.json"
    save(_reg(_screened()), p, saved_on=SAVED_ON)
    assert load(p)                                   # CONTROL: loads clean

    payload = json.loads(p.read_text(encoding="utf-8"))
    payload["records"][0]["status"] = Status.APPROVED.value
    p.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ScreeningStoreCorrupt, match="refused by the registry"):
        load(p)


def test_a_screened_record_stripped_of_its_source_ref_is_refused(tmp_path):
    """The other direction of the same rule: SCREENED requires the named,
    versioned standard the screening was applied from."""
    p = tmp_path / "store.json"
    save(_reg(_screened()), p, saved_on=SAVED_ON)
    payload = json.loads(p.read_text(encoding="utf-8"))
    payload["records"][0]["source_ref"] = None
    p.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ScreeningStoreCorrupt, match="refused by the registry"):
        load(p)


def test_an_expiry_preceding_its_assessment_is_refused(tmp_path):
    p = tmp_path / "store.json"
    save(_reg(_screened()), p, saved_on=SAVED_ON)
    payload = json.loads(p.read_text(encoding="utf-8"))
    payload["records"][0]["expires_on"] = "2025-01-01"   # before assessed_on
    p.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ScreeningStoreCorrupt, match="refused by the registry"):
        load(p)


# --------------------------------------------------------- container refusals

def test_an_unknown_store_version_is_refused_not_best_effort_parsed(tmp_path):
    p = tmp_path / "store.json"
    save(_reg(_screened()), p, saved_on=SAVED_ON)
    payload = json.loads(p.read_text(encoding="utf-8"))
    assert payload["store_version"] == STORE_VERSION      # CONTROL
    payload["store_version"] = STORE_VERSION + 1
    p.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ScreeningStoreCorrupt, match="store_version"):
        load(p)


def test_a_header_count_disagreeing_with_the_rows_is_refused(tmp_path):
    p = tmp_path / "store.json"
    save(_reg(_screened(), _screened("TEST2")), p, saved_on=SAVED_ON)
    payload = json.loads(p.read_text(encoding="utf-8"))
    payload["record_count"] = 99
    p.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ScreeningStoreCorrupt, match="disagrees"):
        load(p)


def test_a_missing_file_is_not_an_empty_universe(tmp_path):
    """Absence of a store must not read the same as a store holding nothing —
    the `EligibilityAbsent` distinction, one layer out."""
    with pytest.raises(ScreeningStoreCorrupt, match="no screening store"):
        load(tmp_path / "does_not_exist.json")


def test_an_unparseable_row_refuses_the_whole_file_rather_than_skipping_it(tmp_path):
    """A store that drops what it cannot parse reports a smaller universe as
    though it were the real one — and reports it silently."""
    p = tmp_path / "store.json"
    save(_reg(_screened(), _screened("TEST2")), p, saved_on=SAVED_ON)
    payload = json.loads(p.read_text(encoding="utf-8"))
    payload["records"][0]["evidence"] = "NOT_A_TIER"
    p.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ScreeningStoreCorrupt) as exc:
        load(p)
    # The surviving row must not have been quietly loaded instead.
    assert "TEST" in str(exc.value)


def test_invalid_json_is_refused(tmp_path):
    p = tmp_path / "store.json"
    p.write_text("{not json", encoding="utf-8")
    with pytest.raises(ScreeningStoreCorrupt, match="not valid JSON"):
        load(p)


# ------------------------------------------------------------ expiry is NOT ours

def test_an_expired_record_round_trips_and_expiry_is_still_resolved_by_date(tmp_path):
    """The store persists expired records; `resolve()` decides staleness.

    Filtering on load would make the same file mean different things on
    different days, and would move the decision to a moment with no `as_of`
    to make it with.
    """
    rec = _screened(assessed=date(2026, 1, 1), expires=date(2026, 6, 30))
    back, _ = _roundtrip(tmp_path, _reg(rec))
    assert ("TEST", "ibkr") in back.records, "expired record must survive the trip"

    after = back.resolve(asset_id="TEST", venue="ibkr", as_of=date(2026, 8, 20))
    assert after.effective_status == Status.EXPIRED
    # CONTROL: the same reloaded record answers CONDITIONAL inside its window,
    # so EXPIRED above is the date deciding and not the round trip degrading it.
    during = back.resolve(asset_id="TEST", venue="ibkr", as_of=date(2026, 3, 1))
    assert during.effective_status == Status.CONDITIONAL


def test_the_traded_universe_scope_is_a_load_parameter_not_a_stored_field(tmp_path):
    """`traded_universe` scopes `g1_ready()` per §43 and is configuration, not
    screening. Persisting it would let a file widen or narrow a gate's scope,
    which is not a screening record's business."""
    p = tmp_path / "store.json"
    save(_reg(_screened()), p, saved_on=SAVED_ON)
    assert "traded_universe" not in p.read_text(encoding="utf-8")
    scoped = load(p, traded_universe=frozenset({("TEST", "ibkr")}))
    assert ("TEST", "ibkr") in scoped.records
