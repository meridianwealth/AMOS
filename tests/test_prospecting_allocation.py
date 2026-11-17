"""L1 light scan, frontier ledger and focus allocator — stage 2.

Pins P-R7 (the scan runs no rule — zero KC4), P-R25 (pre-registered feature
set, gaps declared not proxied), seeded determinism, the frontier's no-silent-
drop and starvation guard, P-R5 (shadow slice, one promotion per tick,
displaced named, pre-registered margin), P-R10 (the allocator's decisions
land in the ledger with EV and basis), and R-CL-14 (grid reported, split not
chosen here).
"""

from __future__ import annotations

import math

import pytest

from adaptive_apex.prospecting.attention_index import PatchEvidence
from adaptive_apex.prospecting.budget_governor import BudgetGovernor, Envelope
from adaptive_apex.prospecting.fabric_ledger import (
    BUDGET_TYPES,
    FabricEvent,
    FabricLedger,
)
from adaptive_apex.prospecting.focus_allocator import (
    SHADOW_MARGIN,
    TIER_SPLIT,
    allocate_attention,
)
from adaptive_apex.prospecting.frontier import (
    Frontier,
    FrontierEntry,
    FrontierMisuse,
    load as load_frontier,
    save as save_frontier,
)
from adaptive_apex.prospecting.light_scan import (
    FEATURES,
    GAPS,
    LightScanMisuse,
    light_scan,
)
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ZERO = {k: 0.0 for k in BUDGET_TYPES}


# --- light scan -----------------------------------------------------------

def _series(n=200):
    out, price = [], 100.0
    for i in range(n):
        price *= 1.0 + 0.002 * math.sin(i)
        out.append((f"2025-01-{(i % 28) + 1:02d}", price))
    return out


def test_the_scan_is_deterministic_under_the_same_seed():
    a = light_scan(_series(), instrument="X", computed_on="2026-09-02", seed=7)
    b = light_scan(_series(), instrument="X", computed_on="2026-09-02", seed=7)
    assert a.ics == b.ics and a.p_values == b.p_values


def test_the_feature_set_is_the_preregistered_tuple_with_gaps_declared():
    r = light_scan(_series(), instrument="X", computed_on="2026-09-02", seed=1)
    assert FEATURES == ("rolling_vol", "log_price", "trailing_return")
    assert len(r.ics) == len(FEATURES) == len(r.p_values)
    assert any("institutional_ownership" in g for g in GAPS)
    assert r.gaps == GAPS


def test_too_few_bars_routes_to_p_r9_not_a_thinner_scan():
    with pytest.raises(LightScanMisuse, match="P-R9"):
        light_scan(_series(40), instrument="X", computed_on="2026-09-02",
                   seed=1)


def test_the_scan_returns_no_rule_and_no_verdict():
    r = light_scan(_series(), instrument="X", computed_on="2026-09-02", seed=1)
    for a in ("entry", "exit", "signal", "sharpe", "verdict"):
        assert not hasattr(r, a)  # zero KC4: statistics only (P-R7)


# --- frontier -------------------------------------------------------------

def test_frontier_round_trip_and_the_ev_note_requirement(tmp_path):
    f = Frontier(as_of="2026-09-02", entries=(
        FrontierEntry(patch_id="fx/G10/majors", last_index=0.31,
                      last_look_on="2026-09-02", ev_note="index 0.31"),))
    path = tmp_path / "frontier.json"
    assert save_frontier(f, path) == 1
    assert load_frontier(path).entries[0].patch_id == "fx/G10/majors"
    with pytest.raises(FrontierMisuse, match="silent drop"):
        FrontierEntry(patch_id="x/y/z", last_index=0.0,
                      last_look_on="2026-09-02", ev_note="  ")


def test_starvation_guard_flags_entries_unvisited_a_full_phase():
    f = Frontier(as_of="2026-09-02", entries=(
        FrontierEntry(patch_id="old", last_index=0.1,
                      last_look_on="2026-07-01", ev_note="stale lead"),
        FrontierEntry(patch_id="fresh", last_index=0.1,
                      last_look_on="2026-09-01", ev_note="fresh lead"),))
    starving = f.starving(phase_started_on="2026-08-01")
    assert [e.patch_id for e in starving] == ["old"]


# --- allocator ------------------------------------------------------------

