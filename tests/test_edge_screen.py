"""The screen's question is registered before it is answered, tier by tier.

The traps these tests pin:

* **A regime label has nowhere to live** — no `ScreenRecord` field name
  admits one, inspected directly, because the spec says the label joins at
  the registry, not here.
* **Confirming an effect with the wrong shape is refused** — a breakout
  screen "confirming" short-term reversal is a new hypothesis wearing a
  known name and the KK tier's larger budget.
* **The hypothesis-free tier cannot spawn** — a UU record is a lead, and
  citing an inventory effect from UU is refused as tier-shopping (the
  exploratory tier's smaller pool would deflate a known-known's screen).
* **There is no path to a screen without a counted trial** — `open_screen`
  registers prospectively, and the registration row exists with no result.
"""

import pytest

from adaptive_apex.research.edge_screen import (
    DIRECTIONS, ScreenMisuse, ScreenRecord, open_screen,
)
from adaptive_apex.research.trial_registry import TrialType, read, resolve


def _kk(**over):
    base = dict(instrument="SPY_d", position="hold while 12m return positive",
                window_bars=252, direction="positive", shape="trend",
                tier="known_known", effect="trend")
    base.update(over)
    return ScreenRecord(**base)


class TestTierRules:
    def test_a_valid_kk_record_carries_its_effect(self):
        r = _kk()
        assert r.spawnable and r.effect == "trend"

    def test_kk_without_an_effect_is_refused(self):
        with pytest.raises(ScreenMisuse, match="CONFIRMS"):
            _kk(effect=None)

    def test_kk_with_an_effect_not_on_the_inventory_is_refused(self):
        with pytest.raises(KeyError, match="known_unknown"):
            _kk(effect="lunar_cycles")

    def test_kk_shape_must_match_the_inventory_entrys_shape(self):
        """Confirming Jegadeesh with a breakout screen confirms nothing."""
        with pytest.raises(ScreenMisuse, match="confirms nothing"):
            _kk(effect="short_term_reversal", shape="trend")

    def test_ku_requires_a_stated_mechanism(self):
        with pytest.raises(ScreenMisuse, match="hypothesis-TESTING"):
            _kk(tier="known_unknown", effect=None, hypothesis="edge?")

    def test_ku_with_a_mechanism_is_spawnable(self):
        r = _kk(tier="known_unknown", effect=None,
                hypothesis="post-auction ETF flows push next-day closes in "
                           "the direction of the imbalance")
        assert r.spawnable

    def test_uu_is_hypothesis_free_and_a_lead_never_a_strategy(self):
        r = _kk(tier="unknown_unknown", effect=None, hypothesis="")
        assert not r.spawnable

    def test_uu_citing_an_inventory_effect_is_tier_shopping(self):
        """A known effect screened from the exploratory tier would be
        deflated against the smaller exploratory pool — refused."""
        with pytest.raises(ScreenMisuse, match="known_known wearing"):
            _kk(tier="unknown_unknown", effect="trend", hypothesis="")

    def test_a_fourth_tier_is_refused(self):
        with pytest.raises(ScreenMisuse, match="exactly three"):
            _kk(tier="maybe_known")


class TestClosedFields:
    def test_no_field_can_carry_a_regime_label(self):
        """The spec: the label joins at the registry, NOT here. Pinned on
        the field names so the temptation has nowhere to live."""
        from dataclasses import fields
        names = [f.name.lower() for f in fields(ScreenRecord)]
        assert not any("regime" in n or "label" in n for n in names)

    def test_no_field_can_carry_a_result_or_score(self):
        from dataclasses import fields
        names = [f.name.lower() for f in fields(ScreenRecord)]
        for forbidden in ("result", "score", "sharpe", "pnl", "return"):
            assert not any(forbidden in n for n in names)

    def test_a_free_text_shape_is_refused_at_the_screen(self):
        with pytest.raises(ScreenMisuse, match="closed"):
            _kk(shape="vibes_reversal")

    def test_direction_is_a_sign_not_a_position_side(self):
        assert DIRECTIONS == ("positive", "negative")
        with pytest.raises(ScreenMisuse, match="SIGN"):
            _kk(direction="short")

    def test_a_non_positive_window_is_refused(self):
        with pytest.raises(ScreenMisuse, match="window"):
            _kk(window_bars=0)


class TestOpenScreen:
    def test_the_registration_precedes_the_answer(self, tmp_path):
        pool = tmp_path / "pool.jsonl"
        t = open_screen(pool, _kk(), date="2026-08-28")
        assert t.trial_type is TrialType.EPISODE
        assert t.result_summary is None          # registered BEFORE any look
        assert not t.retrospective
        assert t.trial_id == "SCREEN-SPY_D-TREND-2026-08-28-01"
        assert "Confirms inventory effect 'trend'" in t.basis

    def test_the_screen_resolves_through_the_registry(self, tmp_path):
        pool = tmp_path / "pool.jsonl"
        t = open_screen(pool, _kk(), date="2026-08-28")
        resolve(pool, t.trial_id, result_summary="no measurable edge",
                date="2026-08-29")
        (row,) = [x for x in read(pool) if x.trial_id == t.trial_id]
        assert row.is_resolved

    def test_a_uu_screens_basis_says_lead_never_strategy(self, tmp_path):
        pool = tmp_path / "pool.jsonl"
        t = open_screen(pool, _kk(tier="unknown_unknown", effect=None,
                                  hypothesis=""),
                        date="2026-08-28")
        assert "lead, never a strategy" in t.basis

    def test_two_screens_same_day_need_distinct_sequences(self, tmp_path):
        pool = tmp_path / "pool.jsonl"
        a = open_screen(pool, _kk(), date="2026-08-28", sequence=1)
        b = open_screen(pool, _kk(window_bars=126), date="2026-08-28",
                        sequence=2)
        assert a.trial_id != b.trial_id
