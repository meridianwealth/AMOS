"""Fully-live wiring: tier selection is pure and correct; the weekly
harmony re-run holds its three directions on the provenance's own 20-seed
means (single seeds are noisy by measurement: seed 9000 alone reads
-0.012 while the 20-seed mean is positive)."""

import statistics

import adaptive_apex.research.design_sims.harmonysim_repro as hsim
from adaptive_apex.health.scheduler import calendar_cell, is_weekly_boundary
from adaptive_apex.health.checkers.harmony import direction_receipt


def test_calendar_cell_and_weekly_boundary_are_pure_and_correct():
    # 2026-09-06 was a Sunday (isocalendar weekday 7 -> idx 6).
    assert calendar_cell("2026-09-06")[1] == 6
    assert is_weekly_boundary("2026-09-06")
    assert not is_weekly_boundary("2026-09-07")   # Monday
    assert calendar_cell("2026-09-07") == calendar_cell("2026-09-07")


def test_weekly_harmony_directions_hold_on_20_seed_means():
    gains = [hsim.harmony_learning(seed=9000 + i)["matured_genuine_gain"]
             for i in range(20)]
    chases = [hsim.harmony_learning(seed=9000 + i)["chasing_false_multiple"]
              for i in range(20)]
    cov_q = [hsim.coverage_quota(seed=9100 + i)["coverage_quota"]
             for i in range(20)]
    cov_n = [hsim.coverage_quota(seed=9100 + i)["coverage_none"]
             for i in range(20)]
    r = direction_receipt("2026-09-07",
                          matured_gain=statistics.fmean(gains),
                          chasing_false_multiple=statistics.fmean(chases),
                          coverage_with_quota=statistics.fmean(cov_q),
                          coverage_without_quota=statistics.fmean(cov_n))
    assert r.outcome == "GREEN", r.detail
    # And the single-seed noise that mandated the means is real:
    assert min(gains) < 0 < statistics.fmean(gains)
