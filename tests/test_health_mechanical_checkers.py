"""Build steps 4-7 DoDs:
4. GROUNDED: a planted nonexistent-record citation halts its emitter and
   files a work order (finding).
5. ALIVE: a planted stalled queue is reported within one nightly run.
6. PRODUCTIVE: the phase's binding constraint is named with days lost.
7. CORRECT: every planted break is flagged and attributed to its station.
"""

import numpy as np
import pytest

from adaptive_apex.health.checkers.grounded import (
    Citation, HaltBoard, RecordView, check_citations, run_grounded_check)
from adaptive_apex.health.checkers.alive import (
    AliveBaselines, BASELINE_FLOOR, StageObservation, check_alive,
    detect_repeat_action)
from adaptive_apex.health.checkers.productive import (
    ControlChart, StageWait, constraint_receipt, find_constraint)
from adaptive_apex.health.checkers.correct import (
    PLANTED_DEFECTS, adversarial_regimes, empirical_bootstrap,
    mutation_drill, parametric_jump_sv, plant_defect,
    relation_duplicate_does_not_inflate, relation_permutation_invariance,
    relation_scale_invariance)
from adaptive_apex.health.record_resolvers import screen_verdict_resolver


# ---- GROUNDED (step 4) ---------------------------------------------------

def _store(records):
    def resolve(rid):
        return records.get(rid, RecordView(exists=False))
    return resolve


def test_dod_nonexistent_record_halts_emitter_and_files_finding(tmp_path):
    board = HaltBoard(root=str(tmp_path))
    cites = [Citation("R-DOES-NOT-EXIST", "score", 1.0, output_ts=10)]
    receipt, finding = run_grounded_check(
        "2026-09-04", "scorecard.emitter", 32, "Scorecard & forward lanes",
        "CREATION LOOP", cites, _store({}), board)
    assert receipt.outcome == "RED"
    assert board.is_halted("scorecard.emitter")
    assert finding is not None and finding.fix_class == "C"
    assert finding.money_path


def test_field_mismatch_and_future_record_both_fail():
    rec = {"R1": RecordView(True, {"score": 2.0}, record_ts=20)}
    v = check_citations("e", [Citation("R1", "score", 1.0, 10)], _store(rec))
    assert v.outcome == "RED"
    assert any("cited" in f for f in v.failures)      # value mismatch
    assert any("future" in f for f in v.failures)     # ts after output


def test_grounded_green_leaves_no_halt(tmp_path):
    board = HaltBoard(root=str(tmp_path))
    rec = {"R1": RecordView(True, {"score": 1.0}, record_ts=5)}
    receipt, finding = run_grounded_check(
        "2026-09-04", "e", 32, "Scorecard", "CREATION LOOP",
        [Citation("R1", "score", 1.0, 10)], _store(rec), board)
    assert receipt.outcome == "GREEN" and finding is None
    assert not board.is_halted("e")


def test_real_store_resolver_grounds_a_true_screening_claim():
    resolve = screen_verdict_resolver()
    v = check_citations("compliance.page",
                        [Citation("BTC-USD", "bucket", "approved", 10)],
                        resolve)
    assert v.outcome == "GREEN"
    v2 = check_citations("compliance.page",
                         [Citation("FAKE-COIN", "bucket", "approved", 10)],
                         resolve)
    assert v2.outcome == "RED"


# ---- ALIVE (step 5) ------------------------------------------------------

def test_dod_planted_stalled_queue_reported_within_one_run(tmp_path):
    b = AliveBaselines(root=str(tmp_path))
    for i in range(BASELINE_FLOOR):
        b.record("tester.t1", 2.0 + 0.2 * (i % 2))   # measured dispersion
    obs = StageObservation("2026-09-04", "tester.t1", age_ticks=50.0,
                           queue_len=9, heartbeat_age=1.0)
    receipt, streak = check_alive(obs, b, 34, "T0 parity runner")
    assert receipt.outcome == "AMBER" and streak == 1
    # third consecutive breach goes RED (freeze_policy)
    receipt3, streak3 = check_alive(obs, b, 34, "T0 parity runner",
                                    amber_streak=2)
    assert receipt3.outcome == "RED"


def test_unmeasured_deadline_is_skipped_never_invented(tmp_path):
    b = AliveBaselines(root=str(tmp_path))
    obs = StageObservation("2026-09-04", "fresh.stage", 999.0, 1, 0.0)
    receipt, _ = check_alive(obs, b, 3, "Background pre-screener")
    assert receipt.outcome == "SKIPPED"
    assert "UNMEASURED" in receipt.detail


def test_component_health_halt_is_carried_not_rederived(tmp_path):
    b = AliveBaselines(root=str(tmp_path))
    obs = StageObservation("2026-09-04", "s", 1.0, 0, 0.0,
                           availability="HALT")
    receipt, _ = check_alive(obs, b, 3, "Background pre-screener")
    assert receipt.outcome == "RED" and "component_health" in receipt.detail


def test_repeat_action_detector_needs_measured_n():
    assert detect_repeat_action(["a"] * 9, ["s"] * 9, None) == "UNMEASURED"
    assert detect_repeat_action(["a"] * 9, ["s"] * 9, 5) == "RED"
    assert detect_repeat_action(["a", "b"] * 5, ["s"] * 10, 5) == "GREEN"
    # state changing => not a loop even with identical actions
    assert detect_repeat_action(["a"] * 9, [str(i) for i in range(9)], 5) == "GREEN"


