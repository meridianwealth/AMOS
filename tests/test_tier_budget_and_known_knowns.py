"""The tier budget moves only on survival counts; the KK queue carries grades.

The traps these tests pin:

* **The budget cannot be re-ruled on P&L** — `re_rule`'s inputs are counts,
  and the type admits nothing else (asserted on the signature, the same
  unrepresentable-temptation construction as the shape map).
* **A partial re-ruling is refused whole** — one tier below the minimum
  forward count stops all three, because moving budget between tiers on
  asymmetric evidence is exactly the rotation R-CL-14 forbids.
* **All-dead evidence holds the prior** — a 0/0/0 renormalisation would
  invent relative merit from nothing.
* **The KK inventory's shapes all bind** — a queue entry outside the shape
  map's closed vocabulary would feed SPEC SILENT forever; and `breakout`'s
  grade B is pinned so nobody quietly launders it to A.
"""

import pytest

from adaptive_apex.research import known_knowns, tier_budget
from adaptive_apex.research.shape_family_map import (
    NO_CONVENTION_FAMILIES, SHAPE_TO_FAMILY, SpecSilent, bind,
)
from adaptive_apex.research.tier_budget import (
    OPENING_SPLIT, TierBudgetMisuse, opening_split, re_rule,
)

FULL = dict(known_known=10, known_unknown=10, unknown_unknown=10)
PROV = dict(
    minimum_forward_count=5,
    minimum_forward_count_provenance="test fixture: chosen a priori",
    shrinkage_weight=0.5,
    shrinkage_weight_provenance="test fixture: chosen a priori",
)


class TestOpeningSplit:
    def test_the_ruled_numbers(self):
        assert OPENING_SPLIT == {"known_known": 0.50, "known_unknown": 0.35,
                                 "unknown_unknown": 0.15}
        assert abs(sum(OPENING_SPLIT.values()) - 1.0) < 1e-12

    def test_opening_split_returns_a_copy_not_the_ruling(self):
        s = opening_split()
        s["known_known"] = 0.99
        assert OPENING_SPLIT["known_known"] == 0.50


class TestReRule:
    def test_full_shrinkage_returns_the_prior_exactly(self):
        r = re_rule(spawned=FULL, survived=dict(known_known=8,
                                                known_unknown=2,
                                                unknown_unknown=1),
                    **{**PROV, "shrinkage_weight": 1.0})
        assert r.split == pytest.approx(OPENING_SPLIT)

    def test_zero_shrinkage_returns_the_normalised_rates(self):
        r = re_rule(spawned=FULL, survived=dict(known_known=6,
                                                known_unknown=3,
                                                unknown_unknown=1),
                    **{**PROV, "shrinkage_weight": 0.0})
        assert r.split["known_known"] == pytest.approx(0.6)
        assert r.split["known_unknown"] == pytest.approx(0.3)
        assert r.split["unknown_unknown"] == pytest.approx(0.1)

    def test_the_blend_sums_to_one(self):
        r = re_rule(spawned=FULL, survived=dict(known_known=1,
                                                known_unknown=5,
                                                unknown_unknown=9),
                    **PROV)
        assert sum(r.split.values()) == pytest.approx(1.0)

    def test_rates_not_raw_counts_a_bigger_tier_wins_nothing_by_size(self):
        """Same survival RATE at different N must produce the same split —
        a tier given more tries must not win budget merely for the tries."""
        small = re_rule(spawned=dict(known_known=10, known_unknown=10,
                                     unknown_unknown=10),
                        survived=dict(known_known=5, known_unknown=5,
                                      unknown_unknown=5), **PROV)
        big = re_rule(spawned=dict(known_known=100, known_unknown=10,
                                   unknown_unknown=10),
                      survived=dict(known_known=50, known_unknown=5,
                                    unknown_unknown=5),
                      **{**PROV, "minimum_forward_count": 5})
        assert small.split == pytest.approx(big.split)

    def test_one_tier_below_the_minimum_refuses_the_whole_re_ruling(self):
        with pytest.raises(TierBudgetMisuse, match="WHOLE re-ruling"):
            re_rule(spawned=dict(known_known=10, known_unknown=10,
                                 unknown_unknown=3),
                    survived=dict(known_known=5, known_unknown=5,
                                  unknown_unknown=1), **PROV)

    def test_all_dead_holds_the_prior_and_says_so(self):
        r = re_rule(spawned=FULL, survived=dict(known_known=0,
                                                known_unknown=0,
                                                unknown_unknown=0), **PROV)
        assert r.split == pytest.approx(OPENING_SPLIT)
        assert r.shrinkage_weight == 1.0
        assert "unmeasured" in r.basis

    def test_more_survivors_than_spawned_is_a_counting_defect(self):
        with pytest.raises(TierBudgetMisuse, match="counting defect"):
            re_rule(spawned=FULL, survived=dict(known_known=11,
                                                known_unknown=0,
                                                unknown_unknown=0), **PROV)

    def test_a_missing_tier_is_refused(self):
        with pytest.raises(TierBudgetMisuse, match="exactly the three"):
            re_rule(spawned=dict(known_known=10, known_unknown=10),
                    survived=dict(known_known=5, known_unknown=5), **PROV)

    def test_blank_minimum_count_provenance_refused(self):
        with pytest.raises(TierBudgetMisuse, match="unmeasured"):
            re_rule(spawned=FULL, survived=FULL,
                    **{**PROV, "minimum_forward_count_provenance": " "})

    def test_blank_shrinkage_provenance_refused(self):
        with pytest.raises(TierBudgetMisuse, match="DIRECTION"):
            re_rule(spawned=FULL, survived=FULL,
                    **{**PROV, "shrinkage_weight_provenance": ""})

    def test_weight_outside_the_unit_interval_refused(self):
        with pytest.raises(TierBudgetMisuse, match="blend"):
            re_rule(spawned=FULL, survived=FULL,
                    **{**PROV, "shrinkage_weight": 1.5})

    def test_no_argument_admits_a_return_series(self):
        """The no-P&L rule as an unrepresentable temptation: nothing in the
        signature is named for returns, sharpe, or pnl."""
        import inspect
        params = inspect.signature(re_rule).parameters
        for forbidden in ("return", "pnl", "sharpe", "score"):
            assert not any(forbidden in p.lower() for p in params)


