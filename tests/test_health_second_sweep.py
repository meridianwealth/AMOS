"""Second wiring sweep (2026-09-05): break-tests for every newly wired
monitor — each fires on a planted defect of its class — plus the backfill
rules (measured history only, idempotent, floor honoured)."""

import json
import os

import pytest

from adaptive_apex.health.backfill import backfill
from adaptive_apex.health.checkers.alive import AliveBaselines, BASELINE_FLOOR
from adaptive_apex.health.monitors import (
    AMBER, GREEN, RED, SKIPPED, MonitorContext, build_registry,
    coverage_of, run_all)


def _ctx(tmp_path, root=None):
    return MonitorContext(run_on="2026-09-05", now=1.799e9,
                          root=str(root or tmp_path),
                          health_root=str(tmp_path / "health"))


def _write_json(root, rel, obj):
    p = os.path.join(str(root), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)


def _write_jsonl(root, rel, rows):
    p = os.path.join(str(root), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


REG = build_registry()


# ---- break-tests: planted defect per newly wired monitor ------------------

def test_c3_fires_on_blank_ceiling_without_basis(tmp_path):
    _write_json(tmp_path, "data/prospecting/envelope_phase1.json", {
        "envelope_version": 1,
        "budgets": {"tokens": {"ceiling": None, "basis": ""}}})
    res = REG["Q3.C1"](_ctx(tmp_path))
    assert res.outcome == RED and "BLANK" in res.detail


def test_c3_accepts_ruled_no_ceiling(tmp_path):
    _write_json(tmp_path, "data/prospecting/envelope_phase1.json", {
        "envelope_version": 1,
        "budgets": {"tokens": {"ceiling": None,
                               "basis": "Hussain 2026-09-02: no ceiling"}}})
    assert REG["Q3.C1"](_ctx(tmp_path)).outcome == GREEN


def test_c10_fires_on_failed_worlds_and_missing_seed(tmp_path):
    _write_json(tmp_path, "data/prospecting/crowding_gate.json", {
        "passed": False, "worlds": {"A": 0.0}, "seed_base": None,
        "residual_method": None, "run_on": "2026-09-04"})
    res = REG["Q10.C1"](_ctx(tmp_path))
    assert res.outcome == RED
    assert "did NOT pass" in res.detail and "seed" in res.detail


def test_c18_fires_on_block_without_station(tmp_path):
    _write_json(tmp_path, "data/tester/blocked_snapshot.json", {
        "as_of": "2026-09-05", "blocked": ["S1"], "station": ""})
    assert REG["Q18.C1"](_ctx(tmp_path)).outcome == RED


def test_c19_fires_on_lag_without_kc4_trial(tmp_path):
    _write_json(tmp_path, "data/forward/regime_lag_dial.json", {
        "regime_lag_dial_bars": 3, "trial_id": None})
    res = REG["Q19.C1"](_ctx(tmp_path))
    assert res.outcome == RED and "trial id" in res.detail


def test_c21_fires_on_kk_effect_without_screen_trial(tmp_path):
    _write_json(tmp_path, "data/forward/loop_kk_queue.json", {
        "effects": {"carry": {"X/Y": {"screen": {"result": "edge absent"}}}}})
    res = REG["Q21.C1"](_ctx(tmp_path))
    assert res.outcome == RED and "without a trial id" in res.detail


def test_c27_fires_on_adjusted_pilot_outcome(tmp_path):
    _write_json(tmp_path, "data/forward/loop_extended_pilots.json", {
        "cases": {"S1": {"family": "f",
                         "first": {"outcome": "adjusted", "window": 100}}}})
    res = REG["Q27.C1"](_ctx(tmp_path))
    assert res.outcome == RED and "adjusted" in res.detail


def test_c30_fires_on_judge_record_without_doors_or_clustering(tmp_path):
    _write_jsonl(tmp_path, "data/calibration/judge_calibration.jsonl", [
        {"batch_id": "B1", "strategy_id": "S1", "g1_state": "PASSED"}])
    res = REG["Q30.C1"](_ctx(tmp_path))
    assert res.outcome == RED
    assert "doors" in res.detail and "effective-N" in res.detail


def test_c33_fires_on_unpassed_scorecard_in_registry(tmp_path):
    _write_jsonl(tmp_path, "data/tester/registry.jsonl", [
        {"strategy_id": "S1", "spec_hash": "aa", "verified_on": "2026-09-01",
         "scorecard_status": "parked"}])
    res = REG["Q33.C1"](_ctx(tmp_path))
    assert res.outcome == RED and "authority" in res.detail


def test_c34_fires_on_parity_mismatch_row(tmp_path):
    _write_jsonl(tmp_path, "data/tester/t0_parity.jsonl", [
        {"strategy_id": "S1", "data_date": "2026-09-01", "spec_hash": "aa",
         "verdict": "MISMATCH", "flips": ["sig"]}])
    res = REG["Q34.C1"](_ctx(tmp_path))
    assert res.outcome == RED and "S1" in res.detail


def test_c44_fires_on_envelope_drifting_from_ruled_figures(tmp_path):
    _write_json(tmp_path, "data/tester/t2_envelope_v1.json", {
        "pilot_notional_gbp": 50, "max_concurrent_pilots": 40,
        "pilot_capital_ceiling_gbp": 1000,
        "basis": "operator's resolved task (addendum 183)"})
    res = REG["Q44.C1"](_ctx(tmp_path))
    assert res.outcome == RED and "GBP 25" in res.detail


def test_c46_fires_on_missing_drill_record(tmp_path):
    _write_json(tmp_path, "data/kill_switch.json", {"enabled": True})
    res = REG["Q46.C1"](_ctx(tmp_path))
    assert res.outcome == AMBER and "drill" in res.detail


def test_c46_green_with_switch_and_drill(tmp_path):
    _write_json(tmp_path, "data/kill_switch.json", {"enabled": True})
    _write_json(tmp_path, "data/loop_state/sim_kill_switch.json", {
        "enabled": True, "tripped_by": "planted signal flip",
        "detail": "planted"})
    assert REG["Q46.C1"](_ctx(tmp_path)).outcome == GREEN


# ---- backfill --------------------------------------------------------------

def _dated_store(tmp_path, n_days):
    # t0_parity.jsonl is component 34's wired artifact; data_date is one
    # of the backfiller's recognised date fields.
    rows = [{"strategy_id": "S1", "data_date": f"2026-08-{d:02d}",
             "verdict": "PARITY_OK", "spec_hash": "aa", "flips": []}
            for d in range(1, n_days + 1) for _ in range(3)]
    _write_jsonl(tmp_path, "data/tester/t0_parity.jsonl", rows)


def test_backfill_seeds_measured_gaps_and_is_idempotent(tmp_path):
    _dated_store(tmp_path, 25)
    ctx = _ctx(tmp_path)
    seeded = backfill(ctx)
    # component 33/34 artifacts wired to tester stores exist? only
    # loop_progress-backed stages seed here; find any seeded stage:
    assert any(v >= 20 for v in seeded.values() if v), seeded
    seeded2 = backfill(_ctx(tmp_path))
    assert seeded2 == {}      # marker makes re-runs a no-op


def test_backfill_respects_the_floor_never_invents(tmp_path):
    _dated_store(tmp_path, 3)      # 2 gaps only — below the floor
    ctx = _ctx(tmp_path)
    backfill(ctx)
    alive = AliveBaselines(root=str(tmp_path / "health"))
    for stage, xs in alive.samples.items():
        if len(xs) < BASELINE_FLOOR:
            assert alive.deadline(stage) is None   # stays unmeasured


def test_second_sweep_raises_real_evaluation_count(tmp_path):
    results = run_all(_ctx(tmp_path, root="."))
    cov = coverage_of(results)
    assert cov["unnamed_skips"] == 0
    assert cov["evaluated"] >= 65, cov   # measured after the sweep: 67
    # (was >=50 / measured 59 before it) — the floor guards against
    # regression to the first-pass count, not an aspiration.


# ---- §46.3 repair, 2026-10-01: c34 graded the whole append-only history ----

def test_c34_RECOVERS_once_the_latest_row_is_clean(tmp_path):
    """**The repair, and the thing that was impossible before it.** c34 used
    to grade EVERY row in the parity ledger, and that ledger is append-only —
    so one data revision, ever, made it RED FOREVER: a re-base appends a
    corrected row but cannot remove the DEFECT rows. A check whose verdict
    cannot move carries no information.

    It now grades the CURRENT state — the latest row per strategy — and
    reports the history instead. The defect is still in the ledger and still
    reported; what changes is that the estate can recover."""
    _write_jsonl(tmp_path, "data/tester/t0_parity.jsonl", [
        {"strategy_id": "S1", "data_date": "2026-09-01", "spec_hash": "aa",
         "verdict": "DEFECT_DATA_REVISION",
         "flips": [{"date": "2026-08-31", "recorded": 1, "recomputed": 0}]},
        {"strategy_id": "S1", "data_date": "2026-09-02", "spec_hash": "aa",
         "verdict": "PARITY_OK", "flips": []}])
    res = REG["Q34.C1"](_ctx(tmp_path))
    assert res.outcome == GREEN, res.detail
    # the history is REPORTED, never graded away
    assert "history (reported, not graded)" in res.detail
    assert "1 of 2 rows not PARITY_OK" in res.detail


def test_c34_still_REDS_on_a_current_defect_so_nothing_is_hidden(tmp_path):
    """The repair must not buy recovery with blindness: a strategy whose
    LATEST row is a defect is still RED, and named."""
    _write_jsonl(tmp_path, "data/tester/t0_parity.jsonl", [
        {"strategy_id": "S1", "data_date": "2026-09-01", "spec_hash": "aa",
         "verdict": "PARITY_OK", "flips": []},
        {"strategy_id": "S1", "data_date": "2026-09-02", "spec_hash": "aa",
         "verdict": "DEFECT_DATA_REVISION",
         "flips": [{"date": "2026-09-01", "recorded": 1, "recomputed": 0}]}])
    res = REG["Q34.C1"](_ctx(tmp_path))
    assert res.outcome == RED
    assert "S1" in res.detail and "2026-09-02" in res.detail
    assert "LATEST parity row not PARITY_OK" in res.detail


def test_c34_grades_each_strategy_separately(tmp_path):
    """One strategy's standing revision must not clear another's, and one
    clean strategy must not mask another's defect."""
    _write_jsonl(tmp_path, "data/tester/t0_parity.jsonl", [
        {"strategy_id": "CLEAN", "data_date": "2026-09-02",
         "spec_hash": "aa", "verdict": "PARITY_OK", "flips": []},
        {"strategy_id": "DIRTY", "data_date": "2026-09-02",
         "spec_hash": "bb", "verdict": "DEFECT_DATA_REVISION",
         "flips": [{"date": "2026-09-01", "recorded": 1, "recomputed": 0}]}])
    res = REG["Q34.C1"](_ctx(tmp_path))
    assert res.outcome == RED
    assert "1/2 strategies" in res.detail and "DIRTY" in res.detail


def test_c34_takes_the_latest_row_by_DATA_DATE_not_by_ledger_order(tmp_path):
    """`t0_rebase` appends a corrected row for the REVISED date, which is
    OLDER than today's — so the rebase row is written last but is not the
    latest. Grading by ledger order would turn c34 green before any run has
    confirmed the fix; grading by data_date waits for the next real run,
    which is the conservative and honest reading."""
    _write_jsonl(tmp_path, "data/tester/t0_parity.jsonl", [
        {"strategy_id": "S1", "data_date": "2026-09-10", "spec_hash": "aa",
         "verdict": "DEFECT_DATA_REVISION",
         "flips": [{"date": "2026-09-01", "recorded": 1, "recomputed": 0}]},
        # the re-base, appended LAST but dated to the revision it corrects
        {"strategy_id": "S1", "data_date": "2026-09-01", "spec_hash": "aa",
         "verdict": "PARITY_OK", "flips": [],
         "rebased": {"recorded": 1, "by": "Hussain", "reason": "vendor"}}])
    res = REG["Q34.C1"](_ctx(tmp_path))
    assert res.outcome == RED, (
        "a re-base alone must not turn the verdict green — the next parity "
        "run is what confirms the flip is gone")


def test_c34_reports_a_historical_missing_flips_record_without_grading_it(tmp_path):
    """Same principle as the verdict: a legacy row with no flips record is a
    permanent record gap, so grading it would make c34 unrecoverable again."""
    _write_jsonl(tmp_path, "data/tester/t0_parity.jsonl", [
        {"strategy_id": "S1", "data_date": "2026-09-01", "spec_hash": "aa",
         "verdict": "PARITY_OK"},                      # no flips key
        {"strategy_id": "S1", "data_date": "2026-09-02", "spec_hash": "aa",
         "verdict": "PARITY_OK", "flips": []}])
    res = REG["Q34.C1"](_ctx(tmp_path))
    assert res.outcome == GREEN, res.detail
    assert "1 without a flips record" in res.detail
