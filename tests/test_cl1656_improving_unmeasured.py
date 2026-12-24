"""CL-1656 (F283, session A2): neither H32 "improving" receipt may read GREEN without a no-learning
control (research/R-CL1652-1-learning-efficacy.md). RED plants: the states that read GREEN before the fix
(focus steady against its own past; the index beating its residual shadow) must not be GREEN. GREEN twins:
a stall still reads AMBER, and the index losing to its shadow still reads AMBER.
"""
from __future__ import annotations

import json

from adaptive_apex.health.learning_health import (
    UNMEASURED_IMPROVING, analyze_creation_learning, analyze_fabric_learning)


def _plans(tmp_path, plans):
    t = tmp_path / "data" / "trials"
    t.mkdir(parents=True, exist_ok=True)
    (t / "kc4_pool.jsonl").write_text("".join(json.dumps(
        {"event": "REGISTERED", "trial_id": f"T{i}", "family": "ma_cross", "instrument_bar_size": f"C{i} 1d",
         "basis": f"s{i}", "date": "2026-09-06"}) + "\n" for i in range(4)), encoding="utf-8")
    p = tmp_path / "data" / "loop_state"
    p.mkdir(parents=True, exist_ok=True)
    (p / "bg_hunt_allocation.jsonl").write_text("".join(json.dumps(x) + "\n" for x in plans), encoding="utf-8")


def _plan(on, looks, finds):
    """The CL-1140 test's plan shape (tests/test_cl1140_creation_improving_trend.py)."""
    return {"kind": "plan", "run_on": on, "tick_ordinal": 0, "phase": "2026-Q4",
            "tier_split": {"KK": .5}, "focus": ["equity@1d"],
            "shadow": {"slice": 0.1, "arms": ["forex@1h"]},
            "arms": {"equity@1d": {"looks": looks, "finds": finds},
                     "forex@1h": {"looks": 100_000, "finds": 0}}}


def _creation(tmp_path, on):
    receipts, _ = analyze_creation_learning(on, root=str(tmp_path))
    (r,) = [x for x in receipts if x.question_id.endswith(".improving")]
    return r


def _fabric(tmp_path, ch, pr):
    p = tmp_path / "data" / "prospecting"
    p.mkdir(parents=True, exist_ok=True)
    rows = ([{"event": "SHADOW_CHALLENGE", "occurred_at": "2026-09-01"}] * ch
            + [{"event": "SHADOW_PROMOTION", "occurred_at": "2026-09-02", "displaced_patch_id": "p"}] * pr)
    (p / "fabric_ledger.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows), encoding="utf-8")
    receipts, _ = analyze_fabric_learning("2026-09-08", root=str(tmp_path))
    (r,) = [x for x in receipts if x.question_id == "H32.fabric.improving"]
    return r


def test_plant_creation_focus_steady_against_its_past_is_not_green(tmp_path):
    _plans(tmp_path, [_plan("2026-10-01", 10_000, 20), _plan("2026-12-01", 25_000, 50)])
    r = _creation(tmp_path, "2026-12-01")
    assert r.outcome != "GREEN" and r.outcome == "SKIPPED"
    assert UNMEASURED_IMPROVING in r.detail


def test_twin_creation_a_stall_still_ambers(tmp_path):
    _plans(tmp_path, [_plan("2026-10-01", 10_000, 20), _plan("2026-12-01", 25_000, 20)])
    assert _creation(tmp_path, "2026-12-01").outcome == "AMBER"


def test_plant_fabric_index_beating_its_residual_is_not_green(tmp_path):
    r = _fabric(tmp_path, 10, 1)
    assert r.outcome == "SKIPPED" and UNMEASURED_IMPROVING in r.detail and "focus_and_shadow" in r.detail


def test_twin_fabric_losing_to_the_shadow_still_ambers(tmp_path):
    r = _fabric(tmp_path, 10, 8)
    assert r.outcome == "AMBER" and UNMEASURED_IMPROVING not in r.detail
