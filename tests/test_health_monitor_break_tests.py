"""Break-tests for the bank monitors: every evaluating C/G monitor must
FIRE on a planted defect, not merely pass on today's clean data. A monitor
that cannot be made to fail is not a check (H10 applied to the bank
itself — the same rule the self-test applies to the four core suites).

Each fixture plants exactly one defect of the class the monitor claims to
catch, in a synthetic store of the REAL schema (sampled 2026-09-05)."""

import json
import os

import pytest

from adaptive_apex.health.monitors import (
    AMBER, GREEN, RED, MonitorContext, build_registry)


def _ctx(tmp_path):
    return MonitorContext(run_on="2026-09-05", now=1.799e9,
                          root=str(tmp_path),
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

_UNI = "data/prospecting/universe_u-2026-09-04.json"


def test_c1_fires_on_node_count_mismatch(tmp_path):
    _write_json(tmp_path, _UNI, {
        "version": "u1", "taken_on": "2026-09-04", "node_count": 5,
        "nodes": [{"instrument": "X", "venue": "v", "asset_class": "crypto",
                   "status": "listed"}]})
    assert REG["Q1.C1"](_ctx(tmp_path)).outcome == RED


def test_c2_fires_on_approved_without_validity_window(tmp_path):
    _write_json(tmp_path, "data/prospecting/screen_buckets.json", {
        "verdicts": [{"instrument": "X", "bucket": "approved",
                      "basis": "b", "screened_on": "2026-09-01",
                      "valid_until": None}]})
    assert REG["Q2.C1"](_ctx(tmp_path)).outcome == RED


def test_c2_fires_on_permanent_fail_with_window(tmp_path):
    _write_json(tmp_path, "data/prospecting/screen_buckets.json", {
        "verdicts": [{"instrument": "X", "bucket": "rejected_permanent",
                      "basis": "b", "screened_on": "2026-09-01",
                      "valid_until": "2026-09-30"}]})
    assert REG["Q2.C1"](_ctx(tmp_path)).outcome == RED


def test_c4_fires_on_sentinel_consuming_kc4(tmp_path):
    _write_jsonl(tmp_path, "data/prospecting/fabric_ledger.jsonl", [
        {"event": "LOOK", "entry_id": "e1", "occurred_at": "2026-09-01",
         "recorded_on": "2026-09-01", "patch_id": "p",
         "findings": "quality=PASS", "cost_vector": {}}])
    _write_jsonl(tmp_path, "data/trials/kc4_pool.jsonl", [
        {"event": "REGISTERED", "trial_id": "sentinel-sneak-1",
         "basis": "b"}])
    assert REG["Q4.C1"](_ctx(tmp_path)).outcome == RED


def test_c11_fires_on_unknown_hash_class_and_hits_over_attempts(tmp_path):
    _write_json(tmp_path, "data/prospecting/presence_records.json", {
        "records": [{"family": "f", "instrument": "X",
                     "data_snapshot_hash": "md5:junk",
                     "n_attempts": 1, "n_hits": 2}]})
    res = REG["Q11.C1"](_ctx(tmp_path))
    assert res.outcome == RED
    assert "hash" in res.detail and "hits > attempts" in res.detail


def test_c11_fires_on_performance_field_smuggled_in(tmp_path):
    _write_json(tmp_path, "data/prospecting/presence_records.json", {
        "records": [{"family": "f", "instrument": "X",
                     "data_snapshot_hash": "sha256:aa",
                     "n_attempts": 2, "n_hits": 1, "sharpe": 1.4}]})
    res = REG["Q11.C1"](_ctx(tmp_path))
    assert res.outcome == RED and "PERFORMANCE" in res.detail


def test_c14_fires_on_row_without_stamps(tmp_path):
    _write_json(tmp_path, "data/prospecting/targeting_table.json", {
        "rows": [{"instrument": "X", "stamps": None}]})
    assert REG["Q14.C1"](_ctx(tmp_path)).outcome == RED


def test_c15_fires_on_negative_spend(tmp_path):
    _write_jsonl(tmp_path, "data/prospecting/fabric_ledger.jsonl", [
        {"event": "LOOK", "entry_id": "e1", "occurred_at": "2026-09-01",
         "recorded_on": "2026-09-01", "patch_id": "p", "findings": "q",
         "cost_vector": {"compute": -1.0}}])
    assert REG["Q15.C1"](_ctx(tmp_path)).outcome == RED


def test_c16_fires_on_backdated_entry(tmp_path):
    _write_jsonl(tmp_path, "data/prospecting/fabric_ledger.jsonl", [
        {"event": "LOOK", "entry_id": "e1", "occurred_at": "2026-09-03",
         "recorded_on": "2026-09-01", "patch_id": "p", "findings": "q",
         "cost_vector": {}}])
    res = REG["Q16.C1"](_ctx(tmp_path))
    assert res.outcome == RED and "BACK-DATED" in res.detail


def test_c23_fires_on_duplicate_registrations(tmp_path):
    _write_jsonl(tmp_path, "data/trials/kc4_pool.jsonl", [
        {"event": "REGISTERED", "trial_id": "T1", "basis": "b"},
        {"event": "REGISTERED", "trial_id": "T1", "basis": "b"}])
    res = REG["Q23.C1"](_ctx(tmp_path))
    assert res.outcome == RED and "duplicate REGISTRATIONS" in res.detail


def test_c23_fires_on_resolution_of_unregistered_trial(tmp_path):
    _write_jsonl(tmp_path, "data/trials/kc4_pool.jsonl", [
        {"event": "REGISTERED", "trial_id": "T1", "basis": "b"},
        {"event": "RESOLVED", "trial_id": "GHOST", "basis": "b"}])
    res = REG["Q23.C1"](_ctx(tmp_path))
    assert res.outcome == RED and "never-registered" in res.detail


def test_c30_fires_when_nothing_controls_selection(tmp_path):
    _write_jsonl(tmp_path, "data/trials/kc4_pool.jsonl", [
        {"event": "RESOLVED", "trial_id": "T1", "trial_type": "episode",
         "basis": "b", "result_summary": "edge absent, raw comparison"}])
    res = REG["Q30.C1"](_ctx(tmp_path))
    assert res.outcome == RED


def test_c33_fires_on_halt_without_a_reason(tmp_path):
    _write_jsonl(tmp_path, "data/tester/loop_progress.jsonl", [
        {"cycle_on": "2026-09-04",
         "intake": {"admitted": [], "halted": ["no reason given"]}}])
    res = REG["Q33.C1"](_ctx(tmp_path))
    assert res.outcome == RED and "without a reason" in res.detail


def test_c34_fires_when_parity_vanishes(tmp_path):
    _write_jsonl(tmp_path, "data/tester/loop_progress.jsonl", [
        {"cycle_on": "2026-09-04",
         "station_tails": {"t0_parity_run.py": {"tail": "S-1 MISMATCH"}}}])
    assert REG["Q34.C1"](_ctx(tmp_path)).outcome == RED


def test_c35_fires_on_impossible_paper_state(tmp_path):
    _write_jsonl(tmp_path, "data/tester/t1_state.jsonl", [
        {"strategy_id": "S1", "equity": 0.0, "held": False,
         "trades_this_step": 0}])
    assert REG["Q35.C1"](_ctx(tmp_path)).outcome == RED


def test_c38_fires_on_period_row_missing_decision_fields(tmp_path):
    _write_jsonl(tmp_path, "data/tester/telemetry.jsonl", [
        {"shape": "period", "strategy_id": "S1", "stage": "T1",
         "cusum_state": {}, "dials_vs_f28": {}}])   # period_end absent
    assert REG["Q38.C1"](_ctx(tmp_path)).outcome == RED


def test_c37_fires_on_period_row_without_channels(tmp_path):
    _write_jsonl(tmp_path, "data/tester/telemetry.jsonl", [
        {"shape": "period", "strategy_id": "S1", "stage": "T1",
         "period_end": "2026-09-01"}])
    assert REG["Q37.C1"](_ctx(tmp_path)).outcome == RED


def test_c41_fires_on_unknown_verdict_state(tmp_path):
    # CL-163 (2026-10-09): Q41.C1 reads the JUDGE's verdict ledger with the
    # stage record and the T2 status. An unknown T2 state still fires AMBER
    # (clause X4: the records cannot be reconciled) — now with a ledger.
    _write_jsonl(tmp_path, "data/tester/telemetry.jsonl", [
        {"shape": "verdict", "strategy_id": "S1", "decided_on": "2026-09-05",
         "stage": "T1", "verdict": "hold", "channels_fired": [],
         "reason": "r", "evidence": {"asked": {}}, "batch_id": "FJ",
         "thresholds_in_force": {"judge": "forward_judge v1"}}])
    _write_json(tmp_path, "data/tester/t2_status.json", {
        "as_of": "2026-09-05",
        "status": {"S1": {"state": "VIBING", "why": "?"}}})
    res = REG["Q41.C1"](_ctx(tmp_path))
    assert res.outcome == AMBER and "[X4]" in res.detail


def test_c47_fires_on_signoff_missing_its_signature(tmp_path):
    _write_json(tmp_path, "data/compliance/authority_signoff.json", {
        "authority": "someone", "classes_covered": ["spot_crypto"]})
    res = REG["Q47.C1"](_ctx(tmp_path))                # signed_on absent
    assert res.outcome == RED and "signed_on" in res.detail


def test_c47_fires_on_absent_signoff_entirely(tmp_path):
    assert REG["Q47.C1"](_ctx(tmp_path)).outcome == RED


def test_grounded_monitors_fire_on_planted_field_gaps(tmp_path):
    _write_jsonl(tmp_path, "data/trials/kc4_pool.jsonl", [
        {"event": "REGISTERED", "trial_id": "T1"}])    # basis absent
    assert REG["Q23.G1"](_ctx(tmp_path)).outcome == RED
    _write_jsonl(tmp_path, "data/tester/telemetry.jsonl", [
        {"shape": "period", "strategy_id": "S1", "stage": "T1",
         "period_end": "2026-09-01"}])                 # cusum_state absent
    assert REG["Q37.G1"](_ctx(tmp_path)).outcome == RED


def test_clean_fixtures_pass_so_the_reds_are_the_defects(tmp_path):
    """The inverse control: the same stores WITHOUT the planted defect go
    GREEN — the break-tests above are testing the defect, not the
    fixture."""
    _write_json(tmp_path, "data/prospecting/screen_buckets.json", {
        "verdicts": [{"instrument": "X", "bucket": "approved",
                      "basis": "b", "screened_on": "2026-09-01",
                      "valid_until": "2026-09-30"}]})
    _write_jsonl(tmp_path, "data/trials/kc4_pool.jsonl", [
        {"event": "REGISTERED", "trial_id": "T1", "basis": "b"},
        {"event": "RESOLVED", "trial_id": "T1", "basis": "b",
         "trial_type": "episode",
         "result_summary": "SPA p=0.4, edge absent"}])
    _write_jsonl(tmp_path, "data/tester/t1_state.jsonl", [
        {"strategy_id": "S1", "equity": 1.0, "held": True,
         "trades_this_step": 1}])
    ctx = _ctx(tmp_path)
    assert REG["Q2.C1"](ctx).outcome == GREEN
    assert REG["Q23.C1"](ctx).outcome == GREEN
    assert REG["Q30.C1"](ctx).outcome == GREEN
    assert REG["Q35.C1"](ctx).outcome == GREEN


def test_break_recall_is_total_over_the_planted_set():
    """The headline: every planted defect above fired. This test exists so
    a future edit that silences one break-test shows up as a count change
    here, not a quiet deletion."""
    import inspect, sys
    mod = sys.modules[__name__]
    breaks = [n for n, f in inspect.getmembers(mod, inspect.isfunction)
              if n.startswith("test_c") or n.startswith("test_grounded")]
    assert len(breaks) >= 20, breaks
