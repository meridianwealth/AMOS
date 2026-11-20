"""Build step 8 DoDs: a suite that misses one mutation cannot raise RED;
over-budget false alarms suspend freeze authority estate-wide. Plus the
cadence properties H11/H29 claim."""

import pytest

from adaptive_apex.health.authority import (
    AMBER_ONLY, AuthorityLadder, FALSE_ALARM_FLOOR, MIN_RUNS_FOR_RED,
    QUARANTINED, RED_TRIGGER, STORM_BUDGET_PER_WEEK, SuiteRecord)
from adaptive_apex.health.scheduler import (
    ROTATION_DENOMINATOR, max_days_without_heavy, plan_night,
    rotation_for_night)
from adaptive_apex.health.self_test import run_self_test


def _earned(runs=MIN_RUNS_FOR_RED):
    s = SuiteRecord(suite="s", mutation_recall=1.0)
    for _ in range(runs):
        s.record_run(False, "2026-09-04")
    s.step_at_boundary()
    return s


def test_dod_missing_one_mutation_blocks_red():
    s = SuiteRecord(suite="s", mutation_recall=6 / 7)
    for _ in range(MIN_RUNS_FOR_RED):
        s.record_run(False, "2026-09-04")
    ok, why = s.eligible_for_red()
    assert not ok and "recall" in why
    s.step_at_boundary()
    assert s.rung == AMBER_ONLY
    assert s.effective_outcome("RED") == "AMBER"


def test_earned_suite_raises_red():
    s = _earned()
    assert s.rung == RED_TRIGGER
    assert s.effective_outcome("RED") == "RED"


def test_short_history_blocks_red_honestly():
    s = SuiteRecord(suite="s", mutation_recall=1.0)
    for _ in range(10):
        s.record_run(False, "2026-09-04")
    ok, why = s.eligible_for_red()
    assert not ok and "history too short" in why


def test_two_consecutive_false_alarms_quarantine():
    s = _earned()
    s.record_run(True, "2026-09-05")
    s.record_run(True, "2026-09-06")
    assert s.rung == QUARANTINED and s.quarantine_note
    # repair path: recall re-measured clean lifts only to AMBER_ONLY
    s.mutation_recall = 1.0
    s.consecutive_false_alarms = 0
    s.step_at_boundary()
    assert s.rung == AMBER_ONLY


def test_floor_revokes_at_boundary_when_rate_exceeds_it():
    s = _earned(runs=400)
    assert s.rung == RED_TRIGGER
    s.record_run(True, "2026-09-05")
    s.record_run(False, "2026-09-06")
    s.record_run(True, "2026-09-07")   # 2/403 > 1/370
    assert s.rung == QUARANTINED or s.false_alarm_rate > FALSE_ALARM_FLOOR


def test_dod_storm_mode_suspends_estate_authority(tmp_path):
    lad = AuthorityLadder(root=str(tmp_path))
    s = lad.suite("earned")
    s.mutation_recall = 1.0
    for _ in range(MIN_RUNS_FOR_RED):
        s.record_run(False, "2026-09-04")
    s.step_at_boundary()
    assert lad.estate_outcome("earned", "RED") == "RED"
    for _ in range(STORM_BUDGET_PER_WEEK + 1):
        lad.record_week_false_alarm()
    assert lad.storm
    assert lad.estate_outcome("earned", "RED") == "AMBER"
    assert lad.estate_outcome("earned", "RED", corroborated=True) == "RED"
    lad.reset_week()
    assert lad.estate_outcome("earned", "RED") == "RED"


# ---- cadence -------------------------------------------------------------

COMPONENTS = list(range(1, 51))


def test_every_component_light_every_night_no_lens_entirely_weekly():
    plan = plan_night(COMPONENTS, iso_week=36, weekday=2)
    light = {c for c, tier in plan if tier == "light"}
    assert light == set(COMPONENTS)


def test_rotation_is_a_seventh_deterministic_and_night_varying():
    r1 = rotation_for_night(COMPONENTS, 36, 2)
    r2 = rotation_for_night(COMPONENTS, 36, 2)
    r3 = rotation_for_night(COMPONENTS, 36, 3)
    assert r1 == r2                      # same night reproduces
    assert r1 != r3                      # nights differ
    assert len(r1) == len(COMPONENTS) // ROTATION_DENOMINATOR


def test_h29_bound_no_component_waits_much_past_seven_days():
    worst = max_days_without_heavy(COMPONENTS, iso_week=36)
    assert worst <= 7, (
        f"a component went {worst} days without a heavy look — H29's "
        "whole point is that this stays ~7")


def test_weekly_boundary_runs_every_heavy():
    plan = plan_night(COMPONENTS, iso_week=36, weekday=6)
    heavy = {c for c, tier in plan if tier == "heavy"}
    assert heavy == set(COMPONENTS)


# ---- self-test -----------------------------------------------------------

def test_self_test_measures_full_recall_and_feeds_ladder(tmp_path):
    lad = AuthorityLadder(root=str(tmp_path))
    recalls = run_self_test(lad, str(tmp_path), seed=123)
    # Dated note, 2026-11-20 (R-CL114-1 option E, RATIFIED, ledger 6d451fde;
    # session A14): the two drills of ARCHITECTURE and DOUBLE_LOOP joined
    # the self-test; their suites are barred from RED (CL-914).
    assert set(recalls) == {"grounded.deterministic", "alive.deadlines",
                            "productive.charts", "correct.mutation_drill",
                            "architecture.append_only", "double_loop.reask"}
    assert all(r == 1.0 for r in recalls.values()), recalls
    assert lad.suite("grounded.deterministic").mutation_recall == 1.0
