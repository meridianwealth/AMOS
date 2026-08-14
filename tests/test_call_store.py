"""R-PS-3's call store: the four rulings, each with its own tests.

The cost registry's anti-gaming protection has two components — bitemporal
resolution and recorded past decisions — and regime had only the first. This
is the second, and the ledger says plainly what it still cannot do:
**it detects that a re-run diverged; it cannot attribute the divergence.**
"""

from __future__ import annotations

import json

import pytest

from adaptive_apex.runtime.call_store import (
    RECORD_SCHEMA_VERSION,
    CallRecord,
    CallRecordMalformed,
    CallStoreAppendOnly,
    CallStoreIntegrityError,
    EstimatorCallWriter,
    InputReference,
    RegimeCallStore,
)
from adaptive_apex.runtime.regime_assess import RegimeCall


def _call(**kw) -> RegimeCall:
    base = dict(distribution={"RISK_ON_TREND": 0.7, "RISK_OFF_TREND": 0.3},
                computed_at="2026-05-21T00:00:00+00:00",
                effective_at="2026-05-21T00:00:00+00:00")
    base.update(kw)
    return RegimeCall(**base)


def _ref(**kw) -> InputReference:
    base = dict(series_id="BTCUSDT_BINANCE_1D", first_ts="2023-01-01T00:00:00+00:00",
                last_ts="2026-05-21T00:00:00+00:00", bar_count=1237,
                trusted_bars_at_call=1237)
    base.update(kw)
    return InputReference(**base)


def _record(call_id="call-000001", **kw) -> CallRecord:
    base = dict(call_id=call_id, call=_call(), input_reference=_ref(),
                recorded_at="2026-05-21T00:01:00+00:00")
    base.update(kw)
    return CallRecord(**base)


# ═══════════════ RULING 1 — one record, with a RESOLVABLE input reference


def test_the_input_reference_resolves_the_window_rather_than_describing_it():
    """**THE PREFIX PROPERTY'S CONSTRAINT.** Stored as prose ("the last 200
    daily bars") anti-gaming still works and the prefix property silently does
    not — a verifier cannot rebuild the window from prose.
    """
    ref = _ref()
    stored = ref.as_dict()

    # Everything needed to REBUILD the window is present and structured.
    assert stored["series_id"] == "BTCUSDT_BINANCE_1D"
    assert stored["first_ts"] and stored["last_ts"]
    assert stored["bar_count"] == 1237
    assert stored["trusted_bars_at_call"] == 1237
    assert InputReference.from_dict(stored) == ref

    # And the prose form exists but is NOT what is stored.
    assert "1237 bars" in ref.describe()
    assert ref.describe() not in json.dumps(stored)


def test_the_reference_records_the_trusted_count_as_it_stood():
    """R-TB-4's count travels with the call.

    Without it, a later re-fetch extending the series makes an old call's
    window unreconstructable — and the prefix property would fail for a reason
    nobody could diagnose.
    """
    assert "trusted_bars_at_call" in _ref().as_dict()
    with pytest.raises(CallRecordMalformed, match="omits"):
        InputReference.from_dict({"series_id": "X", "first_ts": "a",
                                  "last_ts": "b", "bar_count": 1})


def test_a_reference_that_runs_backwards_is_refused():
    with pytest.raises(CallRecordMalformed, match="backwards"):
        _ref(first_ts="2026-05-21T00:00:00+00:00",
             last_ts="2023-01-01T00:00:00+00:00")


def test_the_record_carries_all_eight_call_fields():
    """Nothing about the call is lost, so the stored record can stand in for
    it in an audit."""
    stored = _record().as_dict()
    for name in ("distribution", "computed_at", "effective_at",
                 "information_set", "uncertainty_reason", "model_version",
                 "provenance", "supersedes"):
        assert name in stored, name


def test_the_three_additions_are_present_and_each_is_needed():
    """`RegimeCall` genuinely cannot supply these three."""
    stored = _record().as_dict()
    assert stored["call_id"]                      # supersedes implies IDs
    assert stored["input_reference"]              # provenance names the producer
    assert "parameter_set_id" in stored           # forward to R-PS-1


def test_the_parameter_set_id_is_optional_here_and_is_the_seam_to_r_ps_1():
    """`model_version` names a MODEL, not a FITTED INSTANCE, so two refits of
    one version are indistinguishable by it. Optional here, required there."""
    assert _record().parameter_set_id is None
    assert _record(parameter_set_id="ps-7").parameter_set_id == "ps-7"


# ═══════════════ RULING 2 — write-only from the estimator