def _evidence():
    # F183 / CL-718: the challenge decides on comparator d, so each patch
    # carries judged passes per recut attempt.
    return [
        PatchEvidence(patch_id="crypto/global/spot-route", looks=40,
                      finds=12.0, spend=10.0, trials_in_cluster=0,
                      passes=0, pass_attempts=900),
        PatchEvidence(patch_id="equity/US/tech", looks=40, finds=6.0,
                      spend=10.0, trials_in_cluster=0,
                      passes=3, pass_attempts=600),
        PatchEvidence(patch_id="equity/US/health", looks=40, finds=1.0,
                      spend=10.0, trials_in_cluster=0,
                      passes=0, pass_attempts=600),
        # The shadow candidate: it converts (9 passes in 500) where the
        # weakest focused patch has none.
        PatchEvidence(patch_id="equity/EU/semis", looks=40, finds=20.0,
                      spend=10.0, trials_in_cluster=0,
                      crowding=0.9,  # crowding crushes its index, not its passes
                      passes=9, pass_attempts=500),
    ]


def _allocate(tmp_path, **over):
    ledger = FabricLedger(tmp_path / "fabric.jsonl")
    gov = BudgetGovernor(Envelope.load(
        REPO / "data" / "prospecting" / "envelope_phase1.json"))
    kwargs = dict(evidence=_evidence(), governor=gov,
                  spend_so_far=dict(ZERO), ledger=ledger, on="2026-09-02",
                  tick_id="t1", top_k=3, rotation_seed=0)
    kwargs.update(over)
    return allocate_attention(**kwargs), ledger


def test_every_decision_lands_in_the_ledger_with_ev_and_basis(tmp_path):
    result, ledger = _allocate(tmp_path)
    rows = FabricLedger.read_all(ledger.path)
    idx = [e for e in rows if e.event is FabricEvent.INDEX_VALUE]
    foc = [e for e in rows if e.event is FabricEvent.FOCUS_DECISION]
    assert len(idx) == 4 and len(foc) == 3
    assert all(e.expected_value is not None and e.ev_basis for e in foc)
    assert "a priori" in foc[0].ev_basis  # R1: priors named where applied


def test_shadow_promotion_is_at_most_one_and_names_the_displaced(tmp_path):
    result, ledger = _allocate(tmp_path)
    # equity/EU/semis: crowding 0.9 keeps it out of focus; under comparator d
    # (F183 / CL-718) its 9 passes in 500 beat the weakest focused's 0 in 600.
    assert result.promoted == "equity/EU/semis"
    assert result.displaced == "equity/US/health"
    rows = FabricLedger.read_all(ledger.path)
    promos = [e for e in rows if e.event is FabricEvent.SHADOW_PROMOTION]
    assert len(promos) == 1 and promos[0].displaced_patch_id == result.displaced
    assert SHADOW_MARGIN == 0.20  # the pre-registered value, pinned


def test_nothing_drops_silently_the_rest_is_the_frontier(tmp_path):
    result, _ = _allocate(tmp_path)
    assert set(result.focus) | set(result.frontier.entries and
        {e.patch_id for e in result.frontier.entries}) == {
        e.patch_id for e in _evidence()}


def test_cold_start_seeds_follow_the_documented_literature_p_r28():
    from adaptive_apex.prospecting.cold_start import (
        GRADE_B_WEIGHT, seed_weight_for_class, seeded)
    # Equities: trend + value + low_vol + seasonality + reversal (grade A)
    # + breakout at half weight. Crypto: trend + breakout/2 only — the
    # equity cross-section results do not transfer undocumented.
    assert seed_weight_for_class("equity") == pytest.approx(5.0 + GRADE_B_WEIGHT)
    assert seed_weight_for_class("crypto") == pytest.approx(1.0 + GRADE_B_WEIGHT)
    assert seed_weight_for_class("bond") == 0.0  # unmapped class: no seed
    ev = seeded([PatchEvidence(patch_id="equity/US/tech", looks=0,
                               finds=0.0, spend=0.0, trials_in_cluster=0)])[0]
    assert ev.finds == pytest.approx(5.5) and ev.spend == pytest.approx(10.0)


def test_seed_influence_decays_as_real_evidence_accumulates():
    from adaptive_apex.prospecting.cold_start import seeded
    cold = seeded([PatchEvidence(patch_id="equity/US/tech", looks=0,
                                 finds=0.0, spend=0.0,
                                 trials_in_cluster=0)])[0]
    warm = seeded([PatchEvidence(patch_id="equity/US/tech", looks=400,
                                 finds=0.0, spend=400.0,
                                 trials_in_cluster=0)])[0]
    # Same seed, but measured looks dominate the merged yield.
    assert cold.finds / cold.spend > 10 * (warm.finds / warm.spend)


def test_the_tier_grid_reports_r_cl_14s_split_without_choosing_it(tmp_path):
    result, _ = _allocate(tmp_path)
    assert TIER_SPLIT == {"KK": 0.50, "KU": 0.35, "UU": 0.15}
    for tier, share in TIER_SPLIT.items():
        assert sum(result.tier_grid[tier].values()) == pytest.approx(
            share, abs=1e-4)