# ---- PRODUCTIVE (step 6) -------------------------------------------------

def test_dod_binding_constraint_named_with_days_lost():
    waits = [StageWait("boundary.wait", 12.0, "boundary wait"),
             StageWait("tester.t1", 30.0, "sequential stage"),
             StageWait("data.gate", 4.0, "missing input")]
    c = find_constraint(waits)
    assert c.stage == "tester.t1" and c.days_lost == 30.0
    r = constraint_receipt("2026-09-04", waits)
    assert "tester.t1" in r.detail and "30.0 days" in r.detail


def test_chart_alarm_is_amber_names_station_and_needs_baseline():
    ch = ControlChart("judge", "pass_rate")
    r = ch.point("2026-09-04", 0.5, 30, "Judge gates 1-5")
    assert r.outcome == "SKIPPED"           # no limits yet: honest
    for _ in range(25):
        ch.point("2026-09-04", 0.10, 30, "Judge gates 1-5")
    r2 = ch.point("2026-09-04", 0.10, 30, "Judge gates 1-5")
    assert r2.outcome == "GREEN"
    r3 = ch.point("2026-09-04", 9.0, 30, "Judge gates 1-5")
    assert r3.outcome == "AMBER" and "judge" in r3.detail


def test_point_is_judged_by_limits_that_predate_it():
    ch = ControlChart("s", "m", baseline=[1.0] * 25)
    r = ch.point("2026-09-04", 100.0, 30, "Judge gates 1-5")
    assert r.outcome == "AMBER"   # the outlier cannot widen its own limits


# ---- CORRECT (step 7) ----------------------------------------------------

def _clean_frame(n=300, seed=7):
    rng = np.random.default_rng(seed)
    return {"close": 100 + np.cumsum(rng.standard_normal(n) * 0.5),
            "regime": np.zeros(n)}


def _toy_gate(frame):
    """A data gate with the checks the drill plants against. Returns
    (passed, station)."""
    if "signal_next_close" in frame:
        return False, "data_gate.lookahead"
    if "close_dup" in frame and np.array_equal(frame["close_dup"], frame["close"]):
        return False, "data_gate.duplicate"
    if "regime" in frame:
        lab = np.asarray(frame["regime"])
        if not np.all(np.isin(lab, (0.0, 1.0, 2.0))):
            return False, "regime_detect.smoothed_labels"
    if "universe_flag" in frame and np.all(frame["universe_flag"] == 1):
        return False, "data_gate.survivorship"
    if "embargo_len" in frame and np.all(frame["embargo_len"] == 0):
        return False, "standing_rules.embargo"
    if "bar_size_d" in frame and "bar_size_4h" in frame:
        return False, "data_gate.mixed_bars"
    close = np.asarray(frame["close"])
    jumps = np.abs(np.diff(np.log(close)))
    if np.any(jumps > 0.05):
        return False, "data_gate.price_basis"
    return True, ""


def test_dod_every_planted_break_flagged_and_attributed():
    results = mutation_drill(_toy_gate, _clean_frame(), seed=11)
    assert len(results) == len(PLANTED_DEFECTS)
    missed = [r.defect for r in results if not r.caught]
    assert missed == [], f"planted defects missed: {missed}"
    assert all(r.attributed_station for r in results)


def test_a_gate_that_misses_a_defect_is_the_finding():
    def blind_gate(frame):
        return True, ""   # passes everything
    results = mutation_drill(blind_gate, _clean_frame(), seed=11)
    assert all(not r.caught for r in results)


def test_generators_are_seeded_and_distinct_families():
    a = parametric_jump_sv(seed=1, length=200)
    b = parametric_jump_sv(seed=1, length=200)
    c = parametric_jump_sv(seed=2, length=200)
    assert np.array_equal(a, b) and not np.array_equal(a, c)
    rets, labels = adversarial_regimes(seed=3, length=400, switch_every=100)
    assert set(np.unique(labels)) == {0, 1}
    # storm regime carries visibly more variance than calm
    assert rets[labels == 1].std() > 2 * rets[labels == 0].std()


def test_empirical_bootstrap_reuses_spa_resampler_and_plants_nothing():
    x = np.sin(np.arange(500) / 7.0) * 0.01
    y = empirical_bootstrap(x, seed=5, length=300)
    assert len(y) == 300
    assert set(np.round(y, 12)) <= set(np.round(x, 12))  # only real values


def test_planted_sharpe_patch_raises_mean_in_patch():
    plain = parametric_jump_sv(seed=9, length=1000)
    planted = parametric_jump_sv(seed=9, length=1000,
                                 planted=[(200, 400, 0.5)])
    assert planted[200:400].mean() > plain[200:400].mean()
    assert np.array_equal(planted[:200], plain[:200])


def test_metamorphic_core_relations():
    sharpe = lambda r: float(np.mean(r) / (np.std(r) or 1.0))
    rng = np.random.default_rng(0)
    r = rng.standard_normal(500)
    assert relation_scale_invariance(sharpe, r, k=3.0, tol=1e-9)
    assert relation_permutation_invariance(
        lambda xs: sorted(xs), [3, 1, 2], seed=4)
    eff_n = lambda xs: len(set(map(tuple, xs)))
    base = [(1, 2), (3, 4)]
    assert relation_duplicate_does_not_inflate(eff_n, base, 0)