def test_the_estimator_writer_has_no_read_path_at_all():
    """**ENFORCED BY ABSENCE, NOT BY REFUSAL.**

    A `read()` that raised would still be a read path in the type, and
    something would eventually catch the exception and carry on. There is no
    method to call.
    """
    store = RegimeCallStore()
    writer = EstimatorCallWriter(store)

    public = {name for name in dir(writer) if not name.startswith("_")}
    assert public == {"record"}

    for forbidden in ("get", "all_records", "compare", "current_records",
                      "read", "__iter__", "__len__"):
        assert not hasattr(writer, forbidden), forbidden

    # __slots__ means a read handle cannot even be attached afterwards.
    with pytest.raises(AttributeError):
        writer.store = store


def test_the_writer_records_and_returns_an_id():
    store = RegimeCallStore()
    writer = EstimatorCallWriter(store)

    first = writer.record(_call(), input_reference=_ref(), recorded_at="T1")
    second = writer.record(_call(computed_at="T2", effective_at="T2"),
                           input_reference=_ref(), recorded_at="T2")

    assert first != second
    assert len(store) == 2
    assert store.get(first).call.computed_at.startswith("2026-05-21")


def test_ids_are_counter_derived_not_random_or_content_hashed():
    """Two identical calls at different moments are DIFFERENT EVENTS and must
    not collide; an unseeded random id would break the determinism harness."""
    store = RegimeCallStore()
    writer = EstimatorCallWriter(store)
    a = writer.record(_call(), input_reference=_ref(), recorded_at="T1")
    b = writer.record(_call(), input_reference=_ref(), recorded_at="T2")

    assert a != b
    assert (a, b) == ("call-000001", "call-000002")


def test_recorded_at_is_threaded_and_required():
    """Never read from a clock — the estate's rule for every time value on a
    decision path, and the reason `computed_at` is threaded (R-EST-2)."""
    writer = EstimatorCallWriter(RegimeCallStore())
    with pytest.raises(TypeError, match="recorded_at"):
        writer.record(_call(), input_reference=_ref())


# ═══════════════ RULING 3 — append-only, correction by supersession


def test_a_duplicate_call_id_is_refused():
    store = RegimeCallStore()
    store.append(_record())
    with pytest.raises(CallStoreAppendOnly, match="append-only"):
        store.append(_record())


def test_a_correction_supersedes_and_the_original_stays_readable():
    """§15's posture, and `CostRegistry` retaining Kraken v1 with
    `effective_to` closed rather than overwriting it."""
    store = RegimeCallStore()
    store.append(_record("call-1"))
    store.append(_record("call-2", call=_call(supersedes="call-1")))

    assert len(store) == 2
    assert store.get("call-1") is not None          # still readable
    assert store.superseded_ids() == frozenset({"call-1"})
    assert [r.call_id for r in store.current_records()] == ["call-2"]


def test_a_supersession_pointing_at_nothing_is_refused():
    store = RegimeCallStore()
    with pytest.raises(CallStoreAppendOnly, match="not in the store"):
        store.append(_record("call-2", call=_call(supersedes="call-absent")))


def test_the_file_is_only_ever_appended_to(tmp_path):
    """**THE LIVE HAZARD.** File mutability between the determinism harness's
    two runs is closed because the hazard needs a MUTATION, not a write: any
    prefix of the store is stable for all time.
    """
    path = tmp_path / "calls.jsonl"
    store = RegimeCallStore(path)
    store.append(_record("call-1"))
    after_first = path.read_text(encoding="utf-8")

    store.append(_record("call-2", call=_call(supersedes="call-1")))
    after_second = path.read_text(encoding="utf-8")

    assert after_second.startswith(after_first), (
        "the first record's bytes changed — the ledger was mutated, not "
        "appended to")
    assert len(after_second.splitlines()) == 2


def test_a_reopened_store_reads_what_was_appended(tmp_path):
    path = tmp_path / "calls.jsonl"
    RegimeCallStore(path).append(_record("call-1"))
    reopened = RegimeCallStore(path)
    assert len(reopened) == 1
    assert reopened.get("call-1").input_reference == _ref()


# ═══════════════ the redundant derived values — a free integrity check


def test_the_derived_values_are_stored_redundantly():
    stored = _record().as_dict()["derived"]
    for name in ("conviction", "concentration", "margin", "declared_regime",
                 "is_uncertain"):
        assert name in stored, name


def test_a_corrupted_derived_value_is_caught_on_read():
    """**THE FREE CHECK EARNING ITS KEEP.** A stored conviction disagreeing
    with one recomputed from the stored distribution proves the round-trip
    corrupted something."""
    raw = _record().as_dict()
    raw["derived"]["conviction"] = raw["derived"]["conviction"] + 0.25

    with pytest.raises(CallStoreIntegrityError, match="conviction"):
        CallRecord.from_dict(raw)


def test_a_corrupted_distribution_is_caught_by_the_same_check():
    """The check works in the other direction too: corrupt the distribution
    and the stored derived values no longer match it."""
    raw = _record().as_dict()
    raw["distribution"] = {"RISK_ON_TREND": 0.55, "RISK_OFF_TREND": 0.45}

    with pytest.raises(CallStoreIntegrityError):
        CallRecord.from_dict(raw)


