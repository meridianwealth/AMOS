"""F245 / CL-914, R-CL914-1 (S7), built PROVISIONAL: the authority ladder steps once a night.

research/R-CL914-authority-ladder-boundary-four-steps.md (four steps READY; results 44c45e08 against
the pre-registration e8424bd1 and the gate af0a8dfb). Each RED plant is the fault as shipped (nothing
steps; quarantine absorbing) and each has a GREEN twin on the same path that must NOT move.

What these pin:
  * a QUARANTINED suite returns to AMBER_ONLY after QUARANTINE_EXPIRY_RUNS clean runs (an EXPIRY, not
    evidence of repair: the gate's I2 failed for clustered checkers), and not one run sooner;
  * one step a night: a second call on the same run_on does nothing (gate I6);
  * promotion is looked at only on the first night of a new phase (phase_calendar); demotion is
    immediate;
  * a barred suite (NOT_ELIGIBLE_FOR_RED, R-CL114-1 E) is never promoted;
  * the clean-run count is DERIVED from the two ledgers when the ladder lacks it (on the night of the
    build, or a lost ladder file), never started at zero (gate I4);
  * the nightly's step 1 (`apply_to_ladder`) steps the ladder after tonight's runs are charged;
  * the built step and the gate's (S7) wrapper give the same rung on the same sequence.
"""
from __future__ import annotations

import importlib.util
import json
import os
import random

from adaptive_apex.health import authority, false_alarms
from adaptive_apex.health.authority import (AMBER_ONLY, QUARANTINED, RED_TRIGGER, AuthorityLadder,
                                            SuiteRecord)

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _q(clean):
    return SuiteRecord(suite="correct.mutation_drill", rung=QUARANTINED, runs=90, false_alarms=6,
                       consecutive_false_alarms=0, mutation_recall=1.0, clean_runs=clean,
                       quarantine_note="2026-10-23: 2 consecutive false alarms (H10)")


def _eligible(rung=AMBER_ONLY, suite="grounded.deterministic", stepped_on="2026-12-30"):
    return SuiteRecord(suite=suite, rung=rung, runs=400, false_alarms=0, consecutive_false_alarms=0,
                       mutation_recall=1.0, clean_runs=400, stepped_on=stepped_on)


# ---- quarantine ends (RED plant: absorbing) / not one run sooner (GREEN twin) --------------------

def test_cl914_quarantine_expires_after_the_window_of_clean_runs():
    s = _q(authority.QUARANTINE_EXPIRY_RUNS)
    assert s.step_night("2026-12-03") == AMBER_ONLY
    assert s.quarantine_note is None


def test_cl914_twin_quarantine_holds_one_run_short_of_the_window():
    s = _q(authority.QUARANTINE_EXPIRY_RUNS - 1)
    assert s.step_night("2026-12-03") == QUARANTINED


def test_cl914_window_is_cl270s_28_reused_and_marked_provisional():
    assert authority.QUARANTINE_EXPIRY_RUNS == 28
    assert "PROVISIONAL" in authority.QUARANTINE_EXPIRY_BASIS
    assert "R-CL914-1" in authority.QUARANTINE_EXPIRY_BASIS


# ---- one step a night (gate I6) -----------------------------------------------------------------

def test_cl914_one_step_a_night_even_when_called_twice_on_a_boundary():
    s = SuiteRecord(suite="grounded.deterministic", rung=QUARANTINED, runs=400, false_alarms=0,
                    consecutive_false_alarms=0, mutation_recall=1.0, clean_runs=400,
                    stepped_on="2026-12-31")
    assert s.step_night("2027-01-01") == AMBER_ONLY
    assert s.step_night("2027-01-01") == AMBER_ONLY        # not RED_TRIGGER on the same night


# ---- promotion on the phase boundary only; demotion immediate -----------------------------------

def test_cl914_promotion_waits_for_the_phase_boundary():
    s = _eligible(stepped_on="2026-12-30")
    assert s.step_night("2026-12-31") == AMBER_ONLY        # same phase: not looked at
    assert s.step_night("2027-01-01") == RED_TRIGGER       # first night of 2027-Q1


def test_cl914_twin_first_ever_step_is_not_a_boundary():
    s = _eligible(stepped_on=None)
    assert s.step_night("2027-01-01") == AMBER_ONLY
    assert s.stepped_on == "2027-01-01"


def test_cl914_a_missed_first_night_still_finds_the_boundary():
    s = _eligible(stepped_on="2026-12-30")
    assert s.step_night("2027-01-03") == RED_TRIGGER       # nightly did not run on the 1st


def test_cl914_demotion_is_immediate_off_the_boundary():
    s = _eligible(rung=RED_TRIGGER, stepped_on="2027-01-01")
    s.runs = 100
    s.record_run(false_alarm=True, run_on="2027-01-02")    # 1/101: rate now over the floor
    assert s.step_night("2027-01-02") == AMBER_ONLY


def test_cl914_a_barred_suite_is_never_promoted():
    s = _eligible(suite="double_loop.reask", stepped_on="2026-12-30")
    assert s.step_night("2027-01-01") == AMBER_ONLY


