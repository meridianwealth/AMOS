"""Stage-8 index enrichment: OHLCV-fed sentinel terms, comomentum
crowding, the two ledger folds, the amber-only change detector, and the
dual taxonomy with the effective patch count.

Pins: gaps close only where data exists (volume supplied vs not), negative
comovement is never a crowding bonus, thin crowds are UNMEASURED not zero,
empty folds return their reason, the detector counts and never acts, and
clustering reuses the creation loop's estimator with a stated linkage.
"""

from __future__ import annotations

import math

import pytest

from adaptive_apex.prospecting.change_detector import (
    breakpoint_counts,
    page_hinkley_flags,
)
from adaptive_apex.prospecting.fabric_ledger import (
    BUDGET_TYPES,
    FabricEntry,
    FabricEvent,
)
from adaptive_apex.prospecting.ledger_folds import (
    gate_feedback,
    pipeline_latency,
)
from adaptive_apex.prospecting.sentinel import compute_sentinel
from adaptive_apex.prospecting.taxonomy import (
    TaxonomyMisuse,
    cut_return_taxonomy,
    effective_patch_count,
    load as load_taxonomy,
    save as save_taxonomy,
)

COST = {k: 0.0 for k in BUDGET_TYPES}


def _series(n=300):
    # Dates end at the tick date the tests use (2026-09-02): the original
    # synthetic 2025 dates were ~a year stale against the tick, which the
    # sentinel's staleness check (addendum 226) rightly fails; the tests'
    # subject (volume terms) never depended on stale dates.
    import datetime as _dt
    end = _dt.date(2026, 9, 2)
    out, price = [], 100.0
    for i in range(n):
        price *= 1.001 if i % 2 else 0.999
        out.append(((end - _dt.timedelta(days=n - 1 - i)).isoformat(),
                    price))
    return out


# --- sentinel volume terms (act 8.2) --------------------------------------

def test_volume_terms_compute_when_supplied_and_declare_when_not():
    with_vol = compute_sentinel(_series(), instrument="X", venue="v",
                                computed_on="2026-09-02",
                                dollar_volumes=[1e6] * 300)
    assert with_vol.median_dollar_volume == pytest.approx(1e6)
    assert with_vol.amihud_illiquidity == pytest.approx(0.001 / 1e6, rel=0.1)
    assert not any("volume" in g for g in with_vol.gaps)

    without = compute_sentinel(_series(), instrument="X", venue="v",
                               computed_on="2026-09-02")
    assert without.median_dollar_volume is None
    assert any("volume: not supplied" in g for g in without.gaps)


# --- crowding v1 tests RETIRED 2026-09-02 ---------------------------------
# Two tests pinning the raw-return v1 API (patch_crowding) were removed
# under the operator's ratified crowding-v2 instruction (addendum 178):
# v1 read sector membership as crowding by construction and is superseded.
# Counts recorded at retirement: 3,678 collected / 3,671 passed before;
# the v2 planted-world harness in test_crowding_planted_worlds.py replaces
# them with strictly stronger pins.

# --- ledger folds (acts 8.4-8.5) ------------------------------------------

def _look(entry_id, stage, occurred_at, strategy_id=None, findings=None):
    return FabricEntry(entry_id=entry_id, event=FabricEvent.LOOK,
                       recorded_on="2026-09-02", occurred_at=occurred_at,
                       patch_id="crypto/global/spot-route", stage=stage,
                       cost_vector=dict(COST), strategy_id=strategy_id,
                       findings=findings)


def test_latency_fold_marks_stages_and_states_the_empty_join():
    marks, status = pipeline_latency([
        _look("a", "sentinel", "2026-09-01T00:00"),
        _look("b", "L1", "2026-09-02T00:00"),
    ])
    assert marks["crypto/global/spot-route"]["sentinel"] == "2026-09-01T00:00"
    assert "no hand_off rows yet" in status

    _, status2 = pipeline_latency([
        _look("c", "hand_off", "2026-09-03T00:00", strategy_id="S-1")])
    assert "join to the creation ledger" in status2


def test_gate_feedback_counts_proposals_as_not_ready():
    rates, status = gate_feedback([
        FabricEntry(entry_id="p1", event=FabricEvent.ACQUISITION_PROPOSAL,
                    recorded_on="2026-09-02", occurred_at="2026-09-02",
                    patch_id="fx/G10/majors", findings="no cached series",
                    reason="data absent"),
        _look("h1", "hand_off", "2026-09-02T00:00", strategy_id="S-1",
              findings="gate: ready"),
    ])
    assert rates["fx/G10/majors"] == 0.0
    assert rates["crypto/global/spot-route"] == 1.0
    empty, reason = gate_feedback([])
    assert empty == {} and "no gate verdicts yet" in reason


# --- change detector (act 8.6) --------------------------------------------

def test_the_detector_counts_a_shift_and_moves_nothing():
    quiet = [0.10] * 30
    flags, basis = page_hinkley_flags(quiet)
    assert flags == () and "AMBER only" in basis
    shifted = [0.10] * 30 + [0.40] * 30
    flags2, _ = page_hinkley_flags(shifted)
    assert len(flags2) >= 1 and flags2[0] >= 30
    counts = breakpoint_counts({"p1": shifted, "p2": quiet})
    assert counts["p1"] >= 1 and counts["p2"] == 0


# --- taxonomy + effective count (act 8.7) ---------------------------------

def test_taxonomy_clusters_comoving_patches_and_counts_blocs(tmp_path):
    # Fixture deepened 2026-09-03: under R-CL-25 the old every-17th-day
    # crashes left ~23 joint tail observations — below the floor, so the
    # a-b pair was rightly UNMEASURED and never linked. Denser crashes
    # with varying magnitude keep both pairs measured; assertions
    # unchanged.
    n = 600
    down = {f"d{i:03d}": (-0.03 - 0.005 * math.sin(i) if i % 8 == 0
                          else 0.005 * math.sin(i))
            for i in range(n)}
    off = {f"d{i:03d}": (-0.03 - 0.005 * math.cos(i) if i % 23 == 5
                         else 0.004 * math.cos(i))
           for i in range(n)}
    snap = cut_return_taxonomy(
        {"a": down, "b": down, "c": off},
        version="tax-1", taken_on="2026-09-02")
    assert snap.cluster_of["a"] == snap.cluster_of["b"]  # same tail bloc
    assert snap.cluster_of["c"] != snap.cluster_of["a"]
    assert effective_patch_count(snap) == 2
    assert "no fourth copy" in snap.basis

    path = tmp_path / "taxonomy.json"
    save_taxonomy(snap, path)
    assert load_taxonomy(path).cluster_of == snap.cluster_of
    with pytest.raises(TaxonomyMisuse, match="empty universe"):
        cut_return_taxonomy({}, version="x", taken_on="2026-09-02")
