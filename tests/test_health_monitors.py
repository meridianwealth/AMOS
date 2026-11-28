"""The monitor registry: all 200 bank questions wired — every monitor
either EVALUATES against its component's real store or NAMES the exact
input it waits on. A skip that names nothing is the registry's own
failure mode and is refused here."""

import pytest

from adaptive_apex.health.monitors import (
    GREEN, AMBER, RED, SKIPPED, MonitorContext, build_registry,
    coverage_of, run_all)
from adaptive_apex.health.question_bank import BANK_LENSES, COMPONENTS


def _ctx(tmp_path):
    # Real repo root (read-only reads of the estate's stores); the
    # harness's own mutable state (baselines, charts) isolated to tmp.
    return MonitorContext(run_on="2026-09-05", now=1.799e9, root=".",
                          health_root=str(tmp_path))


def test_registry_is_complete_every_bank_question_has_a_monitor():
    reg = build_registry()
    expected = {f"Q{no}.{lens}1" for no in COMPONENTS
                for lens in BANK_LENSES}
    # Q1.C2 is the Look->Make universe-bridge check added by addendum
    # 210 — a second correct-lens question on component 1.
    expected.add("Q1.C2")
    assert set(reg) == expected
    assert len(reg) == 201


def test_run_all_no_unnamed_skips_and_real_evaluation_happens(tmp_path):
    results = run_all(_ctx(tmp_path))
    cov = coverage_of(results)
    assert cov["wired"] == 201    # 200 bank + Q1.C2 (the bridge check)
    assert cov["unnamed_skips"] == 0, [
        r.qid for r in results if r.outcome == SKIPPED
        and "waiting on" not in r.detail and "UNMEASURED" not in r.detail]
    # Real evaluation, not vacuous wiring: a substantial share of the bank
    # must be judged against real stores on this very repo, tonight.
    assert cov["evaluated"] >= 50, cov


def test_every_waiting_monitor_names_its_input(tmp_path):
    results = run_all(_ctx(tmp_path))
    for r in results:
        if r.outcome == SKIPPED:
            assert ("waiting on" in r.detail or "UNMEASURED" in r.detail), \
                f"{r.qid} skipped without naming its input: {r.detail}"


def test_trial_registry_monitor_evaluates_the_real_kc4_pool(tmp_path):
    reg = build_registry()
    res = reg["Q23.C1"](_ctx(tmp_path))
    assert res.outcome in (GREEN, RED)
    assert "ids" in res.detail or "trial" in res.detail


def test_condition_stamps_monitor_reads_real_targeting_rows(tmp_path):
    reg = build_registry()
    res = reg["Q14.C1"](_ctx(tmp_path))
    assert res.outcome in (GREEN, RED)
    assert "stamps" in res.detail


def test_screen_gate_monitor_checks_validity_windows(tmp_path):
    reg = build_registry()
    res = reg["Q2.C1"](_ctx(tmp_path))
    # AMBER joined the legitimate outcomes 2026-09-08: the standing
    # review-debt state for admitted-pending-review instruments
    # (operator ruling, addendum 215).
    assert res.outcome in (GREEN, AMBER, RED)


def test_backdated_ledger_check_runs_on_real_fabric(tmp_path):
    reg = build_registry()
    res = reg["Q16.C1"](_ctx(tmp_path))
    assert res.outcome in (GREEN, RED, SKIPPED)
    if res.outcome != SKIPPED:
        assert "back-dated" in res.detail or "no back-dated" in res.detail


def test_absent_store_monitor_judges_the_absence(tmp_path):
    # Third sweep: an absent store with a VERIFIED precondition is judged,
    # not skipped — netting results are correctly absent while t2_status
    # shows nothing past T1, and the store is still named.
    reg = build_registry()
    res = reg["Q45.C1"](_ctx(tmp_path))
    assert "netting result records" in res.detail
    assert res.outcome == GREEN and "correctly absent" in res.detail


def test_grounded_monitor_reds_on_planted_provenance_gap(tmp_path):
    # Break-test of the monitor itself: a store whose rows lack the
    # required fields must go RED, not pass quietly.
    import json, os
    fake = {"verdicts": [{"instrument": "X", "bucket": "approved"}]}
    p = tmp_path / "data" / "prospecting"
    os.makedirs(p, exist_ok=True)
    (p / "screen_buckets.json").write_text(json.dumps(fake),
                                           encoding="utf-8")
    ctx = MonitorContext(run_on="2026-09-05", now=1.799e9,
                         root=str(tmp_path),
                         health_root=str(tmp_path / "health"))
    reg = build_registry()
    res = reg["Q2.G1"](ctx)
    assert res.outcome == RED and "provenance" in res.detail


def test_alive_monitors_record_into_measuring_baselines(tmp_path):
    ctx = _ctx(tmp_path)
    reg = build_registry()
    res = reg["Q2.A1"](ctx)
    assert res.outcome in (GREEN, AMBER, SKIPPED)
    if res.outcome == SKIPPED:
        assert "recorded" in res.detail    # measuring, not idle


def test_harness_self_check_reads_its_own_ladder(tmp_path):
    ctx = _ctx(tmp_path)
    reg = build_registry()
    res = reg["Q50.C1"](ctx)
    assert res.outcome == SKIPPED          # tmp health root: no self-test yet
    # against the production health root the same monitor evaluates:
    prod = MonitorContext(run_on="2026-09-05", now=1.799e9, root=".",
                          health_root="data/health", read_only=True)
    res2 = reg["Q50.C1"](prod)
    assert res2.outcome in (GREEN, AMBER, RED)
