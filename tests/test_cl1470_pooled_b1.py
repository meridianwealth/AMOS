"""F118 / CL-1470: decision B's B1 of `scripts/mc_cl409_g4_intraday.py` read POOLED over fresh seeds.

Amendment 8 of `artifacts/mc_cl409_g4_intraday/preregistration.md` (RULED by Hussain, ledger addendum 1845
item (10), "3"; note `research/R-CL1470-cl409-flip-localised.md`): per k, pooled over the fresh seeds 14706-14710,
B-END's permissive rate exceeds B-HOLD's by at least 0.05 with `two_prop_p` < 0.01. Same margin, same bar; only the
every-cell requirement is dropped. B1-P: pooled B-PLANT must NOT read over B-END. Round 1 (every-cell, the gate's own
seeds) and each seed's margin are reported and decide nothing.

These tests feed `decide_b` synthetic per-seed counts, so they run in milliseconds and test the reading, not the
worlds. The gate's real run is its own proof.
"""
from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


def _gate():
    spec = importlib.util.spec_from_file_location("_cl409_t1470", REPO / "scripts" / "mc_cl409_g4_intraday.py")
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    return g


G = _gate()


def _arm(permissive, scored, mean_abs=0.05):
    return {"permissive": permissive, "scored": scored, "measured": scored, "abs": mean_abs * scored,
            "mean_abs": mean_abs, "rate": permissive / scored if scored else None}


def _seed(end, hold, plant=None, split=(60, 1000, 0.05)):
    """One seed's run_b_seed-shaped result; each arm is (permissive, scored) at BOTH k."""
    plant = plant or end
    by_k = {}
    for k in G.B_KS:
        by_k[k] = {"B-END": _arm(*end), "B-HOLD": _arm(*hold), "B-PLANT": _arm(*plant),
                   "B-SPLIT": _arm(split[0], split[1], split[2])}
    return {"by_k": by_k, "twin": True, "accounted": True}


def _results(fresh, seen):
    out = {s: seen for s in G.SEEDS}
    out.update({s: r for s, r in zip(G.B_FRESH, fresh)})
    return out


# a seed whose every-cell B1 fails by one count (the seed-4090 shape: margin 0.049) and four that pass well
NEAR = _seed(end=(49, 999), hold=(0, 1000))
CLEAR = _seed(end=(70, 1000), hold=(1, 250))
FLAT = _seed(end=(60, 1000), hold=(60, 1000))


def test_the_fresh_seeds_are_the_five_the_amendment_declares_and_none_is_seen():
    assert G.B_FRESH == (14706, 14707, 14708, 14709, 14710)
    seen = set(G.SEEDS) | {1, 2, 3, 4, 5} | set(range(14701, 14706))
    assert not seen & set(G.B_FRESH)
    text = (REPO / "artifacts" / "mc_cl409_g4_intraday" / "preregistration.md").read_text(encoding="utf-8")
    amend = text[text.index("## Amendment 8"):]
    assert re.search(r"14706, 14707, 14708, 14709\s+and 14710", amend)


def test_plant_one_cell_one_count_short_no_longer_reads_b1_red_when_the_pool_clears():
    """RED on the every-cell form: one fresh seed one count short of the margin in one cell."""
    d = G.decide_b(_results([NEAR, CLEAR, CLEAR, CLEAR, CLEAR], seen=CLEAR))
    assert d["B1_HOLD_over_END"] is True
    assert d["adopted"] == "B-HOLD" and d["build_matches_decision"] is True


def test_twin_a_pool_where_hold_is_no_better_than_end_reads_b1_not_met():
    d = G.decide_b(_results([FLAT] * 5, seen=CLEAR))
    assert d["B1_HOLD_over_END"] is False
    assert d["adopted"] == "B-END" and d["build_matches_decision"] is False


def test_the_seen_seeds_never_enter_the_pooled_read():
    """The gate's own seeds clear B1 by a mile; the fresh pool is flat. B1 must read the pool only."""
    huge = _seed(end=(500, 1000), hold=(0, 1000))
    d = G.decide_b(_results([FLAT] * 5, seen=huge))
    assert d["B1_HOLD_over_END"] is False
    assert d["round1_every_cell_B1"] is True       # reported, deciding nothing


def test_round_one_and_each_seeds_margin_are_reported_and_decide_nothing():
    d = G.decide_b(_results([CLEAR] * 5, seen=NEAR))
    assert d["round1_every_cell_B1"] is False      # the registered every-cell form, on the gate's own seeds
    assert d["B1_HOLD_over_END"] is True
    margins = d["per_seed_margin"]
    assert set(margins) == {str(s) for s in G.SEEDS + G.B_FRESH}
    assert margins["4090"]["k4"] == pytest.approx(49 / 999, abs=1e-4)
    assert set(d["pooled"]) == {f"k{k}" for k in G.B_KS}
    assert d["pooled"]["k4"]["END"] == [350, 5000] and d["pooled"]["k4"]["HOLD"] == [5, 1250]


def test_a_pooled_plant_that_reads_over_end_fails_b1_p():
    """B1-P: B-PLANT must reproduce B-END. A plant arm as good as HOLD means the test cannot see a flat world."""
    planted = _seed(end=(70, 1000), hold=(1, 250), plant=(1, 250))
    d = G.decide_b(_results([planted] * 5, seen=CLEAR))
    assert d["B1P_pooled_plant_red"] is False
    d2 = G.decide_b(_results([CLEAR] * 5, seen=CLEAR))
    assert d2["B1P_pooled_plant_red"] is True


def test_a_missing_fresh_seed_is_refused_not_pooled_over_fewer():
    res = _results([CLEAR] * 5, seen=CLEAR)
    del res[G.B_FRESH[-1]]
    with pytest.raises(ValueError, match="14710"):
        G.decide_b(res)


def test_b2_and_bp_are_still_read_on_every_seed_b_runs():
    """Unchanged by amendment 8, and over the gate's seeds AND the fresh ones: harder, never easier."""
    good_split = (0, 1000, 0.01)
    fresh = [_seed(end=(70, 1000), hold=(1, 250), split=good_split)] * 5
    seen = _seed(end=(70, 1000), hold=(1, 250), split=(60, 1000, 0.05))
    d = G.decide_b(_results(fresh, seen=seen))
    assert d["B2_SPLIT_over_winner"] is False      # a seen seed's SPLIT fails B2, so B2 is not met
