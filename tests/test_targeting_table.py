"""The targeting table's refusals — stage 0 of the prospecting build.

Pins Q5's fail-closed hand-over (only APPROVED rows can exist), Q3's
shadow-first contract (sole_source needs the pre-registered cutover ref),
R1's non-blank provenance, and the screening_store-pattern load checks.
"""

from __future__ import annotations

import json

import pytest

from adaptive_apex.prospecting.targeting_table import (
    TargetingRow,
    TargetingTable,
    TargetingTableMisuse,
    load,
    save,
)


def _row(**over):
    kwargs = dict(
        instrument="BTC-USD",
        venue="kraken",
        patch_id="crypto/majors",
        asset_class="crypto",
        rank_basis="sentinel vol/volume rank 1 of 12, 2026-09-01 tick",
        screen_ref="crypto_screening:BTC-USD:2026-07-30",
        recorded_on="2026-09-01",
    )
    kwargs.update(over)
    return TargetingRow(**kwargs)


def _table(**over):
    kwargs = dict(
        generated_on="2026-09-01",
        ledger_ref="data/prospecting/fabric_ledger.jsonl",
        rows=(_row(),),
    )
    kwargs.update(over)
    return TargetingTable(**kwargs)


def test_only_approved_rows_can_exist_q5_fail_closed():
    for status in ("pending_screen", "rejected_permanent", "rejected_ratio", "LOOK"):
        with pytest.raises(TargetingTableMisuse, match="fail-closed"):
            _row(screen_status=status)


def test_blank_provenance_is_refused_r1():
    for name in ("rank_basis", "screen_ref", "recorded_on"):
        with pytest.raises(TargetingTableMisuse, match=name):
            _row(**{name: "  "})


def test_pinned_without_reason_is_refused():
    with pytest.raises(TargetingTableMisuse, match="P-R29"):
        _row(pinned=True)
    r = _row(pinned=True, pin_reason="Hussain: watch the majors this phase")
    assert r.pin_reason


def test_sole_source_requires_the_preregistered_cutover_ref_q3():
    with pytest.raises(TargetingTableMisuse, match="cutover"):
        _table(mode="sole_source")
    t = _table(mode="sole_source",
               cutover_ref="preregistration:shadow-vs-incumbent:2026-09-01")
    assert t.mode == "sole_source"
    assert _table().mode == "shadow"  # the default is the shadow phase


def test_a_duplicate_instrument_venue_row_is_refused():
    with pytest.raises(TargetingTableMisuse, match="P-R16"):
        _table(rows=(_row(), _row(rank_basis="second membership, same key")))


def test_round_trip_and_the_census_check(tmp_path):
    path = tmp_path / "targeting.json"
    n = save(_table(), path)
    assert n == 1
    loaded = load(path)
    assert loaded.rows[0].instrument == "BTC-USD"
    assert loaded.mode == "shadow"

    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["row_count"] = 5
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(TargetingTableMisuse, match="census"):
        load(path)


def test_loading_revalidates_a_hand_edited_row(tmp_path):
    path = tmp_path / "targeting.json"
    save(_table(), path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["rows"][0]["screen_status"] = "pending_screen"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(TargetingTableMisuse, match="fail-closed"):
        load(path)


def test_a_missing_file_is_not_an_empty_table(tmp_path):
    with pytest.raises(TargetingTableMisuse, match="missing"):
        load(tmp_path / "absent.json")


def test_both_grains_ride_the_same_table(tmp_path):
    """P-R33 hand-over (addendum 179): a row may carry its bucket id and
    k/(k+2) weight so the creation loop can pool by bucket OR take the
    row as a singular instrument; an uncomparable instrument carries
    None — waiting alone, never assumed similar."""
    bucketed = _row(bucket_id="ebkt-001", bucket_weight=0.6)
    alone = _row(instrument="ETH-USD",
                 screen_ref="crypto_screening:ETH-USD:2026-07-30")
    t = _table(rows=(bucketed, alone))
    path = tmp_path / "targeting.json"
    save(t, path)
    loaded = load(path)
    by_inst = {r.instrument: r for r in loaded.rows}
    assert by_inst["BTC-USD"].bucket_id == "ebkt-001"
    assert by_inst["BTC-USD"].bucket_weight == 0.6
    assert by_inst["ETH-USD"].bucket_id is None
