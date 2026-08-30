"""The promotion judge: four verdicts by construction, a returns alarm
that provably cannot demote, and the T-R14 fork routing a wasted edge
and a dead edge differently.

Build order P4's DoD, pinned.
"""

import pytest

from adaptive_apex.testing.promotion_judge import (
    JudgeMisuse, PrecisionResult, Verdict, calibrate_h, capture_ratio,
    cusum_statistic, discriminate_decay, judge_promotion, shortfall_ci_gate)

OK_PRECISION = PrecisionResult(True, 40, 1.0, 2.0, "half-width fine")
NO_PRECISION = PrecisionResult(False, 12, float("inf"), 2.0, "n=12")
QUIET = {"shortfall_vs_dial": 0.0, "execution_delay": 0.0,
         "regime_lag": 0.0}


class TestCalibration:
    def test_h_is_monotone_in_the_run_length(self):
        assert calibrate_h(target_arl=1000) > calibrate_h(target_arl=100)

    def test_cusum_accumulates_only_above_the_reference(self):
        assert cusum_statistic([0.1] * 10, k=0.5) == 0.0
        assert cusum_statistic([2.0] * 5, k=0.5) == pytest.approx(7.5)


class TestPrecision:
    def test_the_thirty_floor_and_the_quarter_dial(self):
        r = shortfall_ci_gate([5.0] * 20, cost_dial_bps=8.0)
        assert not r.met and "30 floor" in r.reason
        tight = shortfall_ci_gate([5.0 + 0.01 * (i % 3) for i in range(60)],
                               cost_dial_bps=8.0)
        assert tight.met and tight.half_width <= 2.0


class TestVerdicts:
    def test_promote_on_the_full_gate(self):
        v = judge_promotion(stage="T1", dial_cusums=QUIET, h=5.0,
                            dials_crossed=[], stopout_breached=False,
                            precision=OK_PRECISION, full_gate_met=True)
        assert v.verdict == "promote" and v.stage_after == "T2"

    def test_hold_below_precision(self):
        v = judge_promotion(stage="T1", dial_cusums=QUIET, h=5.0,
                            dials_crossed=[], stopout_breached=False,
                            precision=NO_PRECISION, full_gate_met=True)
        assert v.verdict == "hold" and "T-R3" in v.reason

    def test_one_dial_alarm_demotes_immediately(self):
        v = judge_promotion(stage="T2",
                            dial_cusums={**QUIET,
                                         "shortfall_vs_dial": 9.0},
                            h=5.0, dials_crossed=[],
                            stopout_breached=False,
                            precision=OK_PRECISION, full_gate_met=True)
        assert v.verdict == "demote" and v.stage_after == "T1"
        assert "shortfall_vs_dial" in v.channels_fired

    def test_stopout_retires_over_everything(self):
        v = judge_promotion(stage="T3", dial_cusums=QUIET, h=5.0,
                            dials_crossed=["cost"],
                            stopout_breached=True,
                            precision=OK_PRECISION, full_gate_met=True)
        assert v.verdict == "retire" and v.channels_fired == ("stopout",)

    def test_a_returns_only_alarm_provably_cannot_demote(self):
        """The MC's own lesson: 35% false kills. Returns drift is amber,
        never a verdict."""
        v = judge_promotion(stage="T2", dial_cusums=QUIET, h=5.0,
                            dials_crossed=[], stopout_breached=False,
                            precision=OK_PRECISION, full_gate_met=False,
                            returns_cusum=99.0)
        assert v.verdict == "hold"
        assert any("amber" in a for a in v.amber)

    def test_a_non_dial_channel_is_refused(self):
        with pytest.raises(JudgeMisuse, match="HIGH-SIGNAL"):
            judge_promotion(stage="T1",
                            dial_cusums={"returns": 1.0}, h=5.0,
                            dials_crossed=[], stopout_breached=False,
                            precision=OK_PRECISION, full_gate_met=False)


class TestDecayFork:
    def test_a_dead_edge_retires_and_a_wasted_edge_revalidates(self):
        dead = discriminate_decay(edge_present=False, capture=None,
                                  prior_capture=None)
        assert dead["route"] == "retire_dead_edge"
        wasted = discriminate_decay(edge_present=True, capture=0.4,
                                    prior_capture=0.7)
        assert wasted["route"] == "revalidate_convention"
        assert "never a recipe edit" in wasted["reason"]
        v = judge_promotion(stage="T2", dial_cusums=QUIET, h=5.0,
                            dials_crossed=[], stopout_breached=False,
                            precision=OK_PRECISION, full_gate_met=False,
                            decay_route=dead)
        assert v.verdict == "retire"

    def test_capture_against_nothing_is_not_a_measurement(self):
        assert capture_ratio(0.1, 0.0) is None
        assert capture_ratio(0.06, 0.10) == pytest.approx(0.6)
