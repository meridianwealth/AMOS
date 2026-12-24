"""CL-1140 (F02, session A14): `H32.creation.improving` must be able to read AMBER.

The row: the check compared the focus arms' finds per look with the shadow arms' on the SAME plan's cumulative
counts, and the plan puts an arm in the shadow set exactly when its yield is at or below the pool's (MVT), so focus
beat shadow whenever any find existed. It was GREEN on all 430 plan rows while the focus find rate fell 0.00178 to
0.00075. The grade now compares the focus arms' NEW finds in a trailing window against what their own earlier rate
predicts (a Poisson lower control limit), which a stall can fail.

RED plants fail on the code before the fix; GREEN twins pass before and after.
"""
from __future__ import annotations

import json

from adaptive_apex.health.learning_health import analyze_creation_learning


def _plan(run_on, focus_looks, focus_finds, shadow_looks=100_000, shadow_finds=0):
    return {"kind": "plan", "run_on": run_on, "tick_ordinal": 0, "phase": "2026-Q4",
            "tier_split": {"KK": .5}, "focus": ["equity@1d"],
            "shadow": {"slice": 0.1, "arms": ["forex@1h"]},
            "arms": {"equity@1d": {"looks": focus_looks, "finds": focus_finds},
                     "forex@1h": {"looks": shadow_looks, "finds": shadow_finds}}}


def _write(tmp_path, plans):
    t = tmp_path / "data" / "trials"
    t.mkdir(parents=True, exist_ok=True)
    (t / "kc4_pool.jsonl").write_text("".join(json.dumps(
        {"event": "REGISTERED", "trial_id": f"T{i}", "family": "ma_cross", "instrument_bar_size": f"C{i} 1d",
         "basis": f"s{i}", "date": "2026-09-06"}) + "\n" for i in range(4)), encoding="utf-8")
    d = tmp_path / "data" / "loop_state"
    d.mkdir(parents=True, exist_ok=True)
    (d / "bg_hunt_allocation.jsonl").write_text("".join(json.dumps(p) + "\n" for p in plans), encoding="utf-8")


def _improving(tmp_path, run_on):
    receipts, stats = analyze_creation_learning(run_on, root=str(tmp_path))
    return [r for r in receipts if r.question_id.endswith(".improving")][0], stats


def test_plant_a_stalled_focus_reads_amber_even_while_it_beats_its_shadow(tmp_path):
    """20 finds in 10,000 looks, then 15,000 more looks and no new find (about 30 expected): a stall.
    Focus still beats shadow (20/25,000 against 0/100,000), which is what read GREEN before."""
    _write(tmp_path, [_plan("2026-10-01", 10_000, 20), _plan("2026-12-01", 25_000, 20)])
    r, _ = _improving(tmp_path, "2026-12-01")
    assert r.outcome == "AMBER", r.detail
    assert "control limit" in r.detail


def test_plant_a_halved_find_rate_reads_amber(tmp_path):
    """The row's own shape: rate 0.002 over the first 10,000 looks, then 0.0005 over 20,000 more."""
    _write(tmp_path, [_plan("2026-10-01", 10_000, 20), _plan("2026-12-01", 30_000, 30)])
    r, _ = _improving(tmp_path, "2026-12-01")
    assert r.outcome == "AMBER", r.detail


def test_twin_a_steady_find_rate_reads_green(tmp_path):
    _write(tmp_path, [_plan("2026-10-01", 10_000, 20), _plan("2026-12-01", 25_000, 50)])
    r, _ = _improving(tmp_path, "2026-12-01")
    # Changed 2026-12-24 (F283 / CL-1656, session A2): a steady rate passes the stall check, which is not
    # learning, so it reads SKIPPED (UNMEASURED, no control) and never AMBER: the twin still proves the
    # check does not cry stall on a steady rate.
    assert r.outcome == "SKIPPED", r.detail
    assert "no-learning control" in r.detail and "found no stall" in r.detail


def test_twin_no_finds_at_all_stays_unmeasured(tmp_path):
    _write(tmp_path, [_plan("2026-10-01", 10_000, 0), _plan("2026-12-01", 25_000, 0)])
    r, _ = _improving(tmp_path, "2026-12-01")
    assert r.outcome == "SKIPPED"


def test_after_fix_no_older_plan_is_named_unmeasured_not_graded(tmp_path):
    _write(tmp_path, [_plan("2026-12-01", 25_000, 20)])
    r, _ = _improving(tmp_path, "2026-12-01")
    assert r.outcome == "SKIPPED" and "14 days older" in r.detail


def test_after_fix_a_look_counter_that_went_backwards_is_named(tmp_path):
    _write(tmp_path, [_plan("2026-10-01", 50_000, 20), _plan("2026-12-01", 25_000, 20)])
    r, _ = _improving(tmp_path, "2026-12-01")
    assert r.outcome == "SKIPPED" and "went backwards" in r.detail
