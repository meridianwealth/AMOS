"""F324 / CL-1404 — the cold-start seed's class key matches the fabric's own
patch classes, and a class key that matches none can no longer pass silently.

THE FAULT (research/R-FABRIC-CONTRACT-2026-12-10.md section 5.2 (a) and (e)):
`cold_start.EFFECT_CLASS_MAP` spelled forex as "fx", while every universe
node and patch id says "forex" (`emission.build_universe_v1`), so
`seed_weight_for_class('forex')` was 0.0 and forex was never seeded; the
tier-2 documented presence rows inherited the spelling as `class:fx`.

Plants are RED on the unfixed code; twins are GREEN before and after.
"""

from __future__ import annotations

import pytest

from adaptive_apex.prospecting.attention_index import PatchEvidence


def _ev(patch_id: str) -> PatchEvidence:
    return PatchEvidence(patch_id=patch_id, looks=0, finds=0.0, spend=0.0,
                         trials_in_cluster=0)


# --- plants (RED on the unfixed code) ---------------------------------------

def test_plant_forex_receives_the_trend_and_breakout_seed():
    from adaptive_apex.prospecting.cold_start import (
        GRADE_B_WEIGHT, seed_weight_for_class)
    assert seed_weight_for_class("forex") == pytest.approx(
        1.0 + GRADE_B_WEIGHT)


def test_plant_a_forex_patch_is_seeded_like_every_other_mapped_class():
    from adaptive_apex.prospecting.cold_start import SEED_LOOKS, seeded
    ev = seeded([_ev("forex/global/majors")])[0]
    assert ev.looks == int(SEED_LOOKS) and ev.finds > 0


def test_plant_every_seeded_class_is_a_class_the_universe_carries():
    from adaptive_apex.prospecting.cold_start import EFFECT_CLASS_MAP
    from adaptive_apex.prospecting.universe_graph import ASSET_CLASSES
    keys = {c for classes in EFFECT_CLASS_MAP.values() for c in classes}
    assert keys <= set(ASSET_CLASSES), keys - set(ASSET_CLASSES)


def test_plant_a_misspelled_class_key_is_refused_not_silently_unseeded():
    from adaptive_apex.prospecting.cold_start import (
        ColdStartMisuse, check_class_keys)
    with pytest.raises(ColdStartMisuse, match="fx"):
        check_class_keys({"trend": ("crypto", "fx")})


def test_plant_documented_presence_marks_forex_by_the_patch_spelling():
    from adaptive_apex.prospecting.presence_seeding import (
        documented_from_inventory)
    markers = {r.instrument for r in
               documented_from_inventory(recorded_on="2026-12-11")}
    assert "class:forex" in markers and "class:fx" not in markers


def test_plant_coverage_names_a_class_that_enters_with_no_seed():
    """Q18: C-D13 re-arms when a whole new asset class enters. The coverage
    names it, instead of the class reading as a deliberate non-seed."""
    from adaptive_apex.prospecting.cold_start import seed_coverage
    cov = seed_coverage(["forex/global/majors", "bond/US/treasury",
                         "equity/US/tech"])
    assert cov["unknown"] == ("bond",)
    assert cov["seeded"]["forex"] > 0
    assert "forex" not in cov["unseeded"]


def test_plant_the_class_vocabulary_is_what_the_universe_builder_writes():
    from adaptive_apex.prospecting.emission import build_universe_v1
    from adaptive_apex.prospecting.universe_graph import ASSET_CLASSES
    snap = build_universe_v1(
        version="t", taken_on="2026-12-11",
        hand_universe={"forex": [{"symbol": "EURUSD.FOREX"}],
                       "commodities": [{"symbol": "XAUUSD.FOREX"}],
                       "equities_singles": [{"symbol": "ZZZT.US"}]})
    assert {n.asset_class for n in snap.all_nodes} == set(ASSET_CLASSES)


# --- twins (GREEN before and after) -----------------------------------------

def test_twin_equity_crypto_and_commodity_seeds_are_unchanged():
    from adaptive_apex.prospecting.cold_start import (
        GRADE_B_WEIGHT, seed_weight_for_class)
    assert seed_weight_for_class("equity") == pytest.approx(
        5.0 + GRADE_B_WEIGHT)
    assert seed_weight_for_class("crypto") == pytest.approx(
        1.0 + GRADE_B_WEIGHT)
    assert seed_weight_for_class("commodity") == pytest.approx(
        1.0 + GRADE_B_WEIGHT)


def test_twin_an_unmapped_class_still_gets_no_seed_and_is_left_unaltered():
    from adaptive_apex.prospecting.cold_start import (
        seed_weight_for_class, seeded)
    assert seed_weight_for_class("bond") == 0.0
    ev = _ev("bond/US/treasury")
    assert seeded([ev])[0] == ev


def test_twin_documented_presence_keeps_one_row_per_effect_and_class():
    from adaptive_apex.prospecting.cold_start import EFFECT_CLASS_MAP
    from adaptive_apex.prospecting.presence_seeding import (
        documented_from_inventory)
    rows = documented_from_inventory(recorded_on="2026-12-11")
    assert len(rows) == sum(len(v) for v in EFFECT_CLASS_MAP.values()) == 12
