"""CL-77 component (5): every look's p-value logged, BHY over the vector at
phase end (ruled 2026-10-07, note under addendum 481)."""

from __future__ import annotations

import math

import pytest

from adaptive_apex.research.look_ledger import (
    PHASE_FDR_LEVEL, Look, LookLedgerMisuse, bhy_power_floor,
    calibration_can_reach, draws_needed, harmonic, looks_from_trials,
    p_from_summary, phase_end_control, step_up)
from adaptive_apex.research.trial_registry import Trial, TrialType


def test_harmonic_is_the_by_constant():
    assert harmonic(1) == 1.0
    assert math.isclose(harmonic(4), 1 + 1 / 2 + 1 / 3 + 1 / 4)


def test_step_up_matches_the_bh_definition_by_hand():
    # m=5, q=0.05: thresholds 0.01, 0.02, 0.03, 0.04, 0.05
    p = [0.009, 0.5, 0.025, 0.031, 0.9]
    rej, thr = step_up(p, q=0.05, c=1.0)
    # sorted: .009(1) .025(2) .031(3) .5 .9 — .031 > .03, .025 > .02? 0.025 > 0.02
    # largest i with p_(i) <= i q/m: i=1 only
    assert rej == (0,)
    assert math.isclose(thr, 0.01)


def test_step_up_admits_a_later_rank_that_rescues_earlier_ones():
    p = [0.011, 0.012, 0.013]           # each above 0.01 alone, all <= 0.05·3/3
    rej, _ = step_up(p, q=0.05, c=1.0)
    assert rej == (0, 1, 2)


def test_bhy_is_never_more_permissive_than_bh():
    p = [0.0001 * i for i in range(1, 60)] + [0.5] * 40
    looks = [Look(trial_id=f"SCREEN-X-{i}", p_value=v) for i, v in enumerate(p)]
    c = phase_end_control(looks, phase="P1")
    assert set(c.discoveries) <= set(c.bh_discoveries)
    assert len(c.discoveries) < len(c.bh_discoveries)


def test_a_look_without_a_p_value_counts_in_m_and_is_never_a_discovery():
    looks = [Look("SCREEN-A", 0.0001), Look("SCREEN-B", None),
             Look("SCREEN-C", None)]
    c = phase_end_control(looks, phase="P1")
    assert c.m == 3 and c.m_unscored == 2 and c.m_measured == 1
    assert "SCREEN-B" not in c.discoveries
    assert c.notes and "count in m" in c.notes[0]


def test_dropping_unscored_looks_would_loosen_the_bar():
    """Why they stay: the same strong p passes at m=1 and fails at m=400."""
    alone = phase_end_control([Look("SCREEN-A", 0.002)], phase="P")
    crowd = phase_end_control([Look("SCREEN-A", 0.002)]
                              + [Look(f"SCREEN-{i}", None) for i in range(399)],
                              phase="P")
    assert alone.discoveries == ("SCREEN-A",)
    assert crowd.discoveries == ()


def test_duplicate_trial_ids_and_empty_phases_are_refused():
    with pytest.raises(LookLedgerMisuse):
        phase_end_control([Look("SCREEN-A", 0.1), Look("SCREEN-A", 0.2)], phase="P")
    with pytest.raises(LookLedgerMisuse):
        phase_end_control([], phase="P")
    with pytest.raises(LookLedgerMisuse):
        Look("SCREEN-A", 1.5)


def test_only_the_p_prefix_is_read_as_a_measurement():
    assert p_from_summary("p=0.0123 (floor 0.0010, 999 draws ...) edge present") == 0.0123
    assert p_from_summary("p=1e-05 edge present") == 1e-05
    assert p_from_summary("edge present: on 3.10 vs off 1.20 bps/day, dev only") is None
    assert p_from_summary(None) is None


def test_looks_from_trials_reads_screens_only_and_counts_unresolved():
    ts = [Trial(trial_id="SCREEN-A-1D-TREND-2026-10-07-01", date="2026-10-07",
                trial_type=TrialType.EPISODE, basis="edge screen basis text here",
                result_summary="p=0.0300 edge present"),
          Trial(trial_id="SCREEN-B-1D-TREND-2026-10-07-01", date="2026-10-07",
                trial_type=TrialType.EPISODE, basis="edge screen basis text here"),
          Trial(trial_id="S-BG-0001", date="2026-10-07",
                trial_type=TrialType.EPISODE, basis="a spawned strategy basis"),
          Trial(trial_id="SCREEN-C-1D-TREND-2026-10-06-01", date="2026-10-06",
                trial_type=TrialType.EPISODE, basis="edge screen basis text here",
                result_summary="p=0.0100")]
    looks = looks_from_trials(ts, on="2026-10-07")
    assert [lk.trial_id[:8] for lk in looks] == ["SCREEN-A", "SCREEN-B"]
    assert looks[0].p_value == 0.03 and looks[1].p_value is None


def test_the_calibration_floor_against_the_bhy_bar():
    """The ruling's reversal condition, computable: 999 draws (screen_core's
    default) cannot reach a lone BHY discovery once m is in the tens."""
    assert calibration_can_reach(1, 999)
    assert not calibration_can_reach(1000, 999)
    m = 1000
    d = draws_needed(m)
    assert calibration_can_reach(m, d) and not calibration_can_reach(m, d - 1)
    assert math.isclose(bhy_power_floor(1), PHASE_FDR_LEVEL)