def test_an_intact_record_round_trips_exactly():
    """The negative control: the integrity check must not fire on good data,
    or it would be muted."""
    original = _record()
    restored = CallRecord.from_dict(original.as_dict())

    assert restored.call_id == original.call_id
    assert dict(restored.call.distribution) == dict(original.call.distribution)
    assert restored.call.conviction == original.call.conviction
    assert restored.input_reference == original.input_reference


def test_an_unknown_record_schema_version_is_refused():
    raw = _record().as_dict()
    raw["schema_version"] = RECORD_SCHEMA_VERSION + 99
    with pytest.raises(CallRecordMalformed, match="schema_version"):
        CallRecord.from_dict(raw)


def test_an_unreadable_line_is_refused_not_skipped(tmp_path):
    """A skipped record is a call that silently never happened."""
    path = tmp_path / "calls.jsonl"
    path.write_text('{"not": "a record"\n', encoding="utf-8")
    with pytest.raises(CallRecordMalformed, match="line 1"):
        RegimeCallStore(path)


# ═══════════════ RULING 4 — raise in conformance, record in audit


def test_compare_returns_a_verdict_and_never_raises_on_divergence():
    """**ONE COMPARISON, TWO DISPOSITIONS.** The store states the verdict; the
    caller chooses. It never decides which question was being asked."""
    store = RegimeCallStore()
    store.append(_record("call-1"))

    same = store.compare("call-1", _call())
    assert not same.diverged
    assert "reproduced exactly" in same.summary()

    different = store.compare("call-1", _call(
        distribution={"RISK_ON_TREND": 0.6, "RISK_OFF_TREND": 0.4}))
    assert different.diverged                      # returned, not raised
    assert different.fields == ("distribution",)
    assert "DIVERGED" in different.summary()


def test_the_conformance_disposition_raises():
    """RG2-4: a divergence means the FILTERED mark is false, and that is a
    failure."""
    store = RegimeCallStore()
    store.append(_record("call-1"))
    verdict = store.compare("call-1", _call(computed_at="LATER"))

    with pytest.raises(CallStoreIntegrityError, match="FILTERED mark is"):
        verdict.raise_if_diverged()


def test_the_audit_disposition_collects_rather_than_crashing():
    """In a refit audit the divergence IS the evidence, and crashing would
    destroy what is being collected."""
    store = RegimeCallStore()
    for i in range(3):
        store.append(_record(f"call-{i}", call=_call(computed_at=f"T{i}",
                                                     effective_at=f"T{i}")))

    collected = [store.compare(f"call-{i}", _call(computed_at="REFIT",
                                                  effective_at=f"T{i}"))
                 for i in range(3)]

    assert len(collected) == 3                     # nothing crashed
    assert all(v.diverged for v in collected)
    assert all("computed_at" in v.fields for v in collected)


def test_a_reproduced_call_passes_the_conformance_disposition():
    """The negative control for the raise: it must not fire on a match."""
    store = RegimeCallStore()
    store.append(_record("call-1"))
    assert store.compare("call-1", _call()).raise_if_diverged() is not None


def test_provenance_and_supersedes_are_excluded_from_the_comparison():
    """`provenance` names the producer and `supersedes` is a ledger
    relationship; neither is part of what the estimator computed."""
    store = RegimeCallStore()
    store.append(_record("call-1", call=_call(provenance="SVC-024/A")))

    verdict = store.compare("call-1", _call(provenance="SVC-024/B"))
    assert not verdict.diverged


# ═══════════════ what the store CANNOT do — pinned so it is not overclaimed


def test_the_store_detects_divergence_but_cannot_attribute_it():
    """**STATED PLAINLY, AND PINNED.**

    Without parameter resolution, a post-refit divergence is
    indistinguishable between three causes: the refit, a code change, and a
    data change. The anti-gaming guarantee COMPLETES AT THE PARAMETER STORE,
    not here — which confirms R-PS-3's sequencing rather than undermining it.

    This test should be revisited when the parameter store lands: at that
    point a divergence with an unchanged `parameter_set_id` rules out the
    refit, which is the attribution this cannot make today.
    """
    store = RegimeCallStore()
    store.append(_record("call-1"))
    verdict = store.compare("call-1", _call(
        distribution={"RISK_ON_TREND": 0.6, "RISK_OFF_TREND": 0.4}))

    assert verdict.diverged
    # The verdict says WHAT differs. It says nothing about WHY, and there is
    # no field on it that could — deliberately, rather than by omission.
    assert verdict.fields == ("distribution",)
    assert not hasattr(verdict, "cause")
    assert not hasattr(verdict, "attributed_to")
    # And with no parameter_set_id stored, a refit cannot even be ruled out.
    assert store.get("call-1").parameter_set_id is None