class TestKnownKnownsInventory:
    def test_the_spec_list_verbatim_in_order(self):
        assert [e.name for e in known_knowns.INVENTORY] == [
            "trend", "carry", "value", "low_volatility", "seasonality",
            "short_term_reversal", "volatility_risk_premium", "breakout"]

    def test_every_shape_is_in_the_maps_closed_vocabulary(self):
        for effect in known_knowns.INVENTORY:
            assert effect.shape in SHAPE_TO_FAMILY, (
                f"{effect.name} screens as {effect.shape!r}, which the map "
                "does not know — the queue would feed SPEC SILENT forever")

    def test_every_entry_carries_a_citation(self):
        for effect in known_knowns.INVENTORY:
            assert len(effect.citation.strip()) > 20
            assert any(ch.isdigit() for ch in effect.citation), (
                f"{effect.name}: a citation without a year is a vibe")

    def test_breakout_is_grade_b_and_alone_in_it(self):
        """Pin the honest grade: the Turtle rules are practitioner-published.
        Anyone promoting this to A must delete this test deliberately."""
        grades = {e.name: e.grade for e in known_knowns.INVENTORY}
        assert grades.pop("breakout") == "B"
        assert set(grades.values()) == {"A"}

    def test_vrp_feeds_spec_silent_and_its_note_says_so(self):
        """threshold -> threshold_macro carries no convention: the entry must
        both bind-refuse today and carry the warning on its face."""
        vrp = known_knowns.by_name("volatility_risk_premium")
        assert SHAPE_TO_FAMILY[vrp.shape] in NO_CONVENTION_FAMILIES
        with pytest.raises(SpecSilent, match="NO convention"):
            bind(vrp.shape, convention_cutoff="2026-06-30")
        assert "SPEC SILENT" in vrp.note

    def test_the_other_seven_bind_today(self):
        for effect in known_knowns.INVENTORY:
            if effect.name == "volatility_risk_premium":
                continue
            binding = bind(effect.shape, convention_cutoff="2026-06-30")
            assert binding.family in set(SHAPE_TO_FAMILY.values())

    def test_by_name_refuses_with_the_ku_route_named(self):
        with pytest.raises(KeyError, match="known_unknown"):
            known_knowns.by_name("lunar_cycles")

    def test_the_inventory_is_frozen(self):
        assert isinstance(known_knowns.INVENTORY, tuple)
        with pytest.raises(Exception):
            known_knowns.INVENTORY[0].grade = "C"