# ---- the clean-run count -----------------------------------------------------------------------

def test_cl914_record_run_keeps_the_clean_count():
    s = SuiteRecord(suite="x", clean_runs=3)
    s.record_run(false_alarm=False, run_on="2026-12-01")
    assert s.clean_runs == 4
    s.record_run(false_alarm=True, run_on="2026-12-02")
    assert s.clean_runs == 0


def test_cl914_an_unknown_clean_count_never_lifts():
    s = _q(None)
    assert s.step_night("2026-12-03") == QUARANTINED


def _stores(tmp_path, checker, run_days, fa_days):
    with open(tmp_path / "harness_ledger.jsonl", "w", encoding="utf-8") as fh:
        for d in run_days:
            fh.write(json.dumps({"checker": checker, "run_on": d, "question_id": "Q", "outcome": "GREEN"}) + "\n")
    with open(tmp_path / "false_alarms.jsonl", "w", encoding="utf-8") as fh:
        for d in fa_days:
            fh.write(json.dumps({"checker": checker, "recorded_on": d, "order_id": f"WO-{d}",
                                 "suite": None}) + "\n")


def _days(n, start=1):
    import datetime as dt
    d0 = dt.date(2026, 10, 1)
    return [(d0 + dt.timedelta(days=i)).isoformat() for i in range(start - 1, start - 1 + n)]


def test_cl914_the_count_is_derived_from_the_ledgers_not_started_at_zero(tmp_path):
    days = _days(40)
    _stores(tmp_path, "CORRECT", days, [days[9], days[9]])   # two on night 10: quarantined; 30 clean after
    lad = AuthorityLadder(root=str(tmp_path))
    lad.suites["correct.mutation_drill"] = _q(None)
    false_alarms.apply_to_ladder(lad, "2026-11-10", [], {"correct.mutation_drill": 1.0},
                                 health_root=str(tmp_path))
    rec = lad.suites["correct.mutation_drill"]
    assert rec.clean_runs == 31                              # 30 from the ledgers + tonight's clean run
    assert rec.rung == AMBER_ONLY                            # the nightly stepped it out


def test_cl914_twin_a_recent_false_alarm_keeps_it_quarantined(tmp_path):
    days = _days(40)
    _stores(tmp_path, "CORRECT", days, [days[9], days[9], days[35]])
    lad = AuthorityLadder(root=str(tmp_path))
    lad.suites["correct.mutation_drill"] = _q(None)
    false_alarms.apply_to_ladder(lad, "2026-11-10", [], {"correct.mutation_drill": 1.0},
                                 health_root=str(tmp_path))
    rec = lad.suites["correct.mutation_drill"]
    assert rec.clean_runs == 5
    assert rec.rung == QUARANTINED


def test_cl914_the_nightly_steps_once_even_if_rerun(tmp_path):
    days = _days(40)
    _stores(tmp_path, "CORRECT", days, [days[9], days[9]])
    lad = AuthorityLadder(root=str(tmp_path))
    lad.suites["correct.mutation_drill"] = _q(None)
    for _ in range(2):
        false_alarms.apply_to_ladder(lad, "2026-11-10", [], {"correct.mutation_drill": 1.0},
                                     health_root=str(tmp_path))
    assert lad.suites["correct.mutation_drill"].stepped_on == "2026-11-10"


def test_cl914_persisted_and_reloaded_keeps_the_new_fields(tmp_path):
    lad = AuthorityLadder(root=str(tmp_path))
    lad.suites["x"] = SuiteRecord(suite="x", clean_runs=7, stepped_on="2026-12-02")
    lad.persist()
    again = AuthorityLadder(root=str(tmp_path))
    assert again.suites["x"].clean_runs == 7
    assert again.suites["x"].stepped_on == "2026-12-02"


# ---- the built step equals the gate's (S7) wrapper ----------------------------------------------

def _gate():
    p = os.path.join(REPO, "scripts", "mc_cl914_ladder_step.py")
    spec = importlib.util.spec_from_file_location("mc_cl914_ladder_step", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_cl914_built_step_matches_the_gate_wrapper():
    gate = _gate()
    import datetime as dt
    rng = random.Random(914)
    for _ in range(60):
        p = rng.choice([0.0, 0.002, 0.02, 0.1])
        a = SuiteRecord(suite="sim.a", mutation_recall=1.0, clean_runs=0)
        b = SuiteRecord(suite="sim.b", mutation_recall=1.0)
        clean, last = 0, None
        for i in range(400):
            on = (dt.date(2026, 11, 1) + dt.timedelta(days=i)).isoformat()
            k = (rng.randint(1, 3) if rng.random() < p else 0)
            for r in (a, b):
                r.record_run(false_alarm=k > 0, run_on=on)
                for _ in range(k - 1):
                    r.record_false_alarm(on)
            clean = 0 if k else clean + 1
            a.step_night(on)
            last = gate.step("S7", b, on, last, clean, {})
            assert a.rung == b.rung, (p, on)
