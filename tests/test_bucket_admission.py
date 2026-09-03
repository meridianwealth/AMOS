"""P-R33 bucket admission — each ratified bracket pinned (addendum 176).

Pins: decisive posteriors (undecided excluded, never rounded), exact-match
admission with no tolerance parameter in the signature, the 2-family
uncomparable floor, k/(k+2) membership weights, R-CL-26 decay zeroing,
class-marker exclusion, weighted odds pooling, and the versioned store.
"""

from __future__ import annotations

import inspect

import pytest

from adaptive_apex.prospecting.bucket_admission import (
    AdmissionMisuse,
    BucketCut,
    bucket_mapping_for_odds,
    cut_buckets,
    decisive_profile,
    load as load_cut,
    profiles_from_records,
    save as save_cut,
)
from adaptive_apex.prospecting.presence import PresenceRecord, fold_odds


def _rec(instrument, family, hits, attempts):
    return PresenceRecord(
        family=family, instrument=instrument, present=hits > 0,
        n_hits=hits, n_attempts=attempts,
        first_attempt_on="2026-09-02", last_attempt_on="2026-09-02",
        data_snapshot_hash="sha256:test", tier="recut",
        trial_ids=("orig",),
        statistic_basis="screen-station recut, test fixture")


def test_decisive_needs_the_posterior_not_the_point_estimate():
    # 1 hit of 1 attempt: point estimate 1.0 but posterior mean 2/3 —
    # UNDECIDED, excluded, never rounded (the ruling's words).
    assert decisive_profile({"trend": (1, 1)}) == {}
    # 7/7: posterior 8/9 = 0.89 >= 0.8 — decisively present.
    assert decisive_profile({"trend": (7, 7)}) == {"trend": True}
    # 0/6: posterior 1/8 = 0.125 <= 0.2 — decisively absent.
    assert decisive_profile({"trend": (0, 6)}) == {"trend": False}


def test_exact_match_over_two_decisive_families_admits():
    records = [
        _rec("A", "trend", 7, 7), _rec("A", "value", 0, 6),
        _rec("B", "trend", 9, 9), _rec("B", "value", 0, 8),
        _rec("C", "trend", 0, 6), _rec("C", "value", 0, 6),  # disagrees on trend
    ]
    cut = cut_buckets(records, version="t1", cut_on="2026-09-02")
    assert cut.bucket_of["A"] == cut.bucket_of["B"]
    assert cut.bucket_of["C"] != cut.bucket_of["A"]


def test_below_two_decisive_shared_families_is_uncomparable():
    records = [
        _rec("A", "trend", 7, 7), _rec("A", "value", 0, 6),
        _rec("D", "trend", 7, 7),  # only ONE decisive shared family
    ]
    cut = cut_buckets(records, version="t1", cut_on="2026-09-02")
    assert "D" in cut.uncomparable and "D" not in cut.bucket_of


def test_no_tolerance_parameter_exists_by_construction():
    params = inspect.signature(cut_buckets).parameters
    assert not any("tolerance" in p or "threshold" in p for p in params), (
        "the ruling: no tolerance until one is measured — a parameter "
        "would be a tolerance chosen in advance")


def test_membership_weight_is_k_over_k_plus_2_and_decay_zeroes():
    records = [
        _rec("A", "trend", 7, 7), _rec("A", "value", 0, 6),
        _rec("B", "trend", 9, 9), _rec("B", "value", 0, 8),
        _rec("B", "breakout", 8, 8),
    ]
    cut = cut_buckets(records, version="t1", cut_on="2026-09-02")
    assert cut.membership_weight["A"] == pytest.approx(2 / 4)   # k=2
    assert cut.membership_weight["B"] == pytest.approx(3 / 5)   # k=3
    decayed = cut_buckets(records, version="t2", cut_on="2026-09-02",
                          decayed={"B"})
    assert decayed.membership_weight["B"] == 0.0
    assert "B" in decayed.bucket_of  # in the bucket, pooling nothing


def test_class_markers_seed_odds_not_admission():
    records = [_rec("A", "trend", 7, 7), _rec("A", "value", 0, 6)]
    doc = PresenceRecord(
        family="trend", instrument="class:equity", present=True,
        n_hits=1, n_attempts=1, first_attempt_on="2026-09-02",
        last_attempt_on="2026-09-02",
        data_snapshot_hash="published:x", tier="documented",
        source_citation="Moskowitz-Ooi-Pedersen 2012, JFE",
        statistic_basis="documented presence, test fixture")
    profiles = profiles_from_records(records + [doc])
    assert "class:equity" not in profiles


def test_weighted_fold_pools_thin_evidence_weakly():
    records = [
        _rec("A", "trend", 7, 7), _rec("A", "value", 0, 6),
        _rec("B", "trend", 9, 9), _rec("B", "value", 0, 8),
    ]
    cut = cut_buckets(records, version="t1", cut_on="2026-09-02")
    mapping = bucket_mapping_for_odds(cut, records)
    weighted = fold_odds(records, bucket_of=mapping,
                         membership_weight=cut.membership_weight)
    unweighted = fold_odds(records, bucket_of=mapping)
    key = ("trend", cut.bucket_of["A"])
    # Half weights halve the pseudo-counts, pulling odds toward the prior.
    assert weighted[key].a < unweighted[key].a
    assert "k/(k+2)-weighted" in weighted[key].basis
    zeroed = fold_odds(records, bucket_of=mapping,
                       membership_weight={"A": 0.0, "B": 0.0})
    assert zeroed == {}  # decay-zeroed members pool nothing at all


def test_store_round_trip_and_the_census(tmp_path):
    records = [
        _rec("A", "trend", 7, 7), _rec("A", "value", 0, 6),
        _rec("B", "trend", 9, 9), _rec("B", "value", 0, 8),
    ]
    cut = cut_buckets(records, version="t1", cut_on="2026-09-02")
    path = tmp_path / "buckets.json"
    save_cut(cut, path)
    loaded = load_cut(path)
    assert loaded.bucket_of == cut.bucket_of
    assert loaded.membership_weight == cut.membership_weight
    with pytest.raises(AdmissionMisuse, match="seed before cutting"):
        cut_buckets([], version="x", cut_on="2026-09-02")
