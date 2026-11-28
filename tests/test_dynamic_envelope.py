"""The dynamic envelope and the kill switches: derived down, never up,
and the most cautious voice always wins.

Addendum 151's ratified design, pinned:

* **The budget derives from the ruled stop-out** — thin history gives
  ZERO (unmeasured → conservative), and the §21 ladder clamps the
  engine's output (at Research the effective budget is zero and the
  publication says so).
* **Kelly is quartered, floored, and melts with drawdown** — no
  forward floor, no size; at the ruled stop-out the multiplier is 0.
* **A returns-shaped binary kill is unrepresentable** — Tier 1 accepts
  only named operational faults; drawdown pain de-risks in steps on
  fractions of the RULED limit; the five-sigma breaker fails closed
  until the operator's review is recorded.
"""

import json

import pytest

from adaptive_apex.testing.dynamic_envelope import (
    EnvelopeMisuse, compute_envelope, drawdown_multiplier,
    erc_class_budgets, es_budget_fraction, kelly_fraction,
    scheduler_envelope)
from adaptive_apex.testing.risk_switches import (
    SwitchMisuse, SwitchState, combined_multiplier,
    evaluate_circuit_breaker, evaluate_risk_tier, trip_operational)


def _rets(n=120, mean=0.0006, wob=0.008):
    return [mean + (wob if i % 2 else -wob) for i in range(n)]


class TestEngine:
    def test_thin_history_gives_zero_budget(self, tmp_path):
        out = compute_envelope(
            tmp_path / "env.jsonl", computed_on="2026-08-31",
            book_returns=_rets(10), ladder_ceiling_fraction=1.0,
            class_vols={"spot_equity": 0.01}, strategies=[],
            ruled_dd_limit=0.2)
        assert out.budget_fraction == 0.0
        assert any("conservative" in n for n in out.notes)

    def test_the_ladder_clamps_and_says_so(self, tmp_path):
        out = compute_envelope(
            tmp_path / "env.jsonl", computed_on="2026-08-31",
            book_returns=_rets(200), ladder_ceiling_fraction=0.0,
            class_vols={"spot_equity": 0.01}, strategies=[],
            ruled_dd_limit=0.2)
        assert out.budget_fraction > 0.0
        assert out.effective_budget_fraction == 0.0
        assert any("RECOMMENDATION" in n for n in out.notes)

    def test_kelly_is_quartered_floored_and_melts(self):
        assert kelly_fraction(_rets(10)) is None          # floor
        kf = kelly_fraction(_rets(120))
        assert kf is not None and kf > 0
        assert drawdown_multiplier(current_drawdown=0.2,
                                   ruled_limit=0.2) == 0.0
        assert drawdown_multiplier(current_drawdown=0.1,
                                   ruled_limit=0.2) == pytest.approx(0.5)
        with pytest.raises(EnvelopeMisuse):
            drawdown_multiplier(current_drawdown=0.1, ruled_limit=0.0)

    def test_erc_gives_the_quieter_class_the_bigger_budget(self):
        b = erc_class_budgets({"calm": 0.01, "wild": 0.04})
        assert b["calm"] == pytest.approx(0.8)
        assert b["wild"] == pytest.approx(0.2)

    def test_unsized_strategies_keep_earning_at_t1(self, tmp_path):
        out = compute_envelope(
            tmp_path / "env.jsonl", computed_on="2026-08-31",
            book_returns=_rets(200), ladder_ceiling_fraction=1.0,
            class_vols={"spot_equity": 0.01},
            strategies=[{"strategy_id": "S-NEW",
                         "slot_class": "spot_equity",
                         "forward_returns": _rets(5),
                         "current_drawdown": 0.0}],
            ruled_dd_limit=0.2)
        s = out.sizings[0]
        assert s.size_fraction == 0.0 and "T1" in s.reason


class TestMicroWiring:
    """Addendum 160: the scheduler's envelope derives from the engine,
    zeroed while the effective budget is zero, hard-capped per class."""

    def _out(self, tmp_path, ceiling):
        return compute_envelope(
            tmp_path / "env.jsonl", computed_on="2026-09-01",
            book_returns=_rets(200), ladder_ceiling_fraction=ceiling,
            class_vols={"spot_equity": 0.01},
            strategies=[{"strategy_id": f"S-{i}",
                         "slot_class": "spot_equity",
                         "forward_returns": _rets(120),
                         "current_drawdown": 0.0} for i in range(3)],
            ruled_dd_limit=0.2)

    def test_zero_effective_budget_zeroes_every_class(self, tmp_path):
        out = self._out(tmp_path, 0.0)
        env, version = scheduler_envelope(
            out, {"spot_equity": 50, "screened_fund": 0})
        assert env == {"spot_equity": {"slots": 0},
                       "screened_fund": {"slots": 0}}
        assert version.endswith("+zero-effective")

    def test_engine_slots_flow_and_the_unsigned_cap_holds(self, tmp_path):
        out = self._out(tmp_path, 0.02)
        env, version = scheduler_envelope(
            out, {"spot_equity": 50, "screened_fund": 0})
        assert env["spot_equity"]["slots"] == out.slots["spot_equity"]
        assert env["spot_equity"]["slots"] > 0
        # a class capped at zero in the ruled YAML stays zero even if
        # the engine computed room for it
        assert env["screened_fund"]["slots"] == 0
        assert version == out.version


