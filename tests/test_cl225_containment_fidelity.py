"""CL-225 (F68, 2026-10-14): T2's cost containment reads its LOWER side and an
error a flat fee hides, and its verdict is exactly what it was.

research/R-CL225-containment-fidelity.md; gate
scripts/mc_cl225_containment_fidelity.py.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

import pytest

from adaptive_apex.testing import containment as ct
from adaptive_apex.testing.promotion_judge import t2_promotion_gate

REPO = Path(__file__).resolve().parents[1]
D = 10.0                        # per-fill model, bps
RT = 2 * D                      # the round-trip dial


def _fills(mean, sd, n=480, seed=7):
    r = random.Random(seed)
    return [r.gauss(mean, sd) for _ in range(n)]


def _state(c, level="all_in"):
    return c.fidelity[level]["state"]


def test_the_verdict_is_identical_with_and_without_the_reading():
    for mean, sd, n in ((5.0, 2.5, 480), (10.0, 2.5, 60), (14.0, 1.0, 200),
                        (18.0, 2.5, 480), (0.0, 0.5, 40), (10.0, 2.5, 12)):
        fills = _fills(mean, sd, n)
        bare = ct.contain_cost(fills, round_trip_dial_bps=RT)
        full = ct.contain_cost(fills, round_trip_dial_bps=RT, flat_round_trip_bps=19.4,
                               sample_source="venue")
        assert full.contained == bare.contained
        assert full.reason == bare.reason


def test_a_registry_twice_the_true_cost_is_read_overstated_and_still_contained():
    c = ct.contain_cost(_fills(0.5 * D, 0.25 * D), round_trip_dial_bps=RT,
                        sample_source="venue")
    assert c.contained                      # the ceiling never refuses a cheap cost
    assert _state(c) == ct.OVERSTATED
    assert c.fidelity["decides"] is False


def test_a_cost_three_times_the_model_is_read_understated():
    c = ct.contain_cost(_fills(3.0 * D, 0.25 * D), round_trip_dial_bps=RT)
    assert not c.contained and _state(c) == ct.UNDERSTATED


def test_a_correct_model_reads_consistent():
    c = ct.contain_cost(_fills(D, 0.25 * D), round_trip_dial_bps=RT)
    assert c.contained and _state(c) == ct.CONSISTENT


def test_a_flat_fee_no_longer_hides_a_threefold_spread_error():
    # AMD's shape: the contractual flat is 97% of the per-fill model
    f = 0.97 * D
    u = D - f
    fills = [f + x for x in _fills(3.0 * u, 2.0)]
    c = ct.contain_cost(fills, round_trip_dial_bps=RT, flat_round_trip_bps=2 * f,
                        sample_source="venue")
    assert c.contained                              # (c) contains it, as ruled
    assert _state(c, "all_in") != ct.UNDERSTATED    # the all-in level cannot see it
    assert _state(c, "uncertain") == ct.UNDERSTATED
    assert c.fidelity["flat_per_fill_bps"] == pytest.approx(f)


def test_without_a_flat_split_the_uncertain_level_says_it_is_unmeasured():
    c = ct.contain_cost(_fills(D, 1.0), round_trip_dial_bps=RT)
    assert _state(c, "uncertain") == ct.UNMEASURED
    assert "flat" in c.fidelity["uncertain"]["reason"]


def test_below_the_floor_nothing_is_read():
    c = ct.contain_cost(_fills(0.2 * D, 0.1, n=29), round_trip_dial_bps=RT)
    assert _state(c) == ct.UNMEASURED


def test_paper_fills_say_the_comparison_is_model_against_model():
    c = ct.contain_cost([15.48] * 40, round_trip_dial_bps=20.53, sample_source="paper")
    assert c.fidelity["sample_source"] == "paper"
    assert "model against" in c.fidelity["source_note"]
    und = ct.contain_cost([15.48] * 40, round_trip_dial_bps=20.53)
    assert und.fidelity["sample_source"] == "undeclared"


def test_zero_dispersion_reads_the_point_inside_the_domain():
    c = ct.contain_cost([4.0] * 40, round_trip_dial_bps=RT)
    r = c.fidelity["all_in"]
    assert r["hw_bps"] == 0.0 and r["domain"]["in_domain"]
    assert r["state"] == ct.OVERSTATED          # 4 < 10 / 1.5, said, never decided


def test_a_heavily_skewed_sample_is_outside_the_domain_and_claims_nothing():
    xs = [0.0] * 38 + [400.0, 0.0]             # one huge fill: skewness ~6
    r = ct.fidelity_reading(xs, model_bps=D)
    assert r["state"] == ct.UNRESOLVED
    assert not r["domain"]["in_domain"]
    assert r["domain"]["n_needed"] > len(xs)


def test_the_domain_constant_is_cochrans_rule():
    assert ct.DOMAIN_SKEW_COEF == 25.0
    assert "Cochran" in ct.DOMAIN_BASIS


@pytest.mark.parametrize("flat", [-1.0, RT, RT + 1])
def test_a_flat_that_is_not_part_of_the_round_trip_is_refused(flat):
    with pytest.raises(ct.ContainmentMisuse):
        ct.contain_cost(_fills(D, 1.0), round_trip_dial_bps=RT, flat_round_trip_bps=flat)


def test_the_t2_gate_carries_the_reading_and_its_condition_is_unchanged():
    fills = _fills(0.5 * D, 0.25 * D, n=60)
    kw = dict(parity_streak_unbroken=True, paper_trade_count=60,
              expected_trade_range=(1, 10 ** 6), paper_shortfall_mean_bps=None,
              cost_dial_bps=RT, pooled_shortfalls_bps=fills, own_shortfalls_bps=fills)
    plain = t2_promotion_gate(**kw)
    read = t2_promotion_gate(**kw, own_flat_round_trip_bps=4.0, own_sample_source="paper")
    assert plain.conditions == read.conditions and plain.passed == read.passed
    assert read.containment["fidelity"]["all_in"]["state"] == ct.OVERSTATED
    assert read.containment["fidelity"]["sample_source"] == "paper"
    assert "fidelity" in plain.containment      # always read, source undeclared


def test_the_runner_passes_the_paper_source_and_the_deployed_flat():
    src = (REPO / "scripts" / "t2_live_run.py").read_text(encoding="utf-8")
    assert 'own_sample_source="paper"' in src
    assert '"flat_round_trip_bps") if _in_force else None' in src
    fd = (REPO / "adaptive_apex" / "testing" / "framework_deployment.py").read_text(
        encoding="utf-8")
    assert '"flat_round_trip_bps": round(a["flat_round_trip_bps"], 4)' in fd


def test_the_gate_record_is_green_with_every_plant_red():
    rec = json.loads((REPO / "artifacts" / "cl225_containment_fidelity_2026-10-14" /
                      "mc_cl225_containment_fidelity.json").read_text(encoding="utf-8"))
    assert rec["verdict"].startswith("GREEN")
    assert all(rec["twins"].values()) and all(rec["plants"].values())
    assert "4 plants ran, 4 of 4 RED" in rec["verdict"]
    for p in rec["per_seed"].values():
        assert p["G"]["with_vs_without_differ"] == 0
        assert p["G"]["vs_head_formula_differ"] == 0
        assert p["U"]["worst_false"] <= 0.05 and p["V"]["worst_false"] <= 0.05


def test_the_gate_declares_r24():
    from tools.r24_conformance import conforms, read_r24
    assert conforms(read_r24(str(REPO / "scripts" / "mc_cl225_containment_fidelity.py"))) == []
