"""Presence records, Beta odds, and the P-R35 pins — stage 5 of the
outstanding prospecting build.

Pins: the performance-vocabulary refusal in every text field (a P&L number
in a presence record is unconstructable), the three-tier evidence
discipline (fresh attempts cost trial ids; documented presence cites),
the caller-supplied bucket mapping (P-R33 pending — admission is never
invented), and the P-R35 sweep over the EXISTING fabric outputs, closing
finding F2 of the outstanding-order review.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from adaptive_apex.prospecting.presence import (
    PERFORMANCE_TERMS,
    PresenceMisuse,
    PresenceRecord,
    fold_odds,
    load_records,
    save_records,
)

REPO = Path(__file__).resolve().parents[1]


def _record(**over):
    kwargs = dict(
        family="trend", instrument="BTC-USD", present=True,
        n_hits=3, n_attempts=4,
        first_attempt_on="2026-09-02", last_attempt_on="2026-09-02",
        data_snapshot_hash="sha256:abc123", tier="fresh",
        trial_ids=("T-1", "T-2", "T-3", "T-4"),
        statistic_basis="sign predictability at family horizon, "
                        "pre-registered threshold 0.55")
    kwargs.update(over)
    return PresenceRecord(**kwargs)


def test_a_performance_quantity_anywhere_in_the_record_is_unconstructable():
    for text in ("Sharpe 1.2 on the window", "pnl positive", "12% return",
                 "drawdown small", "alpha of 3bps"):
        with pytest.raises(PresenceMisuse, match="P-R35"):
            _record(note=text)
        with pytest.raises(PresenceMisuse, match="P-R35"):
            _record(statistic_basis=text)


def test_presence_language_is_accepted():
    r = _record(note="variance ratio below one at the family horizon")
    assert r.present and r.n_hits == 3


def test_a_fresh_attempt_without_its_trial_id_is_refused():
    with pytest.raises(PresenceMisuse, match="KC4"):
        _record(trial_ids=("T-1",))  # 1 id for 4 attempts


def test_recut_and_documented_tiers_carry_their_own_evidence():
    recut = _record(tier="recut", trial_ids=("ORIG-1",))
    assert recut.tier == "recut"  # cites originals, count not forced
    with pytest.raises(PresenceMisuse, match="citation"):
        _record(tier="documented", trial_ids=())
    doc = _record(tier="documented", trial_ids=(),
                  source_citation="Moskowitz-Ooi-Pedersen 2012, JFE")
    assert doc.source_citation


def test_fold_refuses_to_invent_bucket_admission_p_r33_pending():
    records = [_record(), _record(instrument="ETH-USD", trial_ids=("T-5", "T-6", "T-7", "T-8"))]
    odds = fold_odds(records, bucket_of={("trend", "BTC-USD"): "bucket-1"})
    # ETH has no assignment: skipped, never guessed into a bucket.
    assert set(odds) == {("trend", "bucket-1")}
    o = odds[("trend", "bucket-1")]
    assert o.a == 1.0 + 3 and o.b == 1.0 + 1  # uniform prior + hits/misses
    assert o.mean == pytest.approx(4 / 6)
    assert "P-R33" in o.basis


def test_round_trip_revalidates(tmp_path):
    path = tmp_path / "presence.json"
    save_records([_record()], path)
    assert load_records(path)[0].family == "trend"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["records"][0]["note"] = "Sharpe 2.0"  # hand-edit the defect in
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(PresenceMisuse, match="P-R35"):
        load_records(path)


# --- the P-R35 sweep over the EXISTING build (closes finding F2) ---------

def test_the_live_targeting_table_carries_no_performance_ranking():
    table = json.loads((REPO / "data" / "prospecting" /
                        "targeting_table.json").read_text(encoding="utf-8"))
    for row in table["rows"]:
        assert not PERFORMANCE_TERMS.search(row["rank_basis"]), (
            f"{row['instrument']}: rank_basis ranks by a performance "
            f"metric — P-R35 forbids it: {row['rank_basis']!r}")


def test_the_fabric_ledger_bases_carry_no_performance_ranking():
    from adaptive_apex.prospecting.fabric_ledger import FabricLedger
    path = REPO / "data" / "prospecting" / "fabric_ledger.jsonl"
    for e in FabricLedger.read_all(path):
        assert not PERFORMANCE_TERMS.search(e.ev_basis or ""), (
            f"{e.entry_id}: ev_basis carries a performance metric (P-R35)")


def test_the_index_and_table_types_have_no_performance_fields():
    from adaptive_apex.prospecting.attention_index import IndexValue
    from adaptive_apex.prospecting.targeting_table import TargetingRow
    for cls in (IndexValue, TargetingRow):
        fields = set(cls.__dataclass_fields__)
        assert not {f for f in fields
                    if PERFORMANCE_TERMS.search(f)}, (
            f"{cls.__name__} carries a performance-named field")