class TestSwitches:
    def test_a_returns_shaped_binary_kill_is_unrepresentable(self, tmp_path):
        with pytest.raises(SwitchMisuse, match="T-R5"):
            trip_operational("bad_performance", detail="down 10%",
                             kill_switch_path=tmp_path / "ks.json")

    def test_an_operational_fault_flips_the_estate_switch(self, tmp_path):
        ks = tmp_path / "ks.json"
        s = trip_operational("parity_defect",
                             detail="signal flip on recomputation",
                             kill_switch_path=ks)
        assert s.action == "halt_all" and s.multiplier == 0.0
        assert json.loads(ks.read_text())["enabled"] is False

    def test_drawdown_derisks_in_steps_on_the_ruled_limit(self):
        half = evaluate_risk_tier(book_drawdown=0.11,
                                  ruled_dd_limit=0.2,
                                  es_used_fraction=0.5)
        assert half.multiplier == 0.5
        quarter = evaluate_risk_tier(book_drawdown=0.16,
                                     ruled_dd_limit=0.2,
                                     es_used_fraction=0.5)
        assert quarter.multiplier == 0.25
        at = evaluate_risk_tier(book_drawdown=0.2, ruled_dd_limit=0.2,
                                es_used_fraction=0.5)
        assert at.multiplier == 0.0 and "R-CL-16" in at.reason

    def test_the_breaker_fails_closed_until_reviewed(self):
        tripped = evaluate_circuit_breaker(day_return=-0.06,
                                           target_daily_vol=0.01,
                                           review_recorded=False)
        assert tripped.action == "halt_new"
        cleared = evaluate_circuit_breaker(day_return=-0.06,
                                           target_daily_vol=0.01,
                                           review_recorded=True)
        assert cleared.action == "none"

    def test_the_most_cautious_voice_wins(self):
        states = [SwitchState(2, "derisk", 0.5, "dd", "half"),
                  SwitchState(3, "none", 1.0, "", "fine"),
                  SwitchState(1, "halt_all", 0.0, "fault", "stop")]
        assert combined_multiplier(states) == 0.0

    def test_an_empty_evaluation_fails_closed(self):
        """The break-test's find: no tiers evaluated must never mean
        full exposure."""
        assert combined_multiplier([]) == 0.0


class TestBreakSession:
    def test_the_budget_is_monotone_in_risk_and_binds_the_wild_book(self):
        """The vacuity break, pinned properly: a wilder book earns a
        STRICTLY smaller fraction, and f x p99 never breaches the 30%
        floor. (A calm book earning 1.0 is a real verdict — the ladder
        clamps it — so the pin is monotonicity, not f < 1 everywhere.)"""
        import random
        random.seed(7)
        calm = [random.gauss(0.0006, 0.008) for _ in range(250)]
        random.seed(7)
        wild = [random.gauss(0.0006, 0.045) for _ in range(250)]
        f_calm, f_wild = es_budget_fraction(calm), es_budget_fraction(wild)
        assert f_wild < f_calm
        assert 0.0 < f_wild < 1.0
        from adaptive_apex.research.monte_carlo import path_risk
        risk = path_risk(wild, seed=20260831)
        assert f_wild * risk.maxdd_p99 <= risk.ruin_threshold + 1e-6

    def test_a_non_positive_book_gets_zero_with_no_sample_lottery(self):
        """The direct mean check: zero regardless of what a lucky
        resample might have said."""
        import random
        random.seed(7)
        rets = [random.gauss(-0.0004, 0.012) for _ in range(250)]
        rets[0] -= sum(rets)          # force the observed sum <= 0
        assert es_budget_fraction(rets) == 0.0

    def test_noisy_kelly_is_capped_at_one(self):
        rets = [0.002 + (0.0001 if i % 2 else -0.0001)
                for i in range(60)]        # tiny var, big mean ratio
        assert kelly_fraction(rets) == 1.0
